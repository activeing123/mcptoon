# Copyright 2025-2026 activeing123
#
# Licensed under the Apache License, Version 2.0 (the "License");
# you may not use this file except in compliance with the License.
# You may obtain a copy of the License at
#
#     http://www.apache.org/licenses/LICENSE-2.0
#
# Unless required by applicable law or agreed to in writing, software
# distributed under the License is distributed on an "AS IS" BASIS,
# WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
# See the License for the specific language governing permissions and
# limitations under the License.
# search-first: 搜过=src/mcptoon 下 installer.py/skills.py/cli.py 的安装与自启代码 候选=无现成桌面面板安装模块 结论=自建 理由=桌面面板是 Windows 专属产物，需单独负责复制、开机启动、启动与卸载，不能塞进 skills.py

"""Install / remove the mcptoon desktop panel (the bottom-right Windows panel).

The panel binary (`mcptoon-panel.exe`) ships inside the wheel as package data.
`mcptoon quickstart` installs it best-effort on Windows; users can also run
`mcptoon desktop install` / `uninstall` / `status` directly.

What "installed" means on Windows:
  - copied to %LOCALAPPDATA%\\Programs\\mcptoon-panel\\mcptoon-panel.exe
  - an entry under HKCU\\...\\CurrentVersion\\Run so it starts at login
  - started right away so it shows up in the bottom-right corner

It is a normal user-level install: no admin rights, nothing written outside the
user's own profile, and `uninstall` removes the autostart entry and the files.
"""
from __future__ import annotations

import filecmp
import os
import shutil
import subprocess
import sys
import time
from pathlib import Path

APP_NAME = "mcptoon-panel"
RUN_KEY = r"Software\Microsoft\Windows\CurrentVersion\Run"
RUN_VALUE = "mcptoon-panel"
CREATE_NO_WINDOW = 0x08000000
DETACHED_PROCESS = 0x00000008


def supported() -> bool:
    """The panel binary is a Windows build."""
    return sys.platform == "win32"


def bundled_exe() -> Path | None:
    """Path to the panel binary shipped with this mcptoon build, if any."""
    override = os.environ.get("MCPTOON_DESKTOP_EXE")
    if override:
        p = Path(override)
        if p.is_file():
            return p
    p = Path(__file__).resolve().parent / "desktop" / f"{APP_NAME}.exe"
    return p if p.is_file() else None


def install_dir() -> Path:
    base = os.environ.get("LOCALAPPDATA") or str(Path.home() / "AppData" / "Local")
    return Path(base) / "Programs" / APP_NAME


def target_exe() -> Path:
    return install_dir() / f"{APP_NAME}.exe"


def autostart_entry() -> str | None:
    """The command currently registered for login startup, or None."""
    if not supported():
        return None
    import winreg
    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, RUN_KEY, 0, winreg.KEY_READ) as key:
            value, _ = winreg.QueryValueEx(key, RUN_VALUE)
            return str(value)
    except OSError:
        return None


def set_autostart(exe: Path) -> None:
    import winreg
    with winreg.CreateKeyEx(winreg.HKEY_CURRENT_USER, RUN_KEY, 0, winreg.KEY_SET_VALUE) as key:
        winreg.SetValueEx(key, RUN_VALUE, 0, winreg.REG_SZ, f'"{exe}"')


def remove_autostart() -> None:
    import winreg
    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, RUN_KEY, 0, winreg.KEY_SET_VALUE) as key:
            winreg.DeleteValue(key, RUN_VALUE)
    except OSError:
        pass


def running_pids() -> list[int]:
    """PIDs of a running mcptoon-panel.exe (empty list when none)."""
    if not supported():
        return []
    try:
        out = subprocess.run(
            ["tasklist", "/FI", f"IMAGENAME eq {APP_NAME}.exe", "/FO", "CSV", "/NH"],
            capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=10,
            creationflags=CREATE_NO_WINDOW,
        ).stdout
    except Exception:
        return []
    pids: list[int] = []
    for line in out.splitlines():
        parts = [p.strip('"') for p in line.strip().split('","')]
        if len(parts) >= 2 and parts[0].lower() == f"{APP_NAME}.exe":
            try:
                pids.append(int(parts[1]))
            except ValueError:
                pass
    return pids


