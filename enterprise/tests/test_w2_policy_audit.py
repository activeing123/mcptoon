# search-first: 搜过=本机仓库 候选=无 结论=自建 理由=企业版 W2 策略与 W3 审计测试为新功能
"""W2/W3 tests: policy engine, hook evaluation, audit hash chain and export."""

from __future__ import annotations

import json
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from mcptoon_enterprise import audit, hooks, policy, team_config  # noqa: E402
from mcptoon_enterprise.policy import PolicyError  # noqa: E402

# RFC 8032 section 7.1 test vector 1 seed/public key (test-only, public vector).
TEST_SEED = "9d61b19deffd5a60ba844af492ec2cc44449c5697b326919703bac031cae7f60"
TEST_PUBLIC = "d75a980182b10ab7d54bfed3c964073a0ee172f3daa62325af021a68f707511a"


def _policy(mode="enforce", rules=None, default="allow"):
    return policy.parse_policy(
        {"version": 1, "mode": mode, "default": default, "rules": rules or []}
    )


def _installed_team(tmp_path: Path, policy_doc: dict, mode: str = "enforce") -> Path:
    repo = tmp_path / "team-repo"
    (repo / "policies").mkdir(parents=True)
    (repo / "team.json").write_text(
        json.dumps(
            {
                "name": "acme-platform",
                "version": "2026.12.1",
                "min_mcptoon": "0.8.53",
                "default_policy_mode": mode,
                "servers": [],
                "skills": [],
                "policy": "policies/default.json",
            }
        ),
        encoding="utf-8",
    )
    (repo / "policies" / "default.json").write_text(
        json.dumps(policy_doc), encoding="utf-8"
    )
    team_config.write_manifest(repo, TEST_SEED, signer="tester")
    root = tmp_path / "home"
    team_config.team_init(str(repo), TEST_PUBLIC, root)
    return root


class TestPolicyEvaluate:
    def test_default_allow(self):
        d = _policy().evaluate("srv", "tool", {})
        assert d["decision"] == "allow" and d["rule"] is None and d["enforced"] is True

    def test_default_deny(self):
        d = _policy(default="deny").evaluate("srv", "tool", {})
        assert d["decision"] == "deny" and d["rule"] is None

    def test_deny_rule_matches_server_glob_and_tool_glob(self):
        p = _policy(
            rules=[
                {
                    "id": "no-prod",
                    "action": "deny",
                    "reason": "prod locked",
                    "match": {"server": "prod-*", "tool": "*query*"},
                }
            ]
        )
        d = p.evaluate("prod-db", "sql_query", {})
        assert d["decision"] == "deny" and d["rule"] == "no-prod"
        assert d["reason"] == "prod locked"
        assert p.evaluate("dev-db", "sql_query", {})["decision"] == "allow"
        assert p.evaluate("prod-db", "status", {})["decision"] == "allow"

    def test_server_list_pattern(self):
        p = _policy(
            rules=[{"id": "r", "action": "deny", "match": {"server": ["a", "b-*"]}}]
        )
        assert p.evaluate("b-2", "t", {})["decision"] == "deny"
        assert p.evaluate("c", "t", {})["decision"] == "allow"

    def test_arg_regex_with_paths(self):
        p = _policy(
            rules=[
                {
                    "id": "no-write",
                    "action": "deny",
                    "match": {"arg_regex": r"(?i)\b(drop|delete)\b", "arg_paths": ["sql"]},
                }
            ]
        )
        assert p.evaluate("db", "query", {"sql": "DROP TABLE x"})["decision"] == "deny"
        assert (
            p.evaluate("db", "query", {"note": "drop it", "sql": "select 1"})["decision"]
            == "allow"
        )

    def test_arg_equals_nested_path(self):
        p = _policy(
            rules=[
                {"id": "prod-env", "action": "approval", "match": {"arg_equals": {"env": "prod"}}}
            ]
        )
        assert p.evaluate("s", "t", {"env": "prod"})["decision"] == "approval"
        assert p.evaluate("s", "t", {"env": "dev"})["decision"] == "allow"
        assert p.evaluate("s", "t", {})["decision"] == "allow"

    def test_arg_equals_dotted_path(self):
        p = _policy(
            rules=[
                {"id": "nested", "action": "deny", "match": {"arg_equals": {"opts.mode": "prod"}}}
            ]
        )
        assert p.evaluate("s", "t", {"opts": {"mode": "prod"}})["decision"] == "deny"
        assert p.evaluate("s", "t", {"opts": {"mode": "dev"}})["decision"] == "allow"

    def test_first_match_wins(self):
        p = _policy(
            rules=[
                {"id": "a", "action": "deny", "match": {"tool": "*"}},
                {"id": "b", "action": "allow", "match": {"tool": "*"}},
            ]
        )
        assert p.evaluate("s", "t", {})["rule"] == "a"

    def test_redact_enforce_rewrites_only_matching_paths(self):
        p = _policy(
            rules=[
                {
                    "id": "redact-token",
                    "action": "redact",
                    "match": {"arg_paths": ["token"], "arg_regex": ".+"},
                }
            ]
        )
        d = p.evaluate("s", "t", {"token": "abc", "other": "keep"})
        assert d["decision"] == "redact"
        assert d["arguments"]["token"] == "[REDACTED]"
        assert d["arguments"]["other"] == "keep"
        assert d["enforced"] is True

    def test_observe_keeps_original_args_and_not_enforced(self):
        p = _policy(
            mode="observe",
            rules=[
                {
                    "id": "r",
                    "action": "redact",
                    "match": {"arg_paths": ["token"], "arg_regex": ".+"},
                }
            ],
        )
        d = p.evaluate("s", "t", {"token": "abc"})
        assert d["decision"] == "redact"
        assert d["arguments"]["token"] == "abc"
        assert d["enforced"] is False

    def test_redact_without_paths_redacts_matching_strings_recursively(self):
        p = _policy(
            rules=[{"id": "r", "action": "redact", "match": {"arg_regex": "secret"}}]
        )
        d = p.evaluate("s", "t", {"a": {"b": "my secret"}, "c": "fine"})
        assert d["arguments"]["a"]["b"] == "[REDACTED]"
        assert d["arguments"]["c"] == "fine"

    @pytest.mark.parametrize(
        "doc",
        [
            None,
            [],
            {"mode": "bogus"},
            {"default": "maybe"},
            {"rules": "no"},
            {"rules": [{"action": "nope"}]},
            {"rules": [{"id": "x", "action": "allow", "match": {"unknown": 1}}]},
            {"rules": [{"id": "x", "action": "allow"}, {"id": "x", "action": "deny"}]},
            {"rules": [{"id": "x", "action": "allow", "match": {"arg_regex": "("}}]},
            {"rules": [{"id": "x", "action": "allow", "match": {"arg_equals": []}}]},
        ],
    )
    def test_malformed_policy_rejected(self, doc):
        with pytest.raises(PolicyError):
            policy.parse_policy(doc)


