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

"""``mcptoon bench`` — prove the savings on your own machine, both halves.

One command, one table, the whole pitch: what an agent would load natively
versus what it loads through mcptoon.

    MCP tools   every full schema        vs  manifest (names)  vs  manifest --slim
    Skills      every SKILL.md, full text vs  skills manifest  vs  resolve --k 5

Why this exists next to ``scripts/bench_tokens.py`` and ``scripts/bench_skills.py``:
those are *repository* tools (tiktoken, a clone, a separate run each). A user who
just ran ``pip install mcptoon`` cannot run either one, so the proof was only ever
available to someone who already trusted us. This ships in the wheel, needs no
network, and covers both halves in a single call.

Two honesty rules this module is built around:

1. **Never mix calibers.** With tiktoken installed the numbers are the ones the
   README quotes. Without it, a ``len//4`` estimate is used and *labelled* as an
   estimate — silently swapping them would make the table a lie.
2. **Never double-count a junction.** A machine where several agent folders are
   junctions onto one real skills directory is the *normal* multi-agent layout, and
   walking each root naively inflates the catalog by the number of links (4x on the
   reference machine). Roots and files are de-duplicated by real ``SKILL.md`` path
   first, and the skipped duplicate roots are reported rather than hidden.

   The walk is **recursive**, because skills nest: a one-level walk silently hid 30
   of this machine's 406 skills (the whole ``video-seedance`` sub-family) and made
   ``bench`` disagree with ``skills index`` by exactly that much. A bench that
   measures a *different* catalog than the manager serves is worse than no bench,
   so the two now walk the same way.
"""
from __future__ import annotations

import json
import os
from pathlib import Path

# A 128K context window, in tokens — the yardstick the closing line divides by.
_WINDOWS_128K = 131072


def _dedup_roots(roots: list[Path]) -> tuple[list[Path], int]:
    """Roots with junctions collapsed, and how many alias roots were dropped.

    Roots are de-duplicated by *resolved* real path so the same catalog reached
    through several agent folders is walked once. That is the whole point of the
    number ``dupes`` reports, and it is why the note says "roots" rather than
    "files": a junction farm is a root-level alias, not a duplicated skill.

    The count is deliberately ``roots seen - distinct real paths`` (i.e. the
    number of alias roots), not "SKILL.md files skipped mid-walk". Both used to
    be the same number when the walk was one level deep, so the note could not
    tell them apart; once the walk became recursive the mid-walk skip count
    inflated with every nested duplicate and stopped meaning anything.
    """
    seen: set[str] = set()
    unique: list[Path] = []
    for root in roots:
        try:
            key = str(root.resolve())
        except OSError:
            key = str(root)
        if key in seen:
            continue
        seen.add(key)
        unique.append(root)
    return unique, len(roots) - len(unique)


def _unique_skill_files(roots: list[Path]):
    """Yield ``(slug, skill_md_path)`` once per *real* file.

    **Recursive**, matching what the catalog manager (``skills index`` /
    ``scan_roots``) treats as a managed skill, and accepting both layouts seen in
    the wild (``<root>/<slug>`` and ``<root>/skills/<slug>``). It used to be one
    level deep, which undercounted nested sub-catalogs — on this machine it hid
    the entire ``video-seedance`` family and printed 376 where the catalog had
    406. Roots are de-duplicated by resolved path first (see ``_dedup_roots``) so
    a junction farm counts each SKILL.md exactly once; files are de-duplicated by
    real path too, so a catalog reachable by two distinct roots cannot
    double-count either.

    Returns ``(files, dupes)`` where ``dupes`` is the number of alias *roots*
    dropped, not files skipped.
    """
    from . import skills as sk

    unique, dupes = _dedup_roots(roots)
    seen_files: set[str] = set()
    out: list[tuple[str, Path]] = []
    for root in unique:
        if not root.is_dir():
            continue
        for slug, md in sk._iter_skill_dirs(root):
            try:
                key = str(md.resolve())
            except OSError:
                key = str(md)
            if key in seen_files:
                continue
            seen_files.add(key)
            out.append((slug, md))
    # A real path is unique per file, so the loop above still counts a *copy* of
    # a skill twice — the layout a fresh install creates, because the packaged
    # skill is written into every agent view. Collapse byte-identical copies so
    # this and `skills index` (which does the same) cannot quote two figures for
    # one machine. Reuses the catalog's helper rather than a second definition.
    out, _copies = sk._collapse_identical_copies(out)
    return out, dupes


