# search-first: 搜过=src/mcptoon 下 upgrade.py/desktop.py/cli.py 的升级与面板安装代码 候选=无现成面板更新模块 结论=自建 理由=面板是包内 exe，需要独立检查清单、校验 sha256、停面板替换再启动
"""Keep the installed desktop panel in step with mcptoon.

Why this module exists
-----------------------
`pip install -U mcptoon` puts a fresh `mcptoon-panel.exe` inside the package, but
the copy the user runs lives in `%LOCALAPPDATA%\\Programs\\mcptoon-panel` and is
never swapped by pip. Before this module the only ways to get a new panel were
to run `mcptoon desktop install` again or reinstall.

What it does
------------
1. Local sync (no network): if the bundled exe in the running package differs
   from the installed one, replace it (stop the panel first, then restart it).
2. Daily check-in: `POST {API}/v1/ping` sends a random `install_id` plus the
   version / platform / arch / language. The service answers with the latest
   release manifest (`panel-manifest.json`, uploaded by the release workflow).
   Rows are deduplicated per day, there is no IP storage, and the check is off
   when `MCPTOON_NO_UPDATE_CHECK=1`, `DO_NOT_TRACK=1`, or `settings.json` has
   `"update_check": false`.
3. Remote sync: when the manifest's sha256 differs from the installed exe, the
   new exe is downloaded, its sha256 is verified, the panel is stopped, the exe
   is replaced, and the panel is started again.

Everything here is best-effort: failures return an error dict instead of
raising, because this runs detached from user commands and from the footer.
"""
from __future__ import annotations

import hashlib
import json
import os
import platform
import re
import sys
import time
import urllib.error
import urllib.request
import uuid
from pathlib import Path

from . import config

API_DEFAULT = "https://mcptoon-panel-api.cyber-translator.workers.dev"
STATE_NAME = "panel-update.json"
INSTALL_ID_NAME = "install-id"
CHECK_TTL_HOURS = 24.0
_ID_RE = re.compile(r"^[0-9a-f]{32}$")
_OPT_OUT_VALUES = {"1", "true", "yes", "on"}
_SHA_CACHE: dict[str, tuple[int, int, str]] = {}


def _state_dir() -> Path:
    return Path(config.STATE_DIR)


def _state_path() -> Path:
    return _state_dir() / STATE_NAME


def _under_pytest() -> bool:
    return bool(os.environ.get("PYTEST_CURRENT_TEST")) and not os.environ.get("MCPTOON_PANEL_API")


def update_enabled() -> bool:
    """False when the user turned update checks off."""
    for name in ("MCPTOON_NO_UPDATE_CHECK", "DO_NOT_TRACK"):
        if os.environ.get(name, "").strip().lower() in _OPT_OUT_VALUES:
            return False
    try:
        raw = config._read_settings_raw()
    except Exception:
        raw = {}
    value = raw.get("update_check")
    if value is False:
        return False
    if isinstance(value, str) and value.strip().lower() in {"0", "false", "off", "no", "disabled"}:
        return False
    return True


def api_url() -> str:
    override = os.environ.get("MCPTOON_PANEL_API", "").strip()
    return (override or API_DEFAULT).rstrip("/")


def install_id() -> str:
    """A random UUID4 hex that stays the same across upgrades on this install."""
    path = _state_dir() / INSTALL_ID_NAME
    try:
        value = path.read_text(encoding="utf-8").strip().lower()
        if _ID_RE.match(value):
            return value
    except OSError:
        pass
    value = uuid.uuid4().hex
    try:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(value, encoding="utf-8")
    except OSError:
        pass
    return value


def _request_json(url: str, data: dict | None = None, timeout: float = 6.0) -> dict:
    headers = {"user-agent": f"mcptoon/{_current_version()} panel-update"}
    body = None
    if data is not None:
        body = json.dumps(data).encode("utf-8")
        headers["content-type"] = "application/json"
    req = urllib.request.Request(url, data=body, headers=headers,
                                 method="POST" if body is not None else "GET")
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        raw = resp.read(1024 * 1024)
    parsed = json.loads(raw.decode("utf-8"))
    return parsed if isinstance(parsed, dict) else {}


def _current_version() -> str:
    from . import __version__
    return __version__


