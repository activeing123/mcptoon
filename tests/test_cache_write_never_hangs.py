# search-first: 搜过=本仓 tests/ 无此场景 候选=无 结论=自建 理由=钉住 2026-12-10 的 tempfile.mkstemp 无限重试卡死
"""A cache write must never be able to hang the CLI.

Measured 2026-12-10 on a machine whose `%TEMP%` was not writable by the
interpreter: `mcptoon list` never returned (40 s, killed), `mcptoon doctor` ran
**60.7 minutes** with no output, and a fresh venv reproduced it 3/3.

Root cause is a Python stdlib property, not a bug in that stdlib: on Windows
`tempfile.TMP_MAX` is `2147483647`, and `mkstemp`'s `PermissionError` branch
(`tempfile.py:259-264`) reads a *writable-looking* directory as "that name is
taken, try another" and `continue`s. When the open is denied for a reason
`os.access(W_OK)` cannot see, every retry fails identically and the loop runs up
to two billion times.

These tests pin the replacement (`config.unique_scratch`): bounded retries,
fast failure, and callers that swallow the failure instead of propagating it.
"""

import os
import time

import pytest

from mcptoon import config as cfg_mod
from mcptoon import footer as footer_mod


class TestUniqueScratchIsBounded:
    def test_a_plain_directory_works(self, tmp_path):
        fd, path = cfg_mod.unique_scratch(tmp_path, ".t-", ".tmp")
        os.close(fd)
        assert os.path.dirname(path) == str(tmp_path)
        assert os.path.basename(path).startswith(".t-")
        assert os.path.basename(path).endswith(".tmp")
        os.unlink(path)

    def test_two_calls_never_share_a_name(self, tmp_path):
        fd1, p1 = cfg_mod.unique_scratch(tmp_path, ".t-", ".tmp")
        fd2, p2 = cfg_mod.unique_scratch(tmp_path, ".t-", ".tmp")
        try:
            assert p1 != p2, "concurrent writers must not share a scratch file"
        finally:
            os.close(fd1)
            os.close(fd2)
            os.unlink(p1)
            os.unlink(p2)

    def test_an_unwritable_parent_fails_fast(self):
        """The whole point: a directory that cannot be written raises, quickly.

        Before the fix this call was `tempfile.mkstemp(dir=...)`, which retries
        up to TMP_MAX (2^31-1 on Windows) times — an effective hang.
        """
        # A path that cannot exist as a directory on any platform.
        missing = os.path.join(os.sep, "mcptoon-no-such-parent", "no-such-dir")
        t0 = time.time()
        with pytest.raises(OSError):
            cfg_mod.unique_scratch(missing, ".t-", ".tmp")
        elapsed = time.time() - t0
        assert elapsed < 2.0, (
            f"unique_scratch took {elapsed:.1f}s to fail; it must give up after a "
            "bounded number of attempts, not retry for billions")

    def test_it_gives_up_after_a_bounded_number_of_attempts(self, tmp_path, monkeypatch):
        """Pinned so a future 'just use mkstemp' change cannot come back."""
        attempts = []

        def always_exists(path, flags, mode=0o777):
            attempts.append(path)
            raise FileExistsError(path)

        monkeypatch.setattr(cfg_mod.os, "open", always_exists)
        with pytest.raises(OSError):
            cfg_mod.unique_scratch(tmp_path, ".t-", ".tmp")
        assert len(attempts) <= 16, (
            f"tried {len(attempts)} names; the retry count must stay small and "
            "bounded (mkstemp's TMP_MAX is 2^31-1 on Windows)")


class TestTokenTotalsWriteNeverHangs:
    def test_save_returns_immediately_when_the_cache_dir_is_unusable(
            self, tmp_path, monkeypatch):
        """`_save_token_totals` is decorative — it must never block a command."""
        # Point the token-totals path at a directory that cannot be written to.
        missing = tmp_path / "gone" / "footer-token-totals.json"
        monkeypatch.setattr(footer_mod, "_token_totals_path", lambda: missing)
        t0 = time.time()
        footer_mod._save_token_totals("k", (1, 2, 3, 4))  # must not raise
        elapsed = time.time() - t0
        assert elapsed < 2.0, (
            f"_save_token_totals blocked for {elapsed:.1f}s; a cache write must "
            "never hold the CLI hostage")

    def test_save_swallows_a_scratch_failure(self, tmp_path, monkeypatch):
        target = tmp_path / "footer-token-totals.json"

        def boom(*a, **k):
            raise OSError("no scratch for you")

        monkeypatch.setattr(footer_mod, "_token_totals_path", lambda: target)
        monkeypatch.setattr(cfg_mod, "unique_scratch", boom)
        footer_mod._save_token_totals("k", (1, 2, 3, 4))  # must not raise
