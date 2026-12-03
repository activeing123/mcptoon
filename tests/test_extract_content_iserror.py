# search-first: 搜过=mcptoon 本仓 tests/(test_envelope.py 等) 候选=无 结论=自建 理由=本仓 client._extract_content 的顺序修复回归测试,行为由本仓定义
"""An MCP error must win over structuredContent.

Reported shape (2026-12-02, found by a CLI-vs-MCP differential run): the MCP spec
lets a server attach `structuredContent` to an error result, and openmotion does
exactly that — `{"isError": true, "structuredContent": {"tool", "server",
"result": {"error": {...}}}}`. `_extract_content` returned `structuredContent`
*before* looking at `isError`, so the error object came back as ordinary data:

    mcptoon call openmotion openmotion_get_project projectId=no-such-project-xyz
    -> printed the error object, exit 0

A script writing `mcptoon call ... && next` therefore ran `next` on a failed tool.
On the same four cases the CLI was correct 3/4 while the MCP path was 4/4, the
single divergence being this one. `isError` is the authoritative failure signal,
so it is now checked first; the ordering must not drift back.
"""
from mcptoon.client import MCPClient

_extract_content = MCPClient._extract_content

SC = {"tool": "t", "server": "s", "result": {"error": {"code": "X"}}}


def test_iserror_wins_over_structured_content():
    got = _extract_content({"isError": True, "structuredContent": SC,
                            "content": [{"type": "text", "text": "INVALID_ARGUMENT: x"}]})
    assert got == {"error": True, "message": "INVALID_ARGUMENT: x"}, got


def test_iserror_with_structured_content_and_no_text_still_fails():
    got = _extract_content({"isError": True, "structuredContent": SC, "content": []})
    assert got == {"error": True, "message": "MCP tool returned error"}, got


def test_iserror_joins_every_text_block():
    got = _extract_content({"isError": True, "content": [
        {"type": "text", "text": "part one"},
        {"type": "text", "text": "part two"},
    ]})
    assert got == {"error": True, "message": "part one part two"}, got


def test_structured_content_still_wins_when_the_call_succeeded():
    got = _extract_content({"isError": False, "structuredContent": SC})
    assert got == SC, got


def test_structured_content_is_used_when_iserror_is_absent():
    got = _extract_content({"structuredContent": SC})
    assert got == SC, got


def test_a_non_dict_result_is_returned_unchanged():
    assert _extract_content("plain") == "plain"
    assert _extract_content(None) is None
