# search-first: 搜过=本机仓库 候选=无 结论=自建 理由=企业版 W3 报表与 W4 许可/插件测试为新功能
"""W3/W4 tests: team report aggregation, offline license, plugin package build, CLI."""

from __future__ import annotations

import json
import sys
from datetime import datetime, timezone
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from mcptoon_enterprise import audit, cli, license as license_mod, plugin_build, team_config, team_report  # noqa: E402
from mcptoon_enterprise.license import LicenseError  # noqa: E402

# RFC 8032 section 7.1 test vector 1 seed/public key (test-only, public vector).
TEST_SEED = "9d61b19deffd5a60ba844af492ec2cc44449c5697b326919703bac031cae7f60"
TEST_PUBLIC = "d75a980182b10ab7d54bfed3c964073a0ee172f3daa62325af021a68f707511a"


def _installed_team(tmp_path: Path, with_skill: bool = True) -> Path:
    repo = tmp_path / "team-repo"
    (repo / "policies").mkdir(parents=True)
    skills = []
    if with_skill:
        (repo / "skills" / "code-review").mkdir(parents=True)
        (repo / "skills" / "code-review" / "SKILL.md").write_text("# code review\n", encoding="utf-8")
        skills = ["skills/code-review"]
    (repo / "team.json").write_text(
        json.dumps(
            {
                "name": "acme-platform",
                "version": "2026.12.1",
                "min_mcptoon": "0.8.53",
                "default_policy_mode": "observe",
                "servers": [],
                "skills": skills,
                "policy": "policies/default.json",
            }
        ),
        encoding="utf-8",
    )
    (repo / "policies" / "default.json").write_text(
        json.dumps({"version": 1, "mode": "observe", "rules": []}), encoding="utf-8"
    )
    team_config.write_manifest(repo, TEST_SEED, signer="tester")
    root = tmp_path / "home"
    team_config.team_init(str(repo), TEST_PUBLIC, root)
    return root


def _license_doc(tmp_path: Path, expires: str, features=None, plan: str = "team") -> Path:
    payload = {
        "v": 1,
        "licensee": "Acme",
        "plan": plan,
        "issued_at": "2026-12-01",
        "expires_at": expires,
        "features": features if features is not None else ["report", "plugin"],
        "seats": 5,
    }
    doc = license_mod.build_license(payload, TEST_SEED)
    path = tmp_path / "license.json"
    path.write_text(json.dumps(doc), encoding="utf-8")
    return path


class TestLicense:
    def test_build_and_verify_valid(self, tmp_path):
        path = _license_doc(tmp_path, "2027-12-01")
        doc = json.loads(path.read_text(encoding="utf-8"))
        result = license_mod.verify_license(
            doc, public_key=TEST_PUBLIC, now=datetime(2026, 12, 20, tzinfo=timezone.utc)
        )
        assert result["valid"] is True and result["grace"] is False
        assert result["payload"]["licensee"] == "Acme"
        assert result["days_left"] == 346

    def test_wrong_public_key_invalid(self, tmp_path):
        doc = json.loads(_license_doc(tmp_path, "2027-12-01").read_text(encoding="utf-8"))
        other = "3d4017c3e843895a92b70aa74d1b7ebc9c982ccf2ec4968cc0cd55f12af4660c"
        result = license_mod.verify_license(doc, public_key=other)
        assert result["valid"] is False and "signature" in result["reason"]

    def test_tampered_payload_invalid(self, tmp_path):
        doc = json.loads(_license_doc(tmp_path, "2027-12-01").read_text(encoding="utf-8"))
        doc["payload"]["licensee"] = "Evil"
        assert license_mod.verify_license(doc, public_key=TEST_PUBLIC)["valid"] is False

    def test_expired_within_grace_is_valid(self, tmp_path):
        doc = json.loads(_license_doc(tmp_path, "2026-11-01").read_text(encoding="utf-8"))
        result = license_mod.verify_license(
            doc, public_key=TEST_PUBLIC, now=datetime(2026, 11, 20, tzinfo=timezone.utc)
        )
        assert result["valid"] is True and result["grace"] is True and result["days_left"] == 0

    def test_expired_beyond_grace_invalid(self, tmp_path):
        doc = json.loads(_license_doc(tmp_path, "2026-11-01").read_text(encoding="utf-8"))
        result = license_mod.verify_license(
            doc, public_key=TEST_PUBLIC, now=datetime(2027, 1, 1, tzinfo=timezone.utc)
        )
        assert result["valid"] is False and "grace" in result["reason"]

    def test_missing_expiry_invalid(self, tmp_path):
        doc = license_mod.build_license({"licensee": "Acme", "plan": "team"}, TEST_SEED)
        result = license_mod.verify_license(doc, public_key=TEST_PUBLIC)
        assert result["valid"] is False and "expires_at" in result["reason"]

    def test_activate_and_feature_gating(self, tmp_path, monkeypatch):
        monkeypatch.setenv("MCPTOON_ENTERPRISE_LICENSE_PUBLIC_KEY", TEST_PUBLIC)
        monkeypatch.setattr(license_mod, "FREE_EDITION", False)
        root = tmp_path / "home"
        path = _license_doc(tmp_path, "2099-01-01", features=["report"])
        with pytest.raises(LicenseError, match="requires a valid license"):
            license_mod.require_feature(root, "report")
        out = license_mod.activate_license(path, root)
        assert out["activated"] is True and out["licensee"] == "Acme"
        assert license_mod.has_feature(root, "report") is True
        assert license_mod.has_feature(root, "plugin") is False
        with pytest.raises(LicenseError, match="not included"):
            license_mod.require_feature(root, "plugin")

    def test_activate_rejects_invalid(self, tmp_path, monkeypatch):
        monkeypatch.setenv("MCPTOON_ENTERPRISE_LICENSE_PUBLIC_KEY", TEST_PUBLIC)
        doc = json.loads(_license_doc(tmp_path, "2099-01-01").read_text(encoding="utf-8"))
        doc["payload"]["seats"] = 500
        path = tmp_path / "bad.json"
        path.write_text(json.dumps(doc), encoding="utf-8")
        with pytest.raises(LicenseError, match="not valid"):
            license_mod.activate_license(path, tmp_path / "home")
        assert not (tmp_path / "home" / "license.json").exists()