# ═══════════════════════════════════════════════════
# Tokenizer
# ═══════════════════════════════════════════════════

def _tokenizer():
    """Return ``(encode, name, exact)``.

    ``exact`` is False for the fallback so callers can label the numbers instead
    of letting an estimate pass as a measurement.

    The fallback's *name* is the string that rides the footer's ``[caliber]``
    suffix, so it is kept short on purpose: the older
    ``"chars/4 estimate (pip install tiktoken for the README caliber)"`` is 59
    characters and pushed line 1 past the 80-column budget on every machine
    without tiktoken — i.e. on a plain ``pip install``, where the fallback is
    always the active caliber. The install hint still reaches the user from
    ``mcptoon bench``, which prints it as its own line when ``exact`` is False.
    """
    try:
        import tiktoken  # optional: never a hard dependency
    except ImportError:
        def encode(text: str) -> int:
            return max(1, round(len(text) / 4))
        return encode, "chars/4 estimate", False

    # `get_encoding` can download its BPE file on first use, and tiktoken does
    # that with `requests.get(blobpath)` — **no timeout** (`tiktoken/load.py:17`
    # in 0.12.0, read from the installed source). This function sits on the path
    # every single command walks (`cli._emit_footer` -> `footer.block` ->
    # `footer.facts` -> `_catalog_token_totals` -> here), so a cache miss on a
    # machine with no network, a blackholed route, or a blocked CDN would hang
    # every mcptoon command forever with no output.
    #
    # The cache normally exists (data-gym-cache under %TEMP%), which is why this
    # has never been observed — but "the download is cached" is not a property we
    # control: %TEMP% gets cleared, and a restricted account cannot write it at
    # all (that exact condition caused the 2026-12-10 mkstemp hang).
    #
    # So the download is bounded by a watchdog thread. The tokenizer is cosmetic
    # — a savings *figure* — and the fallback is a documented, labelled estimate,
    # so degrading is strictly better than blocking.
    enc = _load_encoding_with_deadline(tiktoken)
    if enc is None:
        def encode(text: str) -> int:
            return max(1, round(len(text) / 4))
        return encode, "chars/4 estimate", False
    return (lambda text: len(enc.encode(text))), "tiktoken cl100k_base", True


# How long a first-use tiktoken download may take before the footer falls back to
# the chars/4 estimate. A local cache hit returns in microseconds; this only ever
# bounds a network fetch.
_TOKENIZER_LOAD_TIMEOUT = 2.0


def _load_encoding_with_deadline(tiktoken):
    """`tiktoken.get_encoding("cl100k_base")`, or None if it takes too long.

    Runs the load in a daemon thread and waits at most
    `_TOKENIZER_LOAD_TIMEOUT`. A daemon thread that is still blocked when we give
    up dies with the process, so a stuck `requests.get` cannot keep the CLI alive.

    Returns None on timeout or any error — the caller substitutes the estimate.
    """
    import threading

    result: dict = {}

    def _load():
        try:
            result["enc"] = tiktoken.get_encoding("cl100k_base")
        except BaseException as exc:  # noqa: BLE001 - any failure means "no exact"
            result["err"] = exc

    t = threading.Thread(target=_load, name="mcptoon-tiktoken-load", daemon=True)
    t.start()
    t.join(_TOKENIZER_LOAD_TIMEOUT)
    if t.is_alive():
        return None
    return result.get("enc")


