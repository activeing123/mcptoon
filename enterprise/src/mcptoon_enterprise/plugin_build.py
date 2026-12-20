# search-first: 搜过=本机仓库 候选=无 结论=自建 理由=企业版插件包构建为新功能
"""Build an Agent Plugins 1.0.0 package from an installed team snapshot.

The package contains plugin.json (identity), mcp.json (one stdio entry that
runs ``mcptoon serve``) and skills/<name>/SKILL.md copied from the team repo.
The result is validated with mcptoon's own plugin scanner when it is
importable.
"""

from __future__ import annotations

import json
import shutil
from pathlib import Path

from . import team_config

PLUGIN_SCHEMA_URL = "https://agent-plugins.org/schemas/1.0.0/plugin.schema.json"
MCP_SCHEMA_URL = "https://agent-plugins.org/schemas/1.0.0/mcp.schema.json"
DEFAULT_PLUGIN_NAME = "mcptoon-enterprise"


def build_plugin(
    team_root: Path | str,
    out_dir: Path | str,
    name: str = DEFAULT_PLUGIN_NAME,
) -> dict:
    """Create the plugin package in out_dir (replaced if it exists)."""
    root = Path(team_root)
    lock = team_config.read_lock(root)
    snap = root / team_config.SNAPSHOT_DIR
    team = lock["team"]
    out = Path(out_dir)
    if out.exists():
        shutil.rmtree(out)
    out.mkdir(parents=True)

    manifest = {
        "$schema": PLUGIN_SCHEMA_URL,
        "name": name,
        "version": team.get("version", "0.1.0"),
        "description": f"mcptoon team edition plugin for {team.get('name', '')}",
        "author": {"name": "mcptoon"},
        "license": "Proprietary",
    }
    (out / "plugin.json").write_text(
        json.dumps(manifest, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
    )
    mcp = {
        "$schema": MCP_SCHEMA_URL,
        "mcpServers": {
            "mcptoon": {"type": "stdio", "command": "mcptoon", "args": ["serve"]}
        },
    }
    (out / "mcp.json").write_text(
        json.dumps(mcp, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
    )

    skills_out = out / "skills"
    skills_out.mkdir()
    copied: list[str] = []
    for rel in team.get("skills", []):
        src = snap / rel
        if not src.exists():
            continue
        if src.is_dir():
            dst = skills_out / src.name
            shutil.copytree(src, dst)
            copied.append(f"skills/{src.name}/SKILL.md")
        elif src.is_file():
            dst_dir = skills_out / src.parent.name
            dst_dir.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(src, dst_dir / src.name)
            copied.append(f"skills/{src.parent.name}/{src.name}")

    scan: dict
    try:
        from mcptoon.plugin import scan_plugin

        scan = scan_plugin(str(out))
    except Exception as exc:  # noqa: BLE001 - scanner optional for standalone use
        scan = {"ok": None, "error": f"{type(exc).__name__}: {exc}"}
    return {
        "out": str(out),
        "name": name,
        "version": manifest["version"],
        "skills": copied,
        "scan_ok": scan.get("ok"),
        "scan": scan,
    }
