# Copyright 2025-2026 activeing123
#
# Licensed under the Apache License, Version 2.0 (the "License");
# you may not use this file except in compliance with the License.
# You may obtain a copy of the License at
#
#     http://www.apache.org/licenses/LICENSE-2.0
#
# Unless required by applicable law or agreed to in writing, software
# distributed under the License is distributed on an "AS IS" BASIS,
# WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
# See the License for the specific language governing permissions and
# limitations under the License.

"""`status` must not lecture about a stale skills index — it repairs it.

Reported 2026-10-17: `mcptoon status` showed 464 skills (the built index) while
`bench` / `footer-facts` showed 469 (a live scan). The 2026-10-17 fix printed
"(live catalog has 469 — index may be stale, run `mcptoon skills index`)" — two
numbers for one fact plus homework. Since 2026-12-06 `status` rebuilds the index
itself when the live count is higher, and only prints the caveat when that
rebuild could not run (read-only home, scan error) — then the command really is
the fix. These drive `_cmd_status` and pin both halves.

`ensure_index` is stubbed in every case: the real one rebuilds from the real
skill roots and writes the real index file, which a unit test must never do.
"""
import io
from contextlib import redirect_stdout

from mcptoon import cli
from mcptoon import bench as bench_mod
from mcptoon import config as cfg
from mcptoon import manifest as manifest_mod
from mcptoon import skills as skills_mod


def _stub_index(monkeypatch, n):
    monkeypatch.setattr(skills_mod, "load_index",
                        lambda: {"skills": [{"slug": f"s{i}"} for i in range(n)]})


def _wire(monkeypatch, tmp_path, *, index_n, live_n, repaired_n=None):
    """Wire `_cmd_status` to fake counts; `repaired_n` models a successful rebuild."""
    monkeypatch.setattr(manifest_mod, "get_manifest", lambda use_cache=True: {})
    monkeypatch.setattr(cfg, "_settings_file", lambda: tmp_path / "settings.json")
    monkeypatch.setattr(cfg, "list_servers", lambda: [])
    monkeypatch.setattr(cli, "_gateway_wired_in", lambda: False)
    monkeypatch.setattr(bench_mod, "_tokenizer",
                        lambda: (lambda s: len(s), "tiktoken cl100k_base", True))
    _stub_index(monkeypatch, index_n)
    monkeypatch.setattr(skills_mod, "_load_skill_token_cache",
                        lambda: {"figures": {"count": live_n}})

    def _ensure(verbose=False):
        if repaired_n is None:
            return False
        _stub_index(monkeypatch, repaired_n)
        return True

    monkeypatch.setattr(skills_mod, "ensure_index", _ensure)


def _status_out():
    buf = io.StringIO()
    with redirect_stdout(buf):
        cli._cmd_status([], fmt="human")
    return buf.getvalue()


def _status_json():
    import json
    buf = io.StringIO()
    with redirect_stdout(buf):
        cli._cmd_status([], fmt="json")
    return json.loads(buf.getvalue())


def test_lagging_index_is_repaired_before_the_row_prints(monkeypatch, tmp_path):
    _wire(monkeypatch, tmp_path, index_n=464, live_n=469, repaired_n=469)
    out = _status_out()
    assert "469" in out, out
    assert "464" not in out, out
    assert "may be stale" not in out, out
    assert "mcptoon skills index" not in out, out


def test_caveat_survives_when_the_rebuild_cannot_run(monkeypatch, tmp_path):
    # Read-only home / scan error: the index really is behind and nothing fixed
    # it, so naming the command is still the honest thing to do.
    _wire(monkeypatch, tmp_path, index_n=464, live_n=469)
    out = _status_out()
    assert "464" in out
    assert "469" in out, out
    assert "may be stale" in out
    assert "mcptoon skills index" in out


def test_no_hint_when_counts_agree(monkeypatch, tmp_path):
    _wire(monkeypatch, tmp_path, index_n=469, live_n=469)
    out = _status_out()
    assert "469" in out
    assert "stale" not in out, out


def test_json_reports_the_repaired_count_and_no_stale_flag(monkeypatch, tmp_path):
    # A script reading --json needs the number `status` now prints, not the one
    # the index held before the repair.
    _wire(monkeypatch, tmp_path, index_n=464, live_n=469, repaired_n=469)
    data = _status_json()
    assert data["skills"] == 469
    assert data["skills_live"] == 469
    assert data["skills_stale"] is False


def test_json_keeps_the_stale_flag_when_the_rebuild_failed(monkeypatch, tmp_path):
    _wire(monkeypatch, tmp_path, index_n=464, live_n=469)
    data = _status_json()
    assert data["skills"] == 464
    assert data["skills_live"] == 469
    assert data["skills_stale"] is True
