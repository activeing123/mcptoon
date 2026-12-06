# Copyright 2025 activeing123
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

"""
mcptoon manifest — Tool discovery

Lists all tools from all configured servers, with optional caching.
Also provides cross-agent format export and fuzzy matching.
"""
import json
import os
import shlex
import subprocess

from . import cache as cache_mod
from .config import load_config
from .client import MCPClientPool, MCPError


# ─── Tool ranking engines (`select.engine`) ──────────────────────────────────
#
# "Which tools should the agent look at for this task?" The default scorer is
# lexical and pure-stdlib; `command` lets a machine that already has an
# embedding or LLM ranker use it without mcptoon taking a dependency. See
# `config.SELECT_ENGINES` for why this is an opt-in command and not a model.
#
# The command contract is deliberately tiny, because it has to be implemented by
# whoever writes the external ranker:
#
#   stdin  — one JSON object: {"query": str, "tools": [{server, name,
#            description}, ...]}
#   stdout — one JSON array of {"server": str, "name": str, "score": number},
#            best first. Any order is accepted; mcptoon sorts by score.
#
# A ranker that fails, prints nothing, or returns malformed JSON is NOT allowed
# to break the command: the caller falls back to the lexical scorer and says so.
# Silent degradation is the failure mode this whole project exists to fight, so
# the fallback is reported, never hidden.

_CMD_TIMEOUT = 30


def _lexical_rank(query: str, tools: list[dict]) -> list[dict]:
    """Rank `tools` for `query` with the built-in scorer. Always succeeds."""
    query_lower = query.lower().strip()
    query_tokens = set(_tokenize(query_lower))
    scored = []
    for t in tools:
        score = _search_score(query_lower, query_tokens,
                              t.get("name", "").lower(),
                              t.get("description", "").lower())
        if score > 0:
            scored.append({"server": t.get("server", ""), "name": t.get("name", ""),
                           "score": score})
    scored.sort(key=lambda r: (-r["score"], r["server"], r["name"]))
    return scored


def _command_rank(query: str, tools: list[dict], command: str) -> list[dict] | None:
    """Ask an external program to rank `tools`. None means "could not".

    Returning None (rather than raising) is the contract `rank_tools` needs: a
    broken external engine must degrade to the built-in one, not take the command
    down with it.
    """
    payload = json.dumps({
        "query": query,
        "tools": [{"server": t.get("server", ""), "name": t.get("name", ""),
                   "description": t.get("description", "")} for t in tools],
    }, ensure_ascii=False)
    try:
        argv = shlex.split(command, posix=(os.name != "nt"))
        if not argv:
            return None
        proc = subprocess.run(argv, input=payload, capture_output=True, text=True,
                              encoding="utf-8", errors="replace",
                              timeout=_CMD_TIMEOUT)
    except (OSError, subprocess.SubprocessError):
        return None
    if proc.returncode != 0 or not proc.stdout.strip():
        return None
    try:
        data = json.loads(proc.stdout)
    except json.JSONDecodeError:
        return None
    if not isinstance(data, list):
        return None
    out = []
    for row in data:
        if not isinstance(row, dict):
            return None
        name, server = row.get("name"), row.get("server")
        score = row.get("score", 0)
        if not isinstance(name, str) or not isinstance(server, str):
            return None
        if not isinstance(score, (int, float)):
            return None
        out.append({"server": server, "name": name, "score": float(score)})
    # The contract says any order is accepted, so honour it: sort here rather
    # than trusting the ranker to have sorted. An external ranker that returns
    # its rows in dict order would otherwise put a 0.0 first and make the whole
    # feature look broken while the engine is fine.
    out.sort(key=lambda r: (-r["score"], r["server"], r["name"]))
    return out


