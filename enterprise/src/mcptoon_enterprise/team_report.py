# search-first: 搜过=本机仓库 候选=无 结论=自建 理由=企业版团队报表聚合为新功能
"""Team report: aggregate the enterprise audit log and mcptoon activity ledger.

The audit log (team root/audit.jsonl) says what the policy decided and which
calls ran through the gateway; the activity ledger (mcptoon cache
activity.jsonl) says how many tokens each call handed over and from which
client. The report sums both per server, tool, decision and day so a team
lead can see usage and blocks without reading raw logs.
"""

from __future__ import annotations

import json
from collections import Counter, defaultdict
from datetime import datetime, timezone
from pathlib import Path

from . import audit, license as license_mod, team_config


def _now_iso() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def default_activity_path() -> Path:
    try:
        from mcptoon import usage

        return Path(usage._activity_file())
    except Exception:  # noqa: BLE001 - standalone fallback
        return Path.home() / ".cache" / "mcptoon" / "activity.jsonl"


def _day_from_epoch(ts) -> str:
    try:
        return datetime.fromtimestamp(float(ts), timezone.utc).strftime("%Y-%m-%d")
    except (TypeError, ValueError, OSError):
        return "unknown"


def _day_from_iso(ts) -> str:
    if isinstance(ts, str) and len(ts) >= 10:
        return ts[:10]
    return "unknown"


def summarize_audit(entries: list[dict]) -> dict:
    """Totals from audit entries: decisions, results, rules, servers, tools, days."""
    by_decision: Counter = Counter()
    by_result: Counter = Counter()
    by_rule: Counter = Counter()
    by_server: Counter = Counter()
    by_tool: Counter = Counter()
    by_day: Counter = Counter()
    durations: list[int] = []
    for entry in entries:
        by_decision[str(entry.get("decision", "unknown"))] += 1
        by_result[str(entry.get("result", "unknown"))] += 1
        by_rule[str(entry.get("rule") or "(default)")] += 1
        by_server[str(entry.get("server", ""))] += 1
        tool = str(entry.get("tool", ""))
        server = str(entry.get("server", ""))
        by_tool[f"{server}.{tool}" if server else tool] += 1
        by_day[_day_from_iso(entry.get("ts"))] += 1
        try:
            durations.append(int(entry.get("duration_ms", 0)))
        except (TypeError, ValueError):
            pass
    return {
        "entries": len(entries),
        "by_decision": dict(by_decision),
        "by_result": dict(by_result),
        "blocked": by_result.get("blocked", 0),
        "ok": by_result.get("ok", 0),
        "errors": by_result.get("error", 0),
        "by_rule": dict(by_rule),
        "by_server": dict(by_server),
        "by_tool": dict(by_tool),
        "by_day": dict(sorted(by_day.items())),
        "duration_ms": {
            "total": sum(durations),
            "avg": int(sum(durations) / len(durations)) if durations else 0,
            "max": max(durations) if durations else 0,
        },
    }


def read_activity(path: Path | str | None = None) -> list[dict]:
    path = Path(path) if path else default_activity_path()
    if not path.is_file():
        return []
    entries: list[dict] = []
    for line in path.read_text(encoding="utf-8", errors="replace").splitlines():
        if not line.strip():
            continue
        try:
            item = json.loads(line)
        except json.JSONDecodeError:
            continue
        if isinstance(item, dict):
            entries.append(item)
    return entries


