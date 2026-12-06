# search-first: skip=仓库内部单元测试，验证本仓 status 行为，不引入任何外部库或实现
"""`mcptoon status` must repair a lagging skill index, not instruct the reader.

Measured 2026-12-06 on this machine: `status` printed

    Skills in catalog  : 592 index entries ...
                           (live catalog has 621 — index may be stale, run
                           `mcptoon skills index`)

Two numbers for one fact, plus homework for the user: a status command was asked
"how many skills" and answered "ask me again after you run my other command".
`ensure_index()` already exists and rebuilds only when a skill actually changed
under the index (catalog_signature), so the repair is affordable here and this
machine's second run prints the one true number (621) with no caveat line.

These tests pin the repair, not the wall clock: skills.load_index is stubbed, so
nothing walks the filesystem.
"""

from __future__ import annotations

import io
from contextlib import redirect_stderr, redirect_stdout

from mcptoon import cli, skills


def _run_status():
    out, err = io.StringIO(), io.StringIO()
    with redirect_stdout(out), redirect_stderr(err):
        cli._cmd_status([], "human")
    return out.getvalue() + err.getvalue()


def _install_counts(monkeypatch, *, index_n: int, live_n: int):
    """Fake an index of ``index_n`` entries and a live count of ``live_n``."""
    state = {"rebuilt": False, "build_calls": 0}

    def load_index():
        n = live_n if state["rebuilt"] else index_n
        return {"skills": [{"slug": f"s{i}"} for i in range(n)]}

    def ensure_index(verbose: bool = False):
        state["build_calls"] += 1
        state["rebuilt"] = True
        return True

    monkeypatch.setattr(skills, "load_index", load_index)
    monkeypatch.setattr(skills, "_load_skill_token_cache",
                        lambda: {"figures": {"count": live_n}})
    monkeypatch.setattr(skills, "ensure_index", ensure_index)
    return state


def test_a_lagging_index_is_repaired_instead_of_reported(monkeypatch):
    state = _install_counts(monkeypatch, index_n=592, live_n=621)
    out = _run_status()
    assert state["build_calls"] == 1, "status must ask for the rebuild"
    assert "index may be stale" not in out
    assert "run `mcptoon skills index`" not in out
    assert "621 index entries" in out


def test_agreeing_counts_never_trigger_a_rebuild(monkeypatch):
    """A healthy machine pays nothing: the cheap read path stays cheap."""
    state = _install_counts(monkeypatch, index_n=621, live_n=621)
    out = _run_status()
    assert state["build_calls"] == 0
    assert "621 index entries" in out
    assert "index may be stale" not in out


def test_the_index_count_wins_when_it_already_leads(monkeypatch):
    """An index ahead of the cached live figure is not stale — just newer."""
    state = _install_counts(monkeypatch, index_n=621, live_n=610)
    out = _run_status()
    assert state["build_calls"] == 0
    assert "621 index entries" in out