def _pct(part: int, whole: int):
    """Percent saved, or None when there is no baseline to compare against.

    Floored to 2 decimals via the shared `footer.floor_pct`, *not* rounded. The
    old `round(..., 3)` plus a `:.1f` format printed a skills pointer of
    39/961,164 as "100.0%" — the same "省 100%" typo the footer was fixed for, and
    a number that disagreed with `footer-facts` (which floors to 99.99%) on the
    same machine (reported 2026-10-17). Flooring makes `bench` and the footer tell
    one story.
    """
    if not whole:
        return None
    from .footer import floor_pct

    p = floor_pct(whole - part, whole)
    if p is None:
        return 0.0 if part == whole else None
    return p


# ═══════════════════════════════════════════════════
# MCP tools half
# ═══════════════════════════════════════════════════

def _load_cached_tools() -> dict:
    """Read the on-disk schema cache, keeping only servers still configured.

    Deliberately not ``cache.get_cached_tools()``: a measurement must see the
    schemas actually on disk, not obey the runtime freshness TTL. But it must
    still agree with what the user *has*: the cache keeps an entry for a server
    that was later removed from the config, and counting it inflates the bench.
    Measured on the author's box 2026-09-26: the file held a fossil ``mcptoon``
    entry with 461 tools that `status` (config-based) did not count, so `bench`
    said 557 tools while `status` said 96 — the exact "same machine, two numbers"
    the product is supposed to have stopped doing. The config is the source of
    truth for "what servers exist"; the cache supplies their schemas.

    Reads through ``cache.load_all_tools()`` (the same backend the live commands
    use) rather than opening the cache file directly — the cache moved from one
    shared file to one file per server on 2026-10-17, and a direct reader would
    have silently gone blind to it.
    """
    from . import cache as cache_mod
    from .config import list_servers

    tools = cache_mod.load_all_tools()
    try:
        configured = set(list_servers())
    except Exception:
        configured = None
    out = {}
    for name, entry_tools in tools.items():
        if not entry_tools:
            continue
        if configured is not None and name not in configured:
            continue  # a server the user removed — its schemas are not their catalog
        out[name] = entry_tools
    return out


def _tool_rows(encode):
    """Return ``(rows, n_tools, n_servers)`` for the MCP-tools half."""
    from .output import compact, slim_toon

    tools = _load_cached_tools()
    flat = [t for server in tools.values() for t in server if "error" not in t]
    if not flat:
        return [], 0, 0

    # Per-tool sum of the **full** schema, the exact caliber `status` and the
    # footer report. It used to strip to name/description/inputSchema (dropping
    # `annotations`), which made this row 16,641 against `status`'s 21,074 on the
    # same machine — a third "same machine, two numbers" (2026-09-26).
    native = sum(
        encode(json.dumps(t, ensure_ascii=False))
        for t in flat
    )
    # compact() on a *list* truncates to 30 names, which would understate the
    # saving by orders of magnitude; the manifest shape has no such limit.
    names = compact(
        {s: [t.get("name", "") for t in ts if "error" not in t]
         for s, ts in tools.items() if any("error" not in t for t in ts)}
    )
    rows = [
        ("native: every full schema", native),
        ("manifest (name index)", encode(names)),
        ("manifest --slim", encode(slim_toon(flat))),
    ]
    return rows, len(flat), len(tools)


# ═══════════════════════════════════════════════════
# Skills half
# ═══════════════════════════════════════════════════