def rank_tools(query: str, tools: list[dict]) -> tuple[list[dict], str]:
    """Rank `tools` for `query` using the configured engine.

    Returns `(ranked, engine_note)`. `engine_note` is a short string the caller
    can print — it names the engine that actually answered, which is not always
    the one configured: when `select.engine=command` and the external ranker
    fails, this falls back to lexical and the note says so. A user who configured
    an engine and silently got another one would have no way to tell that their
    ranker is broken.
    """
    from . import config as cfg

    engine = cfg.load_settings().get("select.engine", "lexical")
    if engine == "command":
        command = cfg.load_settings().get("select.command", "")
        if command:
            ranked = _command_rank(query, tools, command)
            if ranked is not None:
                return ranked, "command"
            return _lexical_rank(query, tools), "lexical (command failed)"
        return _lexical_rank(query, tools), "lexical (no select.command set)"
    return _lexical_rank(query, tools), "lexical"


def get_manifest(use_cache: bool = True) -> dict[str, list[dict]]:
    """Get tool manifest: {server_name: [tool_defs]}.

    Uses cache when available to avoid slow re-discovery.
    """
    servers = load_config()
    result = {}

    for name in sorted(servers.keys()):
        # Try cache first
        if use_cache:
            cached = cache_mod.get_cached_tools(name)
            if cached is not None:
                result[name] = cached
                continue

        # Fetch from server. `with` (not try/finally) so a server that dies mid
        # list_tools still closes the pool: the old `pool.close()` sat after the
        # call and was skipped whenever list_tools raised, leaking one npx/node
        # child per failed server (measured 2026-10-17: pools=1, close()=0).
        try:
            with MCPClientPool(servers) as pool:
                tools = pool.list_tools(name)
            result[name] = tools
            cache_mod.set_cached_tools(name, tools)
        except (MCPError, Exception) as e:
            result[name] = [{"error": str(e)[:300]}]

    return result


def get_server_tools(server: str, use_cache: bool = True) -> list[dict]:
    """Get tools for a single server.

    On a failed fetch this returns a single ``{"error": ...}`` entry, the same
    shape `get_manifest` uses — NOT ``[]``. The empty list used to mean both
    "the server answered and exposes no tools" and "the server never started",
    and callers that only saw ``[]`` reported the second as the first: `doctor`
    printed ``! dead  [stdio] 0 tools (server may be empty)`` and then "All good!"
    on a machine where that server's binary did not exist (reproduced 2026-10-02).
    """
    # Try cache
    if use_cache:
        cached = cache_mod.get_cached_tools(server)
        if cached is not None:
            return cached

    # Fetch
    servers = load_config()
    if server not in servers:
        return []

    try:
        # `with` so a failed list_tools still closes the pool (see get_manifest).
        with MCPClientPool(servers) as pool:
            tools = pool.list_tools(server)
        cache_mod.set_cached_tools(server, tools)
        return tools
    except (MCPError, Exception) as e:
        return [{"error": str(e)[:300]}]


def inspect_tool(server: str, tool: str) -> dict | None:
    """Get detailed schema for a specific tool."""
    tools = get_server_tools(server)
    for t in tools:
        if t.get("name") == tool:
            return t
    return None


def fuzzy_match_tool(server: str, tool: str, max_suggestions: int = 3) -> list[str]:
    """Find similar tool names using edit distance.

    Returns list of suggestions like ["search", "search_all", "find"]
    """
    tools = get_server_tools(server)
    if not tools:
        return []

    names = [t.get("name", "") for t in tools if "error" not in t]
    if not names:
        return []

    # Simple Levenshtein-based scoring
    scored = []
    for name in names:
        score = _similarity(tool, name)
        if score > 0.4:  # threshold
            scored.append((name, score))

    scored.sort(key=lambda x: -x[1])
    return [name for name, _ in scored[:max_suggestions]]


def _similarity(a: str, b: str) -> float:
    """Normalized similarity score (0=unrelated, 1=identical)."""
    if not a or not b:
        return 0.0
    if a == b:
        return 1.0

    # Quick prefix/substring check
    if a in b or b in a:
        return 0.8

    # Levenshtein distance (optimized for short strings)
    dist = _levenshtein(a, b)
    max_len = max(len(a), len(b))
    return 1.0 - (dist / max_len)


