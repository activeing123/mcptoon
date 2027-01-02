# search-first: 搜过=tests 下 test_skill_package.py 的打包断言写法 候选=无桌面面板安装测试 结论=自建 理由=桌面面板安装是新功能，需要独立单测钉住复制、开机启动和卸载

"""Tests for the bundled desktop panel installer (`mcptoon desktop`)."""
from pathlib import Path

from mcptoon import desktop


def test_panel_binary_is_shipped_with_the_package():
    exe = Path(desktop.__file__).resolve().parent / "desktop" / "mcptoon-panel.exe"
    assert exe.is_file(), "the panel binary must travel inside the package"
    assert exe.stat().st_size > 1_000_000


def test_bundled_exe_env_override(tmp_path, monkeypatch):
    fake = tmp_path / "panel.exe"
    fake.write_bytes(b"MZ")
    monkeypatch.setenv("MCPTOON_DESKTOP_EXE", str(fake))
    assert desktop.bundled_exe() == fake


def test_install_copies_binary_sets_autostart_and_starts(tmp_path, monkeypatch):
    fake = tmp_path / "src" / "mcptoon-panel.exe"
    fake.parent.mkdir()
    fake.write_bytes(b"panel-binary")
    monkeypatch.setenv("LOCALAPPDATA", str(tmp_path / "local"))
    monkeypatch.setattr(desktop, "bundled_exe", lambda: fake)
    monkeypatch.setattr(desktop, "supported", lambda: True)
    calls = {}
    monkeypatch.setattr(desktop, "set_autostart",
                        lambda exe: calls.setdefault("autostart", str(exe)))
    monkeypatch.setattr(desktop, "autostart_entry",
                        lambda: f'"{desktop.target_exe()}"')
    monkeypatch.setattr(desktop, "running_pids", lambda: [])

    class PopenStub:
        def __init__(self, args, **kwargs):
            calls["launch"] = args

    monkeypatch.setattr(desktop.subprocess, "Popen", PopenStub)

    result = desktop.install()
    assert result["installed"] is True
    assert desktop.target_exe().read_bytes() == b"panel-binary"
    assert calls["autostart"] == str(desktop.target_exe())
    assert calls["launch"] == [str(desktop.target_exe())]
    assert result["started"] is True


def test_install_reports_missing_binary(monkeypatch):
    monkeypatch.setattr(desktop, "supported", lambda: True)
    monkeypatch.setattr(desktop, "bundled_exe", lambda: None)
    result = desktop.install()
    assert result["installed"] is False
    assert "mcptoon-panel.exe" in result["error"]


def test_set_autostart_creates_missing_run_key(monkeypatch):
    """A fresh Windows profile has no HKCU Run key; set_autostart must create it."""
    import sys

    calls = []

    class FakeKey:
        def __enter__(self):
            return self

        def __exit__(self, *args):
            return False

    class FakeWinreg:
        HKEY_CURRENT_USER = object()
        KEY_SET_VALUE = 2
        REG_SZ = 1

        def CreateKeyEx(self, root, subkey, reserved, access):
            calls.append(("CreateKeyEx", root, subkey, reserved, access))
            return FakeKey()

        def OpenKey(self, *args):
            raise AssertionError("OpenKey fails when the Run key does not exist")

        def SetValueEx(self, key, name, reserved, typ, value):
            calls.append(("SetValueEx", name, typ, value))

    monkeypatch.setitem(sys.modules, "winreg", FakeWinreg())
    exe = Path(r"C:\x\mcptoon-panel.exe")
    desktop.set_autostart(exe)
    assert calls == [
        ("CreateKeyEx", FakeWinreg.HKEY_CURRENT_USER, desktop.RUN_KEY, 0, FakeWinreg.KEY_SET_VALUE),
        ("SetValueEx", desktop.RUN_VALUE, FakeWinreg.REG_SZ, f'"{exe}"'),
    ]


def test_uninstall_removes_exe_and_autostart(tmp_path, monkeypatch):
    monkeypatch.setenv("LOCALAPPDATA", str(tmp_path / "local"))
    dest = desktop.target_exe()
    dest.parent.mkdir(parents=True)
    dest.write_bytes(b"x")
    removed = {}
    monkeypatch.setattr(desktop, "autostart_entry", lambda: '"old"')
    monkeypatch.setattr(desktop, "remove_autostart",
                        lambda: removed.setdefault("autostart", True))
    monkeypatch.setattr(desktop, "running_pids", lambda: [])
    result = desktop.uninstall()
    assert result["removed_exe"] is True
    assert result["removed_autostart"] is True
    assert not dest.exists()
    assert not desktop.install_dir().exists()
    assert removed.get("autostart") is True


def test_quickstart_empty_machine_installs_desktop_panel(monkeypatch, tmp_path):
    """A fresh machine with zero MCP servers still gets the panel from quickstart."""
    import io
    from contextlib import redirect_stdout
    from mcptoon import cli
    from mcptoon import config as cfg
    from mcptoon import discover

    monkeypatch.setattr(cfg, "_settings_file", lambda: tmp_path / "settings.json")
    monkeypatch.setattr(cfg, "list_servers", lambda: [])
    monkeypatch.setattr(discover, "auto_discover",
                        lambda *a, **k: discover.DiscoveryResult())
    monkeypatch.delenv("MCPTOON_NO_DESKTOP", raising=False)
    monkeypatch.setattr(desktop, "supported", lambda: True)
    monkeypatch.setattr(desktop, "bundled_exe", lambda: tmp_path / "mcptoon-panel.exe")
    calls = []
    monkeypatch.setattr(desktop, "install",
                        lambda *a, **k: calls.append(1) or {
                            "installed": True,
                            "path": str(tmp_path / "mcptoon-panel.exe"),
                        })
    buf = io.StringIO()
    with redirect_stdout(buf):
        cli._cmd_quickstart([], "auto")
    assert calls == [1]
    assert "右下角面板已安装并启动" in buf.getvalue()


def test_quickstart_no_desktop_skips_panel(monkeypatch, tmp_path):
    import io
    from contextlib import redirect_stdout
    from mcptoon import cli
    from mcptoon import config as cfg
    from mcptoon import discover

    monkeypatch.setattr(cfg, "_settings_file", lambda: tmp_path / "settings.json")
    monkeypatch.setattr(cfg, "list_servers", lambda: [])
    monkeypatch.setattr(discover, "auto_discover",
                        lambda *a, **k: discover.DiscoveryResult())
    calls = []
    monkeypatch.delenv("MCPTOON_NO_DESKTOP", raising=False)
    monkeypatch.setattr(desktop, "install", lambda *a, **k: calls.append(1))
    buf = io.StringIO()
    with redirect_stdout(buf):
        cli._cmd_quickstart(["--no-desktop"], "auto")
    assert calls == []
