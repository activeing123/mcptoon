# search-first: 搜过=本机仓库 候选=无 结论=自建 理由=企业版核心挂接点为新功能
"""Optional bridge from core mcptoon to the mcptoon-enterprise package.

Core mcptoon has no dependency on ``mcptoon-enterprise``. When the enterprise
package is installed and a team config is installed under
``<CONFIG_DIR>/team``, every routed tool call is evaluated by the team policy
and recorded in the audit log. Otherwise these helpers are a no-op, so the
core stays zero-dependency and existing behaviour is unchanged.
"""

from __future__ import annotations

from pathlib import Path

from .config import CONFIG_DIR


def _hooks_module():
    try:
        from mcptoon_enterprise import hooks  # type: ignore[import-not-found]
    except Exception:
        return None
    return hooks


def _team_root(hooks_mod) -> Path:
    try:
        return Path(hooks_mod.default_root())
    except Exception:
        return Path(CONFIG_DIR) / "team"


def is_enabled() -> bool:
    hooks_mod = _hooks_module()
    if hooks_mod is None:
        return False
    try:
        return (_team_root(hooks_mod) / "lock.json").exists()
    except Exception:
        return False


def pre_call(server: str, tool: str, arguments: dict, *, source: str = "cli"):
    """Evaluate the team policy before a call.

    Returns None when the enterprise package or team config is absent. Raises
    on malformed policy so callers fail closed instead of letting the call
    through.
    """
    hooks_mod = _hooks_module()
    if hooks_mod is None:
        return None
    root = _team_root(hooks_mod)
    if not (root / "lock.json").exists():
        return None
    return hooks_mod.pre_call(server, tool, arguments, source=source, root=root)


def finish_call(pending, *, ok: bool = True, error: str | None = None):
    """Record the outcome of an allowed call in the audit log (best effort)."""
    if not pending:
        return None
    if isinstance(pending, dict) and isinstance(pending.get("pending"), dict):
        pending = pending["pending"]
    hooks_mod = _hooks_module()
    if hooks_mod is None:
        return None
    try:
        return hooks_mod.finish_call(pending, ok=ok, error=error)
    except Exception:
        return None