def _levenshtein(a: str, b: str) -> int:
    """Compute Levenshtein edit distance."""
    if len(a) < len(b):
        a, b = b, a
    if len(b) == 0:
        return len(a)

    prev = list(range(len(b) + 1))
    for i, ca in enumerate(a):
        curr = [i + 1]
        for j, cb in enumerate(b):
            ins = prev[j + 1] + 1
            dele = curr[j] + 1
            sub = prev[j] + (ca != cb)
            curr.append(min(ins, dele, sub))
        prev = curr
    return prev[-1]


def _prop_hints(pv: dict) -> str:
    """Render compact enum/default hints for a property line in --full output.

    These are the fields whose omission makes an agent emit valid-but-wrong
    calls, so `manifest --full` must surface them. Keeps it terse:
      enum    -> ` {a|b|c}` (capped at 8 values, `|+N` if more)
      default -> ` =<val>`
    """
    if not isinstance(pv, dict):
        return ""
    parts = []
    enum_val = pv.get("enum")
    if isinstance(enum_val, list) and enum_val:
        cap = 8
        shown = enum_val[:cap]
        tail = "|+" + str(len(enum_val) - cap) if len(enum_val) > cap else ""
        joined = "|".join(str(v) for v in shown)
        parts.append(f" {{{joined}{tail}}}")
    if "default" in pv:
        parts.append(f" ={pv['default']}")
    return "".join(parts)


def explain_error(raw: str) -> tuple[str, str]:
    """Turn a raw MCP client error into (plain reason, what to do next).

    The research point: the worst failure mode of an MCP setup is a server that
    *silently* does not work. mcptoon already detects it — but the detection used
    to be reported as a protocol string (`[RESPONSE_TIMEOUT] no JSON-RPC response
    for request id 2 within 30s (server went silent)`), which is written for a
    protocol engineer, not for the person who just ran `mcptoon call`.

    Matching is on the error code first (`MCPError` prefixes its message with it)
    and on the human-readable text second, because the codes are stable and the
    prose is not. Anything unrecognised gets a generic but honest answer — never a
    guess dressed up as a diagnosis.

    Lives in `manifest` (not `cli`) because the failing-server text is rendered in
    several places — `doctor`, `inspect`, `manifest` — and one table beats four
    that drift.
    """
    s = raw or ""
    low = s.lower()

    if "response_timeout" in low or "went silent" in low:
        return (
            "the server started but never answered",
            "It is probably waiting for something: a login, a first-run download, "
            "or a prompt on a terminal it does not have. Run it once by hand to see "
            "what it wants. If it turns out to be merely slow, raise the cap with "
            "MCPTOON_CALL_TIMEOUT — the client now says so on the error itself when "
            "the deadline that fired was the default one.",
        )
    if "process_died" in low or "exited" in low or "brokenpipe" in low:
        return (
            "the server process exited before it could answer",
            "Usually a missing command or a bad package name. The last lines it "
            "printed name the real cause.",
        )
    if "filenotfounderror" in low or "no such file" in low or "errno 2" in low:
        return (
            "the command in this server's config does not exist on this machine",
            "Check the command name and that it is on PATH — `mcptoon inspect "
            "<server>` shows the entry mcptoon is actually using.",
        )
    if "permissionerror" in low or "errno 13" in low or "access is denied" in low:
        return (
            "this machine refused to run the command",
            "On Windows this is often a script the shell will not execute directly; "
            "try running it through `cmd /c` or `npx`.",
        )
    if "no numeric id" in low or "protocol_error" in low:
        return (
            "the server answered, but not in the MCP protocol",
            "The command is probably not an MCP server — it may be a normal CLI "
            "that prints something else. Check the config entry for this server.",
        )
    if "timed out" in low or "timeout" in low:
        return (
            "the server took too long to respond",
            "Slow first runs are normal for `npx` (it downloads the package). If it "
            "happens every time, raise the timeout or pre-install the package.",
        )
    return (
        "the server could not be reached",
        "The full error is above. `mcptoon inspect <server>` shows the config "
        "entry mcptoon is actually using.",
    )


