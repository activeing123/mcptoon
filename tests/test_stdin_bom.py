# search-first: 搜过=mcptoon 本仓 tests/(沿 test_call_bare_arg.py 的 harness) 候选=无 结论=自建 理由=本仓 cli.py 的 _read_stdin_text 回归测试,行为由本仓定义,外网无对应实现
"""`--stdin` must accept a BOM-prefixed UTF-8 payload.

Reported shape (2026-12-02, measured): on Windows the two most natural ways to
produce a `--stdin` payload both prepend a UTF-8 BOM —

    "{...}" | Out-File -Encoding utf8 payload.json   # Out-File utf8 writes a BOM
    "{...}" | mcptoon call <server> <tool> --stdin   # PowerShell pipes a BOM

`_read_stdin_text()` decoded the bytes with plain ``utf-8``, which keeps the BOM as
U+FEFF, and ``json.loads`` then rejected the entire payload with
"Unexpected UTF-8 BOM (decode using utf-8-sig)". So `--stdin` — the documented way
to pass large or nesting-heavy arguments — was broken for the ordinary Windows
spelling of "give it a file".

``utf-8-sig`` strips a leading BOM when present and is byte-for-byte identical to
``utf-8`` when it is absent, so the fix cannot regress a BOM-less payload; both
directions are pinned here.
"""
import io
import json
import sys
from unittest.mock import patch

from mcptoon import cli

PAYLOAD = {"projectId": "abc-123", "note": "中文也要能过"}
BODY = json.dumps(PAYLOAD, ensure_ascii=False)
BOM = b"\xef\xbb\xbf"


class _FakeStdin:
    """Only what `_read_stdin_text` touches: `.buffer` and `.encoding`."""

    def __init__(self, raw, encoding="utf-8"):
        self.buffer = io.BytesIO(raw)
        self.encoding = encoding


def _read(raw, monkeypatch, encoding="utf-8"):
    monkeypatch.setattr(sys, "stdin", _FakeStdin(raw, encoding))
    return cli._read_stdin_text()


def test_a_bom_prefixed_payload_is_accepted(monkeypatch):
    text = _read(BOM + BODY.encode("utf-8"), monkeypatch)
    assert not text.startswith("\ufeff"), "the BOM must be stripped, not carried through"
    assert json.loads(text) == PAYLOAD


def test_a_payload_without_a_bom_is_unchanged(monkeypatch):
    text = _read(BODY.encode("utf-8"), monkeypatch)
    assert text == BODY
    assert json.loads(text) == PAYLOAD


def test_an_empty_payload_is_still_empty(monkeypatch):
    assert _read(b"", monkeypatch) == ""


def test_a_non_utf8_payload_falls_back_to_the_stream_encoding(monkeypatch):
    text = _read(PAYLOAD["note"].encode("cp936"), monkeypatch, encoding="cp936")
    assert text == PAYLOAD["note"]


def test_the_call_path_accepts_a_bom_prefixed_stdin(monkeypatch):
    """End-to-end through `call --stdin`, which is the surface users hit."""
    seen = {}

    def fake_call(server, tool, args=None, **kw):
        seen.update(server=server, tool=tool, args=args)
        return {"ok": True}

    monkeypatch.setattr(cli, "call_tool", fake_call)
    monkeypatch.setattr(sys, "stdin", _FakeStdin(BOM + BODY.encode("utf-8")))
    out, err = io.StringIO(), io.StringIO()
    code = 0
    with patch.object(sys, "argv", ["mcptoon", "call", "srv", "tool", "--stdin"]):
        try:
            from contextlib import redirect_stderr, redirect_stdout
            with redirect_stdout(out), redirect_stderr(err):
                cli.main()
        except SystemExit as e:
            code = e.code if e.code is not None else 0
    assert code == 0, err.getvalue()
    assert seen["args"] == PAYLOAD