class TestPluginBuild:
    def test_build_package_and_scan(self, tmp_path):
        root = _installed_team(tmp_path)
        out = tmp_path / "dist" / "plugin"
        result = plugin_build.build_plugin(root, out)
        assert result["scan_ok"] is True
        assert result["skills"] == ["skills/code-review/SKILL.md"]
        plugin_json = json.loads((out / "plugin.json").read_text(encoding="utf-8"))
        assert plugin_json["name"] == "mcptoon-enterprise"
        assert plugin_json["version"] == "2026.12.1"
        mcp = json.loads((out / "mcp.json").read_text(encoding="utf-8"))
        assert mcp["mcpServers"]["mcptoon"] == {
            "type": "stdio",
            "command": "mcptoon",
            "args": ["serve"],
        }
        assert (out / "skills" / "code-review" / "SKILL.md").is_file()

    def test_rebuild_replaces_old_output(self, tmp_path):
        root = _installed_team(tmp_path)
        out = tmp_path / "dist"
        out.mkdir()
        (out / "stale.txt").write_text("old", encoding="utf-8")
        plugin_build.build_plugin(root, out)
        assert not (out / "stale.txt").exists()


class TestTeamReport:
    def test_summarize_audit(self):
        entries = [
            {"decision": "deny", "result": "blocked", "rule": "r1", "server": "s", "tool": "t",
             "ts": "2026-12-20T10:00:00Z", "duration_ms": 10},
            {"decision": "allow", "result": "ok", "rule": "", "server": "s", "tool": "t",
             "ts": "2026-12-20T11:00:00Z", "duration_ms": 30},
            {"decision": "allow", "result": "error", "rule": "", "server": "u", "tool": "v",
             "ts": "2026-12-21T09:00:00Z", "duration_ms": 20},
        ]
        s = team_report.summarize_audit(entries)
        assert s["entries"] == 3 and s["blocked"] == 1 and s["ok"] == 1 and s["errors"] == 1
        assert s["by_decision"] == {"deny": 1, "allow": 2}
        assert s["by_rule"] == {"r1": 1, "(default)": 2}
        assert s["by_tool"] == {"s.t": 2, "u.v": 1}
        assert s["by_day"] == {"2026-12-20": 2, "2026-12-21": 1}
        assert s["duration_ms"] == {"total": 60, "avg": 20, "max": 30}

    def test_summarize_activity(self):
        entries = [
            {"ts": 1797000000, "host": "pc1", "server": "s", "tool": "t", "ok": True, "tokens": 100},
            {"ts": 1797000100, "host": "pc1", "server": "s", "tool": "u", "ok": False, "tokens": 0},
            {"ts": 1797000200, "host": "pc2", "server": "s", "tool": "t", "ok": True, "tokens": 50},
        ]
        s = team_report.summarize_activity(entries)
        assert s["calls"] == 3 and s["ok"] == 2 and s["failed"] == 1 and s["tokens"] == 150
        assert s["by_server"] == {"s": 3}
        assert s["tokens_by_server"] == {"s": 150}
        assert s["by_host"] == {"pc1": 2, "pc2": 1}
        assert s["top_tools"][0] == {"tool": "t", "calls": 2}

    def test_build_report_and_markdown(self, tmp_path, monkeypatch):
        root = _installed_team(tmp_path)
        monkeypatch.setenv("MCPTOON_ENTERPRISE_LICENSE_PUBLIC_KEY", TEST_PUBLIC)
        license_mod.activate_license(_license_doc(tmp_path, "2099-01-01"), root)
        audit.append(root, {"decision": "allow", "result": "ok", "server": "s", "tool": "t", "rule": ""})
        activity = tmp_path / "activity.jsonl"
        activity.write_text(
            json.dumps({"ts": 1797000000, "host": "pc1", "server": "s", "tool": "t", "ok": True, "tokens": 42}) + "\n",
            encoding="utf-8",
        )
        report = team_report.build_report(root, activity_path=activity)
        assert report["team"]["name"] == "acme-platform"
        assert report["license"]["valid"] is True and report["license"]["licensee"] == "Acme"
        assert report["audit"]["entries"] == 1 and report["activity"]["tokens"] == 42
        md = team_report.render_markdown(report)
        assert "# mcptoon team report" in md and "acme-platform" in md and "42" in md


