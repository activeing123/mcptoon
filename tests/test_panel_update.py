# search-first: 搜过=tests/test_upgrade.py 的 monkeypatch 写法 候选=无面板更新测试 结论=自建 理由=面板检查清单、校验 sha256、替换 exe 都是新行为，需要独立单测
"""Tests for the desktop panel update / install-count module."""

import hashlib
import json
import re
from pathlib import Path

from mcptoon import desktop, panel_update


def _sha(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def test_install_id_is_stable_and_hex(tmp_path, monkeypatch):
    monkeypatch.setattr(panel_update, "_state_dir", lambda: tmp_path)
    first = panel_update.install_id()
    second = panel_update.install_id()
    assert first == second
    assert re.fullmatch(r"[0-9a-f]{32}", first)
    assert (tmp_path / "install-id").read_text(encoding="utf-8") == first


def test_update_enabled_respects_env_and_settings(monkeypatch):
    monkeypatch.delenv("MCPTOON_NO_UPDATE_CHECK", raising=False)
    monkeypatch.delenv("DO_NOT_TRACK", raising=False)
    monkeypatch.setattr(panel_update.config, "_read_settings_raw", lambda: {})
    assert panel_update.update_enabled() is True
    monkeypatch.setenv("MCPTOON_NO_UPDATE_CHECK", "1")
    assert panel_update.update_enabled() is False
    monkeypatch.delenv("MCPTOON_NO_UPDATE_CHECK")
    monkeypatch.setenv("DO_NOT_TRACK", "1")
    assert panel_update.update_enabled() is False
    monkeypatch.delenv("DO_NOT_TRACK")
    monkeypatch.setattr(panel_update.config, "_read_settings_raw",
                        lambda: {"update_check": False})
    assert panel_update.update_enabled() is False
    monkeypatch.setattr(panel_update.config, "_read_settings_raw",
                        lambda: {"update_check": True})
    assert panel_update.update_enabled() is True


def test_ping_posts_payload_and_returns_manifest(tmp_path, monkeypatch):
    monkeypatch.setattr(panel_update, "_state_dir", lambda: tmp_path)
    monkeypatch.setattr(panel_update, "_under_pytest", lambda: False)
    monkeypatch.setattr(panel_update.config, "resolve_lang", lambda: "zh")
    monkeypatch.setenv("MCPTOON_PANEL_API", "https://example.test")
    seen = {}

    def fake_request(url, data=None, timeout=6.0):
        seen["url"] = url
        seen["data"] = data
        return {"ok": True, "manifest": {"sha256": "a" * 64, "url": "https://example.test/x.exe"}}

    monkeypatch.setattr(panel_update, "_request_json", fake_request)
    manifest = panel_update.ping()
    assert seen["url"] == "https://example.test/v1/ping"
    assert seen["data"]["install_id"] == panel_update.install_id()
    assert seen["data"]["lang"] == "zh"
    assert seen["data"]["version"]
    assert seen["data"]["platform"]
    assert manifest["sha256"] == "a" * 64


def test_ping_returns_none_on_network_error(tmp_path, monkeypatch):
    monkeypatch.setattr(panel_update, "_state_dir", lambda: tmp_path)
    monkeypatch.setattr(panel_update, "_under_pytest", lambda: False)
    monkeypatch.setattr(panel_update, "_request_json",
                        lambda *a, **k: (_ for _ in ()).throw(OSError("offline")))
    assert panel_update.ping() is None


def test_valid_manifest_checks_url_and_sha():
    assert panel_update._valid_manifest(
        {"url": "https://example.test/x.exe", "sha256": "b" * 64}) is True
    assert panel_update._valid_manifest({"url": "http://x", "sha256": "b" * 64}) is False
    assert panel_update._valid_manifest({"url": "https://x", "sha256": "zz"}) is False
    assert panel_update._valid_manifest(None) is False


def test_apply_manifest_skips_when_sha_matches(tmp_path, monkeypatch):
    monkeypatch.setenv("LOCALAPPDATA", str(tmp_path / "local"))
    monkeypatch.setattr(desktop, "supported", lambda: True)
    dest = desktop.target_exe()
    dest.parent.mkdir(parents=True)
    dest.write_bytes(b"same-bytes")
    called = []
    monkeypatch.setattr(desktop, "install_from", lambda *a, **k: called.append(1))
    manifest = {"url": "https://example.test/x.exe", "sha256": _sha(b"same-bytes")}
    result = panel_update.apply_manifest(manifest)
    assert result["updated"] is False
    assert result["error"] is None
    assert called == []


def test_apply_manifest_downloads_and_replaces(tmp_path, monkeypatch):
    monkeypatch.setenv("LOCALAPPDATA", str(tmp_path / "local"))
    monkeypatch.setattr(desktop, "supported", lambda: True)
    dest = desktop.target_exe()
    dest.parent.mkdir(parents=True)
    dest.write_bytes(b"old-panel")
    new_bytes = b"new-panel-binary"
    monkeypatch.setattr(panel_update, "_download",
                        lambda url, path, sha, timeout=60.0: path.write_bytes(new_bytes))
    installed = {}

    def fake_install_from(src, launch=True, autostart=True):
        installed["src"] = Path(src)
        installed["bytes"] = Path(src).read_bytes()
        dest.write_bytes(Path(src).read_bytes())
        return {"installed": True, "updated": True, "path": str(dest)}

    monkeypatch.setattr(desktop, "install_from", fake_install_from)
    manifest = {"url": "https://example.test/x.exe", "sha256": _sha(new_bytes)}
    result = panel_update.apply_manifest(manifest)
    assert result["updated"] is True
    assert result["error"] is None
    assert installed["bytes"] == new_bytes
    assert dest.read_bytes() == new_bytes
    assert not dest.with_name(dest.name + ".download").exists()


def test_apply_manifest_rejects_sha_mismatch(tmp_path, monkeypatch):
    monkeypatch.setenv("LOCALAPPDATA", str(tmp_path / "local"))
    monkeypatch.setattr(desktop, "supported", lambda: True)
    dest = desktop.target_exe()
    dest.parent.mkdir(parents=True)
    dest.write_bytes(b"old-panel")

    def bad_download(url, path, sha, timeout=60.0):
        path.write_bytes(b"tampered")
        raise ValueError("panel sha256 mismatch")

    monkeypatch.setattr(panel_update, "_download", bad_download)
    called = []
    monkeypatch.setattr(desktop, "install_from", lambda *a, **k: called.append(1))
    manifest = {"url": "https://example.test/x.exe", "sha256": _sha(b"new-panel")}
    result = panel_update.apply_manifest(manifest)
    assert result["updated"] is False
    assert "sha256" in result["error"]
    assert called == []
    assert dest.read_bytes() == b"old-panel"


def test_maybe_update_throttles_pings(tmp_path, monkeypatch):
    monkeypatch.setattr(panel_update, "_state_dir", lambda: tmp_path)
    monkeypatch.setattr(panel_update, "_under_pytest", lambda: False)
    monkeypatch.setattr(panel_update, "update_enabled", lambda: True)
    calls = []

    def fake_ping(timeout=6.0):
        calls.append(1)
        return None

    monkeypatch.setattr(panel_update, "ping", fake_ping)
    assert panel_update.maybe_update() is None
    assert panel_update.maybe_update() is None
    assert calls == [1]


def test_maybe_update_applies_manifest(tmp_path, monkeypatch):
    monkeypatch.setattr(panel_update, "_state_dir", lambda: tmp_path)
    monkeypatch.setattr(panel_update, "_under_pytest", lambda: False)
    monkeypatch.setattr(panel_update, "update_enabled", lambda: True)
    manifest = {"url": "https://example.test/x.exe", "sha256": "c" * 64}
    monkeypatch.setattr(panel_update, "ping", lambda timeout=6.0: manifest)
    applied = []
    monkeypatch.setattr(panel_update, "apply_manifest",
                        lambda m, timeout=60.0: applied.append(m) or {"updated": True})
    result = panel_update.maybe_update()
    assert result == {"updated": True}
    assert applied == [manifest]


def test_install_from_stops_running_panel_and_restarts(tmp_path, monkeypatch):
    src = tmp_path / "src.exe"
    src.write_bytes(b"new-binary")
    monkeypatch.setenv("LOCALAPPDATA", str(tmp_path / "local"))
    monkeypatch.setattr(desktop, "supported", lambda: True)
    dest = desktop.target_exe()
    dest.parent.mkdir(parents=True)
    dest.write_bytes(b"old-binary")
    state = {"running": [123]}
    events = []

    def fake_running():
        return list(state["running"])

    def fake_stop():
        events.append("stop")
        state["running"] = []
        return True

    def fake_spawn(exe):
        events.append(("spawn", str(exe)))
        state["running"] = [456]
        return True

    monkeypatch.setattr(desktop, "running_pids", fake_running)
    monkeypatch.setattr(desktop, "stop_panel", fake_stop)
    monkeypatch.setattr(desktop, "spawn_panel", fake_spawn)
    monkeypatch.setattr(desktop, "set_autostart", lambda exe: None)
    monkeypatch.setattr(desktop, "autostart_entry", lambda: '"x"')
    result = desktop.install_from(src)
    assert result["installed"] is True
    assert result["updated"] is True
    assert dest.read_bytes() == b"new-binary"
    assert events[0] == "stop"
    assert events[1] == ("spawn", str(dest))
    assert result["started"] is True


def test_cli_desktop_update_check_json(monkeypatch):
    import io
    from contextlib import redirect_stdout
    from mcptoon import cli

    monkeypatch.setattr(panel_update, "update", lambda apply=True: {
        "checked": True,
        "update_available": True,
        "updated": False,
        "error": None,
        "panel_url": "https://example.test/x.exe",
        "sha256": "d" * 64,
    })
    buf = io.StringIO()
    with redirect_stdout(buf):
        cli._cmd_desktop(["update", "--check"], "json")
    payload = json.loads(buf.getvalue())
    assert payload["update_available"] is True
    assert payload["checked"] is True


def test_update_reports_available_without_applying(tmp_path, monkeypatch):
    from mcptoon import upgrade

    monkeypatch.setattr(panel_update, "update_enabled", lambda: True)
    monkeypatch.setattr(panel_update, "_under_pytest", lambda: False)
    monkeypatch.setattr(desktop, "supported", lambda: True)
    monkeypatch.setattr(upgrade, "fetch_latest", lambda timeout=10.0: ("0.0.1", None))
    manifest = {"url": "https://example.test/x.exe", "sha256": "e" * 64, "version": "0.8.62"}
    monkeypatch.setattr(panel_update, "ping", lambda timeout=6.0: manifest)
    monkeypatch.setattr(desktop, "target_exe", lambda: tmp_path / "missing.exe")
    result = panel_update.update(apply=False)
    assert result["checked"] is True
    assert result["update_available"] is True
    assert result["updated"] is False
    assert result["latest"] == "0.8.62"
    assert result["cli_available"] is False


def test_update_reports_newer_cli_package(tmp_path, monkeypatch):
    from mcptoon import upgrade

    monkeypatch.setattr(panel_update, "update_enabled", lambda: True)
    monkeypatch.setattr(panel_update, "_under_pytest", lambda: False)
    monkeypatch.setattr(desktop, "supported", lambda: True)
    monkeypatch.setattr(panel_update, "_current_version", lambda: "0.8.63")
    monkeypatch.setattr(panel_update, "_state_path", lambda: tmp_path / "panel-update.json")
    monkeypatch.setattr(upgrade, "fetch_latest", lambda timeout=10.0: ("0.9.0", None))
    monkeypatch.setattr(upgrade, "write_cache", lambda *a, **k: None)
    manifest = {"url": "https://example.test/x.exe", "sha256": "e" * 64, "version": "0.8.63"}
    monkeypatch.setattr(panel_update, "ping", lambda timeout=6.0: manifest)
    monkeypatch.setattr(desktop, "target_exe", lambda: tmp_path / "missing.exe")
    result = panel_update.update(apply=False)
    assert result["cli_available"] is True
    assert result["cli_latest"] == "0.9.0"


def test_cached_status_reads_cli_cache_and_panel_manifest(tmp_path, monkeypatch):
    from mcptoon import upgrade

    monkeypatch.setattr(panel_update, "_state_path", lambda: tmp_path / "panel-update.json")
    monkeypatch.setattr(upgrade, "_cache_path", lambda: tmp_path / "upgrade-check.json")
    monkeypatch.setattr(panel_update, "_current_version", lambda: "0.8.62")
    exe = tmp_path / "mcptoon-panel.exe"
    exe.write_bytes(b"panel-bytes")
    monkeypatch.setattr(desktop, "supported", lambda: True)
    monkeypatch.setattr(desktop, "target_exe", lambda: exe)
    panel_update._SHA_CACHE.clear()
    empty = panel_update.cached_status()
    assert empty["available"] is False and empty["latest"] == ""
    assert empty["cli"] is False and empty["panel"] is False
    assert empty["version"] == "0.8.62" and empty["checked_at"] is None
    (tmp_path / "upgrade-check.json").write_text(json.dumps({
        "installed": "0.8.62", "latest": "0.8.63", "error": None, "checked_at": 1.0,
    }), encoding="utf-8")
    status = panel_update.cached_status()
    assert status["cli"] is True and status["available"] is True
    assert status["latest"] == "0.8.63"
    (tmp_path / "panel-update.json").write_text(json.dumps({
        "manifest": {"url": "https://example.test/x.exe", "sha256": "f" * 64, "version": "0.8.63"},
    }), encoding="utf-8")
    assert panel_update.cached_status()["panel"] is True
    (tmp_path / "panel-update.json").write_text(json.dumps({
        "manifest": {"url": "https://example.test/x.exe", "sha256": _sha(b"panel-bytes")},
    }), encoding="utf-8")
    assert panel_update.cached_status()["panel"] is False


def test_cached_status_ignores_cache_from_another_install(tmp_path, monkeypatch):
    from mcptoon import upgrade

    monkeypatch.setattr(panel_update, "_state_path", lambda: tmp_path / "panel-update.json")
    monkeypatch.setattr(upgrade, "_cache_path", lambda: tmp_path / "upgrade-check.json")
    monkeypatch.setattr(panel_update, "_current_version", lambda: "0.8.62")
    monkeypatch.setattr(desktop, "supported", lambda: False)
    (tmp_path / "upgrade-check.json").write_text(json.dumps({
        "installed": "0.7.0", "latest": "0.8.63", "error": None, "checked_at": 1.0,
    }), encoding="utf-8")
    assert panel_update.cached_status()["available"] is False


def test_footer_facts_json_carries_update_status(monkeypatch):
    import io
    from contextlib import redirect_stdout
    from mcptoon import cli

    monkeypatch.setattr(panel_update, "cached_status", lambda: {
        "available": True, "latest": "0.8.63", "cli": True, "panel": False,
    })
    buf = io.StringIO()
    with redirect_stdout(buf):
        cli._cmd_footer_facts([], "json")
    payload = json.loads(buf.getvalue())
    assert payload["update"]["available"] is True
    assert payload["update"]["latest"] == "0.8.63"