class TestHooks:
    def test_no_team_install_is_noop(self, tmp_path):
        result = hooks.pre_call("s", "t", {"a": 1}, root=tmp_path / "empty")
        assert result["allowed"] is True and result["pending"] is None
        assert result["arguments"] == {"a": 1}

    def test_enforce_deny_blocks_and_writes_audit(self, tmp_path):
        root = _installed_team(
            tmp_path,
            {
                "mode": "enforce",
                "rules": [{"id": "deny-prod", "action": "deny", "reason": "no prod", "match": {"server": "prod"}}],
            },
        )
        result = hooks.pre_call("prod", "t", {"x": 1}, root=root)
        assert result["allowed"] is False and result["decision"] == "deny"
        entries = audit.read_entries(root)
        assert len(entries) == 1
        assert entries[0]["result"] == "blocked" and entries[0]["rule"] == "deny-prod"
        assert audit.verify(root)["ok"] is True

    def test_enforce_approval_blocks_without_env(self, tmp_path, monkeypatch):
        monkeypatch.delenv("MCPTOON_ENTERPRISE_APPROVE", raising=False)
        root = _installed_team(
            tmp_path,
            {
                "mode": "enforce",
                "rules": [{"id": "ask", "action": "approval", "match": {"tool": "deploy"}}],
            },
        )
        result = hooks.pre_call("s", "deploy", {}, root=root)
        assert result["allowed"] is False and result["decision"] == "approval"

    def test_enforce_approval_allowed_with_env(self, tmp_path, monkeypatch):
        monkeypatch.setenv("MCPTOON_ENTERPRISE_APPROVE", "1")
        root = _installed_team(
            tmp_path,
            {
                "mode": "enforce",
                "rules": [{"id": "ask", "action": "approval", "match": {"tool": "deploy"}}],
            },
        )
        result = hooks.pre_call("s", "deploy", {}, root=root)
        assert result["allowed"] is True
        assert result["decision"] == "approval-approved"
        entry = hooks.finish_call(result["pending"], ok=True)
        assert entry["decision"] == "approval-approved" and entry["result"] == "ok"

    def test_enforce_redact_rewrites_arguments(self, tmp_path):
        root = _installed_team(
            tmp_path,
            {
                "mode": "enforce",
                "rules": [
                    {
                        "id": "redact",
                        "action": "redact",
                        "match": {"arg_paths": ["password"], "arg_regex": ".+"},
                    }
                ],
            },
        )
        result = hooks.pre_call("s", "login", {"password": "hunter2", "user": "bob"}, root=root)
        assert result["allowed"] is True
        assert result["arguments"] == {"password": "[REDACTED]", "user": "bob"}
        entry = hooks.finish_call(result["pending"], ok=True)
        assert entry["args_preview"] == '{"password": "[REDACTED]", "user": "bob"}'
        assert "hunter2" not in json.dumps(audit.read_entries(root))

    def test_observe_records_decision_but_allows_original_args(self, tmp_path):
        root = _installed_team(
            tmp_path,
            {
                "mode": "observe",
                "rules": [{"id": "deny-all", "action": "deny", "match": {"tool": "*"}}],
            },
        )
        result = hooks.pre_call("s", "t", {"x": 1}, root=root)
        assert result["allowed"] is True and result["decision"] == "deny"
        assert result["arguments"] == {"x": 1}
        entry = hooks.finish_call(result["pending"], ok=True)
        assert entry["decision"] == "deny" and entry["result"] == "ok" and entry["mode"] == "observe"

    def test_fail_closed_when_policy_file_missing(self, tmp_path):
        root = _installed_team(tmp_path, {"mode": "enforce", "rules": []})
        (root / "snapshot" / "policies" / "default.json").unlink()
        with pytest.raises(PolicyError, match="missing"):
            hooks.pre_call("s", "t", {}, root=root)

    def test_safe_args_preview_scrubs_secrets(self):
        preview = audit.safe_args_preview(
            {
                "password": "hunter2",
                "api_key": "sk-abcdefgh12345678",
                "nested": {"token": "x"},
                "note": "ghp_" + "a" * 36,
                "ok": "visible",
            }
        )
        assert "hunter2" not in preview
        assert "sk-abcdefgh12345678" not in preview
        assert "ghp_" not in preview
        assert "visible" in preview
        assert "[REDACTED]" in preview