def _skill_rows(encode, roots, query, k):
    """Return ``(rows, n_skills, dupes, resolve_note)`` for the skills half."""
    from . import skills as sk

    files, dupes = _unique_skill_files(roots)
    if not files:
        return [], 0, 0, "no skill catalog found"

    bodies = []
    for _slug, md in files:
        try:
            bodies.append(md.read_text(encoding="utf-8", errors="replace"))
        except OSError:
            continue

    # Join exactly the way scripts/bench_skills.py accumulates it (a "\n" before
    # every body, not just between), so this prints the same resident number the
    # README quotes and the two repo tools can never disagree by a token.
    native = encode("\n" + "\n".join(bodies))
    pointer = encode(sk.MANIFEST_ENTRY)

    resolve_tok, note = None, ""
    index = sk.load_index()
    if index:
        shortlist = sk._BM25(index).search(query, k)
        if shortlist:
            declared = sk._BM25(index).declared_tools(shortlist)
            payload = json.dumps(
                {"query": query, "k": k, "shortlist": shortlist,
                 "declared_tools": declared, "tools": []},
                ensure_ascii=False, indent=1,
            )
            resolve_tok = encode(payload)
        else:
            note = f"no skill matched {query!r}"
    else:
        note = "run 'mcptoon skills index' for the resolve row"

    rows = [
        ("native: every SKILL.md, full text", native),
        ("skills manifest (pointer)", pointer),
    ]
    if resolve_tok is not None:
        rows.append((f"skills resolve --k {k} (one lookup)", resolve_tok))
    return rows, len(files), dupes, note


# ═══════════════════════════════════════════════════
# Rendering
# ═══════════════════════════════════════════════════

def _render(tokname, exact, tool_rows, n_tools,
            skill_rows, n_skills, dupes, note, query, roots):
    lines = [f"mcptoon bench — {tokname}", ""]
    if not exact:
        lines += [
            "  ! these are estimates, not the README's tiktoken numbers",
            "    pip install tiktoken for the README caliber",
            "",
        ]

    header = (f"  {'half':<13} {'what the agent loads':<38} {'tokens':>11} {'vs native':>11}")
    rule = "  " + "-" * (len(header) - 2)
    lines += [header, rule]

    for label, count, rows in (
        (f"MCP tools ({n_tools})", n_tools, tool_rows),
        (f"Agent skills ({n_skills})", n_skills, skill_rows),
    ):
        if not rows:
            continue
        base = rows[0][1]
        for i, (what, tok) in enumerate(rows):
            first = label if i == 0 else ""
            saved = "-" if i == 0 else (
                f"{_pct(tok, base):.2f}%" if _pct(tok, base) is not None else "-")
            lines.append(f"  {first:<13} {what:<38} {tok:>11,} {saved:>11}")
        lines.append("")

    if dupes:
        lines.append(f"  note: {dupes} duplicate root path(s) skipped "
                     f"({len(roots)} roots -> {n_skills} unique skills)")
    if note:
        lines.append(f"  note: {note}")
    if skill_rows:
        lines.append(f"  query: {query!r}   (the resolve row depends on it)")
        lines.append("  caliber: recursive (nested sub-catalogs counted), `_index` "
                     "excluded, roots de-duplicated by real path")
    # CLI caliber. `status` tells users to run `bench` to prove the numbers, yet
    # this table only ever showed the gateway/native rows — so a CLI user's own
    # proof surface never named the saving they actually get. On a CLI machine the
    # saving is "the catalog never loads": a call pulls the name index plus one
    # schema on demand, nothing resident. Only on the CLI path (never relabel a
    # gateway figure as a CLI one).
    try:
        from . import footer as _footer
        _mode = _footer.current_mode()
        if tool_rows and _mode == "cli":
            _native = tool_rows[0][1]
            _idx = tool_rows[1][1] if len(tool_rows) > 1 else 0
            lines.append(f"  CLI: 0 resident — the full {_native:,} tokens never "
                         f"load; a call pulls the name index ({_idx:,}) + one "
                         f"schema on demand")
        elif tool_rows and _mode == "direct":
            # bench proves the numbers; a direct user must not read this table as
            # "I am saving 99%". The rows are the saving you WOULD get once wired.
            lines.append("  direct: you are installed but NOT wired — the numbers "
                         "above are what you WOULD save; right now you save 0.")
            lines.append("          → `mcptoon sync --self` to wire serve, or use "
                         "`mcptoon call`")
        elif tool_rows and _mode == "serve-alongside":
            # Gateway wired but the upstream entries still load directly: the rows
            # above are what takeover WOULD buy, not a saving happening now.
            lines.append("  serve-alongside: the gateway is wired but has NOT taken "
                         "over the direct entries — the numbers above are what you "
                         "WOULD save; right now you save 0.")
            lines.append("          → `mcptoon sync --takeover` to route them through "
                         "the gateway")
    except Exception:
        pass
    lines.append("")
    if skill_rows and skill_rows[0][1]:
        lines.append(f"  {skill_rows[0][1]:,} tokens of skill text is "
                     f"{skill_rows[0][1] / _WINDOWS_128K:.2f} x 128K windows "
                     "an agent would have to hold.")
    return "\n".join(lines)


