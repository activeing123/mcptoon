# search-first: 搜过=本机仓库 候选=无 结论=自建 理由=企业版策略引擎为新功能
"""Team policy engine: match rules against tool calls and decide allow/deny/approval/redact.

Policy document (JSON, or YAML when PyYAML is installed):

    {
      "version": 1,
      "mode": "observe" | "enforce",      # optional; default from team.json
      "default": "allow" | "deny",        # optional; default "allow"
      "rules": [
        {
          "id": "deny-sql-writes",
          "action": "deny" | "allow" | "approval" | "redact",
          "reason": "why this rule exists",
          "match": {
            "server": "postgres" | ["postgres", "prod-*"],
            "tool": "*query*",
            "arg_regex": "(?i)\\\\b(drop|delete)\\\\b" | ["...", "..."],
            "arg_equals": {"env": "prod"},
            "arg_paths": ["query"] | ["env"]
          }
        }
      ]
    }

Rules are evaluated in order; the first matching rule wins. When no rule
matches the document default applies. In ``observe`` mode the decision is
recorded but the call always proceeds with the original arguments. In
``enforce`` mode deny/approval block the call and redact rewrites arguments.
"""

from __future__ import annotations

import copy
import fnmatch
import json
import re
from dataclasses import dataclass, field
from typing import Any

POLICY_MODES = ("observe", "enforce")
ACTIONS = ("allow", "deny", "approval", "redact")
DEFAULTS = ("allow", "deny")
_MATCH_KEYS = {"server", "tool", "arg_regex", "arg_equals", "arg_paths"}
_MISSING = object()
REDACTED = "[REDACTED]"


class PolicyError(Exception):
    """Raised when a policy document is malformed."""