def summarize_activity(entries: list[dict]) -> dict:
    """Totals from mcptoon activity.jsonl: calls, ok/failed, tokens, hosts, days."""
    calls = len(entries)
    ok = 0
    failed = 0
    tokens = 0
    by_server: Counter = Counter()
    by_tool: Counter = Counter()
    by_host: Counter = Counter()
    by_day: Counter = Counter()
    tokens_by_server: defaultdict = defaultdict(int)
    for entry in entries:
        if entry.get("ok", True):
            ok += 1
        else:
            failed += 1
        try:
            tok = int(entry.get("tokens", 0) or 0)
        except (TypeError, ValueError):
            tok = 0
        tokens += tok
        server = str(entry.get("server", ""))
        by_server[server] += 1
        tokens_by_server[server] += tok
        by_tool[str(entry.get("tool", ""))] += 1
        by_host[str(entry.get("host") or "(unknown)")] += 1
        by_day[_day_from_epoch(entry.get("ts"))] += 1
    top_tools = sorted(by_tool.items(), key=lambda kv: (-kv[1], kv[0]))[:10]
    return {
        "calls": calls,
        "ok": ok,
        "failed": failed,
        "tokens": tokens,
        "by_server": dict(by_server),
        "tokens_by_server": dict(tokens_by_server),
        "by_tool": dict(by_tool),
        "top_tools": [{"tool": t, "calls": c} for t, c in top_tools],
        "by_host": dict(by_host),
        "by_day": dict(sorted(by_day.items())),
    }


def build_report(
    root: Path | str | None = None,
    activity_path: Path | str | None = None,
) -> dict:
    """Build the full team report dict for one machine (or one team root)."""
    root = Path(root) if root else Path.home() / ".mcptoon" / "team"
    team = None
    if (root / team_config.LOCK_NAME).is_file():
        try:
            lock = team_config.read_lock(root)
            team = {
                "name": lock["team"].get("name", ""),
                "version": lock["team"].get("version", ""),
                "policy_mode": lock["team"].get("default_policy_mode", ""),
                "source": lock.get("source", ""),
                "commit": lock.get("commit"),
            }
        except team_config.TeamConfigError:
            team = None
    lic = license_mod.license_status(root)
    return {
        "generated_at": _now_iso(),
        "root": str(root),
        "team": team,
        "license": {
            "present": lic["present"],
            "valid": lic["valid"],
            "grace": lic["grace"],
            "licensee": (lic.get("payload") or {}).get("licensee", ""),
            "plan": (lic.get("payload") or {}).get("plan", ""),
        },
        "audit": summarize_audit(audit.read_entries(root)),
        "activity": summarize_activity(read_activity(activity_path)),
    }


def render_markdown(report: dict) -> str:
    """Render the report dict as a short human-readable Markdown summary."""
    lines = ["# mcptoon team report", "", f"生成时间: {report.get('generated_at', '')}"]
    team = report.get("team")
    if team:
        lines.append(
            f"团队: {team.get('name', '')} v{team.get('version', '')} "
            f"(策略模式: {team.get('policy_mode', '')})"
        )
    lic = report.get("license") or {}
    if lic.get("present"):
        lines.append(
            f"许可证: {lic.get('licensee', '')} / {lic.get('plan', '')} / "
            f"{'有效' if lic.get('valid') else '无效'}{'（宽限期）' if lic.get('grace') else ''}"
        )
    a = report.get("audit") or {}
    lines += [
        "",
        "## 审计统计",
        f"- 记录数: {a.get('entries', 0)}",
        f"- 允许: {a.get('ok', 0)} · 拦截: {a.get('blocked', 0)} · 出错: {a.get('errors', 0)}",
        f"- 按决定: {json.dumps(a.get('by_decision', {}), ensure_ascii=False)}",
        f"- 按规则: {json.dumps(a.get('by_rule', {}), ensure_ascii=False)}",
        f"- 按服务器: {json.dumps(a.get('by_server', {}), ensure_ascii=False)}",
        f"- 平均耗时: {a.get('duration_ms', {}).get('avg', 0)} ms",
    ]
    act = report.get("activity") or {}
    lines += [
        "",
        "## 活动统计",
        f"- 调用: {act.get('calls', 0)}（成功 {act.get('ok', 0)} / 失败 {act.get('failed', 0)}）",
        f"- 返回内容 tokens: {act.get('tokens', 0)}",
        f"- 按服务器: {json.dumps(act.get('by_server', {}), ensure_ascii=False)}",
        f"- 按客户端: {json.dumps(act.get('by_host', {}), ensure_ascii=False)}",
    ]
    top = act.get("top_tools") or []
    if top:
        lines.append("- 最常用工具: " + ", ".join(f"{t['tool']}×{t['calls']}" for t in top))
    lines.append("")
    return "\n".join(lines)