# ═══════════════════════════════════════════════════
# Entry point
# ═══════════════════════════════════════════════════

def _roots_from(rest: list[str]) -> list[Path]:
    from . import skills as sk

    for i, a in enumerate(rest):
        if a == "--roots":
            vals = [v for v in rest[i + 1:] if not v.startswith("-")]
            return [Path(v).expanduser() for v in vals]
        if a.startswith("--roots="):
            return [Path(p).expanduser()
                    for p in a.split("=", 1)[1].split(os.pathsep) if p.strip()]
    return list(sk._default_roots())


def _flag(rest: list[str], name: str, default: str) -> str:
    for i, a in enumerate(rest):
        if a == name and i + 1 < len(rest):
            return rest[i + 1]
        if a.startswith(name + "="):
            return a.split("=", 1)[1]
    return default


def run_bench(rest: list[str], fmt: str = "auto") -> None:
    """Measure both halves and print one table (or JSON)."""
    encode, tokname, exact = _tokenizer()
    roots = _roots_from(rest)
    query = _flag(rest, "--query", "make a PDF")
    try:
        k = int(_flag(rest, "-k", "5") or 5)
    except ValueError:
        k = 5

    tool_rows, n_tools, n_servers = _tool_rows(encode)
    skill_rows, n_skills, dupes, note = _skill_rows(encode, roots, query, k)

    if not tool_rows and not skill_rows:
        print("Nothing to measure yet.")
        print("  MCP tools: run `mcptoon manifest` once to fetch the schemas")
        print("  Skills   : run `mcptoon skills index` to build the catalog index")
        return

    if fmt == "json":
        from . import output as _output
        from . import footer as _footer
        _mode = _footer.current_mode()
        # Direct machine: the table rows are what it WOULD save, so carry the fix
        # (recommended mode + one action) in the JSON, matching the human warning.
        _rec_now = _rec_action = None
        if _mode in ("direct", "serve-alongside"):
            try:
                from . import mode as _mode_mod
                _rec = _mode_mod.recommend()
                _rec_now = _rec.get("recommended")
                _rec_action = _rec.get("one_action")
            except Exception:
                pass
        print(json.dumps(
            _output.stamp_schema({
                "tokenizer": tokname,
                "exact": exact,
                "delivery_mode": _mode,
                "cli_credit": _footer.cli_credit(_footer.facts()),
                "recommended": _rec_now,
                "one_action": _rec_action,
                "tools": {"servers": n_servers, "count": n_tools,
                          "rows": {w: t for w, t in tool_rows}},
                "skills": {"roots": [str(r) for r in roots], "count": n_skills,
                           "duplicates_skipped": dupes, "query": query, "k": k,
                           "rows": {w: t for w, t in skill_rows},
                           "note": note},
            }),
            ensure_ascii=False, indent=2,
        ))
        return

    print(_render(tokname, exact, tool_rows, n_tools,
                  skill_rows, n_skills, dupes, note, query, roots))
