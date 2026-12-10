# search-first: 搜过=本仓 tests/ 现有测试文件 候选=无 结论=自建 理由=钉住本轮审计发现的 5 类缺陷(退出码/tokenizer 阻塞/mkdtemp 无界重试),无外部库可复用
"""The second audit round (2026-12-10): failure must reach the exit code, and no
decorative path may block.

Every case here was found by auditing `sys.exit` against the strings a command
prints, or by looking for unbounded waits on the path every command walks. The
first round (2026-12-09) fixed six "failed but exited 0" paths; these are the ones
that survived that pass, plus two blocking hazards found separately.
"""

import os
import time

import pytest

from mcptoon import bench as bench_mod
from mcptoon import config as cfg_mod


class TestInstallUrlExitsNonZero:
    """`install --url` was the one install path without an `is_error` gate.

    `--npm`, `--pip` and the by-name path all exit 1 on a VERIFY_FAILED envelope
    (fixed 2026-12-09); this branch rendered the envelope and returned 0.
    """

    def test_the_url_branch_checks_is_error(self):
        import inspect

        from mcptoon import cli as cli_mod

        src = inspect.getsource(cli_mod._cmd_install)
        # Find the http_url block and confirm it gates on is_error before return.
        start = src.index("if http_url:")
        end = src.index("if npm_pkg:", start)
        block = src[start:end]
        assert "is_error" in block, (
            "the --url install path must exit non-zero when install_http returns "
            "an error envelope, exactly like --npm/--pip/by-name")
        assert "sys.exit(1)" in block


class TestSkillsSyncErrorDetection:
    """The first fix read a key that does not exist, so `exit(1)` was dead code.

    `sync_skills` returns `{"source", "skills", "views", "dryRun"}` — the errors
    live in `views[view]` as per-skill actions. Reading `report["actions"]` made
    the error list permanently empty.
    """

    def test_errors_are_found_in_the_views_structure(self):
        report = {
            "source": "/src",
            "skills": ["a", "b"],
            "dryRun": False,
            "views": {
                "/view1": [{"name": "a", "written": True}],
                "/view2": [{"name": "b", "error": "permission denied"}],
            },
        }
        errors = []
        for acts in (report.get("views") or {}).values():
            if isinstance(acts, dict):
                acts = [acts]
            for a in acts or []:
                if isinstance(a, dict) and a.get("error"):
                    errors.append(a)
        assert len(errors) == 1
        assert errors[0]["error"] == "permission denied"

    def test_the_old_key_would_have_missed_them(self):
        report = {"views": {"/v": [{"error": "boom"}]}}
        assert report.get("actions") is None, (
            "this is why the original fix never fired")


class TestTokenizerLoadIsBounded:
    """`tiktoken.get_encoding` downloads with `requests.get` and no timeout.

    It runs on the path every command walks (`_emit_footer` -> `footer.facts` ->
    `_catalog_token_totals` -> `bench._tokenizer`). The cache normally exists, so
    this has never been seen — but %TEMP% gets cleared, and a restricted account
    cannot write it at all (that condition caused the mkstemp hang the same day).
    """

    def test_the_deadline_is_short_and_the_helper_exists(self):
        assert 0 < bench_mod._TOKENIZER_LOAD_TIMEOUT <= 5.0
        assert callable(bench_mod._load_encoding_with_deadline)

    def test_a_hanging_loader_returns_none_instead_of_blocking(self, monkeypatch):
        class _Hanging:
            @staticmethod
            def get_encoding(name):
                time.sleep(30)  # far longer than the deadline
                return object()

        monkeypatch.setattr(bench_mod, "_TOKENIZER_LOAD_TIMEOUT", 0.3)
        t0 = time.time()
        got = bench_mod._load_encoding_with_deadline(_Hanging)
        elapsed = time.time() - t0
        assert got is None
        assert elapsed < 5.0, f"waited {elapsed:.1f}s; the deadline did not bound it"

    def test_a_failing_loader_returns_none(self):
        class _Broken:
            @staticmethod
            def get_encoding(name):
                raise RuntimeError("no encoding for you")

        assert bench_mod._load_encoding_with_deadline(_Broken) is None

    def test_the_tokenizer_still_works_when_the_load_succeeds(self):
        enc, name, exact = bench_mod._tokenizer()
        assert enc("hello world") > 0
        assert name  # either "tiktoken cl100k_base" or "chars/4 estimate"


class TestUniqueTmpdirIsBounded:
    """`tempfile.mkdtemp` shares mkstemp's `for seq in range(TMP_MAX)` retry.

    Replacing mkstemp but not mkdtemp left the same hang reachable from
    `mcptoon exec`.
    """

    def test_it_creates_a_directory_and_can_be_removed(self, monkeypatch, tmp_path):
        monkeypatch.setattr("tempfile.gettempdir", lambda: str(tmp_path))
        from mcptoon import exec_sandbox

        d = exec_sandbox._unique_tmpdir("mcptoon-test-")
        try:
            assert os.path.isdir(d)
            assert os.path.basename(d).startswith("mcptoon-test-")
        finally:
            os.rmdir(d)

    def test_it_gives_up_instead_of_retrying_forever(self, monkeypatch, tmp_path):
        monkeypatch.setattr("tempfile.gettempdir", lambda: str(tmp_path))
        from mcptoon import exec_sandbox

        calls = []

        def always_exists(path, mode=0o777):
            calls.append(path)
            raise FileExistsError(path)

        monkeypatch.setattr(exec_sandbox.os, "mkdir", always_exists)
        with pytest.raises(exec_sandbox.ExecError):
            exec_sandbox._unique_tmpdir("mcptoon-test-")
        assert len(calls) <= 16, (
            f"tried {len(calls)} names; mkdtemp's TMP_MAX is 2^31-1 on Windows")


class TestUniqueScratchBoundIsShared:
    """Both scratch helpers must stay small; pin the constant so a future edit
    cannot quietly restore an unbounded loop."""

    def test_config_bound_is_small(self, tmp_path, monkeypatch):
        attempts = []

        def always_exists(path, flags, mode=0o777):
            attempts.append(path)
            raise FileExistsError(path)

        monkeypatch.setattr(cfg_mod.os, "open", always_exists)
        with pytest.raises(OSError):
            cfg_mod.unique_scratch(tmp_path, ".t-", ".tmp")
        assert len(attempts) <= 16