def sort_manifest(manifest: dict, order: str = "default") -> dict:
    """Reorder tools inside each server by ``order``.

    ``order`` is one of:
      * ``default`` — leave insertion order (server's own tools/list order)
      * ``alpha``   — tool name, case-insensitive
      * ``usage``   — most-called first, ties broken alphabetically
      * ``recent``  — most-recently-called first, never-called last

    Servers keep their own order; only the tool lists inside are reordered.
    Unknown values fall back to ``default`` rather than raising — this is a
    display hint, not a contract.

    ``usage``/``recent`` read the rolling call window via
    :func:`usage.tool_usage_index`; with no history every tool ties and the
    alphabetical tiebreak makes the output stable instead of arbitrary.
    """
    order = (order or "default").lower()
    if order not in ("default", "alpha", "usage", "recent"):
        order = "default"
    if order == "default":
        return manifest

    index = {}
    if order in ("usage", "recent"):
        try:
            from . import usage as usage_mod
            index = usage_mod.tool_usage_index()
        except Exception:
            index = {}

    out = {}
    for server, tools in manifest.items():
        if not isinstance(tools, list) or any("error" in t for t in tools):
            out[server] = tools
            continue
        if order == "alpha":
            out[server] = sorted(tools, key=lambda t: (t.get("name") or "").lower())
        elif order == "usage":
            out[server] = sorted(
                tools,
                key=lambda t: (
                    -(index.get((server, t.get("name")), {}).get("calls", 0)),
                    (t.get("name") or "").lower(),
                ),
            )
        else:  # recent
            out[server] = sorted(
                tools,
                key=lambda t: (
                    -(index.get((server, t.get("name")), {}).get("last_ts", 0.0)),
                    (t.get("name") or "").lower(),
                ),
            )
    return out


def cap_tools_per_server(manifest: dict, top_n: int) -> dict:
    """Keep only the first ``top_n`` tools of each server (for agent budgets)."""
    if not top_n or top_n <= 0:
        return manifest
    out = {}
    for server, tools in manifest.items():
        out[server] = tools[:top_n] if isinstance(tools, list) else tools
    return out


def format_manifest(manifest: dict, full: bool = False) -> str:
    """Format manifest as human-readable text."""
    lines = []
    for server, tools in sorted(manifest.items()):
        if not tools:
            continue
        has_error = any("error" in t for t in tools)
        if has_error:
            raw = str(tools[0].get("error", "?"))
            reason, next_step = explain_error(raw)
            lines.append(f"  {server}: cannot start — {reason}.")
            lines.append(f"    → {next_step}")
            lines.append(f"    (raw: {raw[:200]})")
            continue

        if full:
            lines.append(f"\n  [{server}] ({len(tools)} tools)")
            for t in tools:
                name = t.get("name", "?")
                desc = t.get("description", "")[:80]
                lines.append(f"    {name}: {desc}")
                schema = t.get("inputSchema", {})
                props = schema.get("properties", {})
                if props:
                    for pk, pv in props.items():
                        ptype = pv.get("type", "?")
                        if isinstance(ptype, list):
                            ptype = "|".join(str(x) for x in ptype)
                        pdesc = pv.get("description", "")[:60]
                        req = " (required)" if pk in schema.get("required", []) else ""
                        # Enum and default are load-bearing discriminators: an
                        # agent that cannot see them emits syntactically-valid
                        # but semantically-inert calls (e.g. navigate_page
                        # without type=url silently does nothing). Keep them.
                        hints = _prop_hints(pv)
                        lines.append(f"      {pk}: {ptype}{req} — {pdesc}{hints}")
        else:
            names = " ".join(t.get("name", "?") for t in tools)
            lines.append(f"  {server} ({len(tools)}): {names}")

    return "\n".join(lines)


