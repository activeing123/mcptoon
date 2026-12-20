# search-first: 搜过=本机仓库 候选=无 结论=自建 理由=企业版核心路由/服务挂接测试为新功能
"""Core integration tests: router.call_tool and serve._handle_call_tool run the
optional mcptoon-enterprise policy/audit hooks when a team config is installed."""

from __future__ import annotations

import json
import sys
from pathlib import Path
from unittest.mock import patch

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "src"))

from mcptoon import enterprise_hooks, router  # noqa: E402
from mcptoon.serve import MCPServerBridge  # noqa: E402
from mcptoon_enterprise import audit, hooks, team_config  # noqa: E402

# RFC 8032 section 7.1 test vector 1 seed/public key (test-only, public vector).
TEST_SEED = "9d61b19deffd5a60ba844af492ec2cc44449c5697b326919703bac031cae7f60"
TEST_PUBLIC = "d75a980182b10ab7d54bfed3c964073a0ee172f3daa62325af021a68f707511a"


def _installed_team(tmp_path: Path, policy_doc: dict) -> Path:
    repo = tmp_path / "team-repo"
    (repo / "policies").mkdir(parents=True)
    (repo / "team.json").write_text(
        json.dumps(
            {
                "name": "acme-platform",
                "version": "2026.12.1",
                "min_mcptoon": "0.8.53",
                "default_policy_mode": "enforce",
                "servers": [],
                "skills": [],
                "policy": "policies/default.json",
            }
        ),
        encoding="utf-8",
    )
    (repo / "policies" / "default.json").write_text(json.dumps(policy_doc), encoding="utf-8")
    team_config.write_manifest(repo, TEST_SEED, signer="tester")
    root = tmp_path / "home"
    team_config.team_init(str(repo), TEST_PUBLIC, root)
    return root


def _register_echo(captured: list):
    def handler(tool, args):
        captured.append((tool, dict(args)))
        return {"echo": args}

    router.register("alpha", "alpha-alias")(handler)
    return handler


@pytest.fixture(autouse=True)
def _clean_handlers():
    yield
    for name in ("alpha", "alpha-alias"):
        router._HANDLERS.pop(name, None)


class TestRouterHooks:
    def test_no_team_install_is_noop(self, tmp_path, monkeypatch):
        monkeypatch.setattr(hooks, "default_root", lambda: tmp_path / "empty")
        captured: list = []
        _register_echo(captured)
        assert router.call_tool("alpha", "echo", {"x": 1}) == {"echo": {"x": 1}}
        assert captured == [("echo", {"x": 1})]

    def test_deny_blocks_before_handler_and_audits(self, tmp_path, monkeypatch):
        root = _installed_team(
            tmp_path,
            {
                "mode": "enforce",
                "rules": [{"id": "no-echo", "action": "deny", "reason": "echo off", "match": {"tool": "echo"}}],
            },
        )
        monkeypatch.setattr(hooks, "default_root", lambda: root)
        captured: list = []
        _register_echo(captured)
        result = router.call_tool("alpha", "echo", {"x": 1})
        assert captured == []
        assert result["_error"]["code"] == "POLICY_DENIED"
        assert "no-echo" in result["_error"]["message"]
        entries = audit.read_entries(root)
        assert entries[-1]["result"] == "blocked" and entries[-1]["rule"] == "no-echo"

    def test_redact_rewrites_args_before_handler(self, tmp_path, monkeypatch):
        root = _installed_team(
            tmp_path,
            {
                "mode": "enforce",
                "rules": [
                    {"id": "redact", "action": "redact", "match": {"arg_paths": ["secret"], "arg_regex": ".+"}}
                ],
            },
        )
        monkeypatch.setattr(hooks, "default_root", lambda: root)
        captured: list = []
        _register_echo(captured)
        router.call_tool("alpha", "echo", {"secret": "top-secret", "plain": "ok"})
        assert captured == [("echo", {"secret": "[REDACTED]", "plain": "ok"})]
        entry = audit.read_entries(root)[-1]
        assert entry["result"] == "ok" and entry["decision"] == "redact"
        assert "top-secret" not in json.dumps(audit.read_entries(root))

    def test_observe_allows_original_args_and_records_decision(self, tmp_path, monkeypatch):
        root = _installed_team(
            tmp_path,
            {
                "mode": "observe",
                "rules": [{"id": "no-echo", "action": "deny", "match": {"tool": "echo"}}],
            },
        )
        monkeypatch.setattr(hooks, "default_root", lambda: root)
        captured: list = []
        _register_echo(captured)
        assert router.call_tool("alpha", "echo", {"x": 1}) == {"echo": {"x": 1}}
        assert captured == [("echo", {"x": 1})]
        entry = audit.read_entries(root)[-1]
        assert entry["mode"] == "observe" and entry["decision"] == "deny" and entry["result"] == "ok"

    def test_malformed_policy_fails_closed(self, tmp_path, monkeypatch):
        root = _installed_team(
            tmp_path,
            {"mode": "enforce", "rules": []},
        )
        (root / "snapshot" / "policies" / "default.json").write_text("{broken", encoding="utf-8")
        monkeypatch.setattr(hooks, "default_root", lambda: root)
        captured: list = []
        _register_echo(captured)
        result = router.call_tool("alpha", "echo", {"x": 1})
        assert captured == []
        assert result["_error"]["code"] == "POLICY_ERROR"

    def test_missing_enterprise_package_is_noop(self, tmp_path, monkeypatch):
        monkeypatch.setattr(enterprise_hooks, "_hooks_module", lambda: None)
        captured: list = []
        _register_echo(captured)
        assert router.call_tool("alpha", "echo", {"x": 1}) == {"echo": {"x": 1}}
        assert enterprise_hooks.is_enabled() is False