def spawn_panel(exe: Path) -> bool:
    """Start the panel detached. True when the process was launched."""
    try:
        subprocess.Popen(
            [str(exe)], stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL, close_fds=True,
            creationflags=CREATE_NO_WINDOW | DETACHED_PROCESS,
        )
        return True
    except OSError:
        return False


def stop_panel() -> bool:
    """Stop a running panel so its exe can be replaced. True when one was stopped."""
    if not supported() or not running_pids():
        return False
    try:
        subprocess.run(
            ["taskkill", "/IM", f"{APP_NAME}.exe", "/F"],
            capture_output=True, timeout=10, creationflags=CREATE_NO_WINDOW,
        )
    except Exception:
        pass
    for _ in range(30):
        if not running_pids():
            break
        time.sleep(0.1)
    return True


def install_from(src: Path, launch: bool = True, autostart: bool = True) -> dict:
    """Copy `src` exe to the programs dir (stopping the panel if needed), set autostart, start it."""
    if not supported():
        return {"installed": False, "error": "the desktop panel is only available on Windows"}
    dest = target_exe()
    try:
        dest.parent.mkdir(parents=True, exist_ok=True)
        updated = False
        if not dest.exists() or not filecmp.cmp(src, dest, shallow=False):
            if running_pids():
                stop_panel()
            tmp = dest.with_name(dest.name + ".new")
            shutil.copyfile(src, tmp)
            try:
                os.replace(tmp, dest)
                updated = True
            except PermissionError:
                tmp.unlink(missing_ok=True)
                if not dest.exists():
                    return {"installed": False, "error": f"could not write {dest} (file in use)"}
        if autostart:
            set_autostart(dest)
    except OSError as exc:
        return {"installed": False, "error": str(exc)}
    started = False
    if launch and not running_pids():
        started = spawn_panel(dest)
    return {
        "installed": True,
        "path": str(dest),
        "updated": updated,
        "autostart": autostart_entry(),
        "running": bool(running_pids()),
        "started": started,
    }


def install(launch: bool = True, autostart: bool = True) -> dict:
    """Copy the bundled panel to the user's programs dir, set autostart, start it."""
    src = bundled_exe()
    if src is None:
        if not supported():
            return {"installed": False, "error": "the desktop panel is only available on Windows"}
        return {"installed": False, "error": "this build does not include mcptoon-panel.exe"}
    return install_from(src, launch=launch, autostart=autostart)


def uninstall() -> dict:
    """Stop the panel, drop its autostart entry and remove the installed files."""
    removed_autostart = autostart_entry() is not None
    remove_autostart()
    if running_pids():
        try:
            subprocess.run(
                ["taskkill", "/IM", f"{APP_NAME}.exe", "/F"],
                capture_output=True, timeout=10, creationflags=CREATE_NO_WINDOW,
            )
        except Exception:
            pass
    exe_removed = False
    dest = target_exe()
    if dest.exists():
        try:
            dest.unlink()
            exe_removed = True
        except OSError:
            pass
    try:
        if install_dir().is_dir() and not any(install_dir().iterdir()):
            install_dir().rmdir()
    except OSError:
        pass
    return {"uninstalled": True, "removed_autostart": removed_autostart, "removed_exe": exe_removed}


def status() -> dict:
    """Where the panel is, whether it runs, and whether it starts at login."""
    exe = target_exe()
    bundled = bundled_exe()
    return {
        "supported": supported(),
        "bundled": str(bundled) if bundled else None,
        "installed": exe.exists(),
        "path": str(exe),
        "running": bool(running_pids()),
        "autostart": autostart_entry(),
    }