# Every name `export_manifest` implements. The CLI validates `--format` against
# this set *before* calling: the function itself falls back to JSON for an unknown
# name, which is a deliberate contract for library callers (pinned by
# tests/test_v02_features.py::test_export_unknown_format) but is exactly wrong for a
# typed command line — `mcptoon manifest --format mpc` (typo) printed a full JSON
# dump and exited 0, and `list --format json` was accepted by a command that has no
# export at all (issue #50, measured 2026-11-12).
EXPORT_FORMATS = frozenset({"json", "mcp", "openai", "openapi", "human"})


def export_manifest(manifest: dict, fmt: str) -> str:
    """Export manifest in various agent-specific formats.

    Args:
        manifest: {server: [tool_defs]}
        fmt: "openai" | "openapi" | "mcp" | "json" | "human"

    Returns:
        Formatted string ready to use with the target agent/framework.
    """
    if fmt == "json":
        return json.dumps(manifest, indent=2, ensure_ascii=False)

    if fmt == "mcp":
        # MCP tools/list format: flat array of all tools
        all_tools = []
        for server, tools in manifest.items():
            for t in tools:
                if "error" not in t:
                    all_tools.append(t)
        return json.dumps({"tools": all_tools}, indent=2, ensure_ascii=False)

    if fmt == "openai":
        # OpenAI function calling format
        functions = []
        for server, tools in manifest.items():
            for t in tools:
                if "error" in t:
                    continue
                schema = t.get("inputSchema", {})
                functions.append({
                    "type": "function",
                    "function": {
                        "name": f"{server}_{t.get('name', '')}",
                        "description": t.get("description", ""),
                        "parameters": schema,
                    },
                })
        return json.dumps(functions, indent=2, ensure_ascii=False)

    if fmt == "openapi":
        # OpenAPI 3.0 spec
        paths = {}
        for server, tools in manifest.items():
            for t in tools:
                if "error" in t:
                    continue
                tool_name = t.get("name", "")
                path = f"/{server}/{tool_name}"
                schema = t.get("inputSchema", {})
                paths[path] = {
                    "post": {
                        "summary": t.get("description", ""),
                        "operationId": f"{server}_{tool_name}",
                        "requestBody": {
                            "content": {
                                "application/json": {
                                    "schema": schema or {"type": "object"}
                                }
                            }
                        },
                        "responses": {
                            "200": {"description": "Tool result"}
                        },
                    }
                }

        spec = {
            "openapi": "3.0.0",
            "info": {
                "title": "mcptoon MCP tools",
                "version": "0.2.0",
                "description": "Auto-generated from MCP tool manifest",
            },
            "paths": paths,
        }
        return json.dumps(spec, indent=2, ensure_ascii=False)

    if fmt == "human":
        return format_manifest(manifest, full=True)

    # Fallback
    return json.dumps(manifest, indent=2, ensure_ascii=False)


# ═══════════════════════════════════════════════════════════════
# Cross-server tool search
# ═══════════════════════════════════════════════════════════════

