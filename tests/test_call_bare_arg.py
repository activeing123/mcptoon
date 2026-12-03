# search-first: 搜过=mcptoon 本仓 tests/(沿 test_call_flag_order.py 的 harness) 候选=无 结论=自建 理由=这是本仓 cli.py 改动的回归测试,被钉的行为由本仓定义,外网没有对应实现可采纳
"""A `call` argument that is neither JSON nor key=value must fail, not vanish.

Reported shape (2026-12-02, measured): a value containing spaces was passed
without quotes, so the shell handed `mcptoon call` four argv items —

    mcptoon call openmotion openmotion_create_project requestId=x \\
        projectType=natural_language title=t namingLanguage=zh-CN \\
        requirements=有 空格 的 中文

`requirements=有` was applied and `空格`, `的`, `中文` were dropped **without any
message**: the tool ran on truncated input and reported success. The same call
with the pair quoted works, which is what makes the unquoted form so dangerous —
it looks like it worked.

`key=value` parsing exists so callers can avoid JSON quoting hazards at the shell
layer; silently discarding the fragments undermines exactly that purpose. Two
layers are pinned here: the exit code/message the user sees, and the stronger
property that the truncated arguments never reach `call_tool` at all.
"""
import io
import sys
from contextlib import redirect_stderr, redirect_stdout
from unittest.mock import patch

from mcptoon import cli


def _run(argv):
    """Drive cli.main() end-to-end, capturing (exit_code, stdout, stderr)."""
    out, err = io.StringIO(), io.StringIO()
    code = 0
    with patch.object(sys, "argv", ["mcptoon"] + argv):
        try:
            with redirect_stdout(out), redirect_stderr(err):
                cli.main()
        except SystemExit as e:
            code = e.code if e.code is not None else 0
    return code, out.getvalue(), err.getvalue()


def _capture(argv, monkeypatch):
    """Run a `call` with the router stubbed; return (exit_code, seen, stderr).

    `seen` stays empty when the argument parser rejects the call before dispatch,
    which is the property that matters here: a rejected call must not reach the
    server with a silently shortened argument set.
    """
    seen = {}

    def fake_call(server, tool, args=None, **kw):
        seen.update(server=server, tool=tool, args=args)
        return {"ok": True}

    monkeypatch.setattr(cli, "call_tool", fake_call)
    code, _out, err = _run(argv)
    return code, seen, err


# ── the regression: a bare token is an error, and nothing is dispatched ──

def test_a_bare_token_is_rejected_and_named(monkeypatch):
    code, seen, err = _capture(["call", "srv", "tool", "a=1", "world"], monkeypatch)
    assert code != 0, "a bare token must not be accepted"
    assert "world" in err, err
    assert seen == {}, "the call must not be dispatched with dropped arguments"


def test_the_shell_split_case_is_loud_instead_of_truncating(monkeypatch):
    # Exactly what the shell produces for an unquoted value with spaces.
    code, seen, err = _capture(
        ["call", "srv", "tool", "requirements=有", "空格", "的", "中文"], monkeypatch)
    assert code != 0
    assert "空格" in err, f"the dropped fragment should be named: {err!r}"
    assert seen == {}, f"truncated args reached the server: {seen!r}"


def test_a_flag_shaped_token_is_rejected_too(monkeypatch):
    # Unknown flags used to be swallowed like any other bare token.
    code, seen, err = _capture(["call", "srv", "tool", "--nope"], monkeypatch)
    assert code != 0
    assert "--nope" in err, err
    assert seen == {}


# ── the supported forms keep working ──

def test_a_quoted_pair_with_spaces_still_works(monkeypatch):
    argv = ["call", "srv", "tool", "requirements=有 空格 的 中文"]
    code, seen, err = _capture(argv, monkeypatch)
    assert code == 0, err
    assert seen["args"] == {"requirements": "有 空格 的 中文"}


def test_json_args_still_work(monkeypatch):
    code, seen, err = _capture(["call", "srv", "tool", '{"q": 1}'], monkeypatch)
    assert code == 0, err
    assert seen["args"] == {"q": 1}


def test_multiple_key_value_pairs_still_work(monkeypatch):
    argv = ["call", "srv", "tool", "a=1", "b=true", "c=hello"]
    code, seen, err = _capture(argv, monkeypatch)
    assert code == 0, err
    assert seen["args"] == {"a": 1, "b": True, "c": "hello"}


def test_a_value_may_itself_contain_an_equals_sign(monkeypatch):
    argv = ["call", "srv", "tool", "expr=a=b"]
    code, seen, err = _capture(argv, monkeypatch)
    assert code == 0, err
    assert seen["args"] == {"expr": "a=b"}