def ping(timeout: float = 6.0) -> dict | None:
    """One check-in. Returns the manifest dict when the service answered."""
    if not update_enabled() or _under_pytest():
        return None
    payload = {
        "install_id": install_id(),
        "version": _current_version(),
        "platform": sys.platform,
        "arch": platform.machine() or "",
        "lang": config.resolve_lang(),
    }
    try:
        data = _request_json(api_url() + "/v1/ping", data=payload, timeout=timeout)
    except Exception:
        return None
    if not data.get("ok"):
        return None
    manifest = data.get("manifest")
    return manifest if isinstance(manifest, dict) else None


def _read_state() -> dict:
    try:
        data = json.loads(_state_path().read_text(encoding="utf-8"))
        return data if isinstance(data, dict) else {}
    except (OSError, json.JSONDecodeError):
        return {}


def _write_state(data: dict) -> None:
    try:
        path = _state_path()
        path.parent.mkdir(parents=True, exist_ok=True)
        tmp = path.with_name(path.name + ".tmp")
        tmp.write_text(json.dumps(data), encoding="utf-8")
        os.replace(tmp, path)
    except OSError:
        pass


def _valid_manifest(manifest) -> bool:
    if not isinstance(manifest, dict):
        return False
    url = manifest.get("url")
    sha = manifest.get("sha256")
    return (isinstance(url, str) and url.startswith("https://")
            and isinstance(sha, str) and re.fullmatch(r"[0-9a-fA-F]{64}", sha) is not None)


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def _sha_cached(path: Path) -> str:
    """sha256_file with a (mtime, size) memo, so the 12s footer poll stays cheap."""
    try:
        st = path.stat()
    except OSError:
        return ""
    hit = _SHA_CACHE.get(str(path))
    if hit and hit[0] == st.st_mtime_ns and hit[1] == st.st_size:
        return hit[2]
    try:
        value = sha256_file(path)
    except OSError:
        return ""
    _SHA_CACHE[str(path)] = (st.st_mtime_ns, st.st_size, value)
    return value


def _download(url: str, dest: Path, expected_sha: str, timeout: float = 60.0) -> None:
    req = urllib.request.Request(url, headers={"user-agent": f"mcptoon/{_current_version()} panel-update"})
    h = hashlib.sha256()
    total = 0
    with urllib.request.urlopen(req, timeout=timeout) as resp, dest.open("wb") as f:
        while True:
            chunk = resp.read(1024 * 256)
            if not chunk:
                break
            total += len(chunk)
            if total > 64 * 1024 * 1024:
                raise ValueError("panel download is larger than 64 MB")
            h.update(chunk)
            f.write(chunk)
    if h.hexdigest() != expected_sha.lower():
        raise ValueError("panel sha256 mismatch")


def apply_manifest(manifest: dict, timeout: float = 60.0) -> dict:
    """Download and install the panel described by `manifest` when it changed."""
    from . import desktop

    result = {"updated": False, "error": None, "path": None}
    if not desktop.supported():
        result["error"] = "the desktop panel is only available on Windows"
        return result
    if not _valid_manifest(manifest):
        result["error"] = "invalid manifest"
        return result
    dest = desktop.target_exe()
    result["path"] = str(dest)
    if not dest.exists():
        result["error"] = "panel is not installed"
        return result
    expected = str(manifest["sha256"]).lower()
    if sha256_file(dest) == expected:
        return result
    tmp = dest.with_name(dest.name + ".download")
    try:
        _download(str(manifest["url"]), tmp, expected, timeout=timeout)
        res = desktop.install_from(tmp)
    except Exception as exc:
        result["error"] = f"{type(exc).__name__}: {exc}"
        return result
    finally:
        try:
            tmp.unlink(missing_ok=True)
        except OSError:
            pass
    if not res.get("installed"):
        result["error"] = res.get("error") or "install failed"
        return result
    result["updated"] = bool(res.get("updated", True))
    return result