def search_tools(query: str, use_cache: bool = True, limit: int = 20) -> list[dict]:
    """Search tools across all configured servers by keyword.

    Searches tool names and descriptions using a multi-factor scoring
    algorithm (exact match > prefix > substring > token overlap > fuzzy).

    Args:
        query: Search query (e.g. "search web", "git commit", "fetch url")
        use_cache: Use cached tool manifests when available
        limit: Maximum results to return

    Returns:
        List of dicts, each with: server, tool, name, description, score
        Sorted by score (highest first).

    Example:
        >>> results = search_tools("search web")
        >>> # [{"server": "exa", "name": "search", "description": "...", "score": 1.0}, ...]
    """
    manifest = get_manifest(use_cache=use_cache)
    query_lower = query.lower().strip()
    query_tokens = set(_tokenize(query_lower))

    results = []

    for server, tools in sorted(manifest.items()):
        if not tools:
            continue

        for t in tools:
            if "error" in t:
                continue

            name = t.get("name", "")
            desc = t.get("description", "")
            name_lower = name.lower()
            desc_lower = desc.lower()

            score = _search_score(query_lower, query_tokens, name_lower, desc_lower)
            if score > 0:
                # Extract schema summary
                schema = t.get("inputSchema", {})
                props = schema.get("properties", {})
                required = set(schema.get("required", []))
                params = []
                for pname, pdef in props.items():
                    ptype = pdef.get("type", "any")
                    if isinstance(ptype, list):
                        ptype = ptype[0] if ptype else "any"
                    marker = "*" if pname in required else ""
                    params.append(f"{pname}:{ptype}{marker}")

                results.append({
                    "server": server,
                    "name": name,
                    "description": desc[:120] if desc else "",
                    "params": ",".join(params) if params else "",
                    "score": round(score, 2),
                })

    results.sort(key=lambda x: -x["score"])
    return results[:limit]


def find_tool_across_servers(tool_name: str, use_cache: bool = True) -> list[str]:
    """Find which servers have a tool with the given name.

    Args:
        tool_name: Exact tool name to search for
        use_cache: Use cached manifests when available

    Returns:
        List of server names that have this tool.
        Empty list if no server has it.

    Example:
        >>> find_tool_across_servers("search")
        ["exa", "brave-search", "tavily"]
    """
    manifest = get_manifest(use_cache=use_cache)
    servers_with_tool = []

    for server, tools in sorted(manifest.items()):
        if not tools:
            continue
        for t in tools:
            if "error" in t:
                continue
            if t.get("name") == tool_name:
                servers_with_tool.append(server)
                break  # Found in this server, no need to check more tools

    return servers_with_tool


def _tokenize(text: str) -> list[str]:
    """Split text into search tokens.

    Splits on non-alphanumeric characters, filters short tokens.
    """
    tokens = []
    current = []
    for c in text:
        if c.isalnum():
            current.append(c)
        else:
            if current:
                token = "".join(current)
                if len(token) >= 2:
                    tokens.append(token)
                current = []
    if current:
        token = "".join(current)
        if len(token) >= 2:
            tokens.append(token)
    return tokens


def _search_score(query: str, query_tokens: set, name: str, desc: str) -> float:
    """Multi-factor relevance score for tool search.

    Scoring factors:
      - Exact name match: 1.0
      - Name starts with query: 0.8
      - Query substring in name: 0.7
      - Name token in query tokens: 0.6 each
      - Query in description: 0.4
      - Query token overlap with description: 0.2 each
      - Fuzzy name similarity: 0.3 * similarity

    Returns 0 if no relevance.
    """
    if not query or not name:
        return 0.0

    score = 0.0

    # Factor 1: Exact match
    if query == name:
        return 1.0

    # Factor 2: Name starts with query
    if name.startswith(query):
        score = max(score, 0.85)

    # Factor 3: Query is substring of name
    if query in name:
        score = max(score, 0.75)

    # Factor 4: Name tokens match query tokens
    name_tokens = set(_tokenize(name))
    if query_tokens and name_tokens:
        overlap = len(query_tokens & name_tokens)
        if overlap > 0:
            score = max(score, 0.6 + 0.05 * overlap)

    # Factor 5: Query in description
    if desc and query in desc:
        score = max(score, 0.45)

    # Factor 6: Query token overlap with description
    if desc and query_tokens:
        desc_tokens = set(_tokenize(desc))
        overlap = len(query_tokens & desc_tokens)
        if overlap > 0:
            score = max(score, 0.2 + 0.05 * overlap)

    # Factor 7: Fuzzy similarity (for typos) — always try as a last resort
    sim = _similarity(query, name)
    if sim > 0.5:
        score = max(score, 0.3 * sim)

    return score