def canonical_json(obj: Any) -> bytes:
    return json.dumps(obj, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode("utf-8")


def _as_list(value: Any) -> list:
    if value is None:
        return []
    return list(value) if isinstance(value, (list, tuple)) else [value]


def _field_match(pattern: Any, value: str) -> bool:
    if isinstance(pattern, (list, tuple)):
        return any(_field_match(p, value) for p in pattern)
    return fnmatch.fnmatchcase(str(value), str(pattern))


def _get_path(args: Any, path: str) -> Any:
    if isinstance(args, dict) and path in args:
        return args[path]
    cur = args
    for part in path.split("."):
        if isinstance(cur, dict) and part in cur:
            cur = cur[part]
        elif isinstance(cur, list) and part.isdigit() and int(part) < len(cur):
            cur = cur[int(part)]
        else:
            return _MISSING
    return cur


def _arg_texts(args: Any, paths: list[str] | None) -> list[str]:
    if paths:
        out: list[str] = []
        for p in paths:
            val = _get_path(args, p)
            if val is not _MISSING:
                out.append(val if isinstance(val, str) else json.dumps(val, ensure_ascii=False, default=str))
        return out
    return [json.dumps(args, ensure_ascii=False, sort_keys=True, default=str)]


def _redact_value(value: Any, regexes: list[re.Pattern[str]], path: str = "", paths: list[str] | None = None) -> Any:
    if isinstance(value, str):
        if paths is not None and path not in paths:
            return value
        return REDACTED if any(rx.search(value) for rx in regexes) else value
    if isinstance(value, dict):
        return {
            k: _redact_value(v, regexes, f"{path}.{k}" if path else str(k), paths)
            for k, v in value.items()
        }
    if isinstance(value, list):
        return [
            _redact_value(v, regexes, f"{path}.{i}" if path else str(i), paths)
            for i, v in enumerate(value)
        ]
    return value


@dataclass(frozen=True)
class Policy:
    """A parsed, validated policy document."""

    mode: str = "observe"
    default: str = "allow"
    rules: tuple[dict, ...] = field(default_factory=tuple)
    source: str = ""

    def evaluate(self, server: str, tool: str, args: dict | None = None) -> dict:
        """Return the decision for one call.

        Result keys: decision (allow/deny/approval/redact), rule (id or None),
        reason, mode, arguments (redacted copy when decision is redact and mode
        is enforce), enforced (True when the decision takes effect).
        """
        args = args if isinstance(args, dict) else {}
        for rule in self.rules:
            if _match_rule(rule, server, tool, args):
                action = rule["action"]
                new_args = args
                if action == "redact" and self.mode == "enforce":
                    regexes = _compile_regexes(rule["match"].get("arg_regex")) or [
                        re.compile(r".+")
                    ]
                    paths = rule["match"].get("arg_paths")
                    new_args = _redact_value(copy.deepcopy(args), regexes, paths=list(paths) if paths else None)
                return {
                    "decision": action,
                    "rule": rule["id"],
                    "reason": rule.get("reason", ""),
                    "mode": self.mode,
                    "arguments": new_args,
                    "enforced": self.mode == "enforce",
                }
        return {
            "decision": self.default,
            "rule": None,
            "reason": f"default {self.default}",
            "mode": self.mode,
            "arguments": args,
            "enforced": self.mode == "enforce",
        }

    def to_dict(self) -> dict:
        return {"mode": self.mode, "default": self.default, "rules": list(self.rules)}


def _compile_regexes(value: Any) -> list[re.Pattern[str]]:
    out: list[re.Pattern[str]] = []
    for item in _as_list(value):
        try:
            out.append(re.compile(str(item)))
        except re.error as exc:
            raise PolicyError(f"invalid arg_regex {item!r}: {exc}") from exc
    return out


def _match_rule(rule: dict, server: str, tool: str, args: dict) -> bool:
    match = rule.get("match") or {}
    if "server" in match and not _field_match(match["server"], server):
        return False
    if "tool" in match and not _field_match(match["tool"], tool):
        return False
    if "arg_equals" in match:
        for path, expected in match["arg_equals"].items():
            actual = _get_path(args, path)
            if actual is _MISSING:
                return False
            if canonical_json(actual) != canonical_json(expected):
                return False
    if "arg_regex" in match:
        regexes = _compile_regexes(match["arg_regex"])
        texts = _arg_texts(args, match.get("arg_paths"))
        blob = "\n".join(texts)
        if not any(rx.search(blob) for rx in regexes):
            return False
    return True


def parse_policy(data: Any, default_mode: str = "observe", source: str = "") -> Policy:
    """Validate a policy document dict and return a Policy."""
    if not isinstance(data, dict):
        raise PolicyError("policy document must be an object")
    mode = data.get("mode", default_mode)
    if mode not in POLICY_MODES:
        raise PolicyError(f"policy mode must be one of {POLICY_MODES}, got {mode!r}")
    default = data.get("default", "allow")
    if default not in DEFAULTS:
        raise PolicyError(f"policy default must be one of {DEFAULTS}, got {default!r}")
    raw_rules = data.get("rules", [])
    if not isinstance(raw_rules, list):
        raise PolicyError("policy rules must be a list")
    rules: list[dict] = []
    seen_ids: set[str] = set()
    for i, raw in enumerate(raw_rules):
        if not isinstance(raw, dict):
            raise PolicyError(f"rule #{i + 1} must be an object")
        action = raw.get("action")
        if action not in ACTIONS:
            raise PolicyError(f"rule #{i + 1}: action must be one of {ACTIONS}, got {action!r}")
        match = raw.get("match", {})
        if match is None:
            match = {}
        if not isinstance(match, dict):
            raise PolicyError(f"rule #{i + 1}: match must be an object")
        unknown = set(match) - _MATCH_KEYS
        if unknown:
            raise PolicyError(f"rule #{i + 1}: unknown match keys {sorted(unknown)}")
        if "arg_regex" in match:
            _compile_regexes(match["arg_regex"])
        if "arg_equals" in match and not isinstance(match["arg_equals"], dict):
            raise PolicyError(f"rule #{i + 1}: arg_equals must be an object")
        if "arg_paths" in match and not isinstance(match["arg_paths"], list):
            raise PolicyError(f"rule #{i + 1}: arg_paths must be a list")
        rid = str(raw.get("id") or f"rule-{i + 1}")
        if rid in seen_ids:
            raise PolicyError(f"duplicate rule id {rid!r}")
        seen_ids.add(rid)
        rules.append(
            {
                "id": rid,
                "action": action,
                "reason": str(raw.get("reason", "")),
                "match": match,
            }
        )
    return Policy(mode=mode, default=default, rules=tuple(rules), source=source)


def load_policy_file(path, default_mode: str = "observe") -> Policy:
    """Load a policy document from a JSON (or YAML) file."""
    from .team_config import TeamConfigError, load_doc

    try:
        data = load_doc(path)
    except TeamConfigError as exc:
        raise PolicyError(str(exc)) from exc
    return parse_policy(data, default_mode=default_mode, source=str(path))
