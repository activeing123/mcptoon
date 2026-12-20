# search-first: 搜过=本机仓库 候选=无 结论=自建 理由=企业版 W1 团队仓库测试为新功能
"""W1 tests: Ed25519 vectors, team repo manifest verify, init/pull/status/check, drift, secrets."""

from __future__ import annotations

import json
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from mcptoon_enterprise import cli, ed25519, team_config  # noqa: E402
from mcptoon_enterprise.team_config import TeamConfigError  # noqa: E402

# RFC 8032 section 7.1 test vector 1 seed/public key (test-only, public vector).
TEST_SEED = "9d61b19deffd5a60ba844af492ec2cc44449c5697b326919703bac031cae7f60"
TEST_PUBLIC = "d75a980182b10ab7d54bfed3c964073a0ee172f3daa62325af021a68f707511a"


class TestEd25519:
    def test_rfc8032_vector1_empty_message(self):
        seed = bytes.fromhex(TEST_SEED)
        assert ed25519.public_key(seed).hex() == TEST_PUBLIC
        sig = ed25519.sign(seed, b"")
        assert sig.hex() == (
            "e5564300c360ac729086e2cc806e828a84877f1eb8e5d974d873e06522490155"
            "5fb8821590a33bacc61e39701cf9b46bd25bf5f0595bbe24655141438e7a100b"
        )
        assert ed25519.verify(bytes.fromhex(TEST_PUBLIC), b"", sig)

    def test_rfc8032_vector2_one_byte(self):
        seed = bytes.fromhex("4ccd089b28ff96da9db6c346ec114e0f5b8a319f35aba624da8cf6ed4fb8a6fb")
        pub = "3d4017c3e843895a92b70aa74d1b7ebc9c982ccf2ec4968cc0cd55f12af4660c"
        msg = b"\x72"
        sig = ed25519.sign(seed, msg)
        assert ed25519.public_key(seed).hex() == pub
        assert sig.hex() == (
            "92a009a9f0d4cab8720e820b5f642540a2b27b5416503f8fb3762223ebdb69da"
            "085ac1e43e15996e458f3613d0f11d8c387b2eaeb4302aeeb00d291612bb0c00"
        )
        assert ed25519.verify(bytes.fromhex(pub), msg, sig)

    def test_verify_rejects_tampering(self):
        seed = bytes.fromhex(TEST_SEED)
        sig = ed25519.sign(seed, b"hello")
        pub = bytes.fromhex(TEST_PUBLIC)
        assert ed25519.verify(pub, b"hello", sig)
        assert not ed25519.verify(pub, b"hellp", sig)
        bad = bytearray(sig)
        bad[0] ^= 1
        assert not ed25519.verify(pub, b"hello", bytes(bad))
        assert not ed25519.verify(pub, b"hello", sig[:63])
        assert not ed25519.verify(pub, b"hello", b"\x00" * 64)


def _make_team_repo(tmp_path: Path, *, sign: bool = True, version: str = "2026.12.1") -> Path:
    repo = tmp_path / "team-repo"
    (repo / "servers").mkdir(parents=True)
    (repo / "skills" / "code-review").mkdir(parents=True)
    (repo / "policies").mkdir(parents=True)
    (repo / "team.json").write_text(
        json.dumps(
            {
                "name": "acme-platform",
                "version": version,
                "min_mcptoon": "0.8.53",
                "default_policy_mode": "observe",
                "servers": ["servers/github.json"],
                "skills": ["skills/code-review"],
                "policy": "policies/default.json",
            }
        ),
        encoding="utf-8",
    )
    (repo / "servers" / "github.json").write_text(
        json.dumps(
            {
                "name": "github",
                "transport": "stdio",
                "command": "npx",
                "args": ["-y", "@modelcontextprotocol/server-github"],
                "env": {"GITHUB_PERSONAL_ACCESS_TOKEN": "env:GITHUB_TOKEN"},
            }
        ),
        encoding="utf-8",
    )
    (repo / "skills" / "code-review" / "SKILL.md").write_text("# code review\n", encoding="utf-8")
    (repo / "policies" / "default.json").write_text(
        json.dumps({"version": 1, "mode": "observe", "rules": []}), encoding="utf-8"
    )
    if sign:
        team_config.write_manifest(repo, TEST_SEED, signer="tester")
    return repo