class TestAudit:
    def test_chain_append_and_verify(self, tmp_path):
        e1 = audit.append(tmp_path, {"actor": "a", "server": "s", "tool": "t", "result": "ok"})
        e2 = audit.append(tmp_path, {"actor": "a", "server": "s", "tool": "u", "result": "blocked"})
        assert e1["seq"] == 1 and e1["prev"] == ""
        assert e2["seq"] == 2 and e2["prev"] == e1["hash"]
        result = audit.verify(tmp_path)
        assert result == {"ok": True, "entries": 2, "error": None, "bad_seq": None}

    def test_tampering_detected(self, tmp_path):
        audit.append(tmp_path, {"actor": "a", "server": "s", "tool": "t", "result": "ok"})
        audit.append(tmp_path, {"actor": "a", "server": "s", "tool": "u", "result": "ok"})
        path = audit.audit_path(tmp_path)
        lines = path.read_text(encoding="utf-8").splitlines()
        first = json.loads(lines[0])
        first["tool"] = "evil"
        lines[0] = json.dumps(first, sort_keys=True)
        path.write_text("\n".join(lines) + "\n", encoding="utf-8")
        result = audit.verify(tmp_path)
        assert result["ok"] is False and "hash mismatch" in result["error"]

    def test_removing_entry_breaks_chain(self, tmp_path):
        for i in range(3):
            audit.append(tmp_path, {"actor": "a", "server": "s", "tool": f"t{i}", "result": "ok"})
        path = audit.audit_path(tmp_path)
        lines = path.read_text(encoding="utf-8").splitlines()
        path.write_text("\n".join([lines[0], lines[2]]) + "\n", encoding="utf-8")
        result = audit.verify(tmp_path)
        assert result["ok"] is False and "seq" in result["error"]

    def test_invalid_json_line_detected(self, tmp_path):
        audit.append(tmp_path, {"actor": "a", "server": "s", "tool": "t", "result": "ok"})
        path = audit.audit_path(tmp_path)
        with path.open("a", encoding="utf-8") as fh:
            fh.write("{not json}\n")
        result = audit.verify(tmp_path)
        assert result["ok"] is False and "invalid JSON" in result["error"]

    def test_empty_log_verifies_ok(self, tmp_path):
        assert audit.verify(tmp_path)["ok"] is True

    def test_export_jsonl_and_json(self, tmp_path):
        audit.append(tmp_path, {"actor": "a", "server": "s", "tool": "t", "result": "ok"})
        audit.append(tmp_path, {"actor": "a", "server": "s", "tool": "u", "result": "blocked"})
        out1 = tmp_path / "out" / "a.jsonl"
        r1 = audit.export_audit(tmp_path, out1, "jsonl")
        assert r1["entries"] == 2 and len(out1.read_text(encoding="utf-8").splitlines()) == 2
        out2 = tmp_path / "out" / "a.json"
        r2 = audit.export_audit(tmp_path, out2, "json")
        assert r2["entries"] == 2 and len(json.loads(out2.read_text(encoding="utf-8"))) == 2
        with pytest.raises(ValueError):
            audit.export_audit(tmp_path, tmp_path / "x", "csv")

    def test_args_digest_is_stable(self):
        a = audit.args_digest({"b": 1, "a": 2})
        b = audit.args_digest({"a": 2, "b": 1})
        assert a == b and len(a) == 64