class TestCliW2W4:
    def test_policy_show_and_test(self, tmp_path, capsys):
        root = _installed_team(tmp_path)
        (root / "snapshot" / "policies" / "default.json").write_text(
            json.dumps(
                {
                    "version": 1,
                    "mode": "enforce",
                    "rules": [{"id": "deny-prod", "action": "deny", "reason": "no prod", "match": {"server": "prod"}}],
                }
            ),
            encoding="utf-8",
        )
        assert cli.main(["--home", str(root), "--json", "policy", "show"]) == 0
        out = json.loads(capsys.readouterr().out)
        assert out["installed"] is True and out["mode"] == "enforce" and out["rules"] == 1
        assert cli.main(
            ["--home", str(root), "--json", "policy", "test", "--server", "prod", "--tool", "t", "--args", '{"x":1}']
        ) == 0
        out = json.loads(capsys.readouterr().out)
        assert out["decision"] == "deny" and out["rule"] == "deny-prod" and out["enforced"] is True

    def test_audit_verify_export_cli(self, tmp_path, capsys):
        root = tmp_path / "home"
        audit.append(root, {"actor": "a", "server": "s", "tool": "t", "result": "ok"})
        assert cli.main(["--home", str(root), "--json", "audit", "verify"]) == 0
        out = json.loads(capsys.readouterr().out)
        assert out["ok"] is True and out["entries"] == 1
        out_file = tmp_path / "exp.json"
        assert cli.main(["--home", str(root), "--json", "audit", "export", "--out", str(out_file), "--format", "json"]) == 0
        out = json.loads(capsys.readouterr().out)
        assert out["entries"] == 1 and out["format"] == "json"
        assert len(json.loads(out_file.read_text(encoding="utf-8"))) == 1
        (root / "audit.jsonl").write_text("garbage\n", encoding="utf-8")
        assert cli.main(["--home", str(root), "--json", "audit", "verify"]) == 1
        assert json.loads(capsys.readouterr().out)["ok"] is False

    def test_report_requires_license(self, tmp_path, capsys, monkeypatch):
        monkeypatch.setenv("MCPTOON_ENTERPRISE_LICENSE_PUBLIC_KEY", TEST_PUBLIC)
        monkeypatch.setattr(license_mod, "FREE_EDITION", False)
        root = tmp_path / "home"
        assert cli.main(["--home", str(root), "report"]) == 1
        assert "requires a valid license" in capsys.readouterr().err

    def test_license_sign_activate_show_cli(self, tmp_path, capsys, monkeypatch):
        monkeypatch.setenv("MCPTOON_ENTERPRISE_LICENSE_PUBLIC_KEY", TEST_PUBLIC)
        key_file = tmp_path / "key.json"
        key_file.write_text(json.dumps({"seed": TEST_SEED, "public": TEST_PUBLIC}), encoding="utf-8")
        lic_file = tmp_path / "license.json"
        assert cli.main(
            [
                "--json", "license", "sign", "--key-file", str(key_file), "--licensee", "Acme",
                "--plan", "enterprise", "--issued", "2026-12-20", "--days", "365",
                "--features", "report,plugin", "--out", str(lic_file),
            ]
        ) == 0
        out = json.loads(capsys.readouterr().out)
        assert out["signed"] is True and out["expires_at"] == "2027-12-20"
        assert cli.main(["--json", "license", "verify", "--file", str(lic_file)]) == 0
        assert json.loads(capsys.readouterr().out)["valid"] is True
        root = tmp_path / "home"
        assert cli.main(["--home", str(root), "--json", "license", "activate", "--file", str(lic_file)]) == 0
        assert json.loads(capsys.readouterr().out)["activated"] is True
        assert cli.main(["--home", str(root), "--json", "license", "show"]) == 0
        out = json.loads(capsys.readouterr().out)
        assert out["valid"] is True and out["licensee"] == "Acme" and out["plan"] == "enterprise"
        doc = json.loads(lic_file.read_text(encoding="utf-8"))
        doc["payload"]["seats"] = 99
        bad = tmp_path / "bad.json"
        bad.write_text(json.dumps(doc), encoding="utf-8")
        assert cli.main(["--json", "license", "verify", "--file", str(bad)]) == 1
        assert json.loads(capsys.readouterr().out)["valid"] is False

    def test_report_and_plugin_cli_with_license(self, tmp_path, capsys, monkeypatch):
        monkeypatch.setenv("MCPTOON_ENTERPRISE_LICENSE_PUBLIC_KEY", TEST_PUBLIC)
        root = _installed_team(tmp_path)
        license_mod.activate_license(_license_doc(tmp_path, "2099-01-01"), root)
        activity = tmp_path / "activity.jsonl"
        activity.write_text("", encoding="utf-8")
        out_md = tmp_path / "report.md"
        assert cli.main(["--home", str(root), "report", "--activity", str(activity), "--out", str(out_md)]) == 0
        assert "# mcptoon team report" in out_md.read_text(encoding="utf-8")
        capsys.readouterr()
        plugin_out = tmp_path / "plugin"
        assert cli.main(["--home", str(root), "--json", "plugin", "build", "--out", str(plugin_out)]) == 0
        out = json.loads(capsys.readouterr().out)
        assert out["built"] is True and out["scan_ok"] is True
        assert (plugin_out / "plugin.json").is_file()

    def test_plugin_build_requires_license(self, tmp_path, capsys, monkeypatch):
        monkeypatch.setenv("MCPTOON_ENTERPRISE_LICENSE_PUBLIC_KEY", TEST_PUBLIC)
        monkeypatch.setattr(license_mod, "FREE_EDITION", False)
        root = _installed_team(tmp_path)
        assert cli.main(["--home", str(root), "plugin", "build", "--out", str(tmp_path / "plugin")]) == 1
        assert "requires a valid license" in capsys.readouterr().err

    def test_free_edition_needs_no_license(self, tmp_path, capsys):
        root = _installed_team(tmp_path)
        activity = tmp_path / "activity.jsonl"
        activity.write_text("", encoding="utf-8")
        out_md = tmp_path / "report.md"
        assert cli.main(["--home", str(root), "report", "--activity", str(activity), "--out", str(out_md)]) == 0
        assert "# mcptoon team report" in out_md.read_text(encoding="utf-8")
        capsys.readouterr()
        plugin_out = tmp_path / "plugin"
        assert cli.main(["--home", str(root), "--json", "plugin", "build", "--out", str(plugin_out)]) == 0
        out = json.loads(capsys.readouterr().out)
        assert out["built"] is True and out["scan_ok"] is True

    def test_license_verify_with_explicit_public_key(self, tmp_path, capsys, monkeypatch):
        monkeypatch.delenv("MCPTOON_ENTERPRISE_LICENSE_PUBLIC_KEY", raising=False)
        key_file = tmp_path / "key.json"
        key_file.write_text(json.dumps({"seed": TEST_SEED, "public": TEST_PUBLIC}), encoding="utf-8")
        lic_file = tmp_path / "license.json"
        assert cli.main(
            [
                "--json", "license", "sign", "--key-file", str(key_file), "--licensee", "Acme",
                "--issued", "2026-12-20", "--days", "365", "--out", str(lic_file),
            ]
        ) == 0
        out = json.loads(capsys.readouterr().out)
        assert out["public_key"] == TEST_PUBLIC and "--public-key" in out["verify_with"]
        # without --public-key the signing key is not the embedded vendor key
        assert cli.main(["--json", "license", "verify", "--file", str(lic_file)]) == 1
        captured = capsys.readouterr()
        assert json.loads(captured.out)["valid"] is False
        assert "hint:" in captured.err
        assert cli.main(
            ["--json", "license", "verify", "--file", str(lic_file), "--public-key", TEST_PUBLIC]
        ) == 0
        assert json.loads(capsys.readouterr().out)["valid"] is True
        root = tmp_path / "home"
        assert cli.main(
            [
                "--home", str(root), "--json", "license", "activate",
                "--file", str(lic_file), "--public-key", TEST_PUBLIC,
            ]
        ) == 0
        assert json.loads(capsys.readouterr().out)["activated"] is True
        assert cli.main(["--home", str(root), "--json", "license", "show", "--public-key", TEST_PUBLIC]) == 0
        out = json.loads(capsys.readouterr().out)
        assert out["valid"] is True and out["free_edition"] is True and out["licensee"] == "Acme"