def update(*, apply: bool = True, timeout: float = 60.0) -> dict:
    """Check for a newer panel now. With apply=True, install it right away."""
    out = {
        "checked": False,
        "update_available": False,
        "updated": False,
        "error": None,
        "panel_url": None,
        "sha256": None,
        "latest": None,
        "cli_available": False,
        "cli_latest": None,
        "version": _current_version(),
        "checked_at": None,
    }
    if not update_enabled():
        out["error"] = "update check is off"
        return out
    if _under_pytest():
        out["error"] = "skipped under pytest"
        return out
    from . import desktop, upgrade
    if not desktop.supported():
        out["error"] = "the desktop panel is only available on Windows"
        return out
    out["checked"] = True
    out["checked_at"] = time.time()
    try:
        latest, err = upgrade.fetch_latest(timeout=10.0)
        if latest:
            upgrade.write_cache(latest, err)
            if upgrade.is_newer(latest, _current_version()):
                out["cli_available"] = True
                out["cli_latest"] = latest
    except Exception:
        pass
    manifest = ping()
    if manifest is None:
        out["error"] = "could not reach the update service"
        return out
    if not _valid_manifest(manifest):
        out["error"] = "the service returned an invalid manifest"
        return out
    state = _read_state()
    state["last_ping"] = time.time()
    state["manifest"] = manifest
    _write_state(state)
    dest = desktop.target_exe()
    out["panel_url"] = manifest.get("url")
    out["sha256"] = str(manifest.get("sha256", "")).lower()
    out["latest"] = str(manifest.get("version") or "")
    if dest.exists() and sha256_file(dest) == out["sha256"]:
        return out
    out["update_available"] = True
    if not apply:
        return out
    res = apply_manifest(manifest, timeout=timeout)
    out["updated"] = bool(res.get("updated"))
    out["error"] = res.get("error")
    return out


def maybe_update(*, ttl_hours: float = CHECK_TTL_HOURS, timeout: float = 60.0) -> dict | None:
    """Daily hook: sync the bundled exe, check in at most once per ttl_hours, then apply."""
    if not update_enabled() or _under_pytest():
        return None
    sync_bundled()
    state = _read_state()
    now = time.time()
    last = state.get("last_ping")
    if isinstance(last, (int, float)) and now - last < ttl_hours * 3600:
        return None
    manifest = ping()
    state["last_ping"] = now
    if _valid_manifest(manifest):
        state["manifest"] = manifest
    _write_state(state)
    if not _valid_manifest(manifest):
        return None
    return apply_manifest(manifest, timeout=timeout)


def cached_status() -> dict:
    """Network-free view of the last update check, for the footer and panel badge.

    CLI availability comes from the `upgrade-check.json` cache (`upgrade --check`
    writes it); panel availability compares the manifest sha256 recorded by the
    last ping with the installed exe. Only newer records count: a stale cache
    about an older install is ignored, same rule as `upgrade.footer_hint`.
    """
    from . import desktop, upgrade

    out = {
        "available": False,
        "latest": "",
        "cli": False,
        "panel": False,
        "version": _current_version(),
        "checked_at": None,
    }
    try:
        cache = upgrade.read_cache() or {}
        latest = str(cache.get("latest") or "")
        installed = _current_version()
        checked = cache.get("checked_at")
        if isinstance(checked, (int, float)):
            out["checked_at"] = float(checked)
        if (not cache.get("error") and latest
                and str(cache.get("installed") or "") == installed
                and upgrade.is_newer(latest, installed)):
            out["cli"] = True
            out["latest"] = latest
    except Exception:
        pass
    try:
        manifest = _read_state().get("manifest")
        if _valid_manifest(manifest) and desktop.supported():
            dest = desktop.target_exe()
            if dest.exists() and _sha_cached(dest) != str(manifest["sha256"]).lower():
                out["panel"] = True
                if not out["latest"]:
                    out["latest"] = str(manifest.get("version") or "")
    except Exception:
        pass
    out["available"] = bool(out["cli"] or out["panel"])
    return out


def sync_bundled() -> dict:
    """Replace the installed panel with the exe bundled in this package, if different."""
    from . import desktop
    bundled = desktop.bundled_exe()
    dest = desktop.target_exe()
    if not desktop.supported() or bundled is None or not dest.exists():
        return {"updated": False, "error": None}
    if not filecmp_equal(bundled, dest):
        res = desktop.install_from(bundled)
        return {"updated": bool(res.get("updated")), "error": res.get("error")}
    return {"updated": False, "error": None}


def filecmp_equal(a: Path, b: Path) -> bool:
    import filecmp
    try:
        return filecmp.cmp(a, b, shallow=False)
    except OSError:
        return False
