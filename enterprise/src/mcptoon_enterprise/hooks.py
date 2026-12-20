# search-first: 搜过=本机仓库 候选=无 结论=自建 理由=企业版策略+审计挂接点为新功能
"""Hook API called by mcptoon core (router.call_tool and serve._handle_call_tool).

pre_call evaluates the installed team policy and returns an allow/deny
decision. Allowed calls come back with a ``pending`` audit record that
finish_call completes with the duration and result. If no team config with a
policy is installed, pre_call is a no-op (allowed, pending None).

Fail-closed: when a team snapshot references a policy that is missing or
malformed, load raises PolicyError and the core hook blocks the call.
"""

from __future__ import annotations

import getpass
import os
import time
from pathlib import Path

from . import audit
from .policy import Policy, PolicyError, load_policy_file


def default_root() -> Path:
    try:
        from mcptoon.config import CONFIG_DIR

        return Path(CONFIG_DIR) / "team"
    except Exception:  # noqa: BLE001 - standalone fallback
        return Path.home() / ".mcptoon" / "team"


def load_installed_policy(root: Path | str | None = None) -> Policy | None:
    """Load the policy referenced by the installed team config, or None."""
    root = Path(root) if root else default_root()
    lock_path = root / "lock.json"
    if not lock_path.is_file():
        return None
    import json

    try:
        lock = json.loads(lock_path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise PolicyError(f"installed lock.json is unreadable: {exc}") from exc
    team = lock.get("team") if isinstance(lock, dict) else None
    if not isinstance(team, dict):
        raise PolicyError("installed lock.json has no team section")
    policy_rel = team.get("policy")
    if not policy_rel:
        return None
    snap = root / "snapshot"
    policy_file = snap / str(policy_rel)
    if not policy_file.is_file():
        raise PolicyError(f"team policy file missing from snapshot: {policy_rel}")
    return load_policy_file(policy_file, default_mode=team.get("default_policy_mode", "observe"))


def _actor() -> str:
    try:
        return getpass.getuser()
    except Exception:  # noqa: BLE001 - no passwd entry in some containers
        return "unknown"


def pre_call(
    server: str,
    tool: str,
    arguments: dict | None,
    *,
    source: str = "cli",
    root: Path | str | None = None,
    actor: str | None = None,
    agent: str | None = None,
) -> dict:
    """Evaluate the installed policy for one call.

    Returns {"allowed": bool, "arguments": dict, "rule": str|None,
             "reason": str, "decision": str, "pending": dict|None}.
    """
    root = Path(root) if root else default_root()
    args = arguments if isinstance(arguments, dict) else {}
    policy = load_installed_policy(root)
    if policy is None:
        return {
            "allowed": True,
            "arguments": args,
            "rule": None,
            "reason": "",
            "decision": "allow",
            "pending": None,
        }
    decision = policy.evaluate(server, tool, args)
    mode = decision["mode"]
    action = decision["decision"]
    effective_args = decision["arguments"] if mode == "enforce" else args
    actor_name = actor if actor is not None else _actor()
    agent_name = agent if agent is not None else os.environ.get("MCPTOON_ENTERPRISE_AGENT", "")
    base = {
        "actor": actor_name,
        "client": source,
        "agent": agent_name,
        "server": server,
        "tool": tool,
        "args_digest": audit.args_digest(args),
        "args_preview": audit.safe_args_preview(args),
        "rule": decision["rule"] or "",
        "reason": decision["reason"],
        "mode": mode,
    }
    if mode == "observe":
        pending = {
            **base,
            "root": str(root),
            "decision": action,
            "started": time.monotonic(),
        }
        return {
            "allowed": True,
            "arguments": args,
            "rule": decision["rule"],
            "reason": decision["reason"],
            "decision": action,
            "pending": pending,
        }
    approved = os.environ.get("MCPTOON_ENTERPRISE_APPROVE") == "1"
    if action == "deny" or (action == "approval" and not approved):
        audit.append(
            root,
            {
                **base,
                "decision": action,
                "duration_ms": 0,
                "result": "blocked",
                "error": "",
            },
        )
        return {
            "allowed": False,
            "arguments": args,
            "rule": decision["rule"],
            "reason": decision["reason"],
            "decision": action,
            "pending": None,
        }
    final_decision = "approval-approved" if action == "approval" else action
    if action == "redact":
        base["args_digest"] = audit.args_digest(effective_args)
        base["args_preview"] = audit.safe_args_preview(effective_args)
    pending = {
        **base,
        "root": str(root),
        "decision": final_decision,
        "started": time.monotonic(),
    }
    return {
        "allowed": True,
        "arguments": effective_args,
        "rule": decision["rule"],
        "reason": decision["reason"],
        "decision": final_decision,
        "pending": pending,
    }


def finish_call(pending: dict | None, *, ok: bool = True, error: str | None = None) -> dict | None:
    """Append the audit record for a call that pre_call allowed."""
    if not pending:
        return None
    started = pending.get("started", time.monotonic())
    record = {
        "actor": pending.get("actor", ""),
        "client": pending.get("client", ""),
        "agent": pending.get("agent", ""),
        "server": pending.get("server", ""),
        "tool": pending.get("tool", ""),
        "args_digest": pending.get("args_digest", ""),
        "args_preview": pending.get("args_preview", ""),
        "decision": pending.get("decision", "allow"),
        "rule": pending.get("rule", ""),
        "mode": pending.get("mode", "observe"),
        "duration_ms": int((time.monotonic() - started) * 1000),
        "result": "ok" if ok else "error",
        "error": str(error or "")[:200],
    }
    return audit.append(pending.get("root", ""), record)
