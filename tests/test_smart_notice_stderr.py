# search-first: 搜过=mcptoon 本仓 tests/(沿 test_stdin_bom.py 风格) 候选=无 结论=自建 理由=本仓 compressor.compress_with_ccr 的 notice_to_stderr 回归测试,行为由本仓定义
"""The CLI's compressed output must stay machine-readable on stdout.

Reported shape (2026-12-02, measured): `compress_with_ccr` renders the compressed
body as JSON and then appends the "[mcptoon smart: ...]" notice to the *same*
string. That is right for the MCP bridge (the model reads one text blob and needs
to learn its payload was cut), but the CLI advertises machine-readable stdout for
`--json`, `| jq` and `json.loads`. Redirecting a call to a file produced 13,587
bytes of valid JSON followed by the notice line, and `json.loads` rejected the
whole file with "Extra data: line 2 column 1".

`notice_to_stderr=True` moves the notice to stderr and leaves the body pure. The
default stays inline so the MCP path cannot change; both directions are pinned.
"""
import io
import json
import sys

from mcptoon import compressor


def _big_payload():
    """Large enough that `compress` reports applied=True (else the test is vacuous)."""
    return {"items": [{"i": n, "text": "重复内容" * 40, "pad": "x" * 300}
                      for n in range(120)]}


def _compress(**kw):
    return compressor.compress_with_ccr(_big_payload(), server="srv", tool="tool", **kw)


def test_the_cli_path_returns_parseable_json_and_puts_the_notice_on_stderr(monkeypatch):
    err = io.StringIO()
    monkeypatch.setattr(sys, "stderr", err)
    text, stats = _compress(notice_to_stderr=True)
    assert stats.get("applied"), "payload must actually be compressed for this test to mean anything"
    assert text is not None
    parsed = json.loads(text)  # must not raise
    assert isinstance(parsed, dict)
    assert "mcptoon smart" in err.getvalue(), "the notice must still be reported somewhere"


def test_the_mcp_path_keeps_the_notice_inline(monkeypatch):
    err = io.StringIO()
    monkeypatch.setattr(sys, "stderr", err)
    text, stats = _compress()  # default: no notice_to_stderr
    assert stats.get("applied")
    assert "mcptoon smart" in text, "serve relies on the notice riding with the body"
    assert "mcptoon smart" not in err.getvalue()


def test_nothing_compressed_still_returns_none(monkeypatch):
    monkeypatch.setattr(sys, "stderr", io.StringIO())
    text, stats = compressor.compress_with_ccr({"a": 1}, server="srv", tool="tool",
                                              notice_to_stderr=True)
    assert text is None
    assert not stats.get("applied")
