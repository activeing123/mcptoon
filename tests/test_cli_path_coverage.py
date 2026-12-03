# search-first: 搜过=mcptoon 本仓 tests/(沿 test_call_bare_arg.py 与 test_stdin_bom.py 的 harness) 候选=无 结论=自建 理由=本轮新增四个覆盖点的回归测试,行为由本仓定义,外网无对应实现
"""Four coverage gaps found while judging CLI stability against the MCP path.

Each one was picked because it is a path the differential run did NOT exercise,
and each is pinned at the layer that decides the behaviour:

1. ``--envelope`` must reach the client unchanged — it is the escape hatch to the
   raw MCP result, so a dropped flag would silently return the flattened payload.
2. ``--auto`` with the same tool name on two servers must SAY which server ran.
   ``generate_image`` exists on both ``blender-mcp`` and ``comfy-mcp``; choosing
   one silently made a wrong-server result read as a wrong-tool result
   (measured 2026-12-02).
3. A tool that only one server has must not print that note — otherwise the note
   becomes noise on every ordinary ``--auto`` call and stops being read.
4. ``MCPTOON_CALL_TIMEOUT`` must be honoured, and a large non-ASCII ``--stdin``
   payload must survive (the BOM fix must hold at size, not just for tiny JSON).
"""
import io
import json
import sys

from mcptoon import cli, manifest, router
from mcptoon.client import default_call_timeout


# ── 1. --envelope reaches the client ──

def test_envelope_is_forwarded_to_the_client(monkeypatch):
    seen = {}

    def fake_call(server, tool, args=None, **kw):
        seen.update(kw)
        return {"content": [], "isError": False}

    monkeypatch.setattr(cli, "call_tool", fake_call)
    import contextlib
    out, err = io.StringIO(), io.StringIO()
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
        try:
            from unittest.mock import patch
            with patch.object(sys, "argv", ["mcptoon", "call", "srv", "tool", "--envelope"]):
                cli.main()
        except SystemExit:
            pass
    assert seen.get("return_envelope") is True, seen


# ── 2./3. --auto ambiguity is announced, and only when it exists ──

def test_an_ambiguous_tool_names_the_servers_and_the_one_chosen(monkeypatch, capsys):
    monkeypatch.setattr(manifest, "find_tool_across_servers",
                        lambda t: ["blender-mcp", "comfy-mcp"])
    monkeypatch.setattr(router, "call_tool", lambda *a, **k: {"ok": True})
    got = router.call_tool_auto("generate_image", {})
    cap = capsys.readouterr()
    assert got == {"ok": True}
    assert "exists on 2 servers" in cap.err, cap.err
    assert "blender-mcp" in cap.err and "comfy-mcp" in cap.err
    assert cap.out == "", "the note must never touch stdout"


def test_a_single_server_tool_prints_no_note(monkeypatch, capsys):
    monkeypatch.setattr(manifest, "find_tool_across_servers", lambda t: ["blender-mcp"])
    monkeypatch.setattr(router, "call_tool", lambda *a, **k: {"ok": True})
    router.call_tool_auto("get_scene_info", {})
    cap = capsys.readouterr()
    assert "exists on" not in cap.err


# ── 4. timeout plumbing and a large non-ASCII payload ──

def test_default_call_timeout_follows_the_environment(monkeypatch):
    monkeypatch.delenv("MCPTOON_CALL_TIMEOUT", raising=False)
    assert default_call_timeout() == 30
    monkeypatch.setenv("MCPTOON_CALL_TIMEOUT", "7")
    assert default_call_timeout() == 7


def test_a_large_chinese_payload_survives_stdin_with_a_bom(monkeypatch):
    payload = {"projectId": "abc", "title": "中文标题" * 200, "body": "重复内容" * 400}
    raw = b"\xef\xbb\xbf" + json.dumps(payload, ensure_ascii=False).encode("utf-8")
    assert len(raw) > 5000, "this case only means something at size"

    class _FakeStdin:
        buffer = io.BytesIO(raw)
        encoding = "utf-8"

    monkeypatch.setattr(sys, "stdin", _FakeStdin())
    text = cli._read_stdin_text()
    assert not text.startswith("\ufeff")
    assert json.loads(text) == payload