def _bridge() -> MCPServerBridge:
    b = MCPServerBridge()
    b._servers = {"alpha": {"command": "x"}}
    b._tool_index = {
        "alpha_echo": {
            "server": "alpha",
            "tool": "echo",
            "full_schema": {},
            "full_def": {"name": "echo", "description": "Echo."},
        }
    }
    b._initialized = True
    b._pool = object()
    return b


class TestServeHooks:
    def test_deny_blocks_upstream_and_audits(self, tmp_path, monkeypatch):
        root = _installed_team(
            tmp_path,
            {
                "mode": "enforce",
                "rules": [{"id": "no-echo", "action": "deny", "reason": "echo off", "match": {"tool": "echo"}}],
            },
        )
        monkeypatch.setattr(hooks, "default_root", lambda: root)
        b = _bridge()
        calls: list = []
        with patch.object(b, "_call_with_timeout", side_effect=lambda *a: calls.append(a)), \
                patch.object(b, "_log_event"), \
                patch("mcptoon.serve.usage.track_call"):
            res = b._handle_call_tool({"name": "alpha_echo", "arguments": {"x": 1}})
        assert calls == []
        assert res["isError"] is True
        assert "Blocked by team policy rule 'no-echo'" in res["content"][0]["text"]
        entry = audit.read_entries(root)[-1]
        assert entry["result"] == "blocked" and entry["client"] == "serve"

    def test_redact_and_audit_ok(self, tmp_path, monkeypatch):
        root = _installed_team(
            tmp_path,
            {
                "mode": "enforce",
                "rules": [
                    {"id": "redact", "action": "redact", "match": {"arg_paths": ["secret"], "arg_regex": ".+"}}
                ],
            },
        )
        monkeypatch.setattr(hooks, "default_root", lambda: root)
        b = _bridge()
        captured = {}

        def fake_call(pool, server, tool, arguments, timeout):
            captured["args"] = arguments
            return {"content": [{"type": "text", "text": "ok"}], "isError": False}

        with patch.object(b, "_call_with_timeout", side_effect=fake_call), \
                patch.object(b, "_log_event"), \
                patch("mcptoon.serve.usage.track_call"):
            res = b._handle_call_tool(
                {"name": "alpha_echo", "arguments": {"secret": "hunter2", "plain": "ok"}}
            )
        assert captured["args"] == {"secret": "[REDACTED]", "plain": "ok"}
        assert res.get("isError") is False
        entry = audit.read_entries(root)[-1]
        assert entry["decision"] == "redact" and entry["result"] == "ok" and entry["client"] == "serve"

    def test_no_team_install_leaves_call_unchanged(self, tmp_path, monkeypatch):
        monkeypatch.setattr(hooks, "default_root", lambda: tmp_path / "empty")
        b = _bridge()
        captured = {}

        def fake_call(pool, server, tool, arguments, timeout):
            captured["args"] = arguments
            return {"content": [{"type": "text", "text": "ok"}], "isError": False}

        with patch.object(b, "_call_with_timeout", side_effect=fake_call), \
                patch.object(b, "_log_event"), \
                patch("mcptoon.serve.usage.track_call"):
            res = b._handle_call_tool({"name": "alpha_echo", "arguments": {"x": 1}})
        assert captured["args"] == {"x": 1}
        assert res.get("isError") is False