class TestManifest:
    def test_verify_ok(self, tmp_path):
        repo = _make_team_repo(tmp_path)
        result = team_config.verify_manifest(repo, TEST_PUBLIC)
        assert result["extras"] == []
        assert "team.json" in result["files"]
        assert "manifest.json" not in result["files"]

    def test_tampered_file_detected(self, tmp_path):
        repo = _make_team_repo(tmp_path)
        (repo / "servers" / "github.json").write_text("{}", encoding="utf-8")
        with pytest.raises(TeamConfigError, match="hash check failed"):
            team_config.verify_manifest(repo, TEST_PUBLIC)

    def test_tampered_manifest_detected(self, tmp_path):
        repo = _make_team_repo(tmp_path)
        manifest = json.loads((repo / "manifest.json").read_text(encoding="utf-8"))
        manifest["files"]["team.json"] = "0" * 64
        (repo / "manifest.json").write_text(json.dumps(manifest), encoding="utf-8")
        with pytest.raises(TeamConfigError, match="signature is invalid"):
            team_config.verify_manifest(repo, TEST_PUBLIC)

    def test_wrong_public_key(self, tmp_path):
        repo = _make_team_repo(tmp_path)
        other = ed25519.public_key(bytes.fromhex("4ccd089b28ff96da9db6c346ec114e0f5b8a319f35aba624da8cf6ed4fb8a6fb"))
        with pytest.raises(TeamConfigError, match="signature is invalid"):
            team_config.verify_manifest(repo, other.hex())

    def test_missing_file_detected(self, tmp_path):
        repo = _make_team_repo(tmp_path)
        (repo / "skills" / "code-review" / "SKILL.md").unlink()
        with pytest.raises(TeamConfigError, match="missing="):
            team_config.verify_manifest(repo, TEST_PUBLIC)

    def test_extra_file_listed(self, tmp_path):
        repo = _make_team_repo(tmp_path)
        (repo / "README.md").write_text("hi\n", encoding="utf-8")
        result = team_config.verify_manifest(repo, TEST_PUBLIC)
        assert result["extras"] == ["README.md"]

    def test_secret_scan_and_check_rejects(self, tmp_path):
        repo = _make_team_repo(tmp_path, sign=False)
        (repo / "servers" / "github.json").write_text(
            json.dumps({"env": {"TOKEN": "ghp_" + "a" * 36}}), encoding="utf-8"
        )
        team_config.write_manifest(repo, TEST_SEED)
        findings = team_config.scan_secrets(repo)
        assert findings and findings[0]["kind"] == "github_token"
        with pytest.raises(TeamConfigError, match="plaintext secrets"):
            team_config.check_repo(repo, TEST_PUBLIC)

    def test_env_ref_is_not_a_secret(self, tmp_path):
        repo = _make_team_repo(tmp_path)
        assert team_config.scan_secrets(repo) == []


class TestInitPullStatus:
    def test_init_creates_snapshot_and_lock(self, tmp_path):
        repo = _make_team_repo(tmp_path)
        root = tmp_path / "home"
        lock = team_config.team_init(str(repo), TEST_PUBLIC, root)
        assert lock["team"]["name"] == "acme-platform"
        assert (root / "lock.json").is_file()
        assert (root / "snapshot" / "team.json").is_file()
        assert (root / "snapshot" / "servers" / "github.json").is_file()
        assert "manifest.json" not in lock["files"]

    def test_status_no_drift(self, tmp_path):
        repo = _make_team_repo(tmp_path)
        root = tmp_path / "home"
        team_config.team_init(str(repo), TEST_PUBLIC, root)
        status = team_config.team_status(root)
        assert status["drift"]["has_drift"] is False
        assert status["drift"]["signature_valid"] is True

    def test_status_drift_after_modify(self, tmp_path):
        repo = _make_team_repo(tmp_path)
        root = tmp_path / "home"
        team_config.team_init(str(repo), TEST_PUBLIC, root)
        (repo / "team.json").write_text(
            (repo / "team.json").read_text(encoding="utf-8").replace("acme-platform", "acme-x"),
            encoding="utf-8",
        )
        status = team_config.team_status(root)
        assert status["drift"]["has_drift"] is True
        assert "team.json" in status["drift"]["changed"]

    def test_check_repo_fails_after_modify(self, tmp_path):
        repo = _make_team_repo(tmp_path)
        root = tmp_path / "home"
        team_config.team_init(str(repo), TEST_PUBLIC, root)
        (repo / "team.json").write_text("{}", encoding="utf-8")
        with pytest.raises(TeamConfigError):
            team_config.team_check(root)

    def test_pull_updates_after_resign(self, tmp_path):
        repo = _make_team_repo(tmp_path)
        root = tmp_path / "home"
        team_config.team_init(str(repo), TEST_PUBLIC, root)
        data = json.loads((repo / "team.json").read_text(encoding="utf-8"))
        data["version"] = "2026.12.2"
        (repo / "team.json").write_text(json.dumps(data), encoding="utf-8")
        team_config.write_manifest(repo, TEST_SEED, signer="tester")
        result = team_config.team_pull(root)
        assert result["changes"]["changed"] == ["team.json"]
        assert result["team"]["version"] == "2026.12.2"
        assert "2026.12.2" in (root / "snapshot" / "team.json").read_text(encoding="utf-8")

    def test_pull_invalid_keeps_old_snapshot(self, tmp_path):
        repo = _make_team_repo(tmp_path)
        root = tmp_path / "home"
        team_config.team_init(str(repo), TEST_PUBLIC, root)
        old_lock = (root / "lock.json").read_text(encoding="utf-8")
        old_snapshot = (root / "snapshot" / "team.json").read_text(encoding="utf-8")
        (repo / "team.json").write_text("{}", encoding="utf-8")
        with pytest.raises(TeamConfigError):
            team_config.team_pull(root)
        assert (root / "lock.json").read_text(encoding="utf-8") == old_lock
        assert (root / "snapshot" / "team.json").read_text(encoding="utf-8") == old_snapshot

    def test_keygen_writes_private_file(self, tmp_path):
        out = tmp_path / "keys" / "team-key.json"
        assert cli.main(["keygen", "--out", str(out)]) == 0
        data = json.loads(out.read_text(encoding="utf-8"))
        assert len(data["seed"]) == 64
        assert len(data["public"]) == 64
        assert ed25519.public_key(bytes.fromhex(data["seed"])).hex() == data["public"]


class TestCli:
    def test_init_check_status_roundtrip(self, tmp_path, capsys):
        repo = _make_team_repo(tmp_path)
        home = tmp_path / "home"
        assert cli.main(["--home", str(home), "--json", "init", "--repo", str(repo), "--public-key", TEST_PUBLIC]) == 0
        out = json.loads(capsys.readouterr().out)
        assert out["installed"] is True and out["team"] == "acme-platform"
        assert cli.main(["--home", str(home), "--json", "check"]) == 0
        assert json.loads(capsys.readouterr().out)["ok"] is True
        assert cli.main(["--home", str(home), "--json", "status"]) == 0
        assert json.loads(capsys.readouterr().out)["has_drift"] is False
        (repo / "servers" / "github.json").write_text("{}", encoding="utf-8")
        assert cli.main(["--home", str(home), "check"]) == 1
        assert "hash check failed" in capsys.readouterr().err
        assert cli.main(["--home", str(home), "--json", "status"]) == 0
        assert json.loads(capsys.readouterr().out)["has_drift"] is True

    def test_sign_command(self, tmp_path, capsys):
        repo = _make_team_repo(tmp_path, sign=False)
        key_file = tmp_path / "key.json"
        key_file.write_text(json.dumps({"seed": TEST_SEED, "public": TEST_PUBLIC}), encoding="utf-8")
        assert cli.main(["--json", "sign", "--repo", str(repo), "--key-file", str(key_file), "--signer", "tester"]) == 0
        assert json.loads(capsys.readouterr().out)["signed"] is True
        assert team_config.verify_manifest(repo, TEST_PUBLIC)["files"]

    def test_check_without_install_requires_key(self, tmp_path, capsys):
        repo = _make_team_repo(tmp_path)
        home = tmp_path / "empty-home"
        assert cli.main(["--home", str(home), "check", "--repo", str(repo)]) == 1
        assert "--public-key is required" in capsys.readouterr().err
        assert cli.main(["--home", str(home), "check", "--repo", str(repo), "--public-key", TEST_PUBLIC]) == 0
