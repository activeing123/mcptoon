# Changelog

All notable changes to mcptoon will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [0.8.65] - 2026-12-29

### Added — a version and update row in the panel

- The expanded panel now carries a dedicated version row under the header:
  the running version, when the last check ran (or the newer version found),
  and one button that either updates right away or re-checks now.
- The same version row opens the Usage tab, so the update entry is reachable
  from the guide page the panel already links to.
- The crowded download icon button in the header is gone; the chip on the
  collapsed capsule stays as the always-visible hint.

## [0.8.64] - 2026-12-29

### Added — a manual update check button in the panel

- The expanded panel header now always carries a "check for updates" button
  (download icon). Clicking it runs `mcptoon desktop update --check --json`,
  shows "up to date" or "vX available · click to update", and refreshes the
  update badge right away instead of waiting for the daily check.
- `mcptoon desktop update --check --json` now also reports `cli_available`,
  `cli_latest` and `latest` (the panel manifest version), so the button covers
  both the Python package and the panel exe.

## [0.8.63] - 2026-12-29

### Added — visible update entry in the desktop panel

- The panel now shows when a newer release is known: a compact `↑ vX` chip on
  the collapsed capsule and a `有新版 vX` / `Update vX` pill in the expanded
  header. Clicking it runs `mcptoon upgrade --yes` (package + bundled panel)
  or `mcptoon desktop update` when only the panel exe changed.
- `mcptoon footer-facts --json` carries an `update` object
  (`available`, `latest`, `cli`, `panel`) read from local caches only.
- `footer-facts --json` now also triggers the detached daily
  `upgrade --check --quiet` (`maybe_refresh_cache`), so panel-only users get
  the same once-a-day update check as CLI users.

## [0.8.62] - 2026-12-29

### Added — update check, panel self-update, install counting

- mcptoon now checks for a newer desktop panel once a day (`panel_update.py`):
  `POST /v1/ping` with a random `install_id`, version, OS, arch and language
  returns the release manifest; a newer exe is downloaded, sha256-verified,
  and swapped in with the panel stopped and restarted. The bundled exe is
  also synced after `pip install -U mcptoon` / `mcptoon upgrade`.
- New CLI: `mcptoon desktop update [--check] [--json]`.
- The update check also counts installs per day on a Cloudflare Worker +
  Durable Object (`panel-api/`, `/v1/stats` with bearer token). It can be
  turned off with `MCPTOON_NO_UPDATE_CHECK=1`, `DO_NOT_TRACK=1` or
  `"update_check": false` in settings.json; details in `docs/update-check.md`.
- Release workflow attaches `mcptoon-panel.exe` and `panel-manifest.json`
  (version, sha256, size, url) to every GitHub Release.
- `desktop.install_from()` stops a running panel before replacing the exe
  and starts it again (fixes `PermissionError` on in-place replacement).
- README privacy wording updated to describe the daily update check.

## [0.8.61] - 2026-12-28

### Fixed — README screenshots render on PyPI

- The desktop showcase images in README.md / README.zh-CN.md now use absolute
  raw.githubusercontent.com URLs. PyPI resolves relative image paths against
  its own domain, so 0.8.60's PyPI page showed three broken images; 0.8.61
  fixes that.

## [0.8.60] - 2026-12-28

### Added — bilingual desktop panel

- The Windows panel now speaks English and Chinese. It follows mcptoon's
  existing `lang` setting (auto = the Windows display language, then
  `MCPTOON_LANG` / `LC_ALL` / `LANG`), and a small EN / 中 button in the
  header switches instantly. The choice is stored in
  `~/.mcptoon/settings.json` and applies to the panel, its tray menu and
  the CLI at the same time.
- Skill and MCP result messages now follow the same language.
- README.md and README.zh-CN.md show a three-panel desktop showcase
  (activity, skills/MCP, usage) with English or Chinese screenshots
  matching the document language.

### Changed — docs and tests

- `cargo test` grows to 8 tests (language tag mapping, settings write
  guard, plus the existing rename/remove/backup tests).

## [0.8.59] - 2026-12-28

### Added — Windows desktop panel ships with the package

- The bottom-right panel (Tauri 2 + Rust, source in `desktop/`) is bundled
  into the wheel as `mcptoon/desktop/mcptoon-panel.exe`. On Windows,
  `mcptoon quickstart --yes` copies it to
  `%LOCALAPPDATA%\Programs\mcptoon-panel`, registers a per-user autostart
  entry and launches it; the panel shows live activity, token savings, lets
  you rename/remove skills and remove MCP servers (with a config backup),
  and explains day-to-day `/mcptoon` usage plus copyable commands.
- New `mcptoon desktop status | install | uninstall` commands (all accept
  `--json`). Other platforms report that the panel is Windows-only.
- `mcptoon quickstart --no-desktop` skips the panel installation.
- The panel's tray icon lives in the overflow area; left-click or
  `Ctrl+Alt+M` shows it, the tray menu has "Show panel" / "Quit panel".

### Changed — docs reflect the bundled panel

- Wheel size claims updated from 565KB to 3.6MB (the binary rides along);
  Python dependencies stay zero.
- README and README.zh-CN gained a "Desktop panel (Windows)" section.

## [0.8.58] - 2026-12-26

### Added — install Agent Plugins from a zip archive or a URL

- `mcptoon plugin install <source>` now accepts a local `.zip` archive or an
  HTTP(S) URL pointing at a zip, in addition to a folder. All three routes run
  the same scan → copy → merge `mcpServers` → sync pipeline.
- Archive extraction is guarded: absolute paths, drive-letter paths, `..`
  traversal and symlink entries are rejected, and archives that would expand
  past 50 MB or hold more than 5000 entries fail before anything is installed.
- A zip may carry `plugin.json` at its root or inside a single top-level
  wrapper folder; URL downloads are capped at 50 MB and the original source is
  recorded in the plugin registry.
- Tests: `tests/test_plugin_sources.py` covers local zip, URL, wrapper folder,
  traversal, symlink and size-limit rejection.

### Changed — release workflows ignore non-core tags

- The PyPI, MCP Registry, portable-zip and release-smoke workflows now run only
  for `v*` release tags (or manual dispatch), so `mcptoon-enterprise` tags no
  longer start failing core-release runs.

### Docs — website links in the README

- Both READMEs now surface Website, Quick Start and Plugin Directory links next
  to the team edition link.

## [0.8.57] - 2026-12-20

### Added — a click-to-read link to the team edition above every badge

- Right under the tagline in both READMEs there is now a single bold link,
  "Using mcptoon in a team? → Team / Enterprise edition (free in 0.1.x)",
  pointing at the team section of the website (`https://mcptoon.github.io/#team`,
  Chinese: `index-zh.html#team`) where the edition is explained with its three
  capability cards and install steps.
- The heading of the team / enterprise block below the link row is a link to the
  same place.

No code changes — metadata only.

## [0.8.56] - 2026-12-20

### Changed — the team edition gets one block of its own near the top

- Both READMEs (EN and zh-CN) now carry a dedicated two-line block right under
  the top link row: what the team / enterprise edition is (signed team config,
  local policy, hash-chained audit log, team usage report, plugin package), that
  it is free in 0.1.x with no license key or account, and where to install it
  (`pip install mcptoon-enterprise`). A badge and a nav link alone were too easy
  to miss, and the detailed section sits past a thousand lines.

No code changes — metadata only, so the PyPI project page shows the new block.

## [0.8.55] - 2026-12-20

### Changed — team edition is visible on the PyPI page too

- **README (EN + zh-CN) top:** added a "team edition — free in 0.1.x" badge, a
  link in the top link row and a clause in the feature summary line, all pointing
  at absolute GitHub URLs so they render on PyPI as well as on GitHub. The
  `mcptoon-enterprise` links inside the enterprise section are absolute too.
- **Docs:** `docs/llms.txt` and `docs/README-details.md` now describe the team /
  enterprise edition (signed team config, local policy, audit log, usage report,
  plugin package).

This release carries no code changes — it re-publishes the package metadata so
the PyPI project page shows the team edition entry points.

## [0.8.54] - 2026-12-20

### Fixed — stdio startup no longer waits for upstream manifests (issue #65)

- **`serve` answers `initialize` / `tools/list` immediately.** Under the default
  `compact` exposure the tool list is the gateway's own tools and no longer
  depends on upstream manifests; the index is warmed in a background thread and
  only an actual upstream call waits for it. `prompts/list` likewise no longer
  blocks, and the gateway's native tools answer without waiting — except the
  index-reading discovery tools (`mcptoon_manifest`, `mcptoon_servers`,
  `mcptoon_inspect`), which still wait so they never answer empty mid-warmup.
- **`shutdown` request is answered with `{}`** instead of `Method not found`
  (the exit flag was set, but the response was an error). The `exit` notification
  and `notifications/cancelled` are now handled and logged.
- **Optional file logging:** `MCPTOON_LOG_FILE` appends timestamped lines
  (timestamp, pid, level); `MCPTOON_LOG_LEVEL=debug` also logs startup stage
  timings and each JSON-RPC method with its duration — for hosts that hide the
  server's stderr.

### Added — optional team policy/audit hooks

- **Core bridge for `mcptoon-enterprise`** (`src/mcptoon/enterprise_hooks.py`):
  when the separate `mcptoon-enterprise` package and a team config are installed,
  `router.call_tool` (CLI) and `serve`'s `_handle_call_tool` evaluate the team
  policy before the upstream call and append the outcome to the audit log.
  Without the package or a team config, behaviour is unchanged; a malformed
  policy fails closed.
- **New separate package `mcptoon-enterprise` 0.1.0** (`enterprise/`, free in
  0.1.x): signed team config source (`init` / `pull` / `check` / `status` /
  `keygen` / `sign`), local policy rules (`policy show` / `policy test`),
  hash-chained audit log (`audit verify` / `audit export`), team usage report,
  offline Ed25519 license (`license show` / `verify` / `activate` / `sign`), and
  an Agent Plugins 1.0.0 package builder (`plugin build`).

## [0.8.53] - 2026-12-15

### Added — skim-style Python skeleton, built into mcptoon

- **New `mcptoon skeleton <file.py>` command.** Shows a Python file's structure
  — imports, module/class/function docstrings, design-rationale comments,
  constants, and every class/function signature — with function bodies dropped.
  It answers "what is in this file and why" for a fraction of the tokens, then
  the model reads the full file only for implementation detail. Built on
  Python's standard-library `ast`, so it keeps mcptoon's zero-dependency rule;
  Python files only. `--full` prints the original source (reversible).
- READMEs (EN + zh-CN) document the command in the all-commands block.

## [0.8.52] - 2026-12-12

### Added — update prompts now reach the agent, not just the terminal

- **SKILL.md tells the host agent to relay the footer update hint.** mcptoon
  prints a one-line footer (`新版 mcptoon X 可用（当前 Y） · mcptoon upgrade`)
  when its background PyPI check finds a newer release; most mcptoon users are
  agents, and a human may never see CLI output. The Setup section now instructs
  the agent to tell the user which version is available and ask before running
  `mcptoon upgrade` — never upgrade without asking.

## [0.8.51] - 2026-12-10

**`uvx`-backed servers now work on machines where uv's default directories are
not writable, and the pointer block agents read can finally be updated.**

Both were found by asking "what does a real install look like for someone else's
machine", not by reading the code.

### Fixed — uvx on a locked-down machine

- **Every `uvx` server failed on an interpreter that could not write `%TEMP%`.**
  `fetch`, `time` and `git` are offered as `uvx` entries, and `uv` writes to four
  independent roots: its cache (`UV_CACHE_DIR`), tool environments
  (`UV_TOOL_DIR`/`UV_TOOL_BIN_DIR`), downloaded interpreters
  (`UV_PYTHON_INSTALL_DIR`), and the temp scratch (`TMPDIR`/`TMP`/`TEMP`). On a
  restricted account, a container, or a corporate profile, each one fails on its
  own — measured 2026-12-10: `Failed to install … os error 5 at path …\.tmpU4FjU0`,
  then after redirecting the cache, `…\AppData\Roaming\uv\tools\.lock`, then
  `os error 3 系统找不到指定的路径` at the redirect target because **uv does not
  create its own TEMP root**.

  The first `doctor` a new user runs therefore showed a wall of red crosses about
  servers mcptoon had recommended for them.

  `discover` now probes uv's default roots once (~0.4 ms), and when one is not
  writable it stamps an `env` block into the server entry pointing every uv root at
  `~/.mcptoon/uv/`, creating those directories first. Verified end to end: the same
  `mcp-server-time` that failed now answers an MCP `initialize` handshake.

  The common case is untouched: when uv's defaults are writable the probe returns
  `{}` and **no `env` block is added to anyone's config**.

### Fixed — the agent pointer can be updated

- **A stale pointer block was never replaced.** `sync` treated "the heading
  `## Skill catalog (mcptoon)` is present" as "nothing to write", which made the
  block's *content* unupdatable: any change reached new installs only, while every
  existing user kept the old advice forever — and `sync` reported "found, nothing
  to write" as if that were correct.

  The block is what tells MCP-incapable hosts (DSH, Codex, Zed, Crush, opencode)
  how to reach the tools, so this mattered: the old text pointed at
  `mcptoon manifest`, which takes **31-96 s** on an expired schema cache, while
  `manifest --slim` is 0.8 s. An agent doing a catalog lookup on a cold cache sat
  there with no output and concluded the tool was broken.

  An upgrade now replaces a block whose body mcptoon recognises **verbatim** from
  its shipped history (`_LEGACY_POINTER_BODIES`), so a user's own section that
  reuses our heading is never touched — measured: a file containing
  `## Skill catalog (mcptoon)\n\nmy own notes\n` survived unchanged, where trusting
  the undo path's next-heading fallback would have reduced it to `\n`.

  The new block also tells agents to `inspect` one tool rather than pulling the
  whole index, and to `call` through the CLI.

  Verified end to end on an existing install: old block → `sync --self` (0.4 s) →
  new block present, old text gone, the user's own section intact, and a second run
  is a no-op.

  **When editing the block's text, move the old body into `_LEGACY_POINTER_BODIES`
  first**, or existing users will not receive the change.

## [0.8.50] - 2026-12-10

**Two rules, applied across the whole CLI: no decorative code may block a
command, and a failure must reach the exit code.** Both were violated in more
places than the previous pass found, so this release is one sweep rather than a
sequence of one-line fixes.

### Fixed — nothing that is merely cosmetic may block

- **`tempfile.mkstemp` can hang for hours on Windows, and mcptoon called it in
  eleven places.** `TMP_MAX` there is `2147483647`, and mkstemp's
  `PermissionError` branch (`tempfile.py:259-264`) reads a *writable-looking*
  directory as "that name is taken, try another" and `continue`s. When the open
  is denied for a reason `os.access(W_OK)` cannot see — an ACL, antivirus holding
  the path, a redirected filesystem — every retry fails identically and the loop
  runs up to two billion times.

  Measured on a machine whose `%TEMP%` was not writable by the interpreter:
  `mcptoon list` never returned (40 s, killed), `mcptoon doctor` ran **60.7
  minutes** with no output, and a fresh venv reproduced it 3/3. The stack was
  `footer.py:396 -> tempfile.py:256 (_os.open)` — a decorative cache write
  holding the entire CLI hostage.

  All eleven sites now go through `config.unique_scratch`, which tries sixteen
  names and then raises `OSError`, which every caller already treats as "skip the
  cache write". Affected: `footer`, `config`, `cache`, `graphql`, `installer`
  (×2), `mode`, `oauth`, `openapi`, `exec_sandbox`.

- **`tempfile.mkdtemp` has the identical retry structure** and was still used by
  `mcptoon exec`. Replacing mkstemp without it left the same hang reachable from
  a different command; it now uses a bounded `_unique_tmpdir`.

- **`tiktoken.get_encoding` downloads with `requests.get` and no timeout** — and
  it sits on the path *every* command walks (`cli._emit_footer` →
  `footer.block` → `footer.facts` → `_catalog_token_totals` → `bench._tokenizer`).
  The BPE file is normally cached, so this had never been observed; but the cache
  lives under `%TEMP%`, which gets cleared, and a restricted account cannot write
  it at all — the exact condition that caused the hang above. The load now runs
  behind a 2-second watchdog and falls back to the labelled `chars/4` estimate,
  which is the documented degradation for a machine without tiktoken.

### Fixed — a failure must reach the exit code

- **`skills sync`'s error check was dead code.** The previous fix read
  `report.get("actions")`, but `sync_skills` returns `{"source", "skills",
  "views", "dryRun"}` and the errors live one level down in `views[view]` as
  per-skill actions. The key never existed, so the error list was always empty and
  `exit(1)` could never fire — the fix for "a failed sync exits 0" itself exited
  0.

- **`install --url` was the one install path without an `is_error` gate.**
  `--npm`, `--pip` and the by-name path all exit 1 on a `VERIFY_FAILED` envelope
  (fixed in 0.8.46); this branch rendered the envelope and returned 0.

- **`off` printed `✗ … the gateway entry is STILL there` and exited 0.** Both
  output modes now exit 1, so `--json` callers get the signal from `$?` and not
  only from the `failed` array.

- **`restore` printed `✗` per failed agent and then `Done: N config(s) put back`,
  exiting 0.** The undo is the one command whose failure must never be silent —
  it reported the user's servers as returned while a config still held the
  gateway entry. Both modes exit 1 now.

- **`uninstall` printed `✓ Removed …` and `✗ … STILL there` in the same breath**
  and exited 0, so a script could reinstall over a live entry.

- **`discover --health` and `mcptoon health` disagreed** about the same state:
  `health` exits 1 on a dead server (fixed 2026-10-17), `discover --health` printed
  `x … error` and returned 0. Both exit 1 now.

### Verified

Under an interpreter that cannot write `%TEMP%` — the condition that produced the
hang — `list` returns in 1.4 s, `statusline` in 0.7 s, and `doctor` in 17.9 s
(previously 40 s / never / 60.7 min). On a normal machine nothing changed:
`list` 1 s, `statusline` 0.5 s, the footer still prints its token figures.

## [0.8.49] - 2026-12-10

**A first install on a machine with no servers no longer raises a false alarm,
and the payoff line no longer celebrates and confesses in one sentence.**

### Fixed

- **`quickstart` on a fresh machine no longer prints "you are not saving tokens
  yet" about a state it created itself.** The plain sync wrote every discovered
  server into each agent as a *direct* entry; the takeover offer then found those
  entries, warned that the user was not saving, and removed them again. Measured
  on a clean install with an empty Claude Desktop config: **133 lines of output,
  a red alarm at line 78, and "✓ Mode: serve — saving is on" at line 133.** The
  alarm was true of the intermediate state and false of the outcome, which is
  worse than either being wrong alone — the reader stops at the alarm.

  `takeover_plan()` is now consulted *before* the sync. An empty plan means
  nothing pre-existing to subtract, so there is no consent to obtain and no
  reason to write the expensive shape at all: sync runs with `takeover=True` and
  the gateway is the only entry from the first second. Same machine now:
  **80 lines, zero alarms, `mcptoon` alone in the config file**, `doctor --strict`
  → `11 checks, 0 issue(s)` → exit 0.

  A machine that *does* already have direct entries keeps the existing path —
  sync, list what would be removed, ask — because that subtraction is the user's
  data and Write Consent still governs it.

- **The celebration no longer carries a failure in parentheses.** It read
  `🎉 26 tools ready across 3 servers (2 could not start)!` — a party and a
  confession in one sentence, naming neither the two servers nor the reason, at
  the exact moment a new user decides whether this works. The payoff line now
  counts only servers that answered, and a separate block names the ones that did
  not, explains the usual cause (a first-run `uvx`/`npx` download timing out), and
  points at `mcptoon inspect <server>` for the real reason rather than guessing.

## [0.8.48] - 2026-12-09

**The repository gate from 0.8.47 was itself wrong on Windows: it followed a
subst drive back to the directory it was mapped from.**

### Fixed

- **`_in_git_repo` no longer calls `Path.resolve()`.** The 0.8.47 fix judged the
  current directory by walking its parent chain for a `.git` entry — correct —
  but resolved the path first. On Windows `resolve()` follows a subst drive (and
  a junction) back to the real directory, so a project opened through
  `subst X: E:\work\proj` was judged by the **host** tree's `.git`: a folder with
  no repository anywhere above it was reported as "in a repo", the git server was
  recommended anyway, and it failed on first launch exactly as before.

  Measured 2026-12-09: `X:\nonrepo` resolved to
  `E:\...\.scratch\acc47d\nonrepo`, inherited that repo's verdict, and
  `doctor --strict` still exited 1 on a machine with nothing wrong.

  The user's cwd is the logical path, so that is what gets walked now. Verified
  end to end on the source tree through a subst drive: `quickstart` in a
  non-repository folder installs 5 servers (no `git`), `doctor --strict` reports
  `11 checks, 0 issue(s)` / `All good! ✓` and exits **0**.

  This is a Windows-only defect class and it only bit paths reached through a
  subst drive or junction — but that is how many Windows setups mount a second
  volume, so it was not a theoretical case.

## [0.8.47] - 2026-12-09

**A new user's first self-check no longer shows a red cross about a server
mcptoon picked for them.**

### Fixed

- **`quickstart` no longer recommends the `git` server outside a repository.**
  `git` was gated on the git *binary* being present, not on the current directory
  being a working tree — so a user who ran `quickstart` from a folder that is not
  a repo got `git` written into their config, and `mcp-server-git` then failed on
  first launch. The consequence was the worst possible first impression: the very
  first `doctor` reported `✗ git cannot start` and `1 server(s) need attention`,
  about a server the user never chose.

  Measured on a clean install from PyPI in an isolated environment:
  `quickstart` landed on `serve` (saving correctly) but `doctor --strict` exited
  **1** because of this one entry.

  The gate is a `.git` lookup up the parent chain (a subdirectory of a repo still
  counts, which is where `mcp-server-git` works; a `.git` file counts too, which
  is what a worktree or submodule has). No subprocess: this runs on every
  `quickstart`. The other zero-config servers are unaffected — only `git` has a
  repository precondition.

## [0.8.46] - 2026-12-09

**The default install now reaches the state it was built for, and the tool stops
claiming success where it has failed.** Two audits over the first-run path found
twelve places where mcptoon told the user something that was not true — a warning
followed by "All good", a recommendation pointing at a command that could not
work, a failed install exiting 0. All twelve are fixed here, and the one open
question in the consent rule is closed.

### Changed

- **The takeover question is now asked once per machine and the answer is
  remembered.** `CONTEXT.md` required a subtraction to be "confirmed once" but
  never said what a caller with **no terminal** means — and that is the normal
  install path, because the README recommends letting an agent run `quickstart`
  and an agent's stdin is never a tty. The old reading ("never ask, never take
  over") therefore delivered, every time, the one state that costs *more* per
  turn than not installing: the full catalog **plus** the gateway (~39,500
  tokens/turn instead of ~2,607 on a 12-server catalog).

  The rule now, recorded in `CONTEXT.md` and implemented as
  `takeover-consent.json` (`accepted` / `declined`):

  - no marker + non-interactive → take over once, list what it removes, name the
    undo, record `accepted`
  - no marker + interactive → ask `[Y/n]` as before, record the answer
  - marker `declined` → never ask, never take over
  - `--yes` / `--takeover` → take over, record `accepted`
  - `--no-self` / `MCPTOON_NO_TAKEOVER_OFFER` → record `declined`, act on it
  - **EOF / Ctrl-C → record nothing**: "no answer" is not "answered no"

  That last line is load-bearing. Windows reports a piped stdin as a tty, so a
  scripted run reaches the prompt and raises `EOFError`; recording `declined`
  there would turn one piped run into a permanent refusal the user never gave.

  Nothing about the safety rails moved: the subtraction is still listed before it
  happens, `mcptoon restore` still puts the servers back byte-for-byte, and an
  explicit refusal is still honoured forever.

### Fixed

- **`doctor` no longer says "All good!" about an install that saves nothing.**
  In `serve-alongside` it printed `! Mode: serve-alongside … nothing is saved
  yet` and then `All good! ✓` three lines later — a reader keeps the last line.
  The summary now states what passed, what is not saved, and the one command
  that closes the gap. `serve`/`cli` keep the plain summary; the GitHub-star
  hint is suppressed in the no-saving state.

- **`doctor --strict` exits 2 when the install is healthy but saving nothing.**
  Opt-in, because plain `doctor` already has a contract (exit 1 = a server is
  broken) and `mcptoon doctor && deploy` is a real pattern. Exit 2 rather than 1
  keeps the two failures apart, since the fixes differ (inspect a server vs run
  `sync --takeover`). `--json` gained `saving` and `savings_gap`, because `ok`
  cannot express this state: every server can answer while the saving is zero.

- **`discover` reads Claude Code's `.claude.json`.** `sync` had always written to
  it, so this was a one-way door: measured on this machine, Claude Code held 19
  servers and Claude Desktop 15, while `mcptoon import` reported "Found 13". The
  four that lived only in `.claude.json` were invisible. Adds
  `_scan_claude_code` (global + project-scoped, namespaced so a project entry
  cannot shadow a global one), registers it in `auto_discover` and as
  `import --from claude-code`, and accepts both `type: http` (Claude Code's
  spelling) and bare `{"url": ...}` rows, which used to fall through to the stdio
  branch and vanish.

- **`quickstart --yes` actually works.** It was in the accepted flag set but the
  takeover offer never read it, so a scripted install printed a warning it could
  not act on.

- **Six paths that failed and exited 0**, found by an audit of `install` and
  `serve`:

  - `install --npm` / `--pip` failure exited 0. Reproduced: installing a
    nonexistent package printed the `VERIFY_FAILED` envelope and exited 0, while
    the by-name path has always exited 1 for the same shape.
  - A registry miss printed "No MCP server found" **with** a cross and exited 0;
    the `--search` path printed the same sentence **without** a cross and exited
    1.
  - `install --remove <missing>` swallowed `NOT_FOUND` and exited 0, while the
    standalone `remove` exits 1 for the identical state.
  - `--dry` was accepted on every install path but honoured only for `--pack`,
    so `install x --npm p --dry` really installed while the user believed they
    were previewing. It now refuses loudly (exit 2) where it is not implemented.
  - `--install-autostart` registers a *foreground* serve, which never writes the
    pid file that `--status` and `--stop` read, so both reported "not running"
    while the process was listening — and exited 0. A new
    `_autostart_registered()` asks the OS instead.
  - `--uninstall-autostart` collapsed "nothing to remove" and "removal failed"
    into one sentence and exit 0 — a silently failed undo.

- **Recommendations that pointed at commands which could not deliver:**

  - The status-bar tag for `direct` said `direct→sync`; bare `mcptoon sync` does
    not write the gateway entry (`include_self` defaults off), so typing the tag
    verbatim left the machine saving nothing. Now `direct→sync --self`.
  - `recommend()` told a `direct` machine to run `sync --self` and promised
    "zero-config, saves now". `--self` mounts the gateway *alongside* the direct
    entries a `direct` machine has by definition, which the next `detect()` reads
    as `serve-alongside` — the state the same module calls "not saving yet". Now
    recommends `sync --takeover --yes`.
  - `sync --takeover` refused on a non-tty stdin and then exited 0 — precisely
    the caller `mode.py` sends there. Now exits 2.
  - `skills add` ended with "run `mcptoon skills sync`", which refuses the view
    folder it just wrote to. It now prints the source explicitly.
  - `skills sync` printed `⚠ {error}` for each failed action and exited 0, so a
    script read "published" while the skill was missing from that agent's folder.

- **`statusline` and `footer` now agree about the same machine.** On a
  `serve-alongside` machine the badge printed "not taken over … no saving" while
  the footer printed "CLI route · saves N/turn" — for the same reader. The footer
  has consulted `caller_can_shell()` since 2026-11-11 (a shell reader is already
  on the cheapest route; the "not saving" verdict is about the *other* hosts);
  the badge never did.

- **`restore` says what the undo actually did.** It ended with "Re-run `mcptoon
  quickstart`", which reads as a neutral state; it is the most expensive one.

- **The program's own surfaces recommend `quickstart --yes`**, not just the docs:
  `quickstart --help`, the `--dry` epilogue, the welcome screen's discovery row
  and `demo`'s next-steps block.

## [0.8.45] - 2026-12-06

### Fixed

- **Three numbers now carry their caliber, because each one was read wrong at least once.**
  All three were correct arithmetic and misleading presentation; measured on the 2026-12-06
  ledger of this machine (1,288 calls).

  - `mcptoon activity --summary` printed `150 slow (>3000 ms)` over a ledger where only 463
    rows carry a duration — the gateway's own tools record none — so the honest reading was
    150/463 (32%), not the 150/1,288 (12%) the line implied. It now prints `153 slow of 477
    timed (32%)`, plus `477 of 1292 calls timed (815 untimed, e.g. mcptoon's own tools)`.
    `activity_summary()` gained `timed_count` for this; every latency figure was always computed
    over the timed sample, only the label was missing.
  - `mcptoon usage` printed `Total calls: 1292` and, below it, `Success rate: 992/1000` — one
    lifetime number and one capped-window number with nothing saying so. It now prints
    `Success rate: 992/1000 (last 1,000 calls)` whenever the window is the smaller number, and
    stays bare under 1,000 calls where the two are equal.
  - the bare `mcptoon` banner said `省 31,911 tokens` while `status` said `48,607 → 3,303`
    (`saved 45,304`): two of our own screens, one fact, two numbers, because the banner quoted
    the slim-schema figure (full − `--slim`) and `status` the gateway figure (full − resident).
    Both are true of different installs. The banner now prefers the gateway figure when the
    gateway is wired (`91 个工具, 网关省 45,304 tokens`) and keeps the slim figure only before
    a gateway exists.
  - the README headline carried the same pair stale (`46,808→3,303`, skills
    `1,835,987→39`) while `footer-facts` measured `48,607` / `1,838,453` on the same catalog.
    Both READMEs now quote the measured figures (same caliber: tiktoken `cl100k_base`).

- **Two screens no longer give one error two different stories.** Both were follow-ups found by
  re-reading the surfaces the previous fix touched.

  - A timeout's advice and the client's own hint contradicted each other: `explain_error()`
    (used by `doctor`, `inspect`, `manifest`) said only "it is probably waiting for something —
    run it once by hand", while the client had just appended "if it is merely slow, raise the
    cap". A ComfyUI call that answered at 31,937 ms against a 30 s cap was the second story.
    The advice now names both, with `MCPTOON_CALL_TIMEOUT` as the lever, and deliberately does
    not quote a default deadline it cannot know when a per-server `timeout` is in force.
  - `mcptoon help "how do I ship a release"` answered with the global page and said nothing about
    the mismatch. It now prints `no command named '…' — showing the global page` on stderr and
    points at the three surfaces that do answer questions (`search`, `docs resolve`,
    `skills resolve`), then still prints the global page. Exit code is unchanged (0); a fourth
    router over the same catalog was deliberately not built.

- **`mcptoon status` repairs a lagging skill index instead of instructing you.** The row read
  `592 index entries` and, directly under it, `live catalog has 621 — index may be stale, run
  mcptoon skills index` — two numbers for one fact, plus homework for the reader. `status` now
  calls `ensure_index()` when the counts disagree and prints the repaired figure. That rebuild
  only fires when a skill actually changed under the index (`catalog_signature`), so a machine
  whose numbers agree never pays for it, and the status read path stays the cheap file read it
  was. Measured on this machine 2026-12-06: a deliberately truncated index (600 entries, bad
  signature) rebuilt to 621 inside `status`, and the caveat line disappeared.

- **A tool timeout now names the cap that killed it.** A ComfyUI tool answered at 31,937 ms
  against the 30 s default — one second short of working — and the ledger recorded a bare
  "server went silent", which reads like a dead server rather than a slow one. `RESPONSE_TIMEOUT`
  now ends with `— if it is merely slow, raise the cap: MCPTOON_CALL_TIMEOUT=120 (default 30s)`,
  but only when the deadline in force *is* that default and the env var is unset: a per-call or
  per-server `timeout` was chosen on purpose, so advising a wider one there would be advice the
  caller already declined — and "default 30s" would be a lie under a per-server `timeout: 120`.

## [0.8.44] - 2026-12-03

### Docs

- **DSH's missing MCP leg is now stated, with the recipe to add it.** DSH does not read an
  `mcpServers` JSON — its MCP servers are plugin rows in a profile's `cordis.patch.yml` —
  so `mcptoon sync --self` stops at the skill pointer for DSH, and that was only
  discoverable by reading `sync.py`. Both READMEs now say it under the per-host table and
  carry the exact `- insert:` block to paste into
  `$DSH_HOME/profiles/<profile>/cordis.patch.yml`, with the measured trade-off: 0.83 s per
  call on the shell leg versus 0.32 s on the MCP leg, for 3,303 tokens of resident tool
  schemas every turn. No adapter is added — the writer would have to splice text into a
  host-owned patch format that still ships as `0.1.5-rc.2`, and a malformed block makes DSH
  fail to load the profile. Revisit if that format ships stable. Reported in
  [#63](https://github.com/activeing123/mcptoon/issues/63), closed as not planned.

## [0.8.43] - 2026-12-02

### Fixed

- **A bare `call` argument is an error instead of a silent drop.** `mcptoon call`
  applied `key=value` pairs and discarded every other token without a word. An
  unquoted value containing spaces arrives as several argv items, so
  `requirements=有 空格 的 中文` applied `requirements=有` and threw away the rest:
  the tool then ran on truncated input and reported success. The parser now names
  the offending token and shows the quoting that works.
  `tests/test_call_bare_arg.py` pins both the message and the stronger property
  that a rejected call never reaches the server with a shortened argument set.
- **`--stdin` accepts a BOM-prefixed payload.** The reader decoded with plain
  `utf-8`, which keeps a Windows BOM as U+FEFF, so `json.loads` rejected the whole
  payload with "Unexpected UTF-8 BOM (decode using utf-8-sig)". On Windows both
  natural ways to produce a payload — `Out-File -Encoding utf8` and a plain
  PowerShell pipe — prepend one, which made `--stdin` unusable for the ordinary
  spelling of "give it a file". `utf-8-sig` strips a leading BOM and is
  byte-identical to `utf-8` when there is none, so a BOM-less payload cannot
  regress; both directions are pinned in `tests/test_stdin_bom.py`.
- **The `[mcptoon smart: ...]` notice no longer corrupts stdout.** It was appended
  to the rendered JSON body, which is right for the MCP bridge (the model has to
  learn its payload was cut) but turned CLI stdout into valid JSON followed by a
  sentence: `--json`, `| jq` and `json.loads` all failed with "Extra data: line 2
  column 1". The CLI now emits it on stderr; the MCP path is unchanged.
  `tests/test_smart_notice_stderr.py` pins both sides.
- **An MCP error is no longer swallowed when the server attaches structured
  content.** `_extract_content` returned `structuredContent` before checking
  `isError`, and a server is allowed to send both — openmotion does
  (`structuredContent.result.error`). The error object therefore came back as
  ordinary data and the CLI exited **0**, so `mcptoon call ... && next` ran `next`
  after a failure. `isError` is the authoritative signal and is now checked first,
  pinned by `tests/test_extract_content_iserror.py`.

### Changed

- **`--auto` says which server it chose when a tool name is ambiguous.** A tool
  present on several servers used to resolve to the most recently used one with no
  output at all — `generate_image` exists on both `blender-mcp` and `comfy-mcp` —
  which made a wrong-server result read as a wrong-tool result. The note goes to
  stderr and names every candidate, so `--json` consumers keep a clean stream.
  A tool that only one server exposes prints nothing.

## [0.8.42] - 2026-12-01

### Fixed

- **Argument inspection now walks nested arguments.** `_scan_arguments()` read
  top-level keys only, so the same destructive statement one level down —
  `{"params": {"sql": "DROP TABLE t"}}` — walked past the content scan, and a
  nested `{"opts": {"force": true}}` did too. The walk now covers nested dicts and
  lists, carries a `seen` set so a self-referencing payload cannot loop, and stays
  narrow (a nested `SELECT 1` or `force: false` still passes). External report
  2026-11-08, the residual left after the 0.8.35 fix. Six tests in
  `tests/test_router.py` pin it.

### Changed

- **Both READMEs lead with the shared-catalog claim.** The headline is now
  "All agents share one set of skills and MCP! And built-in compression: MCP tool
  schemas 46,808→3,303 tokens, skill catalog 1,835,987→39 tokens." instead of "One Place for All Your
  Agents' MCP Tools and Skills."

## [0.8.41] - 2026-11-26

### Added

- **The injection/credential screen finally has an off switch, and it reaches the
  MCP path.** `mcptoon config set guard off` — or `MCPTOON_NO_GUARD=1` /
  `MCPTOON_GUARD=off` for a single process — turns `_check_poisoning` and
  `_check_credential_leak` off everywhere: `mcptoon call`, the serve/gateway tool
  result path, and the skill-prompt scan in `prompts/get`. Until now the only
  escape hatch was `mcptoon call --raw`, a flag the MCP/serve path cannot pass at
  all, so a gateway user had no way to disable a heuristic that does produce false
  positives (ordinary technical prose like "you are a ...", release notes quoting a
  `curl` repro, any issue text that happens to contain an indicator) — and a block
  replaces the whole result, so the data is simply gone. Reported as #60. The
  switch fails closed: a missing or unrecognized value keeps the screen **on**, and
  both `TOOL_POISONING` and `CREDENTIAL_LEAK` now name the way out instead of a flag
  the current path never sees. `tests/test_guard_switch.py` pins the setting, both
  env vars and their precedence, the rejected typo, the serve prompt path, and that
  the default is still on.

## [0.8.40] - 2026-11-13

### Fixed

- **An alias is no longer a hole in the flag-ownership check.** `mcptoon list
  --verbose` exited 2, while `mcptoon servers --verbose` — the same command under its
  short form — printed the server list and exited **0**, dropping the flag in silence.
  `COMMAND_FLAGS` is keyed by canonical name and the check looked the raw token up, so
  all four aliases (`servers`, `tools`, `qs`, `brief`) were unmigrated by accident; the
  "did you mean" hint was empty for them too. The alias now resolves to its canonical
  command first, and `tests/test_typo_and_flag_validation.py` pins both the rejection
  and the hint, plus a guard that every alias points at a registered command.

- **A keyword after a garbage word no longer routes.** The natural-language router
  matched its keyword list against the whole line, so any unknown first token followed
  by a keyword ran a command and exited **0**: `mcptoon whatever health` ran the health
  check, `mcptoon garbage tools` ran manifest, `mcptoon asdf search` ran search. This is
  the same defect class as `mcptoon lst list` (fixed in 0.8.38) one token further out —
  the guard rejected a *near-command* first word, but said nothing about an arbitrary
  one. Keywords are now matched against the **first token only**, which is the whole
  input for the phrase this feature exists for (`mcptoon 有什么工具`) because CJK does not
  space its words. A non-ASCII first token still matches the whole line, so a CJK user
  who does space them (`mcptoon 列出 服务器`) keeps working. Found 2026-11-13 while
  closing #41; all five garbage-prefix shapes now exit 1 with a did-you-mean hint, and
  the eight CJK phrases that motivated the router still route.

### Changed

- **Flag ownership now covers the remaining commands whose flags can be enumerated**
  (issue #41, fifth batch). Measured 2026-11-13 on 0.8.39 by running every unregistered
  command with `--roots` — a real flag that only `bench` owns, so the pre-pass tolerates
  it everywhere and whatever the command does with it is its own answer: `usage`,
  `stats`, `status`, `credit`, `savings`, `report`, `mode`, `init`, `quickstart`, `off`,
  `restore`, `uninstall`, `update`, `upgrade`, `import`, `select`, `bench`,
  `footer-facts`, `demo` and `demo-server` all printed their normal output and exited
  **0**. `doctor` and `health` were worse than silent — they exited 1 for an unrelated
  reason (a failing check, a dead server), so a caller saw a failure and never learned
  the flag was the problem. The registry now covers **46 commands**.

  Four commands stay out on purpose, and the reason is a working invocation that a set
  here would reject: `add` (everything after `--stdio`/`--http` belongs to the child
  command — `add foo --stdio node server.js --port 3000`), `exec` (the code positional
  may itself be a flag — `exec bash --version` — and it already rejects unknown options
  itself, exit 1), `config` (`config set <key> <value>`, where a value may start with
  `--`), and the delegated families `auth`/`bake`/`openapi`/`graphql`, whose sub-modules
  own their tails.

## [0.8.39] - 2026-11-12

### Changed

- **Flag ownership now also covers the action-first commands** — `plugin`, `kb`,
  `session`, `resources`, `prompts`, `complete` (issue #41, final batch). Their flags
  follow a subcommand (`mcptoon plugin install <dir> --force`), so each set is the
  union over the actions, read from `_cmd_plugin_*` and the command's own module
  (`kb.py`, `session_log.py`, `mcp_extras.py`). A flag standing where the action
  belongs is still the command's own error, which says more than ours would
  (`Unknown plugin subcommand: --force. Available: scan | install | list | remove`).
  The registry now covers **20 commands**; `auth`, `bake`, `openapi` and `graphql`
  stay out because the pre-pass hands them the rest of the line verbatim and their
  flags belong to a sub-module.
- **Flag ownership now covers `call`, `install`, `activity`, `sync`, `serve`,
  `skills` and `retrieve`** (issue #41, second batch). Each set was read from the
  source that parses it — the handler in `cli.py`, or the command's own module
  (`skills.py`, `serve.py`) — and cross-checked against the invocations the shipped
  docs show. `auth`/`bake`/`openapi`/`graphql` stay out on purpose: the pre-pass
  hands them the rest of the line verbatim, so their flags belong to a sub-module and
  cannot be enumerated here. Two consequences of the wider set: `--help` now always
  passes (ten commands carry their own help page, where it is not consumed by the
  pre-pass and stays in the argument list), and a new test sweeps the docs and fails
  if a registered command would reject a flag those docs promise — so the table can
  keep growing one command at a time without documenting a rejected invocation. The
  error's "did you mean" hint prints names now, not a Python list repr.
- **`--format` now says who owns it, and validates its value.** It is `manifest`'s
  export selector (`openai|openapi|mcp|json|human`), but the global pre-pass consumes
  it for every command — it has to, because `mcptoon --format mcp manifest` puts the
  flag before the command. Measured on 0.8.38: `list --format json`,
  `list --format toon` and `list --format bogus` all printed the *same*
  940-character human list and exited 0 (`fmt` is set by `--json`/`--toon`/`--slim`,
  never by `--format`). A command with no export now exits 2 and points at the flags
  that do set the format, and `manifest --format mpc` (a typo) exits 1 with the
  allowed list instead of silently dumping JSON — which is what `export_manifest`'s
  documented fallback used to produce. `manifest`/`tools` keep working, in either
  position.
- **A flag a command does not own is now a usage error.** `mcptoon list --verbose`
  printed the human server list and exited **0**: `--verbose` is a real flag, just
  `manifest`'s, so the global pre-pass tolerated it and `list` silently dropped it —
  a correctly spelled wrong flag was *quieter* than the typo `list --verbos`
  (exit 2). `list`, `inspect`, `search` and `manifest` now declare the flags they own
  explicitly and reject anything else with exit 2, naming the command that does own
  the flag (`'--verbose' is an option of: manifest`). A command joins that registry
  only once its flags are enumerated by hand — never inferred from a handler's
  docstring, which would reject flags the code supports but the prose omits. Every
  other command keeps the previous behaviour until its turn (issue #41).
  `MCPTOON_STRICT_FLAGS=0` still downgrades this and the unknown-option error to a
  warning.

### Fixed

- **`--yaml` is no longer accepted.** It was registered as a pass-through for a
  per-command YAML renderer that was never written: `ArgParserFactory` declared the
  flag, no code read the parsed attribute, and `output.render` has no yaml branch —
  so `mcptoon list --yaml` printed human text and exited **0** while `list --json`
  printed data, and `mcptoon --help` never mentioned the flag at all (found
  2026-11-12 while auditing the option-ownership surface, #49). It is now an unknown
  option — exit 2 — in either position, and the factory baseline no longer offers it.
  YAML output will come back per command, with a renderer and tests, when that topic
  is taken up.

## [0.8.38] - 2026-11-12

### Fixed

- **A flag in the command position is a usage error, not another command.**
  Command-scoped flags (`--verbose`, `--sort`, `--top`, `--langs`, ...) are known
  to the global pre-pass but owned by the command that defines them, so the
  pre-pass appended them to `cmd_args` and the first one became the command name.
  The unknown-command path then handed the whole line to the natural-language
  router, whose keyword list contains bare command names, so
  `mcptoon --verbose list` silently ran `manifest` and exited **0** (found
  2026-11-12 while auditing #41). It now exits 2 with
  `'--verbose' is an option, not a command`; `-h`/`--help` stay exempt.
- **A mistyped first word is no longer keyword-routed when arguments follow.**
  The near-command guard in the natural-language router applied only to a lone
  word, so `mcptoon lst list` was taken for a phrase, keyword-matched "list" and
  ran `manifest` with exit 0. A near-command first word is now an unknown command
  however many words follow it.

## [0.8.37] - 2026-11-12

### Added

- **Per-command `ArgParserFactory`.** A new
  `src/mcptoon/arg_parser_factory.py` module wraps `argparse.ArgumentParser`
  with `allow_abbrev=False` and `add_help=False`, exposing a shared baseline of
  output flags (`--json`, `--toon`, `--slim`, `--compact`, `--mcptoon`,
  `--yaml`, `--format`, `--head`, `--max-chars`, `--full`, `--transport`,
  `--stdin`, `--fallback-json`). `parse_cmd_args` uses `parse_known_args` so
  positionals and opaque tails pass through to the command handler without
  aborting; strict unknown-flag enforcement stays with the global pre-pass in
  `cli.py`.
- `doctor` subcommand migrated to the new parser. `_cmd_doctor` now takes
  `json_mode=False` instead of the old `fmt`/`--json in rest` heuristic. The
  dispatch is keyed on the resolved command and reads `--json` from the
  factory's namespace, so a `--json` on either side of `doctor` still produces
  JSON, while an argument *value* that happens to read `doctor` on another
  command can no longer reach this branch. The global pre-pass still validates
  every other flag and value, so strict-mode behavior is unchanged.

  Contributed by @examosa (#44); landed with the two review items applied (#46).

## [0.8.36] - 2026-11-11

### Added

- **DSH is a supported host.** `mcptoon sync --self` now writes the skill pointer
  into `$DSH_HOME/AGENTS.md`. The contract was already there — the shell-capability
  table reads `DSH_SHELL` (verified set to `1` inside a real DSH session), and the
  pointer block was written with it in mind ("Codex (and DSH) mount no MCP, so the
  handshake `instructions` channel never reaches them") — but there was no row in
  `sync._AGENT_SPECS`, so a DSH user got no pointer, no `sync --self` and no
  takeover, and had to hand-write the catalog line into their own instruction file.
  The path follows `DSH_HOME` rather than a vendor constant, because DSH is
  relocatable and one machine can run several instances with different homes
  (measured: port 18085 → `~\.dsh\home`, port 18090 → its own); `~/.dsh` is the
  fallback. `mcptoon sync --dry` now scans 13 hosts and names DSH.
- **CLI discovery is counted.** `manifest`, `inspect`, `search` and `select` now
  record a usage line under the reserved `mcptoon` server, the way the gateway's
  own tools already did. Nothing counted them before, so on a CLI machine — the leg
  whose design leans entirely on the model *asking* for the catalog instead of
  receiving it — `mcptoon usage --json` reported `native_calls: 0` on a machine with
  522 routed calls, and there was no way to tell "nobody asked" from "nobody
  counted the asking". `mcptoon activity` now shows `mcptoon:manifest` beside the
  routed calls.

### Changed

- **The per-turn footer describes the reader, not the machine.** On a machine whose
  gateway is wired into *other* hosts while their direct entries remain
  (`serve-alongside`), a reader that can run a shell was told `未接管·未省` on every
  turn — a statement about four other applications, printed at an agent that was
  already on the cheapest route there is (no MCP mounted, zero resident). Measured
  on the machine this was found on: 16 days installed, 527 routed CLI calls,
  `resident_avoided` still 0, and the headline never named the reader's own cost. A
  reader whose environment identifies it as shell-capable (`DSH_SHELL`,
  `CLAUDECODE`, `CODEX_HOME`, `CURSOR_TRACE_ID`) now gets its own figures —
  `CLI 路线 · 0 常驻 · 省 655,518/轮 · 539 次` — while an unidentified or GUI reader
  keeps the machine-global verdict, which is the true one for it. Unknown is
  deliberately not treated as "shell-capable": guessing would print a CLI credit to
  a host whose real cost is a serve figure. The `/轮` suffix was added after the
  bare `省 655,518` read as a running total; the cumulative figure is a different
  caliber (`mcptoon report` measures it as a lower bound on the *serve* caliber and
  says so).
- **The not-saving nudge names the subject.** It used to read `现在还没省:跑
  mcptoon sync --takeover`, which is read as a claim about whoever is reading it —
  how a CLI-leg session got told it was saving nothing. It now says `另有宿主仍直连
  32 条,每次照旧直接加载`, so the entries are attributed to the hosts that hold
  them.

### Fixed

- **Nothing said what to do when nothing is being saved.** The tools line reported
  `未省`, which is a status; a status does not tell a reader what to type. When the
  mode is `direct` or `serve-alongside`, the footer now carries one pasteable
  command (`mcptoon sync --takeover` or `mcptoon quickstart`), throttled to at most
  once per 24 hours and five times in total so it reads as a nudge rather than
  nagging. `--json` stays read-only and does not spend the allowance, so a script
  polling the figures cannot burn a human's.
- **The test suite no longer writes into a developer's real DSH home.** Adding the
  DSH row made `sync` write pointers through `$DSH_HOME`, and `tests/conftest.py`
  isolated `HOME`, `%APPDATA%` and `XDG_CONFIG_HOME` but not that variable — so a
  suite run appended the skill-pointer block to the live
  `$DSH_HOME/AGENTS.md` (measured 1628 → 2368 bytes), i.e. the agent instructions of
  whoever ran pytest. `conftest.py` now points `DSH_HOME` at a temp path and clears
  the agent marker variables (`DSH_SHELL`, `CLAUDECODE`, `CODEX_HOME`, ...) for the
  session, so which agent launched pytest can no longer change what the suite
  asserts. Verified: the file's SHA-1 is unchanged across a full run.

## [0.8.35] - 2026-11-08

### Fixed

- **A `readOnlyHint: true` annotation no longer switches off the argument
  screen.** Reported by a third party (2026-11-06) against 0.8.34 and
  reproducible with no server attached: `_check_dangerous` resolved
  `readOnlyHint` first and returned before step 4b, so a tool whose name dodges
  the pattern list ran with nothing inspecting what it was passed —
  `{"sql": "DROP TABLE customers"}` and `{"cmd": "rm -rf /"}` both returned
  `None` while the identical arguments without the annotation were refused. The
  annotation exists to clear a *name* false positive (`clear_cache`), and
  annotations are server-supplied metadata, so treating it as "skip everything"
  let a sloppy or hostile server opt its own shell/SQL tool out of the guard
  silently. The argument scan now runs in the read-only branch too; only the name
  check is skipped there. The defect shipped in 0.8.27 together with the
  annotations fix and is present through 0.8.34.

## [0.8.34] - 2026-10-30

### Fixed

- **A server that has already exited is reported as `PROCESS_DIED`, not as
  `RESPONSE_TIMEOUT`.** Found by the 0.8.33 numtide packaging PR failing on that
  project's aarch64 builder while every x86_64 run passed: `_stdio_request` waits
  on a queue that is resolved either by the pump thread delivering its EOF
  sentinel (→ `PROCESS_DIED`) or by the deadline (→ `RESPONSE_TIMEOUT`), and on a
  loaded machine the deadline wins that race. The timeout branch never asked
  whether the process was still alive, so a server that had exited was reported
  as merely silent — the reader then goes looking for a slow server instead of a
  dead one. It now checks `poll()` before deciding, which is the direct signal and
  does not depend on the pump being scheduled; a server that is genuinely slow is
  still alive, so it still reports `RESPONSE_TIMEOUT`. The regression test forces
  the ordering (the child keeps stdout open, so no EOF ever arrives) and fails
  with the original `RESPONSE_TIMEOUT != PROCESS_DIED` on the previous code.
- **The self-heal path also printed an unlabelled skill count (issue #40).** The
  0.8.33 fix corrected the quickstart copy and missed the second call site in the
  same file — the one that runs on every command. Two places print "Skill catalog
  indexed"; the tests covering them asserted only the shared prefix, so nothing
  could tell them apart and `mcptoon list` still said `N skill(s) routable`. Both
  now say `N entry/entries routable`, and the presence test pins the caliber
  rather than the prefix so the two sites cannot drift again.

### Docs

- **The channel ledger tracked a winget obligation against a PR that had been
  closed for eight days.** `AGENTS.md` named `#443014` (0.8.3) as the open
  submission; verified against the live API, `#443014` and `#450462` (0.8.17) were
  closed unmerged on 2026-10-21 and `#457898` (0.8.25) on 2026-10-24, leaving
  `#460772` (0.8.27) as the only one open. `release_sync.py` reads the live number
  and was always right, which is exactly why nothing caught the prose drifting.

## [0.8.33] - 2026-10-29

### Fixed

- **The installed-server registry now follows `--dir`, `MCPTOON_HOME` and XDG
  (issue #25, re-raised by @examosa).** `mcptoon install` recorded the servers it
  had installed in `~/.mcp-cli/pro_installed.json`, a path resolved from a
  module-level constant — so it ignored all three. Everything else in the state
  dir moved where the user asked and this one file did not, which meant a
  `--dir X` run wrote half its state inside X and half into `$HOME`. It is now
  resolved the way the rest of `config.py` resolves paths: `MCPTOON_INSTALLED_FILE`
  wins when set; an existing legacy `~/.mcp-cli/pro_installed.json` is kept,
  never orphaned, so nobody's installed servers look uninstalled after upgrading;
  the default is `STATE_DIR/pro_installed.json`, beside `handlers/` and
  `toggles.json`. `installer` no longer caches the path at import time — a
  constant cannot follow `--dir`, which is parsed after import — and `uninstall`
  reports the same path it cleans. 6 new tests run each case in a fresh
  interpreter under a fabricated `$HOME`, the only honest way to observe
  import-time path resolution.
- **Every skill count now names what it counted (issue #40).** Four surfaces
  answered "how many skills?" with four different numbers and none said which
  set it had measured, so each one looked wrong while every surface was
  internally consistent: 453 (top-level `skills/<name>/` dirs), 467 (index
  entries minus alias cards), 483 (every `SKILL.md` under the source,
  recursively — 30 of them nested), 486 (distinct `SKILL.md` across the four
  agent view roots, the footer's number). The fix labels the caliber instead of
  collapsing the numbers: `skills doctor` prints a `calibers:` line reconciling
  all four, and its header says `skill dirs` rather than a bare `skills`;
  `status` says `index entries (recursive, deduped, N aliases)`; `skills index`
  says `indexed N entries (M alias cards, K skills)`; quickstart says
  `indexed N entries routable`. `count_calibers()` reads the footer's own
  sidecar for the view count rather than walking the roots again — a hand-rolled
  walk reported 958 against the footer's 486 here, because two of the four roots
  are whole-directory links to the source. A count it cannot take is omitted,
  never reported as `0`. Reported by @activeing123.

### Docs

- **The wheel-size claim was six releases stale.** Every surface that stated it
  said `534KB`, which was accurate for 0.8.26 (547,084 B on PyPI) and had not
  been re-measured since; 0.8.32 ships 574,555 B, so the honest figure was
  ~561KB. Corrected on all nine surfaces plus the repository description, and
  `534KB` moved into `RETIRED_KB` so the old value stays pinned as a known-past
  number rather than a wrong current one.

## [0.8.32] - 2026-10-28

### Fixed

- **`mcptoon install` now makes the server reachable (issue #36).** `install` answered
  `{"status": "installed", …}` and then the server was nowhere: it did not appear in
  `mcptoon list`, and `mcptoon call <server> <tool>` returned `UNKNOWN_SERVER`. The
  command only wrote a generated handler module into the state dir plus a record in
  `~/.mcp-cli/pro_installed.json`. Nothing ever imported that module — the package
  contains no loader — so `router._HANDLERS` stayed empty, and the **config**, the
  only store `list` and `call` read, was never touched. `install` now registers the
  server in the user's config (`transport: http` for URL installs, `stdio` with
  `command`/`args` otherwise), so the server shows up in `list` and is callable.
  `install --remove` takes the config entry back out and reports it as
  `config_removed`. Every property above has a regression test. Reported by @examosa,
  who traced it into `router.py` instead of only reporting the symptom.
- **`mcptoon call --destructive` works before the positionals (issue #37).**
  `mcptoon call --destructive <server> <tool>` fed the flag in as the *server name*
  and failed with `UNKNOWN_SERVER`, while the identical flag placed after the
  positionals worked. `--destructive` was the one call-level option not stripped
  before the positionals were read (`--envelope`, `--stdin`, `--input-responses`,
  `--request-state` and `--auto` already were). It is now stripped with the others,
  so option order no longer changes the outcome, and `call --destructive <server>`
  reports usage instead of reading the server name as the tool. `inspect` and `list`
  were never affected. Reported by @examosa, with a reproduction in both orders.

### Removed

- **The generated-handler subsystem.** With `install` registering into the config, the
  per-server handler modules were dead weight — written by `install` and `update`,
  imported by nobody. They are no longer generated, and `mcptoon install --remove`
  still deletes a file left by ≤ 0.8.31 so an upgraded machine does not keep stale
  modules. This removes a code-generation primitive instead of mitigating it: the
  0.8.29 hardening of those modules defended files that never executed. An install
  writes no Python to disk at all now.

## [0.8.31] - 2026-10-27

### Fixed

- **`mcptoon install` no longer writes into the installed package (issue #35).**
  Generated handler files were written to `<package>/handlers/` — a path that is
  writable only when mcptoon is installed into the user's own tree. On a Nix store
  path (the reporter's case: `PermissionError` on
  `site-packages/mcptoon/handlers`), a system-wide `pip install`, a distro package
  or a container image the directory is read-only, so every `mcptoon install`
  crashed before recording the server. Handlers now live under the user's state
  dir (`<state>/handlers`, overridable with `MCPTOON_HANDLERS_DIR`), which is
  always writable and is cleaned up by `mcptoon uninstall` like the rest of
  mcptoon's state. The reporter's exact failure mode is pinned by a regression
  test that makes the package's `handlers` path raise `PermissionError` and
  asserts install still succeeds.

## [0.8.30] - 2026-10-25

### Added

- **Zero-config demo on the empty-state card.** A machine with no MCP servers used
  to be told "next: `mcptoon quickstart`" — but quickstart discovers servers and
  there are none to find, a dead end. The first-run card now leads with
  `mcptoon demo` (it spins up its own 22-tool server and shows the before/after in
  ~10s, zero config), then offers quickstart as the discovery step.
- **`docs/real-world-benchmark.md`** — 7 real public MCP servers / 209 tools measured
  on a real machine: 640,606 → 905 tokens (−99.86%), reproducible with `mcptoon
  bench`. Answers the "the 99.2% is a synthetic 255-tool sample" objection; linked
  from both READMEs.

### Fixed

- **Commands no longer crash on a non-UTF-8 (GBK) console.** mcptoon prints glyphs
  (`✓ 🎉 ⚠ ❌ →`). On a default Chinese Windows console (cp936/GBK, Python's legacy
  mode), `status`, `doctor`, `footer-facts`, `quickstart`, `demo`, `sync` and `off`
  raised `UnicodeEncodeError: 'gbk' codec can't encode character` — a raw traceback
  and exit 1. A startup guard now reconfigures stdout/stderr: on a tty it keeps the
  console's encoding but adds `errors="replace"` (localized text stays readable);
  when piped or redirected it switches to UTF-8 with `errors="replace"`. Either way
  a glyph the codec lacks becomes a placeholder instead of a crash.
- **`mcptoon add --stdio` catches a command that can never launch.** A path the user
  wrote that does not exist (`add broken --stdio C:\no\such.exe`) used to print
  "Added server 'broken'" and exit 0; the breakage surfaced only on the next command
  as an opaque `[WinError 2]` that never named the file. It now hard-errors on a
  missing explicit path (with `--force` to override) and warns when a bare command
  name is not on PATH (still added — it may be installed later).
- **`serve --http <addr>` honours the address.** `serve --background --http :18099`
  silently kept the `:8080` shorthand and then failed "8080 is already in use",
  never mentioning the requested port. `--http` now takes a following address (or
  `--http=<addr>`); the bare `--http` shorthand is still `:8080`.

### Changed

- **README (en + zh): one line under the install command** noting the built-in
  "new version available" hint and `mcptoon upgrade`.

## [0.8.29] - 2026-10-25

### Added

- **`mcptoon upgrade` — update the installed CLI itself.** `mcptoon update` refreshes
  the *tool surface* captured from your servers; nothing told you when the mcptoon
  program on disk was behind. `upgrade` asks PyPI for the latest release, compares it
  with the installed version, and — after a confirmation — upgrades in place using the
  installer it detects (`uv` when the interpreter lives under a uv tool dir, else
  `pip`; `MCPTOON_UPGRADE_CMD` overrides). `upgrade --check` is the scriptable probe:
  exit 1 when a newer release exists, 0 when current, 2 when PyPI is unreachable, so a
  shell profile or CI job can surface it. `--yes` skips the prompt; `--json` is
  machine-readable. Zero dependencies — a single `urllib` GET and a hand-rolled
  version compare (no `packaging`). The footer picks it up too: `upgrade --check`
  records its result to a cache, and `footer-facts` appends a one-line "new version
  available" hint read straight from that cache — never the network — while a
  throttled, detached refresh keeps the cache current without ever blocking the turn.
- **`mcptoon serve --background` — a server that outlives the terminal.** The
  foreground server dies when the shell closes, which is why a one-off trial rarely
  becomes a daily install. `--background` detaches the HTTP server (pid + log under the
  mcptoon state dir) and refuses to start if the port is already taken; `serve --status`
  reports the live instance and its last log lines, `serve --stop` ends it. For
  auto-start, `serve --install-autostart` registers a logon entry (a per-user Windows
  Scheduled Task, or a `systemd --user` unit on POSIX) and `--uninstall-autostart`
  removes it — both explicit, opt-in and reversible.

### Security

- **`mcptoon serve --stop` could kill an unrelated process (fixed before release).**
  The background-instance bookkeeping trusted a bare pid and probed liveness with
  `os.kill(pid, 0)` — but on Windows that call is **not** a probe: it invokes
  `TerminateProcess` and ends the process, so even a `--status` liveness check could
  terminate an unrelated process whose pid had been recycled (observed during
  development: it took down an unrelated node process). `_pid_alive` now uses a
  query-only handle (`OpenProcess(PROCESS_QUERY_LIMITED_INFORMATION)` +
  `GetExitCodeProcess`) on Windows and the harmless `kill(pid, 0)` only on POSIX, and
  the pid file records the process **creation time** so `--stop` refuses to signal a
  pid whose identity no longer matches the one it spawned.
- **`mcptoon install` could write arbitrary code into a generated handler file.**
  `installer._generate_http_handler_file` and `_generate_handler_file` build a
  Python module that is later imported (`from router import register` at the top,
  `@register(...)`), but interpolated `server_name`, `url`, `transport`, `command`
  and each arg as *raw* f-string text inside `"..."` literals. A value like
  `install --url 'http://x/sse";import os;os.system("id");_="'` therefore produced
  a **syntactically valid** handler that ran the injected statement on import —
  verified: such a file compiles. These inputs routinely arrive from a pasted
  link, an issue, or an agent, so this was a code-execution primitive. Every one
  of them is now emitted as a `repr()`/`json.dumps()` literal (like `headers` and
  `SCHEMA` already were), so no value can escape its string. The docstring, which
  cannot be a repr, gets a sanitised display copy.

## [0.8.28] - 2026-10-25

### Fixed

- **The savings headline no longer credits mcptoon for a saving it is not
  delivering.** Delivery mode had one "gateway is wired" state, `serve`, and
  every surface quoted it as "saves 99%". But a gateway can be registered in one
  agent while *other* host configs still list the upstream servers mcptoon
  manages — so those hosts keep loading every full schema natively and the
  machine is actually loading *catalog + gateway* (measured here: 640,787 + 3,303
  tokens/turn, i.e. ~0.5% MORE than before install) while the footer, statusline,
  `status`, `credit`, `report`, `savings` and `bench` all reported "省 99%" /
  "≈省 2B · 3,119 次". That is the credit pointing the wrong way: the user is told
  they are saving when they are paying a little extra.

  `mode.detect()` now returns a fifth state, `serve-alongside`, when the gateway
  is registered **and** `sync.takeover_plan()` finds direct server entries it
  would remove (`alongside` / `direct_entries` travel with the mode). Every
  surface branches on it and says the honest thing instead — "wired but not taken
  over, saving nothing yet" — with the one fix, `mcptoon sync --takeover`, and
  the statusline tag `serve→takeover`. `mode recommend` and the JSON `one_action`
  carry the same command. `takeover_plan()` is read-only and ~1.7 ms, and
  `detect()` swallows any failure back to plain `serve`, so a broken config can
  never turn this into a crash.

- **The first-run card (`welcome`) never checked the delivery mode.** It showed
  "上下文本钱 640,787 → 3,303（省 99%）" on a `direct` machine (installed, not
  wired) that saves nothing, and would have shown the same on the new
  `serve-alongside` state. `welcome.render()` now takes the mode from
  `footer.current_mode()` and, on either not-yet-saving state, replaces the saving
  row with the truth ("full N tokens load · not wired/not taken over, no saving
  yet") plus a "First" row naming `mcptoon sync --self` / `--takeover`. A
  genuinely saving `serve`/`cli` machine keeps its saving row unchanged, and a
  bare `render()` with no mode argument (tests, older callers) still renders the
  plain row.

- **`serve --http` was single-threaded despite promising concurrency.**
  `_build_http_server` built a plain `http.server.HTTPServer`, which handles one
  request at a time, so a single slow upstream call blocked every other agent —
  a self-inflicted denial of service — even though `_run_http`'s own docstring
  says "Supports multiple concurrent agents". It now builds a
  `ThreadingHTTPServer` with `daemon_threads = True`.

- **`serve` never forced UTF-8 on its stdio pipes.** On Windows a piped stdout
  defaults to the ANSI code page (cp1252/cp936), so a response carrying a Chinese
  tool result raised `UnicodeEncodeError` inside `_send_response`'s try/except,
  was swallowed, and left the client waiting for a reply that never came. `run()`
  now reconfigures `sys.stdin`/`sys.stdout` to UTF-8 up front (the same guard the
  bundled demo bridge already had).

- **`serve`'s startup timeout was defeated by `shutdown(wait=True)`.** The
  parallel manifest fetch wrapped `ThreadPoolExecutor` in a `with` block and
  capped `as_completed(timeout=60)`; on timeout the `with` exit still waited for
  every hung worker (up to `MCPTOON_CALL_TIMEOUT`, 900s) while holding
  `_ensure_initialized`'s lock. It now cancels pending futures and shuts down
  with `wait=False`, so startup is actually bounded at 60s.

- **A reconnect could inject a spurious "server process exited" into a new
  request.** The stdio response pump signals every registered queue with a `None`
  sentinel on EOF. After `_reconnect_if_dead` spawned a new process, the *old*
  pump thread (still blocked on the dead pipe) could fire that sentinel into the
  shared queue dict and fail a brand-new in-flight request. Each spawn now owns a
  fresh per-generation queue dict, so a dead pump can only fail its own waiters.

- **An unreadable agent config was overwritten with no backup.** In
  `sync._write_json_safe`, if `path.read_text()` raised `OSError`, `old_text`
  became `None`, which skipped both the "refuse to overwrite an unparseable file"
  guard and the `.bak` write — then wrote over a config mcptoon never read,
  irreversibly. An unreadable existing file is now treated like an unparseable
  one: refuse and report.

- **`mcptoon sync --watch --dry` silently wrote configs.** The `--watch` branch
  in `_cmd_sync` returned into `watch.main()` before `sync` parsed `--dry`/
  `--self`/`--takeover`, and `watch.main` dropped them, so every watch cycle
  called `sync_to_all()` with no arguments (a real write). The flags are now
  threaded through `watch.main` → `watch()` → `sync_to_all(...)`.

- **`call --auto` ignored the per-tool output policy and lost the receipt's
  server/tool.** The explicit `call <server> <tool>` path rendered through
  `_effective_fmt()` and passed `server`/`tool`, but `--auto` did neither — so a
  `policy set <tool> raw` was honoured for one path and ignored for the other,
  and smart compression's retrieve handle lost its `server:tool` identity.
  `call_tool_auto` now returns the chosen server and `--auto` renders through the
  same policy path.

- **`mcptoon_health` counted an alive-but-empty server as failed.** The native
  health tool inferred failure from "absent from the tool index", which is also
  true of a healthy server that exposes zero tools — reintroducing a bug
  `serve._handle_health` had already fixed. It now uses the bridge's authoritative
  `fetch_errors` map.

- **Bad numeric/enum arguments exited 0.** `manifest --sort bogus`,
  `manifest --top xyz` and `health --timeout abc` printed an error but returned
  from the handler, so `mcptoon ... && next` ran `next`. All three now `exit 1`.

- **`--raw --full` silently truncated at 50,000 chars.** `--full` sets the
  effective limit to 0, so the normal truncation notice never fired and the user
  got a cut raw body with no warning. The raw hard cap is kept (an unbounded dump
  can wedge a terminal) but now announces the cut.

- **`plugin install --force` deleted the old version before copying the new
  one.** A copy failure then left no plugin at all while the registry still listed
  it installed. The upgrade now copies to a temp dir first and swaps, so a failed
  upgrade leaves the working install intact.

- **Two writers raced on a fixed temp filename.** `skills._save_version_ledger`
  and `bake._save_bakes` both wrote to a fixed `.tmp` sibling, so two concurrent
  runs could clobber each other's temp and `os.replace` could swap in a partial
  file (corrupting the shared skill version ledger). Both now use a unique
  pid+uuid temp name.

- **`installer._save_installed` could silently lose the whole installed-server
  registry.** It wrote `pro_installed.json` with a plain `open("w")` (truncate
  first), so a crash or disk-full mid-write left a truncated file that
  `_load_installed` reads back as `{}` — total, silent loss. It now writes to a
  unique temp file and `os.replace`s. Generated HTTP handler files are likewise
  written atomically.

- **`mcptoon_usage` (the MCP tool) measured tokens with `len(json)//4` while the
  CLI/footer use tiktoken.** On CJK or code-heavy schemas the two diverge, so an
  agent reading the tool's `savingsPct` saw a different number than `mcptoon
  stats` on the same machine — directly contradicting the tool's own docstring.
  It now uses the shared `usage.count_tokens` caliber, as does
  `schema_simplifier.compute_token_stats`.

- **Two more fixed-temp writers raced under concurrency.** `footer._save_token_totals`
  (runs after nearly every command) and `oauth.save_token` (a credential file)
  both used a fixed `.tmp` name; concurrent processes shared one scratch file, so
  one `os.replace` won and the loser raised `FileNotFoundError`, or an interleaved
  write left a torn cache/token. Both now use `tempfile.mkstemp`.

- **`discover` leaked an HTTP socket on every probe.** `_probe_endpoint` and
  `_probe_http_mcp` read the response but never closed it (every other urllib
  call in the repo uses `with ... as resp:`). They now close it too.

- **`_human_tokens` printed `1000M` instead of `1B`.** Values from 999,500,000 to
  999,999,999 rounded to a whole number of millions *before* the billion check, so
  they rendered as the unreadable "1000M". It now promotes to `1B`.

- **`demo` could label the winning format wrong on a token tie.** The best format
  was looked up through a value→name dict, which kept the last write on a tie. It
  is now a single `min()` over `(tokens, name)` pairs.

## [0.8.27] - 2026-10-23

### Fixed

- **`MCPTOON_CALL_TIMEOUT` now actually extends a call.** The gateway read the
  documented env var but used it only for its own worker-thread wait; the MCP
  client underneath kept its separate 30s default, so a call configured for 900s
  still died at 30s with `[RESPONSE_TIMEOUT] ... within 30s (server went silent)`
  while the upstream process kept running and its result was lost. `MCPClientPool`
  now takes a default per-request deadline and forwards it to every client it
  creates, and both construction sites in `serve.py` pass `_get_call_timeout()`.
  An explicit per-server `"timeout"` in `config.json` still wins, so the
  workaround in the report keeps working. Reported as #34.

- **`mcptoon_call` now answers in the shape it advertises.** Under the default
  compact exposure every upstream call is routed through `mcptoon_call`, which
  declares an `outputSchema` requiring `tool` and `server`. The escape hatch
  re-entered the direct-call path and returned that path's envelope verbatim, so
  when the upstream tool answered with its own `structuredContent` (e.g.
  `{"entities": [], "relations": []}` from a graph tool) the response did not
  match the schema the gateway itself published — and a strict client rejected
  every such call. The answer is now rebuilt as `{tool, server, result}`,
  including on a routed error, so the declared schema is always satisfied. A
  side effect of the #22 fix; reported as #33. Workaround until release:
  `mcptoon config set exposure full`.

- **The destructive-op guard now honours MCP `annotations` and inspects
  arguments.** `_check_dangerous` matched only the tool *name* against a
  substring list and never read the `annotations` object it exists to consume,
  so it was both too loose and too strict at once: a `truncate_table` tool that
  declared `destructiveHint: true` ran with no confirmation, a neutral
  `run_query` carrying `{"sql": "DROP TABLE customers"}` passed untouched, and a
  `clear_cache` annotated `readOnlyHint: true` was refused for containing
  `clear`. The screen now reads `readOnlyHint: true` first and lets it clear the
  name check, treats `destructiveHint: true` as dangerous regardless of the
  name, keeps the substring list as a fallback for the many servers that ship no
  annotations (now also catching `truncate`/`overwrite`/`execute`/`run_`), and
  inspects `sql`/`command`-style arguments for destructive statements. The
  gateway path passes the in-memory annotations straight in; the CLI path reads
  them from the tool cache (never spawning a server). Reported by an external
  tester on 0.8.26 with a minimal repro and the fix location.

## [0.8.26] - 2026-10-22

### Added

- **`mcptoon openapi list|call`** — drive any OpenAPI / Swagger REST API as if it
  were MCP tools. One command per operation, `name=value` params, a cached spec
  keyed by a caller-supplied `--cache-key` (traversal-safe), `--cache-ttl`, and
  `--base-url` to point the same spec at prod or staging. Reuses the shared safety
  gates (dangerous-op, poisoning, credential-leak) and usage tracking.
- **`mcptoon graphql list|call`** — the same shape for GraphQL endpoints:
  `list` enumerates queries/mutations, `call` runs one with `--fields "a b"`.
- **`mcptoon auth login|creds|status`** — OAuth for protected APIs. `login` runs
  the PKCE browser flow, `creds` the client-credentials grant, `status` reports
  token state (never the token). `--register URL` performs RFC 7591 Dynamic Client
  Registration so no `client-id` has to be pasted; `--client-name` sets the name the
  server records.
- **`mcptoon resources list|read`, `mcptoon prompts list|get`, `mcptoon complete`** —
  the MCP primitives beyond tools: read a server's resources, render its prompt
  templates, and ask it to complete an argument value
  (`<ref>:<arg>=<prefix>`, split on the first `=` after the arg name).
- **`mcptoon bake create|list|show|update|remove|install|run`** — save a connection
  under a short name and reuse it. **Literal secrets are rejected**; headers accept
  only `env:VAR` or `file:PATH` references, and `install` writes a launcher that
  carries only the bake *name*, never a URL or key.
- **`manifest --sort alpha|usage|recent`, `manifest --top N`, `--verbose`** — order
  the tool list by name / your own call frequency / recency, cap it to N tools per
  server, and optionally add descriptions.
- **`--transport auto|sse|streamable`** — process-wide preference for how HTTP MCP
  servers are negotiated (a per-server `http_transport` in config still wins).

### Changed

- **README restructured.** The hero is now three cards matching the three jobs a
  user actually has — save context (tools, skills **and docs**), configure every
  agent once (a **native CLI**: any shell-capable agent gets every feature; `sync`
  covers the GUI clients), and find the right tool among 17,000+ (`discover` picks
  up what is already installed, so nothing is reinstalled). The capability table is
  regrouped to match those three, and now names the API-passthrough, OAuth, MCP
  resource/prompt and `bake` features that earlier versions omitted.

### Fixed

- **Stale skill-catalog figures.** The READMEs and the two benchmark docs still
  quoted the 371-skill era (**926,232 tokens**, **501**-token lookup, **7.07**
  context windows). Measured on this machine with `tiktoken cl100k_base` over all
  six skill roots, de-duplicated by real path: **480 skills, 1,572,330 tokens,
  791-token lookup, 12.00 windows**. All surfaces now carry the current numbers and
  the caliber that produces them.
- **Stale wheel size.** Every surface said **363KB**; the LF-built wheel for this
  tree is **534KB** (547,133 bytes). Updated on all eight claim surfaces and the
  footprint guard now pins 534KB (`363KB` retired).

## [0.8.25] - 2026-10-21

### Added

- **`mcptoon exec <lang> "<code>"`** — run code so only its stdout enters the
  context. Every other command *brings data back*; this one runs a program and
  returns just what it prints, so a script that reads a 100 KB file costs the
  lines it outputs, not the file. It is a **context sandbox, not a security
  sandbox** — the child process has the machine's full filesystem and network
  access; the module docstring says so and must keep saying so.
- **`mcptoon kb index/fetch/search/list/stats/purge`** — search *inside*
  documents, not just which document to open. `docs` answers "which file"; `kb`
  answers "which passage". It chunks text into SQLite FTS5 with two indexes
  (porter for stemming, trigram for fragments) merged by Reciprocal Rank Fusion,
  so a hit that ranks well in *either* strategy surfaces near the top. Measured
  on a 94,980-byte README: the 3 relevant snippets, ~900 bytes, returned.
  Standard library only (`sqlite3`, FTS5 ships with CPython).
- **Flood guard for the gateway's search tools** — a per-agent sliding-window
  throttle so one agent firing a dozen individual searches is nudged toward a
  single batched call instead of a dozen round trips.
- **`mcptoon session` / `mcptoon_session`** — an honest event log of what routed
  through the gateway (tools run, failures, writes, git commands), handed back as
  a "here is where you were" summary **when asked**. This is **capture +
  on-demand recall**, not automatic restore: MCP has no pre-compact hook, so the
  gateway cannot inject into the host's context. Every summary carries that note
  (pinned by a test); an agent that never calls it gets no benefit.
- **`mcptoon credit`** — one command that names your delivery mode, the real
  saving, and the single next action (human line + `--json`). Prefer it over
  assembling an answer from `status`/`stats`/`footer-facts`.
- **Delivery mode is now named wherever a saving is claimed.** `quickstart` and
  `install` end by saying whether the machine is actually saving (a fresh install
  often stops at `direct` — installed, not wired — where nothing is saved), and
  `report` warns at the top of a `direct` machine that the figures below are what
  you *would* save.
- **One JSON contract across every surface.** `status`, `mode`, `statusline`,
  `report`, `savings`, `bench`, `usage`, `activity --summary`, `footer-facts`,
  `doctor` and `credit` now all emit `delivery_mode`, `cli_credit`, and
  `one_action` (+ `recommended`), so a script reads the mode and the fix instead
  of parsing prose. `doctor` keeps `recommended_action` as a back-compat alias.
- `statusline`'s `direct` tag is now `direct→sync` / `直连→sync` — the fix, not
  just a warning.

### Changed

- SKILL.md (1.4.3) documents `mcptoon credit` and states plainly that `direct`
  mode saves nothing, so an agent relaying savings names the mode first.

## [0.8.24] - 2026-10-20

Wiring the badge into a host, and the defects an adversarial pass over that code
found. Each fix was reproduced first and is pinned by a test.

### Added

- **`mcptoon statusline --install` / `--uninstall` / `--check` wires the badge into
  Claude Code.** The one-line badge existed since 0.8.22 but nothing put it where a
  user would see it, so "I installed mcptoon and cannot tell it is doing anything"
  stayed true. `--install` points `statusLine.command` in `~/.claude/settings.json`
  at `mcptoon statusline`; `--uninstall` removes exactly that entry; `--check`
  reports the state and exits non-zero when not wired, so `doctor` and scripts can
  gate on it. Idempotent, refuses to overwrite a different statusLine, and never
  touches any other key.
- **Every host tier now carries a "mcptoon is doing this" signal, not just the
  savings number.** A user who sees the gateway forward a call but never sees the
  saving has a tool they cannot justify keeping — the worry is not "I cannot see
  it", it is "I see it forwarding and cannot see it saving, so I will delete it".
  Three surfaces close that gap, one per host tier: (1) the **status-line badge**
  (Claude Code's status bar) already shows calls and tokens together; (2) the
  **pointer block** written into `AGENTS.md`-style files (Codex, Gemini CLI, Qwen
  Code, Zed, Crush, opencode, Claude Code) now also states that the saving is
  definition-side and tells the model to run `mcptoon statusline` for the live
  receipt — it used to talk about skills only; (3) the serve-leg **`instructions`**
  now asks the model for the per-turn `mcptoon statusline` presence receipt
  (calls, tokens saved, mode) whenever the turn routed an upstream call, alongside
  the unchanged savings report. All three follow `config.resolve_lang()`, so the
  text is Chinese on a Chinese machine and English otherwise — the same chain
  (explicit `lang` setting > `MCPTOON_LANG` > OS UI language > `LANG` > English)
  every other surface already uses. The pointer block's heading stays English on
  purpose: it is the anchor `_strip_skill_pointer` and the idempotency check key
  on, and the strip path recognises both language bodies, so switching language
  never leaves an un-strippable block behind (pinned byte-for-byte).
- **`uninstall` now says what you LOSE, not only what files vanish.** It deleted the
  whole cache directory — which holds `usage.json` and `activity.jsonl`, the running
  tally a user watched climb for weeks — while printing only a list of paths. The
  plan now ends with "You will lose: your savings history — N routed call(s) over D
  day(s) since <date>", and `--keep-history` clears the rebuildable schema cache but
  keeps the two history files, so the number survives the uninstall.
- **`mcptoon savings` — milestones a person can feel.** `report` answers "how much";
  this answers "was it worth keeping". It shows the token milestones crossed (1M …
  1B …), the same figure in human terms (≈ N novels / books / copies of the Bible),
  and the next milestone with the distance to go. Every number is derived from
  `footer._cumulative_estimate` — the same estimate the footer and report use, never
  a second drifting one — and labelled as the lower bound it is.
- **`mcptoon statusline --guide` wires the badge into every host, not just Claude
  Code.** Only Claude Code has a documented status-bar schema, so `--install` wires
  one host; `--guide` prints the exact one-liners for tmux (`status-right`), bash/zsh
  (`PS1`), fish, and the "run it in a side terminal" pattern for hosts with no status
  bar at all. Bilingual, and honest that the command is identical everywhere.
- **`doctor` now reports the status line.** It tested every server and config path
  but never asked whether the badge was actually visible — so a healthy-but-invisible
  install read as "all good". The new line says wired / not-wired / no-Claude-Code,
  teaches `statusline --install` when the host is present, and is informational only
  (never bumps the issue count or the exit code).
- **`welcome` and `quickstart` point at the badge.** Both explained the saving and
  pointed at `mcptoon status`; neither said how to keep it visible. The welcome card
  gained a "See it / 看得见" row (only when servers exist — nothing to watch
  otherwise), and the quickstart celebration gained a `statusline --install` line.
- **`sync --self --dry` names the roster it scanned.** It used to hide every
  `only_when_present` host that was absent, so a user could not tell "scanned 12,
  found 3" from "only knows about 3". The preview now ends with "Scanned N known
  host(s) — M found on this machine" and names the absent ones, so "not found" for a
  host the user DOES use is a signal to check a path.
- **`report` dates the lifetime total.** A count of 2,920 says nothing about how long
  the user has trusted the tool. `track_call` now stamps a `first_ts` on the first
  call (additive; legacy files fall back to the oldest windowed call), and the
  cumulative section prints "since <date> · N day(s) · ~M calls/day".
- **`scripts/cleanroom_check.sh` — prove the SHIPPED artifact works.** The existing
  cleanroom runs the lifecycle suite against a source install on 3.12 only. This
  script builds the real wheel, installs THAT into a clean container (no repo on
  `sys.path`), and runs a small smoke suite across every Python in `$PY_VERSIONS`
  (default 3.10 + 3.12) — catching wheel-packing drift and a 3.10 regression that an
  editable install on the dev's 3.12 cannot see.

### Fixed

- **`sync_claims.py` now owns the line- and module-count claims, not just test
  totals.** After a refactor added a module, the docs still said "31,410 lines … 45
  modules" while the tree was 31,979 / 46; the module count is compared exactly, and
  nothing auto-wrote either, so they only moved when someone hand-edited five files.
  The script now measures `src/mcptoon/**/*.py` with the guard's own ruler and writes
  both — numbers only, wording untouched (respects the README freeze).

- **`mcptoon statusline` no longer prints the savings footer to stderr.** It is
  machine-consumed (a host reads its stdout as the status line), so the footer was
  both a wasted catalog walk on every prompt and a corrupting extra stream. It
  joins `footer-facts`/`report` in the footer-silent set.
- **The status-line badge was hard-coded English.** On a machine configured for
  Chinese it still printed `tools / saved / calls`, the one surface a user stares
  at all day. It now follows `resolve_lang()`, and the 80-column guard measures
  display columns (a CJK glyph is two) rather than `len()`, so neither language
  overflows.
- **`mcptoon statusline` and `mcptoon footer-facts` no longer leak the first-run
  banner into their output.** On a fresh machine the 16-line welcome card (and, on
  the first command, the self-heal's "skill installed" lines) were printed to stdout
  ahead of the badge. A host renders stdout as the status line, so the bar came out
  as box-drawing; and `footer-facts` is the command `serve` tells the model to paste
  verbatim, so the banner went into the chat too. Both commands are now exempt from
  the welcome and self-heal, leaving `statusline` at one line and `footer-facts` at
  three.
- **`statusline --install` / `--uninstall` is now genuinely byte-reversible.** It
  re-serialised the whole file with `json.dumps`, so a 4-space file came back
  2-space, `["Bash"]` was exploded one-per-line, and a minified file was re-indented
  — the "we only added one key" promise was silently false. Removal now cuts the
  exact text span that was spliced in back out of the original bytes, so a round
  trip restores the file character for character across 2-space, 4-space, tab,
  minified, no-trailing-newline, CRLF, nested-same-key and CJK layouts. A file that
  existed as `{}` before we filled it is restored, not deleted.
- **A `settings.json` that is a directory is a clean error, not a traceback.**
- **The statusline messages follow the configured language.** They were English-only
  on a project where every other user-facing command is bilingual.
- **`statusline` and `footer-facts` no longer re-tokenize the whole catalog on every
  prompt.** Each call recomputed the full/slim token totals for every cached schema —
  ~440 ms on a 209-tool catalog, paid on every prompt because `statusline` renders
  each turn and `footer-facts` is meant to be run each turn. The totals are now
  memoised on a stat-only fingerprint (in memory and in a sidecar), so an unchanged
  catalog costs a stat walk. Measured: a warm `facts()` dropped from ~430 ms to
  ~22 ms. The sidecar never recreates the cache directory that `mcptoon uninstall`
  deletes.
- **`skills list --usage` no longer shows yesterday's date before 08:00.** The
  "last used" stamp was written with `datetime.now(timezone.utc)` while every other
  surface (`usage.py`, the `activity` summary) reads the local calendar day. On a
  UTC+8 machine that made the two disagree for the first eight hours of every day,
  so the column read as yesterday's date in the morning. It now uses the same local
  `datetime.now()` as the rest of the codebase.

## [0.8.23] - 2026-10-19

CLI papercuts and data-safety fixes reported on 2026-10-17, plus a presence channel so
a user who installed mcptoon and forgot can tell it is being used, by which agent, and
when. Each item was reproduced before fixing and pinned by a test. Held for the next
version per the one-release-per-topic rule.

### Added

- **`mcptoon search` prints a copyable `call` line for every hit.** It used to stop
  at `params: message:string*`, leaving the user to assemble the JSON arguments and
  to spot the `*` that marks a required one. Each result now ends with a
  ready-to-edit `→ mcptoon call <server> <tool> '{"required":"..."}'` built from the
  tool's required arguments. Human output only; `--json` stays pure data.
- **`mcptoon call` explains how to fix malformed JSON instead of only quoting the
  parser.** A bad argument object printed the raw `JSONDecodeError` and nothing else.
  It now follows with the correct invocation (required args filled in from the tool
  schema when available, else a generic skeleton) and the `mcptoon inspect` pointer.
- **`mcptoon completion <shell> --install` / `--uninstall`.** `completion` only
  printed a script and told the user to paste it into the right rc file. `--install`
  writes it into that file inside `# >>> mcptoon completion >>>` markers, idempotently
  (a re-run updates in place and reports "already installed"); `--uninstall` removes
  exactly that block and leaves the user's own lines untouched. Printing the script
  (no flag) is unchanged, so `eval "$(mcptoon completion bash)"` still works.
- **`mcptoon inspect <server> <tool>` prints a copyable `call` line.** It printed the
  schema and stopped; the reader still had to turn `required`/`properties` into an
  argument object. It now adds the ready-to-edit `→ mcptoon call …` line to stderr,
  so `inspect … > schema.json` and every machine format stay pure data.
- **`mcptoon select` prints a `call` line for its top pick**, next to the existing
  `Inspect one:` hint — same shape as `search`.
- **`mcptoon search --json` carries a `call_hint` field per hit**, so an agent driving
  the CLI reaches the call as data, not just a human reading a terminal. An extra key;
  existing consumers are unaffected.
- **`mcptoon completion … --install --dry` previews the write.** Prints the target rc
  file and the exact block that would be written, changes nothing.
- **`mcptoon call` warns about a missing required argument before it runs.** When the
  tool's schema is cached, `call echo add '{"a":1}'` now says
  `Warning: missing required argument(s) for add: b` and points at `inspect`, instead
  of surfacing a downstream `KeyError`/server validation text. Cache-only, so a `call`
  never spawns a server just to pre-check.
- **`mcptoon policy set` names the scope in plain words** — "every tool on 'server'
  (current and future)" for the `*` wildcard, "only 'server:tool'" otherwise.
- **`mcptoon toggle` prints the command that reverses it** ("Re-enable it: …" /
  "Disable it again: …"), so the undo is stated rather than remembered.
- **`mcptoon stats` / `mcptoon report` say `--head` does not apply** when it is given:
  both are aggregates (sums over all servers), so a cap cannot shrink them without
  making the totals lie. The note appears only when a cap was actually requested.
- **`mcptoon config get <near-miss>` suggests the closest key** ("did you mean:
  footer?"), using the same matcher as the command/option typo hints.
- **`mcptoon activity` — a readable ledger of what mcptoon actually did.** `usage`
  answers "how many, which servers" from a capped counter that cannot say *which
  agent* or *when*. Every routed call now also appends one line to `activity.jsonl`
  (time, host, `server:tool`, ok, tokens); `mcptoon activity` shows the last 20
  newest-first, `--summary` gives totals (today, last host, by host), `--json` is
  machine-readable, `--clear` wipes the ledger (the `usage` counters are separate
  and untouched). Append-only and capped at 2000 lines, so it never grows without
  bound.
- **Host identity — mcptoon records which agent is using it.** `serve` reads the
  client's self-reported name from the MCP `initialize` handshake and stores it, so
  the ledger and `status` say "Cursor" or "Claude Desktop" instead of only counting
  calls. A client that sends no name leaves the host unknown (null), never guessed.
- **`mcptoon status` shows a "Last used" row** — who last drove it, when, and how
  many calls today, with a pointer to `mcptoon activity`. On a machine nothing has
  routed through yet it says so plainly ("no routed calls yet"), which is itself the
  answer a fresh install needs. `status --json` carries the same fields
  (`activity_entries`, `activity_today`, `last_host`, `last_used_ts`,
  `presence_enabled`).
- **A one-line presence notice after a command that routed a call.** When a command
  actually used mcptoon, one short line goes to stderr: `▸ mcptoon routed 3 calls
  for Cursor this command — see \`mcptoon activity\``. It fires only when something
  was really routed, so `mcptoon status` stays silent, and it is stderr-only so
  `--json`/piped output stays pure data.
- **A `presence` setting (`on|brief|off`, default `on`), separate from `footer`.**
  `footer` is the token-savings broadcast; `presence` is the "you were just used"
  notice. Someone may want the usage notice without the big savings card, or the
  reverse — one switch for two questions forced all-or-nothing. `brief` keeps the
  notice but drops the host clause.
- **The gateway's own tools are now in the activity ledger.** `mcptoon_resolve_skills`,
  `mcptoon_manifest`, `mcptoon_inspect`, `mcptoon_call` and friends are answered
  in-bridge and never passed through the router, so `usage.track_call` never saw
  them: a session that only ever *distributed skills* left `activity` empty — the
  single most important "was I used" event was invisible. They are now recorded
  under the reserved server name `mcptoon`, so `activity` and `status` show them
  alongside upstream calls.
- **A one-per-session "distributed N skills" banner.** The first time
  `mcptoon_resolve_skills` actually surfaces skills in a session, the result carries
  one line — `▸ mcptoon distributed N skills for this task (see \`mcptoon activity\`)`
  — so the "mcptoon is handing your capabilities to the agent" moment is stated, not
  left for the user to infer. Gated on `presence` and on a non-empty shortlist; it
  never repeats within a session.
- **`mcptoon quickstart` names the agents it registered mcptoon into.** The install
  summary used to say only "your agents can now see mcptoon"; it now lists the hosts
  ("Cursor, Claude Desktop …") and points at `mcptoon activity` for watching it work.
- **`mcptoon doctor` teaches how to confirm it is working.** On a fully healthy run
  with the gateway wired in, it now adds one line — let an agent use a tool, then run
  `mcptoon activity` — so a clean bill of health also answers "how would I notice it
  doing anything?".
- **The activity ledger now records *which* skills were distributed.** A
  `mcptoon_resolve_skills` call used to record only that it ran; it now carries a
  `detail` line naming the skill slugs it handed out (`distributed: xiewen-shipin,
  duanju-juben`), and `mcptoon activity` prints it under the call. "Distributing your
  capabilities" is only legible if the ledger says *which* capabilities.
- **`mcptoon usage` shows a by-host breakdown, and `mcptoon activity --host <name>`
  filters to one agent.** `usage` could say which *servers* were used but never which
  *agent* used them, and the ledger's host column was only filterable by hand-editing
  JSON. Both now answer "was it Cursor or Claude just now?" on a multi-agent machine.
- **`status` and `doctor` warn when the gateway is wired in but silent.** A gateway
  registered in an agent that has recorded no call — ever, or for over a day — looks
  identical to one that is quietly working. Both surfaces now name that possibility
  in one soft warning line (never an error, never a changed exit code), so a broken
  wiring is not mistaken for a healthy idle install.
- **`mcptoon activity --export json|csv` dumps the whole ledger.** The on-screen
  view is a 20-line tail; an audit or a pasted bug report wants every line in a form
  a spreadsheet or `jq` can take. `--export csv` writes a header plus one row per
  call (chronological), `--export json` a `{count, ledger, entries}` envelope. Both
  honour `--host`. The ledger is a local file — export prints it, uploads nothing.
- **The activity ledger records *why* a failed call failed.** A red line used to say
  only that it was red; it now carries an `err` field (the error code, or
  `Type: message` for an exception) capped at 200 chars, and `mcptoon activity`
  prints it under the call. Full tracebacks are deliberately not stored — the ledger
  stays one line per call.
- **`mcptoon status` splits "calls recorded" into routed vs the gateway's own
  tools.** The single number conflated calls proxied to *upstream* tools with calls
  to mcptoon's own native tools (skill distribution, manifest, inspect). It now
  reads "N routed to tools, M via mcptoon's own tools", and `status --json` carries
  `calls_routed` / `calls_native` — two different things a user deciding whether
  mcptoon is doing anything cares to tell apart.
- **Each activity line records how long the call took, and slow calls are flagged.**
  The ledger gains an `ms` field (wall-clock, whole call as the caller experienced
  it); `mcptoon activity` prints it and marks anything over 3 s `SLOW`. A call that
  hung for eight seconds used to look identical to one that took ten milliseconds.
- **`mcptoon activity --follow` streams new calls live.** A `tail -f` for the
  ledger: it starts at the current end and prints each new routed call as it
  arrives (honours `--host`), so you can watch an agent drive mcptoon in real time.
  Ctrl-C to stop.
- **`mcptoon activity --summary` reports the retention cap and the ledger's size.**
  The ledger silently keeps only the newest 2000 calls; that roll-off was invisible.
  The summary now names the cap and the current file size, so a user treating it as
  an audit log knows what it actually keeps.
- **`mcptoon status` names the most recent failed call.** A separate question from
  "is it being used": when a call has failed, `status` shows the agent, the tool,
  when, and the short reason ("Last failure: Cursor fetch:boom at … (CALL_ERROR: …)").
  `status --json` carries the same as `last_fail`.
- **`mcptoon activity --since <today|1h|24h|7d|YYYY-MM-DD>` and `--failures`.**
  `--since` narrows the view (and `--export`) to a time window, applied before the
  `--head` cap so `--failures --head 20` means "the last 20 failures"; `--failures`
  shows only calls that failed. Both compose with `--host` and `--export`.
- **`mcptoon demo` now records a line in the activity ledger.** The demo drives a
  raw MCP client and bypassed the router, so it left the ledger empty — the one
  moment a brand-new user wants proof "it really is recording" was the one that
  recorded nothing. `mcptoon demo && mcptoon activity` now shows the demo's echo
  call (server name `demo`, clearly not a real upstream call).
- **`activity --summary` reports success rate and latency.** It now shows
  "Success: N/M (P%)" and "Latency: avg X ms · K slow (>3000 ms)", read off the
  same window (using the `ms` field added last round) — "was it reliable?" is no
  longer unanswerable from the tail view.
- **`mcptoon activity --top [N]` ranks by host and by tool.** "Which agent leans on
  me most, and which capability?" — a counting question the per-line tail cannot
  answer. Two bar tables, top N (default 10), honouring `--since` / `--host` /
  `--failures`; `--json` returns the counts.
- **`mcptoon config set activity_keep N` tunes the ledger cap.** The 2000-line cap
  was a fixed constant; a heavy user can now raise or lower it (validated
  whole-number range 50–100000, bad values fail loudly). The trimmer reads it live.
- **`mcptoon activity --clear --before <when>` prunes only old entries.** A plain
  `--clear` wiped everything; now you can drop calls older than `7d`/`24h`/a date
  while keeping recent history. A torn line is kept, never silently eaten.
- **`mcptoon activity` colours failed/slow lines on a real terminal.** Red for a
  failed call, red for a `SLOW` one — but only on a TTY; a pipe or `NO_COLOR` gets
  plain text, so a captured transcript stays clean. The signal was already in the
  text ("ERR"/"SLOW"); colour just makes it pop for a human watching `--follow`.
- **`status` and `activity --summary` report today's skill distributions.** The
  number of `mcptoon_resolve_skills` calls that actually handed over skills today —
  "did it give me a capability today?", distinct from a generic routed call.
  `status --json` carries `activity_today_skills`; summary carries `first_ts`
  ("how far back does this history go?").
- **`activity --tool <server:tool|tool>` and `--search <keyword>` filter the view.**
  `--tool` narrows to one tool (server:tool or a bare tool name); `--search` is a
  case-insensitive substring match over host/server/tool/detail/err — "when did
  that METHOD_NOT_FOUND happen?" no longer needs reading every line. Both compose
  with `--since` / `--host` / `--failures` / `--export` / `--top`.
- **`activity --export csv` now includes the `ms` column.** It was in the json
  export but missing from csv, so a spreadsheet dropped every call's duration.
- **`activity --summary` reports p50/p90 latency, not just the mean.** One 8s call
  among ninety 20ms calls barely moves the average yet is the one the user
  remembers; p50 says what a typical call costs, p90 what a bad one costs
  (nearest-rank, no interpolation — the honest reading for a small sample).
- **`mcptoon mode` — which delivery mode you are in, and which is cheapest.** A
  fresh install can sit in `direct` (installed, but the agent still loads every
  upstream schema) and save nothing, while `status` and `report` happily showed
  the definition-side "99%". `mode` names the three states side by side — `cli`
  (shell, zero resident, cheapest), `serve` (MCP gateway, small fixed per-turn
  cost) and `direct` (most expensive) — flags the one you are in, and states the
  honest headline: the big saving is definition-side (not loading every schema);
  result compression is a rounding error (0.1–0.5%). Read-only, cache-only.
- **`mcptoon statusline` — one savings badge, safe to run every prompt.** A
  single ≤80-column line (`🎉 mcptoon · 9 tools (99% less) · ≈1.9B saved · 2,903
  calls · cli`) for a status bar or a turn header, so an agent that never runs a
  mcptoon command still shows it is there. Reads only cached figures, never
  spawns a server. `--json` for hosts that prefer structured output.
- **`status` and `report` now name the current delivery mode.** `status` gained a
  `Mode` row and `report` a `⑥ Delivery mode` section, so the "99%" can no longer
  be read without seeing whether this machine is in a mode that realises it.

### Fixed

- **`mcptoon import <path>` accepts a bare file path.** `import` only ever read
  `--file`/`--from`, so a positional path was silently dropped: `import
  /nonexistent/x.json` scanned every client and exited 0 as if the file had been
  read. One positional is now the file; a conflicting/extra positional errors.
- **`mcptoon retrieve --list --json` returns structured store stats.** It printed
  human text regardless of format; scripts could not read count/bytes/ttl.
- **`mcptoon select --top` with a non-integer value fails loudly.** `--top abc`
  used to fall back silently to the default 3, so a scripted `--top $N` with a bad
  value looked like it worked.
- **`mcptoon policy clear` on a missing policy errors instead of faking a
  "Cleared" report.** It printed "Cleared: …" and exited 0 even when nothing was
  set, so `mcptoon policy clear s t && echo done` lied. A miss now exits 1.
- **`mcptoon policy list --json` returns the policy map as JSON.** It printed human
  text regardless of format; scripts could not read it.
- **A bare `mcptoon retrieve` exits 1.** It printed usage but exited 0, so
  `mcptoon retrieve && echo ok` reported success on a no-op. `retrieve --help`
  still exits 0.
- **A mistyped command that is close to a real one now errors instead of running
  the wrong command.** `mcptoon listt` matched "list" inside the word and ran
  `manifest`; `mcptoon healthh` matched "health" and ran the health check — both
  exit 0, so a typo'd command in CI reported success. It now fails with a
  did-you-mean hint (exit 1). Genuine natural-language phrases still route.
- **`--head` / `--max-chars` with a non-integer value fail loudly.** `--head abc`
  used to be swallowed (head_n stayed 0 = unlimited) and printed everything, so a
  scripted `--head $N` with a bad value looked like it worked.
- **`search` / `select` zero-match keep machine formats parseable.** A query with no
  hits printed human text + tips for every format, so `search q --json | jq` (and
  `select ... --json`) crashed on non-JSON. Machine formats now emit an empty
  structure; humans still get the tips.
- **`mcptoon select --head N` caps the number of top picks shown.** Only the json
  branch forwarded `--head` to the renderer; the human output printed every `--top`
  result regardless.
- **`mcptoon doctor --json` returns structured diagnostics.** It printed human text,
  so CI could not parse the result. JSON carries `checks` / `issues` / `ok` /
  `broken` and keeps the exit-code contract (1 on any issue).
- **`mcptoon config get/set/unset` trim surrounding whitespace on the key.**
  `config get " footer "` used to fail as an unknown key (get lowercased but never
  stripped; set never stripped).
- **`mcptoon remove a b` removes every named server.** It used to delete only the
  first and silently ignore the rest; now all are removed, and any missing name
  makes the call exit 1.
- **`mcptoon list` honours `--json` / `--head` / `--max-chars`.** `list` had no
  access to the global output flags, so `--json` printed human text and `--head`
  did nothing — a script could not get the server list as data.
- **`mcptoon manifest --head N` limits the number of servers shown.** It was ignored
  in the human/compact/toon paths (slim already capped tools via the renderer).
- **`mcptoon toggle --list --json` returns JSON.** It printed human text regardless.
- **`mcptoon search --head N` caps the result list in every output mode.** Only the
  json/toon renderers honoured it; slim/compact/human printed all 20 hits, so
  `search file --head 5` (documented "limit to 5 results") showed 20.
- **`mcptoon call --envelope` exits non-zero on a tool error.** The envelope result
  carries `isError: true`; that path printed it and exited 0 while the non-envelope
  path already exited 1.
- **`mcptoon toggle <server> <unknown-tool>` is refused.** It used to write a dead
  "disabled" entry and exit 0. The tool is checked against the cache when the server
  is cached (same offline-only rule as `policy set`).
- **`mcptoon call` refuses a JSON argument and `--stdin` together.** `--stdin`
  silently won, so `echo '{...A}' | mcptoon call s t '{...B}' --stdin` used A and
  dropped B with no warning. Passing both is now an error; either alone works.
- **`mcptoon policy set` rejects a non-existent server or tool.** `policy set zzz
  zzz raw` used to exit 0 and persist a dead rule that matched nothing. The server
  is checked against config, and the tool against the cache when one exists (an
  uncached server is accepted rather than forcing a slow fetch).
- **`mcptoon health` exits non-zero when a server is dead, in both output modes.**
  The JSON path already exited 1; the human-readable path printed "1 dead" and
  exited 0, so `mcptoon health && deploy` treated an unreachable server as healthy.
- **`mcptoon call` exits non-zero when the tool itself reports an error.** A tool
  that ran and returned `isError: true` (e.g. a missing required argument) printed
  its message and exited 0, so `mcptoon call ... && next` ran the next step on a
  failed tool. A tool-level failure is now exit 1; a payload that merely contains
  an `error` field (not the MCP error shape) is not misread as a failure.
- **`mcptoon add --header` refuses a header with no `:`.** `--header "Bearer abc"`
  used to be dropped silently — the server was written with no Authorization header
  and a cheerful "Added", so auth failed later with no clue why. It now errors and
  exits 1 before writing.
- **`mcptoon doctor` exits non-zero when it finds issues.** It printed "✗ … cannot
  start" and "N issue(s)" yet exited 0, so a CI health check read a broken machine
  as healthy. Warnings (`!`, e.g. an empty cache dir) are not issues and keep exit 0.
- **`mcptoon inspect <server>` (one argument) lists that server's tools.** Its own
  usage block advertised this "list all tools" form, but the code required two
  arguments and exited 1, so the documented path was dead. Now a single argument
  renders the server's tool list; an unreachable server still errors to stderr.
- **`mcptoon help <command>` shows that command's own page.** It used to ignore the
  argument and print the whole global page, so the two documented routes to a
  command's help (`help <cmd>` and `<cmd> --help`) disagreed. They now share one
  renderer and produce identical output; `help` with no argument stays the global page.
- **`mcptoon --version --json` prints structured JSON** (`version`, `python`,
  `platform`) for CI/scripts; the plain `--version` line is unchanged.
- **Errors and usage hints go to stderr, not stdout.** A bad argument, a missing
  server, an unknown policy/setting, or a usage block was printed to stdout, so
  `mcptoon x >out 2>err` mixed failures into `out` and left `err` empty — a script
  could not tell success text from a failure. These now go through `cli._err`
  (stderr) with a non-zero exit; legitimate empty *results* ("No servers
  configured", a zero-match search) stay on stdout because they are the answer, not
  an error. `config` with an unknown action now also exits 1 instead of falling
  through to 0.
- **`mcptoon config --help` shows config's own usage.** `config` was missing from
  the per-command handler map even though `_cmd_config` has a `Usage:` docstring, so
  `config --help` re-dumped the whole global page and never showed its
  get/set/unset/reset syntax.
- **`mcptoon add` no longer clobbers an existing server silently.** A re-run or a
  typo'd name used to replace a working server definition and print "Added". It now
  refuses with "already exists — use --force" (exit 1) unless `--force` is given.
- **Config writes are now atomic and keep a `.bak`.** `save_config` called
  `path.write_text(...)` directly, so a crash mid-write, a full disk, or a reader
  landing during the write could leave a truncated/empty `config.json` — the user's
  whole server list, which is not regenerable. It also overwrote a good file with no
  snapshot (the other half of the 2026-10-02 "whole list replaced, no `.bak`"
  incident). The write now goes through a unique temp file + `os.replace`, and the
  last good file is copied to `<config>.bak` once before the first overwrite.
  `set_setting` uses the same atomic write.
- **`mcptoon remove` (and `install --remove`) now drop the server's schema cache.**
  Removing a server from config left its per-server cache file on disk forever —
  `add demo; manifest; remove demo` still showed 1 file under `cache/schema_cache/`.
  `cache.clear_server_cache()` already existed and `uninstall` used it; the two
  `remove` doors simply never called it. Both now do.
- **`mcptoon usage --json` prints JSON, not human text.** `_cmd_usage` only routed
  `toon`/`mcptoon`/`compact` to the renderer, so `--json` fell through to the human
  branch and printed `Total calls: ...`. `json` is now routed too.
- **A typo'd command or flag suggests the nearest real one.** `mcptoon selec` and
  `mcptoon manifest --jsn` failed with only "unknown ...". Both error paths now use
  `cli._closest` (difflib) to add a `did you mean: select, serve?` line, while
  keeping the exit codes (1 for a command, 2 for a flag).

### Added

- **`mcptoon config unset <key>` and `mcptoon config reset`.** `config set` had no
  inverse — once you set `lang=en` there was no supported way back to `auto` short of
  hand-editing `~/.mcptoon/settings.json`. `unset` forgets one override (back to its
  default); `reset` forgets them all. Unknown keys fail loudly (exit 1), matching
  `config set`.
- **`status --json` reports `skills_live` and `skills_stale`.** The human view already
  warned "index may be stale" when the built index lagged the live catalog, but a
  script reading `--json` saw only the index count and trusted it. The JSON now
  carries the live count and a `skills_stale` boolean.

### Changed

- **Machine-readable `--json` payloads carry a schema version.** The five
  script-facing views (`footer-facts`, `status`, `stats`, `usage`, `bench`) now run
  their payload through `output.stamp_schema`, adding `schema_version` (bumped only
  on a breaking shape change) and `mcptoon_version`. A consumer can now tell when a
  field moved instead of silently mis-reading a rename.
- **`mcptoon <command> --help` is short again.** The first per-command-help fix
  printed the command's own usage *followed by the whole global reference*, so
  `skills --help` (10,814 chars) ended up longer than `mcptoon --help` (8,234). It
  now prints the command's own usage, a compact `Options for '<cmd>':` line, and a
  one-line pointer to `mcptoon --help` — strictly shorter than the global page.

### Docs

- **The old GitHub Pages site now hard-redirects to the canonical site.** The
  in-repo `docs/` pages under the retired domain became redirect stubs pointing at
  `mcptoon.github.io`, so an old bookmark or search hit lands on the live site
  instead of a frozen copy. Two things this touched and had to be put back: the
  token-tax calculator pages (`docs/tools/token-tax/*.html`), which the redirect
  commit emptied while the tests still asserted their bodies, and the homepage
  `GitHub vX.Y.Z` badge that `scripts/bump.py` stamps on every release. Both are
  restored and pinned by the suite — the redirect keeps old URLs reachable, and the
  calculator pages keep working.

## [0.8.22] - 2026-10-17

A batch of empirically confirmed bugs found by adversarial auditing of the CLI's
own contracts — each reproduced before it was fixed, each pinned by a test.

### Fixed

- **The schema cache no longer loses writes when two processes update it at
  once.** `cache.py` used to read the whole JSON, change one server's entry, and
  write the whole file back, guarded only by a `threading.Lock` — which is
  process-local. A long-lived `serve` gateway and a short-lived CLI command (or
  two CLIs) writing concurrently clobbered each other: reproduced with 4
  processes × 400 writes, 1,600 entries collapsed to 14. The cache is now one
  file per server (`schema_cache/<sha1(server)>.json`) written with
  `tempfile.mkstemp` + `os.replace`, so concurrent writers touch different files
  and neither can overwrite the other; the same 1,600-entry test now keeps all
  1,600. The old single-file `schema_cache.json` is still read for compatibility
  but never written. `load_all_tools()` is the one reader for "every cached
  schema", so `bench` and `bench_tokens` cannot disagree.
- **Pooled child processes are always closed.** `manifest.get_manifest` /
  `get_server_tools` built an `MCPClientPool` and called `pool.close()` *after*
  `list_tools`; a server that died mid-fetch raised before the close, leaking an
  npx/node child on every failed server. Both now use `with MCPClientPool(...)`.
- **`mcptoon select "<task>"` no longer crashes on a zero-match query.** It
  indexed `ranked[0]`, so any query with no hit (e.g. a Chinese query against an
  all-English catalog) raised `IndexError` and exited 1 with a traceback. It now
  prints "No tools found" plus tips and exits 0, exactly as `search` already did.
- **An unknown command exits non-zero, on stderr.** `mcptoon notacommand` used to
  print "Unknown command" to *stdout* and exit 0 — a typo'd step in CI or a `&&`
  chain looked green. It now writes to stderr and exits 1.
- **An unknown option is refused, not silently ignored.** `mcptoon serve
  --nonsense` printed "ignored" and ran on; a typo like `--jsn` for `--json`
  produced default output with no warning. Unknown options now exit 2 with the
  flag named (`MCPTOON_STRICT_FLAGS=0` restores the old warn-and-continue).
- **`mcptoon <command> --help` shows that command's own usage.** `skills --help`,
  `docs --help` and `quickstart --help` printed the general help page
  byte-for-byte, so a subcommand's flags were undiscoverable. It now prints the
  command's own usage block first, then the full reference.
- **Savings percentages are floored everywhere, never a fake 100%.** `status`
  printed 640,834 → 2,499 tokens as "省 100%" (the true figure is 99.61%) because
  `{gw_pct:.0f}` rounded up — and it disagreed with the skills line on the same
  screen, which floors to 99.99%. The footer tools line, `status`, `welcome` and
  `report` now share one floored whole-number rule (`footer.display_pct`), and
  `bench` floors to two decimals instead of rounding (its skills pointer printed
  100.0% while `footer-facts` said 99.99%).
- **`status` flags a skills index that lags the live catalog.** It could show 464
  skills while the footer showed 469, with no hint which was current. It now
  prints "(live catalog has N — index may be stale, run `mcptoon skills index`)"
  when the cached live count is higher.
- **`mcptoon --dir X` keeps every write inside X.** Config and the skills index
  moved into X, but the schema cache still landed in the real `~/.cache/mcptoon`,
  because `cache._cache_dir()` bound `config.CACHE_DIR` at import and `apply_home`
  only rebound that constant. `_cache_dir()` now reads `config.CACHE_DIR` live and
  `apply_home` also pins `MCPTOON_CACHE_DIR`.

### Docs

- **README's 30-second step 4 now works on a clean machine.** It taught
  `mcptoon call everything echo ...`, but `everything` is only added by
  `mcptoon demo --keep`; a fresh install got `Server 'everything' not configured`.
  It now adds and calls the built-in zero-dependency `demo-server`, which needs no
  Node and no network.
- **`quickstart` no longer recommends a server that can list zero tools.** Its
  empty-machine guidance now leads with `demo-server`; the reference `everything`
  server (which lists 0 tools in a minimal Python image, per DEVELOPERS.md) is
  mentioned only as an aside.
- **New [docs/faq.md](docs/faq.md)** — troubleshooting for the errors people
  actually hit, including the `mcptoon skills sync` mis-delete gate and its
  `--allow-tracked-deletes` override (previously undocumented anywhere).

## [0.8.21] - 2026-10-17

### Fixed

- **`mcptoon call … --stdin` no longer corrupts non-ASCII arguments on a Windows
  console.** `sys.stdin` is bound to the active code page (cp936 on a Chinese UI,
  cp1252 elsewhere), so a UTF-8 JSON payload piped into `--stdin` was re-decoded
  through the wrong codec and sent to the server as mojibake — with no error, because
  the corrupted text is still valid JSON and `json.loads` accepts it. Both `--stdin`
  readers in `_cmd_call` now read `sys.stdin.buffer` and decode UTF-8 first, falling
  back to the stream's own encoding so a legacy console-piped payload still arrives
  unchanged. Reported and fixed by @GIGIGIGIbaby (#28).

## [0.8.20] - 2026-10-13

### Fixed

- **The `python -m` runnability test no longer fails on Python 3.14.** The test
  that pins `_resolve_local_module` used the stdlib `json` package as its example
  of a module that resolves but has no `__main__`, so `python -m json` would be a
  dead server entry. CPython 3.14 added `Lib/json/__main__.py` (gh-122873,
  2024-08), so `python -m json` now works: the function was right to call it
  runnable and only the test's assumption had gone stale. The fixture is now
  `re`, which has no `__main__` on every supported version (3.10-3.14).

### Changed

- **CI now tests Python 3.14** (the matrix ran 3.10-3.13). This is the root cause
  of the miss above: nix builds the package with python3 = 3.14, so the nix
  channel went red for six days while our own CI — which stopped at 3.13 — stayed
  green and could never see it. The matrix now includes the version we are
  actually deployed on.

## [0.8.19] - 2026-10-12

### Fixed

- **The gateway can no longer be its own upstream server.** An agent config
  legitimately carries a `mcptoon` entry (written by `mcptoon sync --self`, so
  the model can see the gateway). `mcptoon import` / `init --auto` read those
  configs and, with no self-filter, merged that entry back into mcptoon's OWN
  server list. The next `serve` then launched a second `serve`, which read the
  same list again — an unbounded fork bomb with **no error and no log line**.
  Measured on the maintainer's machine before the fix: **294 live `mcptoon
  serve` processes, 10.4 GB RAM, count still climbing.** Every layer now
  refuses a self-entry: `config.load_config` drops it on read,
  `config.save_config` refuses to persist it, the `discover` import scanners
  drop it, and `serve` re-checks at the point of use and warns on stderr. The
  matcher keys on whole argv tokens, so `python -m mcptoon demo-server` is not
  a false positive — a substring test on `serve` matched `demo-server` and
  dropped a working server.

## [0.8.18] - 2026-10-11

### Added

- **`mcptoon skills doctor` — a read-only health check of one source catalog and
  every view mirroring it.** It reports the same verdicts the incumbent sync
  script reports, so the two can be compared during a migration: view health (a
  whole-directory link, or a real directory holding every skill — a link OR a
  byte-identical copy both count), stale links (into the source for a skill it
  dropped), dangling links (target gone), foreign links (another manager's),
  derived Roo/OpenCode files, frontmatter lint, and the mis-delete gate. It
  writes nothing, so it is safe on a live machine, and exits 1 when it finds
  anything. Two design points came from failures rather than taste: a copy view
  is healthy when its bytes match (judging CatPaw's real-directory copy by
  "must be a link" is a red light no sync can clear, which trained people to
  ignore the doctor), and the uncommitted-deletions check is **advisory** — it
  flagged 68 files on this machine, every one inside one skill whose `SKILL.md`
  was untouched, i.e. an in-progress edit, not a lost skill. It is reported,
  never a finding; the skill-scoped mis-delete gate is what refuses a write.
- **`mcptoon skills sync` now refuses to prune views from an undecided removal.**
  A view link whose source is gone is correct to prune when the removal was a
  decision and destructive when it was not: one directory that vanished from the
  source (a fat-fingered name, or a copy another session moved aside) propagates
  to every view at once, and a machine that pulls reads the removal as decided.
  The new gate asks git whether the missing skill was ever committed — still in
  `HEAD` but absent on disk means *undecided* — and a real sync stops before
  writing anything, saying how to restore it or how to say the removal is
  intentional with `--allow-tracked-deletes`. A `--dry` run only warns. The
  judgement uses the exact committed path, not a flattened basename: flattening
  reported 30 false "missing" skills on this machine, every one a nested member
  of one pack that was right there on disk, and a false hit is worse than a miss
  because it makes a wrong answer look evidenced.

### Fixed

- **`mcptoon off` leaves no residue in a host config it created.** `off` promises
  to put the machine back as it was. A CLI-only host (gemini, opencode, codex) is
  told about the catalog through a pointer block appended to its global
  instruction file; when that file did not exist yet — a fresh
  `~/.gemini/GEMINI.md` — mcptoon created it to hold the block and `off` left a
  0-byte file behind, residue the host can see. Stripping the block now removes
  the file when nothing but whitespace is left, and keeps it (with its content)
  otherwise; a file the user already had, or one whose text they pasted
  themselves, is never deleted. Deliberately unchanged: a JSON config that held
  only the gateway keeps its (now empty) `mcpServers` key, because removing it
  would delete the file and `uninstall --yes` is specified to keep the user's
  config file on disk.
- **`mcptoon skills sync` reads `--archive`'s value as a value, not as a view.**
  The positional scan kept every non-dash token, so `sync <src> --archive <gy>`
  joined the archive path to the view list and wrote the catalog into the
  graveyard while the real views went untouched. `_positionals` now skips a
  value-taking flag's value, the way the query text was already handled.
- **The mis-delete gate no longer blocks the documented "remove, then sync"
  flow.** `remove` parks a decided removal in `<archive>/removed/<stamp>_<name>`;
  the gate did not look there, so it reported the skill as an undecided removal
  and told the user to run the command they had just run. It now consults every
  conventional graveyard (the `--archive` value, `<src>/../_archive`,
  `<src>/../skills_archive`).
- **`remove_gateway_from_agent(id, path=...)` now redirects the pointer leg
  too.** A host with two legs (Claude Code: a JSON entry plus a block in
  `~/.claude/CLAUDE.md`) still had its *instruction file* leg derived from the
  agent id, so a caller that redirected `path=` alone stripped the real
  `~/.claude/CLAUDE.md` — which is not hypothetical: a probe that copied each
  config into a temp dir and passed `path=` stripped the developer's own memory
  file (the file was restored byte-for-byte). A new `pointer=` override keeps
  both legs in a temp dir; `off` passes neither, so its behavior is unchanged.

### Internal

- Added `scripts/cleanroom/`: a throwaway-root end-to-end toolkit that runs the
  real binary against seeded stubs of all twelve agent hosts, then hashes this
  machine's real configs before and after to prove none moved. Two tiers (Windows
  host paths; a Linux container) over one shared suite. Not shipped in the wheel.

## [0.8.17] - 2026-10-11

### Added

- **`mcptoon select "<task>"` — pick the few tools a task needs, with a pluggable
  ranker.** Past roughly 40-50 tools the model starts choosing the wrong one, and
  compressing the catalog does not fix accuracy. `select` answers the question
  that decides whether the agent succeeds — which 3 tools to look at (default 3)
  — instead of `search`'s "which tools match this keyword" (up to 20). The ranker
  is pluggable through `select.engine`: `lexical` (the default, pure stdlib,
  offline, no model) or `command` (run your own embedding or LLM ranker — one
  JSON object in, one JSON array out), so a machine that already runs a ranker
  gets semantic ranking without mcptoon taking a dependency (`dependencies = []`
  stays true; CI enforces it). The engine that answered is always named in the
  output, including when a configured `command` engine failed and the built-in
  one took over — a silent fallback would leave a broken ranker undiscovered.
  Also fixes a latent bug this surfaced: `config set` lowercased the value as
  well as the key, which is fine for the enum settings and corrupts a free-text
  one (a ranker path with any uppercase was stored mangled). Enums still accept
  "ON" / "Off"; free text is stored verbatim. The skill documents the new command
  (`mcptoon select`), and `tests/test_skill_package.py` now pins the five core
  commands the skill must always name, so a shipped command cannot go unmentioned
  in the file agents actually read.

- **A self-contained Windows zip is attached to every release.** The winget PR
  and the Chocolatey package both install a zip that contains a portable exe, and
  only v0.8.3 ever had one — the script that made it hardcoded the version and
  machine paths, so v0.8.4 .. v0.8.16 shipped with zero release assets and both
  channels sat 13 versions behind PyPI with no error anywhere. (v0.8.16 now has a
  zip, but it was attached two days after the release, when this workflow first
  ran — not at publish time.)
  `scripts/build_portable_zip.py` is that script made version-generic (the wheel
  comes from PyPI or `--wheel`, the embeddable CPython is pinned by sha256) and
  runs three self-checks before writing the zip; `release-portable.yml` runs it
  from the release tag and attaches the asset.

- **The skill now checks that the CLI exists before using it.** A copy of
  `SKILL.md` travels on its own — an agent folder or a dotfiles repo copies the
  one file and does not install the binary with it — so the common failure is an
  agent holding the skill on a machine where `mcptoon` does not exist. Every
  command in the skill then reads as an instruction that cannot run, and the
  skill said nothing about checking first. Step 0 now runs `mcptoon --version`
  before the command tables, gives the install path (`pip install mcptoon`, or
  `uvx mcptoon …` / `pipx install mcptoon`), and tells the agent to say what it
  did rather than report success it never had. Rules gain #6 (the file travels
  alone) and #7 (a stale copy is the second failure after a missing binary —
  judge by `mcptoon --help`, and never compare the skill's frontmatter version
  with the CLI's version, they are different systems).

  Measured failure mode (2026-10-11): `meowveloper/nix-config` vendored this
  skill into `dot-files/programs/.agents/skills/mcptoon/SKILL.md` (233 lines,
  pinned at skill 1.2.0) and never installed the CLI — a full-tree scan of that
  commit finds no `mcptoon.nix` and no binary, only the skill. The copy was
  deleted five days later in a batch "update and cleanup". A skill that cannot
  run is a skill that gets removed.

  Skill version `1.3.0` → `1.4.0`. All three distribution copies (packaged,
  repo-root, Claude Code plugin) stay byte-identical, and
  `tests/test_skill_package.py` pins the check, the install command, the
  no-install command, and that the check precedes the first command table.

### Fixed

- **A wedged server can no longer hang a command, and server failures are
  explained in plain words.** `doctor`, `inspect` and `manifest` reported a
  failure as a raw protocol string (`[RESPONSE_TIMEOUT] no JSON-RPC response for
  request id 2 within 30s`). `manifest.explain_error` now turns the code into the
  plain reason plus the next step, keeps the raw text for the real cause, and
  never invents a diagnosis for an error it does not recognise; `doctor` names
  the broken servers together at the end instead of "see above".

  Same failure, test side: ~65 tests spawn real child processes (`npx`, `uvx`, an
  MCP server over stdio), and one wedged child blocked its test forever — a run
  that normally takes ~150s ran indefinitely, and killing it left the
  grandchildren orphaned. `timeout = 120` in `pyproject.toml` now fails such a
  test and names it, and `scripts/run_tests.ps1` puts a wall-clock ceiling on the
  whole run and kills the process tree on expiry. Both verified: a probe that
  spawns a 600s-sleeping child is killed in 21s with no orphan left.

- **The skill's YAML frontmatter was invalid, so every strict host silently
  dropped the skill.** Since 0.8.16 the `description` — a double-quoted YAML
  scalar — contained two inner quotes left unescaped (`` `mcptoon docs resolve
  "<question>"` `` and `` `mcptoon select "<task>"` ``), while two others were
  correctly written ``\\"``. A double-quoted scalar ends at the first unescaped
  ``"``, so the value closed early and the rest of the line was garbage. PyYAML
  and the ``yaml`` package a skill host uses both reject the whole block with
  ``Nested mappings are not allowed in compact mappings``; the loader logs a
  warning nobody reads and drops the skill. **Measured window: 2026-10-07
  (6245006) to 2026-10-11.** Every version before 0.8.16 parses clean, so this
  was a four-day-old defect, not a long-standing one. Both inner quotes are now
  escaped; the value parses in PyYAML and in DSH's parser, and the skill loads
  again.

  Why nothing caught it: `yaml_frontmatter_error` in `tests/test_skill_package.py`
  pinned only the *plain-scalar* rule (a bare ``': '`` opens a nested mapping,
  the v0.8.2 bug) and explicitly **skipped** any value starting with a quote. It
  returned ``None`` for this block. The guard now also validates double- and
  single-quoted scalars, and a new test cross-checks the guard against PyYAML
  itself (skipped when PyYAML is absent, so the zero-dependency contract holds).

  The count surfaces moved with the four new tests: `2038` → `2044` in
  README.md, README.zh-CN.md, DEVELOPERS.md, ROADMAP.md, docs/index.html,
  docs/index-zh.html and docs/tiktoken-benchmarks.md (the two landing pages also
  re-dated, since they claim the count was taken on the day the page was built).

## [0.8.16] - 2026-10-07

### Added

- **`mcptoon docs` — index a Markdown tree and route a query to the right file.**
  A large `AGENTS.md` / `CONTEXT.md` / `docs/` folder is the biggest context tax
  there is: the agent opens all of it every session to answer one question.
  Measured on the maintainer's machine (2026-10-07, live sessions): a monolithic
  554-line context file peaks at **40,467 tokens**; the same question against a
  router-plus-chapters layout peaks at **17,498**. `mcptoon docs index <dir>`
  indexes a Markdown tree as first-class entries, and
  `mcptoon docs resolve "<question>"` returns the few files worth opening.

  It reuses the skill router's BM25 engine rather than copying it — the adapter
  that presents docs to the ranker is one function — so a machine keeps one
  ranking behaviour instead of two that drift. The docs index is a separate file
  from the skill index, so the two catalogs never fight over one signature, and a
  machine that indexes no docs behaves exactly as before.

  Descriptions are synthesised from the file's own headings and the entry is
  marked `derived: true`, so a weak match can be told apart from a weak document.
  The title is the first heading of **any** level: a chapter file conventionally
  opens at `##` (its parent document owns the `#`), and requiring `#` would
  silently leave every such file nameless. Inline markup (`**bold**`, `` `code` ``)
  is stripped from a derived description, because a tokenizer should match words,
  not asterisks.

  Subcommands: `index` · `resolve` · `list` · `stats` · `doctor` · `clear`.
  It finds files; it does not read them. No embeddings, no LLM, no network.

  Verified on the maintainer's machine: 4/4 top-1 hits over a 19-chapter context
  tree; and a fresh agent asked to answer from that tree — **without being told
  about mcptoon** — ran `mcptoon docs resolve` itself and read 1 file of 19.

### Changed

- **The skill description gains a Chinese/English trigger block for `docs`.**
  The frontmatter description is all an agent sees before deciding to load a
  skill, so a capability missing from it is undiscoverable no matter how well it
  works. The block is bilingual on purpose: a Chinese query matched nothing while
  it was English-only (measured: 0/4 Chinese queries in the top 10, versus 5/5
  top-1 once the Chinese trigger words were added), because this machine's
  high-ranking skills all carry Chinese descriptions.

### Fixed

- **mcptoon's own directory now follows the XDG Base Directory spec (issue #25).**
  `~/.mcptoon` used to be hardcoded and `mkdir`'d unconditionally, so a user who
  wanted a clean `$HOME` had no way to relocate it short of faking `$HOME` and
  symlinking around it. `$XDG_CONFIG_HOME/mcptoon` now holds config,
  `$XDG_STATE_HOME/mcptoon` holds state (logs, toggles) and
  `$XDG_CACHE_HOME/mcptoon` holds cache; `MCPTOON_HOME` overrides all three, with
  `--dir` on top of it.

  Two rules exist to protect installs that already work. XDG is honoured **only when
  the variable is actually set** — an unset `XDG_CONFIG_HOME` means "not set", not
  "use `~/.config`", because inventing a default moves files nobody asked to move.
  And when the XDG directory does not exist yet but the legacy one does, legacy keeps
  winning and the XDG directory is *not* created — without that guard a user
  upgrading from 0.8.15 would watch their configured servers vanish while the data
  sat untouched on disk.

  Only the directory actually in use is created now. `--dir` is the one wrinkle: the
  path constants resolve at import time, so a `mcptoon --dir X …` run creates the
  default directory first and `config.apply_home` then undoes exactly what it
  created, once argv has been parsed.

- **The `342KB` wheel claim had been wrong for two releases — it is `363KB`.**
  Measured by building each tag's tree with LF endings, which reproduces the
  guard's own history (v0.8.13 measures 350,785 B here against the 350,759 B
  recorded in `tests/test_footprint_claims.py` — 26 bytes apart, i.e. build-tool
  noise rather than a different tree):

  | Tag | Wheel | floor KB | Claim then |
  |---|---|---|---|
  | v0.8.13 | 350,785 B | 342KB | 342KB (correct) |
  | v0.8.14 | 355,132 B | 346KB | 342KB (stale) |
  | v0.8.15 | 358,743 B | 350KB | 342KB (stale) |
  | v0.8.16 | 372,376 B | 363KB | this release |

  The guard did not catch it, and could not have: `test_footprint_claims.py` pins a
  *string* and compares the docs against that constant, so it fires when a claim
  disagrees with the constant — never when the constant itself has gone stale.
  `342KB` and `346KB` and `350KB` join `RETIRED_KB`, the claim moves to `363KB` on
  every surface, and the comment above `WHEEL_KB` records the failure mode so the
  next release does not repeat it.

  **Correction, same day:** this entry first said `362KB`. That figure was measured
  from the working tree *before* a concurrent session's README rewrite had merged,
  and the wheel embeds README verbatim (`pyproject` sets `readme = "README.md"`), so
  the rewrite moved the wheel by most of the 1,521-byte difference. The authoritative
  method is `git archive <tag>` — the tree that actually publishes — never the working
  tree. `362KB` joins `RETIRED_KB` too.

## [0.8.15] - 2026-10-07

### Fixed

- **The version gate no longer treats a YAML-quoted version as a different version.**
  A skill whose frontmatter said `version: "1.1.0"` was read as the literal string
  `'"1.1.0"'`, which never equals the ledger's `1.1.0` — so the gate blocked a skill
  that had not moved, and then wrote the quoted value back into the shared
  `skill_versions.json`. That second half was the worse one: the ledger is shared with
  `tongbu-skills`, which reads the same file, so a value one manager wrote could make
  the *other* manager stop blocking that skill — a gate silently switched off by the
  other gate's write. `version_gate` now strips the quotes with the same
  `strip_yaml_quotes` the frontmatter reader uses. Verified against the shared ledger:
  390 skills allowed by both managers, identical sets.

### Changed

- **Discovery, `import`, `install` and `sync` now prefer a locally installed module over
  `uvx`/`npx`.** When a server's package is already importable in the interpreter running
  mcptoon, the entry is written as `python -m <module>` instead of `uvx <pkg>`. `uvx` starts a
  second interpreter and resolves the package into a *fresh temp environment* on every cold
  run, so a host config full of `uvx` entries turns "open my agent" into "fetch N packages at
  once" — the shape of a measured machine freeze on 2026-10-06, where a sync'd config with
  three `uvx` rows and a uv cache building twenty temp environments landed on a box already
  short on commit. The local form has no fetch, no download and no second interpreter. The
  gate is two facts, not one: the module must resolve **and** expose a `__main__`
  (`python -m` executes that), so an importable library with no entry point is never written
  as a server. Servers whose package is *not* installed are unchanged — `uvx` is still the
  fallback, and the behavior is preserved verbatim behind `mcptoon config set runners
  allow-fetch`.

### Added

- **`runners` setting** (`prefer-installed` | `allow-fetch`, default `prefer-installed`) — the
  opt-out for the change above. `mcptoon config set runners allow-fetch` restores the old
  fetch-on-first-run behavior for every surface at once.

### Tests

- `tests/test_discover.py` gains 7 tests over the local-runner resolver (installed module wins,
  absent package keeps `uvx`, the opt-out wins, an importable module with no `__main__` is not
  runnable, an imported `uvx` row is rewritten on the way in), `tests/test_sync.py` gains 4
  (the sync guard rewrites, keeps, and respects the opt-out), `tests/test_installer_registry.py`
  gains 5 (the registry row's runner, including that trailing server args survive the swap),
  and `tests/test_exit_codes.py` gains 4 (the new setting is validated and persisted like every
  other). That is 20 tests for the runner change; the version-gate fix adds 3 more in
  `tests/test_skills.py`. Suite: **1946 passed + 2 skipped**.

## [0.8.14] - 2026-10-05

### Added

- **Five more instruction-file hosts: Gemini CLI, Qwen Code, Zed, Crush and opencode.** `sync --self`
  now writes its one-line pointer into the file each of these actually reads —
  `~/.gemini/GEMINI.md`, `~/.qwen/QWEN.md`, Zed's `AGENTS.md`, `~/.config/crush/CRUSH.md`,
  `~/.config/opencode/AGENTS.md` — and only when that file already exists. The agent table goes from
  7 rows to 12; adding a host is now a table row, not a code path.
- **The README states the whole market, not just what we configure.** The "Works with every AI
  agent" section now opens with the two delivery legs and the clients each one reaches: 42 on the
  CLI leg (the agent runs `mcptoon` itself — zero config) and 61 on the serve leg (a GUI client that
  cannot run a shell gets one `mcptoon serve` entry). 103 clients in total, taken from the public
  `punkpeye/awesome-mcp-clients` list plus vendor docs for coding agents that postdate it; the two
  developer libraries in that list (`mcp-agent`, `mcp-client-go`) are excluded because a user does
  not run them. The Contents entry and the Path 1 intro carry the count and a link, so a reader can
  tell whether their tool is covered without scrolling to the list.

### Fixed

- **The CLI-only sync branch no longer assumes Codex is the only such host.** It hardcoded both
  Codex's path and its pointer text, so it fired on every sync (writing a pointer for a host that
  was not installed) and named only a `mcptoon manifest` — the wrong instruction. It now resolves
  the path from the table and skips hosts that are not CLI-only.
- **`watch` no longer starts watching instruction files it never used to watch.** The skip was a
  literal `id == "codex"`; adding pointer rows silently brought their files into the watch set. It
  now asks the table (`_is_cli_only`).
- **`demo_server` derives its agent-path helpers from the table** instead of restating them, so the
  two cannot drift apart.

### Tests

- `tests/test_sync.py` gains 13 tests over the agent table: every row resolves a config path, the
  shapes are a closed set, a CLI-only host must carry a pointer, pointer paths agree with the table,
  detection only reports hosts in the table, each pointer host names a distinct `.md`/`.txt`
  instruction file, `XDG_CONFIG_HOME` is honoured, the pointer block matches Codex's, and the README
  table names every host in the table.
- Suite: **1922 passed + 2 skipped**. `SKIP_SLACK` moves 2 → 3 for the intermittent registry-network
  skip; the two deterministic skips are the case-insensitive NTFS collision and the WSL-stub bash.

## [0.8.13] - 2026-10-05

### Fixed

- **`--smart` can no longer be dropped without a word.** The output-format flags are one
  mutually exclusive family and the last one wins, so `mcptoon call s t --smart --json`
  compressed nothing and said nothing: the command exited 0 and printed well-formed JSON,
  merely larger. The caller had no way to notice — unlike every other member of the family,
  where losing a flag is visible (ask for TOON after `--json` and you can see you got JSON).
  The parse loop now reports that one loss on stderr, naming both the consequence and the
  fix: `mcptoon: '--json' overrides '--smart', so the result is NOT compressed (format flags
  are last-wins; put '--smart' last) - see 'mcptoon --help'`.
  - **Only the `--smart` loss is reported, and only when it actually happens.** Warning on
    every disagreeing pair would nag the order that *works* — `--json --smart` is how the
    gateway itself calls — about a flag that did exactly what was asked.
  - Verified against the real CLI, both orders: the note lands on stderr for
    `--smart --json`, and stderr stays empty for `--json --smart`.
  - stdout is untouched in both orders. The flags themselves behave exactly as before: the
    change replaces seven `elif fmt = ...` assignments with one look-up table, and
    `_effective_fmt` still gives an explicit flag the same precedence over per-tool policy.
  - `tests/test_cli_flags.py` gains 8 tests — the note's wording, the pairs that must stay
    quiet, a literal pin on the format-flag table (a format flag missing from the map would
    silently stop selecting a format), and two end-to-end runs through `main()` proving the
    note reaches stderr. Suite total: **1909 passed · 2 skipped**, so the claim surfaces move
    with it.

- **Both READMEs and both landing pages now say the same thing about how your agent reaches
  your tools.** A blind review of the README (one reader, product only, no source) read the
  product confidently as "a CLI" — correctly — but that turned out to be because the README
  described only *one* of the two paths `quickstart` actually wires. `sync` writes a pointer
  into the hosts that read one (Claude Code, Codex) **and** registers mcptoon's own `serve`
  entry with every host that takes an MCP entry; the README never mentioned the second path,
  and one line flatly denied it ("Your agent doesn't connect to MCP servers"). Meanwhile the
  landing page had the opposite drift — its `Cut:` heading framed the two paths as
  `know which one you're on`, i.e. a choice the user has to make, which is the one framing
  ADR 0012 explicitly rejected ("the user does not understand the difference between CLI Mode
  and Serve Mode, so choosing is not a real option"). Fixed in one pass:
  - **README (both languages): a new "Two ways in — and you don't pick one" block** after
    `quickstart`, stating that the CLI is the primary way in, that `serve` is registered
    alongside it wherever the host takes one, and that the MCP entry ships in `compact`
    exposure (upstream tools stay out of context; reach them via
    `mcptoon_manifest → inspect → call`).
  - **README positioning line rewritten** so it no longer claims the agent never touches an
    MCP server; it now names both paths and points at the host table for which host takes which.
  - **README takeover line rewritten** — it had said takeover "is the mode that actually saves
    tokens", which compares two different ledgers (the CLI manifest count and the serve
    `tools/list` count) and therefore reads as a promise about *how much*. It now gives the
    real, checkable reason: skip takeover and the same tools appear twice, direct and through
    the gateway, which costs more rather than less.
  - **Both landing pages: the `Cut:` heading** changed from `know which one you're on` /
    `看清你走哪条` to `both wired, and the books stay separate` / `装完都铺好`. The paragraph
    body was already right (the two ledgers' numbers genuinely don't transfer) and is untouched.
  - `CONTEXT.md`'s `CLI Mode` entry said "the only mode mcptoon has" — wording from before
    `serve` existed, contradicting the `Serve Mode` and `Two Legs Always On` entries in the
    same file. Corrected to "the product's defining mode", which is what ADR 0001 actually says.
  - Verified mechanical: heading swap is 4 lines across the two pages, tag balance unchanged
    (7 sections / 6 copy buttons / 5 images each), ZH banned-word law still clean, and the
    project's own `mcptoon_gate.py` reports **zero new violations** on either README (29 and
    34 pre-existing, unchanged).

- **The four claims a stranger meets in the first 30 seconds now agree with each other.**
  A star-curve review found that the surfaces a newcomer reads *before* running anything —
  the GitHub description, the landing page, the README — contradicted themselves. Re-measured
  rather than taken on faith; two of the reported contradictions were false positives, one
  quoted a value that had already moved, and one real defect was not in the report at all:
  - **GitHub description said `227KB`.** That was true for 0.8.1; the wheel is now 341KB.
    The description is the first line anyone reads and it was nine releases stale.
  - **Both landing pages sold `--toon` as "~34% more" on *call outputs*.** 34% is the
    *manifest* (schema) figure; the call-result corpus measures 5.7% (1.8–48.6% by shape,
    `assets/benchmark_results.json`). Quoting a schema number for results is the exact
    conflation that got our upstream TOON PR closed — and both pages were **missing from
    `test_no_bare_34_percent_attached_to_toon`'s file list**, which is why it survived. The
    guard now covers them.
  - **The README's agent table told you to hand-write Claude Code's and Codex's files.**
    `sync --self` writes both automatically (measured in an isolated HOME: `.claude.json` +
    `~/.claude/CLAUDE.md`, `~/.codex/AGENTS.md`). The row also named the wrong file
    (`SKILL.md` instead of `CLAUDE.md`). Fixed in both READMEs.
  - **The README said the slim-schema figure is 24%** while four other places on the same
    page said 88.5%. 24% appears nowhere else; the number was simply wrong.
- Claim surfaces moved to the tree's measured values: **1909 passed** (1911 collected − 2
  environment skips) and **25,257 physical lines**, with the wheel claim at **342KB**. The
  line figure had been 25,224 — measured *before* the 0.8.12 help-text edit landed, so it
  was 3 lines stale and the guard's 2% tolerance never noticed. Corrected here rather than
  left as a known-wrong number; the `--smart` fix in this same release then moved all three
  a second time (1901 → 1909 tests, 25,227 → 25,257 lines, 341KB → 342KB).

- **The published wheel-size claim moved with the wheel.** The tree is now **350,759 bytes
  = 342.54 KB** by the guard's own method — normalise the checkout to LF, then really build
  the wheel — which is past the 342 line, so the claim moves **341KB → 342KB** on all ten
  surfaces that state it and 341KB retires. The method was validated against the outgoing
  release before being trusted: run on the 0.8.12 tree it yields 349,638 bytes, agreeing
  with the 349,540 bytes recorded in that release commit and the 349,666 bytes PyPI serves.
  Physical lines moved with it (25,227 → 25,257).

## [0.8.12] - 2026-10-02

### Added

- **`mcptoon retrieve <handle>` — the CLI's half of compression.** Every `--smart` output can end
  with `full text: mcptoon_retrieve handle=<id>`, but that handle was only redeemable from an MCP
  session: `mcptoon_retrieve` is a native MCP tool and the CLI had no counterpart. A shell user (or
  an agent driving the CLI, which is how most of mcptoon is used) was told exactly how to get their
  data back and then had no command to run. Now `mcptoon retrieve <handle>` reads the same store and
  prints the same original; `mcptoon retrieve --list` shows what the store holds. A miss exits 1
  with the specific reason (`bad-handle` / `never-stored` / `expired` / `unreadable`), so
  `mcptoon retrieve <typo> && …` cannot look like it worked.
- The failure sentences now live in **one place** (`ccr.RETRIEVE_NOTICES` + `ccr.retrieve_notice`).
  The MCP tool and the CLI answer the same question, so a second copy would be a drift waiting to
  happen — and the empty-handle path in `native_tools` already had one, which is how the new
  agreement test caught it.

### Fixed

- **`--json` is never char-truncated.** The 4,000-character default cap lived in
  `output.render` and applied to every format, so a JSON payload past it came back with
  `... [truncated, N chars total, use --full]` glued on — which is **not a shorter
  document, it is invalid JSON**. Measured: `mcptoon install --list --json` was 4,048
  bytes and `json.loads` raised `JSONDecodeError`; `mcptoon install --list --json | jq`
  fails outright. The default cap now applies only to the formats a human reads in a
  terminal (`compact` / `mcptoon` / `slim` / `raw`); `--json` and `--toon` are returned
  whole, so `json.loads` and `toon_decode` both round-trip. An explicit `--max-chars N`
  still truncates anything, because there the user asked.
- **`--head N`, `--max-chars N` and `--full` are no longer silently ignored.** These are
  documented global output flags, but several handlers never received them and
  `output.head()` only understood lists — so on a mapping-shaped payload it did nothing.
  Measured before the fix: `install --list --head 1` printed all 3 servers, `skills list
  --head 2` printed all 421 skills, `install --list --max-chars 500` changed nothing.
  `head()` now caps a mapping of records too (first N keys in **sorted** order, so "the
  first N servers" is deterministic rather than file-order), and every handler that
  renders a record collection — `install`, `skills list`, `health`, `discover`, `import`,
  `config`, `stats`, `report`, `usage`, `footer-facts`, `retrieve` — accepts and forwards
  the flags. `--head N` is now the format-agnostic way to shrink a large payload: it cuts
  records, not bytes, so the result stays valid in every format.
- **`--full` was a lie for `mcptoon install`.** `_cmd_install` never received `full`, so the
  truncation notice "use --full" pointed at a flag that changed nothing. Measured: `install --list`
  with and without `--full` produced byte-identical stdout (4,048 bytes, notice still present);
  with the fix the same command returns 49,876 bytes and no notice.
- **`--raw` was never wired to the safety screen.** The `CREDENTIAL_LEAK` / `TOOL_POISONING` fix
  hint says "use --raw to bypass" verbatim, but `--raw` only set the *output format* — the screen
  still blocked the result, so the advertised escape hatch did nothing. `--raw` now reaches the
  router as `skip_poisoning_check=True`, on both the `call` and `call --auto` paths; the default
  call still screens.
- **`--smart` on `mcptoon install` printed a compressed view with no way back.** `output.render`
  was a second compression entry point next to `compressor.compress_with_ccr`, and the two had
  drifted: the formatter discarded the stats, so a payload could come back cut with no retrieve
  handle and nothing saying it had been cut. Measured on this machine, `mcptoon install --list`
  is **32,835 bytes and does compress**, so this was a reachable path, not a theoretical one.
  `_cmd_install`'s six render sites now go through `_render_result` — the same path `mcptoon call`
  uses — so the compressed view carries `full text: mcptoon_retrieve handle=<id>`.
- **`output.render(fmt="smart")` no longer compresses.** It has no `server:tool` to key a handle
  on, so it cannot honour the contract that makes compression safe: whatever it hides must be
  fetchable. It previously compressed and appended an "original not stored" admission — honest
  about the loss, but still a loss, and a second entry point. There is one entry point now:
  callers that want compression call `compress_with_ccr`; callers that reach the formatter get
  their payload whole. Anyone relying on `render(fmt="smart")` to shrink a payload should call
  `compress_with_ccr` instead.

### Tests

- New `tests/test_machine_readable_output.py` pins the two promises above. It checks that
  `--json`/`--toon` are not char-truncated while `compact`/`slim`/`mcptoon` still are, that an
  explicit `--max-chars` still wins, that `head()` caps a mapping of records in sorted order
  without reshaping a mapping of lists, that the CLI's `--json` actually parses, and that
  `--head`/`--max-chars` shrink the payload. The flag-forwarding rule is checked
  **structurally** — it enumerates every `output.render(` site in `cli.py`, walks back to the
  enclosing `def`, and fails if any site drops a global flag — because reading the code to
  answer the equivalent reachability question was wrong twice in this repo.
- New `tests/test_next_step_works.py` pins the three promises above, grouped by the promise rather
  than by module: what the output tells the user to do next, and whether doing it works. It checks
  that `_cmd_install` accepts and forwards `full`, that `--raw` reaches `skip_poisoning_check` on
  both routing paths while a normal call still screens, that `mcptoon retrieve` returns the original
  byte-identically, and that the CLI and the MCP tool answer every failure status with the *same*
  sentence.
- New `tests/test_smart_reachability.py` pins the rule **structurally** rather than by inspection:
  it enumerates every `render(` call site in the package, walks back to the enclosing `def`, and
  fails if a `fmt=fmt` call has no `fmt` guard in between — i.e. if anything can hand `"smart"`
  to a formatter that cannot return what it dropped. It also asserts `output.render` is not a
  compression entry point and that `compress_with_ccr` is. This exists because reachability was
  stated wrongly twice from reading the code (first missing that `auto_smart_enabled()` makes
  `call` default to smart, then missing the `elif fmt == "json"` branches); the third answer came
  from a script, so the script is the durable form.

## [0.8.11] - 2026-10-02

### Fixed

- **A base64 blob inside a container was sliced in half.** `compressor.py` states, in its own
  comment, that a truncated base64 blob is not "smaller context" but a corrupted image the
  model can no longer reason about — and invariant 5 promises such payloads are never
  compressed. The guard that enforced that promise lived in `is_compressible`, which inspects
  only the **top-level** type, so a blob sitting inside a list of records never reached it.
  Measured: `[{"id": i, "image": <400-char blob>}]` came back with the blob cut to **121
  characters** ending in an ellipsis, and decoding it yields garbage. Same for a nested array,
  for a `data:` URI inside a record, and for a blob among eight dictionary keys. The check now
  runs per string at every depth.
- **The binary alphabet contained every space, so punctuation-free prose was exempt from
  compression.** `_BASE64_RE` allowed all whitespace, and its comment claimed "prose/JSON does
  not match the alphabet above in the first place" — false, because the alphabet holds every
  letter, every digit and (then) every space. A 400-character run of text with no punctuation
  was classified as binary and silently skipped. Spaces and tabs are now evidence *against* a
  blob while `\r\n` still counts for MIME-wrapped base64. The length floor also moves from 256
  to 64 characters, because the check now runs per string, where the strings that matter live:
  at a 120-character budget a 121..255-character blob was still being sliced. Known gap,
  stated rather than hidden: base64url tokens containing `-` or `_`, and JWTs (which contain
  `.`), do not match the alphabet and can still be cut.
- **`compress()` could return an edited object while reporting `applied: False`.** A payload
  can be *changed* without getting smaller: a 121-character string becomes 120 characters plus
  the ellipsis — same length, same token count, different bytes. Any caller treating the flag
  as "nothing happened" was handed modified data with no notice, and one caller did exactly
  that. `applied: False` now means the returned object **is** the input, untouched, with the
  counters zeroed so the stats cannot describe cuts that were not made.
- **`output.render(fmt="smart")` dropped data silently.** It rendered the crushed payload while
  discarding `compress()`'s stats entirely (`crushed, _stats = ...`), so not even the fact that
  something had been cut left a mark: 50 records became 8, a 300-character description became
  121 characters, and the output carried neither a retrieve handle nor any statement that the
  rest was gone. It also rendered the crushed form when compression had not helped at all. This
  formatter has no `server:tool` to key a handle on, so it cannot offer a way back — which makes
  the notice mandatory, not optional. It now appends the same "original not stored — this view
  is all there is" line that `compress_with_ccr` appends when its store refuses, and returns the
  original untouched when nothing was applied. Reachability, corrected twice after the release.
  The first draft said the default format was `json` and this was therefore only a public-entry-point
  defect — wrong: `auto_smart_enabled()` is true, so `mcptoon call` really does default to smart
  (safe, because `call` routes through `compress_with_ccr`, which carries a handle). The second draft
  said "every other command that is passed `--smart`" — also wrong, and this time in the direction of
  overstating. Mapping all 21 `output.render` call sites in `cli.py` shows the format whitelists in
  `manifest` / `inspect` / `search` / `health-check` / `usage` / `discover` / `import` already send
  smart down their prose branch; the sites that can receive it unfiltered are the six in
  **`_cmd_install`** (`--list`, `--remove`, `--url`, `--npm`, `--pip`, and install-by-name). So the
  silent path was `mcptoon install … --smart`, a narrow but genuinely reachable one.
- **A property defined by `anyOf` / `oneOf` collapsed to `{}`.** That is JSON Schema for "any
  value" — the least informative thing `schema_simplifier.py` can emit, for a property that is
  frequently *required*. The remove list at the top of the module never said combinators
  vanish; the code simply had no branch for them. Branch types are now kept (a union is written
  as the JSON Schema array form) and object structure inside an alternative survives, so
  `{"anyOf": [{"type": "string"}, {"type": "number"}]}` reads as `string | number` instead of
  nothing. A branch's `required` is copied for `allOf` (a conjunction, where it really is
  mandatory) but deliberately **not** for `anyOf` / `oneOf`, where it belongs to one
  alternative — telling an agent a parameter is mandatory when the schema does not say so is
  worse than saying nothing.

### Changed

- Two docstrings claimed more than the code does, and both now state their real caliber.
  `compressor.py`'s "the output is always JSON-serialisable" is true of `json.dumps`, which
  emits `NaN` and `Infinity` as bare tokens that JavaScript's `JSON.parse` rejects; they are
  left alone on purpose, because rewriting them as `null` would destroy a value.
  `schema_simplifier.py`'s "the result is always a prefix of the original" was false for
  multi-line descriptions: sentences are re-joined with single spaces and a leading markdown
  marker is stripped, so the words and their order survive but the whitespace between them does
  not. The property that actually matters — no sentence is skipped over to grab a shorter later
  one — holds and is now pinned by a test.
- `output.render(fmt="smart")` output is now the JSON body plus a trailing notice line, matching
  `compress_with_ccr`. A caller parsing it must read line 0, as the smart-format tests already did.

### Tests

- The suite grows by the property tests that pin the six behaviours above: base64 intact at four
  container depths, the 121..255 band, prose-without-punctuation still compressed, wrapped base64
  still detected, `applied: False` returning the identical object with zeroed counters, the
  non-finite-number limit, a 22-shape description corpus checked against both budgets, the
  no-skipped-sentence property, six combinator shapes, and the retirement of the 334KB claim.

## [0.8.10] - 2026-10-02

### Fixed

- **A handle could name a stored original that no longer existed.** Found by attacking the
  0.8.9 code instead of testing it: eviction sorts by file mtime, files written inside the
  same clock tick tie, and a tie can sort the *newest* entry first — so the eviction pass
  that runs at the end of `store_ex` could delete the very entry whose handle was about to
  be returned. Reproduced with a 6,000-byte budget and a 5,911-byte payload: `store_ex`
  answered with a handle and the store was left holding **zero files**. That is precisely
  the silent dead end this module exists to prevent, and it only showed up when the store
  was full enough to evict — which a long session reaches on its own. The entry a call
  just wrote is now exempt from that call's eviction pass; the byte budget still holds,
  because an entry is only written when it fits the budget alone, so keeping it while
  evicting everything else cannot leave the store over budget.
- **The store budget was compared against the payload rather than the bytes written.**
  The JSON wrapper adds a couple of hundred bytes, so a result that "fit" was written and
  then immediately evicted by its own cleanup pass — handing back a handle to nothing. The
  budget is now checked against the size of the entry that actually lands on disk.

### Changed

- `store_ex` now re-checks that the entry exists after cleanup, and if it somehow does not,
  reports `write-failed` instead of returning a handle. Belt and braces on top of the two
  fixes above: a caller that gets a handle can rely on that handle reading back as `ok`.

### Tests

- `test_ccr_lossless.py` grows four tests for the property these fixes exist to guarantee:
  **every handle `store_ex` returns reads back byte-identical**, checked across twelve
  payloads under a budget small enough to force eviction constantly; another asserts the
  kept entry survives even when it is deliberately backdated to be the oldest file in the
  store; another asserts the budget is judged on bytes written; another asserts the store
  is within budget after a successful write.

## [0.8.9] - 2026-10-02

### Added

- **A result this session already sent is not sent a second time.** The CCR handle is
  a hash of the payload, so "have I already given the model this exact thing?" is a set
  lookup — and the answer was always *no*, because nobody asked. Now the second send is
  a one-line reference that still carries the handle, so a model that needs the original
  can still fetch it, and one that already has it does not pay again. Measured on a
  60-row search result (14,980-byte payload, `cl100k_base`): first send 286 tokens,
  second send **50 tokens** — the body was 1,420 characters, the reference 167. The
  saving is per repeat, not per call: it is zero for a payload that never repeats. Scoped
  to one conversation on purpose — a fresh session saying "same as before" would point at
  something the model never saw. `serve` scopes it per bridge (stdio = one process, one
  conversation) and `serve --listen` scopes it per request from the `Mcp-Session-Id`
  header, keeping the active session thread-local so two concurrent agents cannot
  overwrite each other. **A request with no session header gets de-duplication switched
  off**, because that process may be serving several agents at once and telling one of
  them it already saw another's payload would be a wrong answer dressed up as a saving.
  A one-shot CLI run never de-duplicates at all: it has no earlier turn to compare with.

### Changed

- **Stored originals no longer expire on a timer — eviction is the only way they go.**
  The default TTL was 300 seconds and `retrieve` *unlinked the file* on read, so five
  minutes after a tool call the dropped detail was gone permanently: the compressed view
  said "-52 items · 8 strings cut" and the handle behind it was dead. The store is now
  bounded by bytes instead (`MCPTOON_CCR_MAX_BYTES`, default 200 MB, evicted
  oldest-first). `MCPTOON_CCR_TTL` still works for operators who would rather trade
  losslessness for disk; **an explicit `ttl=0` now means "never expires"**, which is the
  opposite of what it meant before.

### Fixed

- **A payload over 1 MB was compressed with no way back.** `_MAX_ENTRY_BYTES` refused it,
  and the notice appended a retrieve hint *only when a handle existed* — so a
  1,416,690-byte result compressed to 218 tokens and the model was told its data had been
  cut with nowhere to go, and nothing distinguished that from a bug. Anything that fits
  the store budget is now stored; anything that cannot be is refused **and said out
  loud** ("original not stored — this view is all there is"), with the reason attached.
  A compressed view with neither a handle nor that admission is now a test failure.
- **`mcptoon_retrieve` could not say why it failed.** Four unrelated situations — a
  mistyped handle, an entry that was never written, one evicted under the budget, one
  past its TTL — all answered `found: false` with the same sentence, so a model could not
  tell "retype it" from "that data is gone" and would retry the same typo. Each now
  reports a `status` from a closed set (`ok` / `bad-handle` / `never-stored` / `expired`
  / `unreadable`) with a sentence that changes what to do next.

  Both halves are pinned by `tests/test_ccr_lossless.py`, which walks the four boundaries
  (just stored, past the TTL, over 1 MB, after eviction) and asserts the rule that makes
  the word "lossless" mean something: for every piece of information withheld from the
  model, either the handle returns it byte-identical, or the notice says there is nothing
  to return.

## [0.8.8] - 2026-10-02

### Fixed

- **`quickstart` recommended a `git` server twice, and on a machine with no `git`.**
  Measured on a clean Windows box (fresh `USERPROFILE`, `uvx` present, no `git`, cwd a
  git repo): the discovery table said "Discovered 3" but listed four rows, and the
  `git` entry was offered even though the binary is absent — so the spawned server
  died with `[PROCESS_DIED] … All git commands will error until this is rectified`
  while the summary still counted it (`🎉 3 tools ready across 3 servers!`). Two
  causes: `git` had been moved into the zero-config `uvx` table without deleting the
  older "we are in a git repository" special case, and the gate checked only for
  `uvx`. The row now carries the binary it needs (`requires`), is offered once, and
  is skipped when that binary is missing. The old test hid the duplicate because it
  matched on a phrase the duplicate's reason did not contain.

- **The skill and the agent configs were written for agents that are not installed.**
  `quickstart` created six agent skill folders (`.claude`, `.agents`, `.codex`,
  `.cursor`, `.catpaw`, `.codeium/windsurf`) on a box with none of the six agents and
  reported "installed for 6 agent(s)"; `sync` likewise wrote a config file for every
  host it knew about — including `%APPDATA%\Code\User\settings.json` on a machine with
  no VS Code. Both now write only where the agent is actually present (the `exists`
  that detection already computed is now acted on, not merely stored), the wording is
  "agent folder(s)", and a machine with no known folder says so and points at
  `mcptoon skills install-self --view <folder>` for an agent mcptoon does not know
  about. Cline's detection was the VS Code *User* directory — true on any box with
  VS Code — and is now Cline's own `saoudrizwan.claude-dev` folder.

  Closing the hole this would otherwise leave: the first-run self-heal marker is
  written once per release, so an agent installed *after* mcptoon would never receive
  the skill. The heal now re-checks, on every command, for an existing agent view that
  lacks our file, so the copy lands as soon as the agent's folder appears.

- **A test asserted the installed skill path equals the source-tree one.** True only
  under `PYTHONPATH=src`; false under Nix, where the packaged copy lives in
  `/nix/store` and the source tree in the build directory. It was the reason
  numtide/llm-agents.nix's `nix-build` failed on all three platforms for every bump
  from 0.8.4 on (`1 failed, 1739 passed, 12 skipped`).

- **A server that never started was counted, celebrated, and called healthy.**
  Reproduced 2026-10-02 on a simulated clean box with one working server and one whose
  binary does not exist:

  - `quickstart` ended with **`🎉 11 tools ready across 2 servers!`** — one of those two
    servers was dead. The tool count was already honest (error entries are skipped);
    the server count was not. The line now names the gap:
    `11 tools ready across 1 server (1 could not start)!`.
  - `mcptoon doctor` printed `! dead  [stdio] 0 tools (server may be empty)`, counted
    **0 issues**, and finished with **"All good! ✓"**. It now reports
    `✗ dead  [stdio] cannot start: …` and counts it as an issue.
  - Root cause: `manifest.get_server_tools` swallowed a failed start into `[]` — the
    same value a server that answered with no tools returns — so callers could not
    tell "could not start" from "started, exposes nothing". It now returns an
    `{"error": …}` entry (the shape `get_manifest` already used), and `discover
    --health` reports that as `error` instead of `no-tools`.

- **Re-running `quickstart` denied the servers it manages.** Discovery reads *other*
  agents' configs (Claude Desktop, Cursor, env vars, …), never mcptoon's own, so a
  second `quickstart` on a machine that already had servers printed **"No MCP servers
  found on this machine."** while `mcptoon list` printed them. It now says
  "Nothing new to discover — you already have N server(s) configured" and points at
  `mcptoon list` / `status` / `sync --self`.

- **A server list that lives in `config.toml` was silently deleted.** `load_config()`
  reads both `config.toml` and `config.json`, but three callers gated on
  `CONFIG_FILE.exists()` — the JSON path alone. On a machine whose servers live in
  TOML that made `quickstart` and `init --auto` take the "no config yet" branch and
  call `save_config()`, which sees the TOML file and rewrites it with *only* the
  newly discovered servers: the user's whole list was gone, with no `.bak`
  (reproduced 2026-10-02). All three now use a new `config.has_config_file()`, which
  checks either format. `doctor` was wrong the other way and now names whichever file
  it actually found instead of reporting "No config found. Run: mcptoon quickstart" —
  advice that, before this fix, would have deleted the config it was diagnosing.

- **A failed write was reported as a successful removal.** `mcptoon off` filtered its
  results on `removed`, which means "the gateway entry was found", not "it is gone" —
  a write that failed still reports `removed=True, written=False`. So `off` printed
  **"Done: 1 agent(s) no longer see mcptoon"** while the file still held the entry
  (reproduced 2026-10-02). It now requires both, names the agent whose write failed
  ("the gateway entry is STILL there"), and `--json` gains a `failed` list. The same
  filter bug in `mcptoon restore` made `--json` and the text form print **two
  different counts for one run**; both now count `restored and written`.

- **`mcptoon health` said "All N servers healthy" while listing a `no-config` row.**
  A row whose server is not in the config is neither alive nor dead; it fell into
  neither counter, and the footer keyed off `error_count == 0`. A report reading
  `0/1 alive, 0 dead` therefore ended **"All 1 servers healthy."** (reproduced
  2026-10-02). Unknown is now its own state — `1 unknown`, and a footer that says
  `0/1 servers healthy; 1 not in the config`.

- **`serve` /health called an alive-but-empty server `status: "error"`.** `failed`
  was inferred from "absent from `_tool_index`", which is also true of a server that
  connects and legitimately exposes zero tools — so a single such server made the
  endpoint report `error` with `failed_servers == 1` (reproduced 2026-10-02). Failure
  is now tracked where the fetch actually raises, the payload carries the per-server
  errors, and an empty-but-alive server is `ok`.

- **An unreachable HTTP endpoint was counted as a discovered server.** Two halves:
  `probe_http_endpoint` returned `{"alive": True, "tools_count": 0}` for *any*
  exception, so an endpoint that answered `initialize` but could not list tools was
  indistinguishable from one that answered with zero tools (now `tools_count: None`,
  `tools_known: False`); and `discover --http <dead-url>` wrote the entry into
  `result.count` and `--write` merges anyway, leaving only the prose "(not
  responding)" as a signal. A dead URL is now reported and not counted.

- **`mcptoon uninstall` counted things it had not removed.** It summed `removed`
  (found, not written) for agent configs, and its unlink loop swallowed `OSError`, so
  a file that could not be deleted was still counted in "Deleted … N file(s)". Both
  now count only what actually happened, and failures are printed. The installer's
  own registry (`~/.mcp-cli/pro_installed.json`) was missing from `state_paths()`, so
  a full uninstall left it behind; it is now bookkeeping, and its path is
  env-overridable like every other state file.

- **The `install.sh` syntax test failed on a Windows box that merely lacks WSL.** It
  ran `bash -n install.sh` and skipped only on exit code 127. On Windows `bash` on
  PATH is usually `%SystemRoot%\System32\bash.exe`, the WSL launcher stub — with no
  distro installed it does not exit 127, it *blocks*, so the run died with
  `subprocess.TimeoutExpired` instead of skipping and the suite went red. The test
  now recognizes the stub and treats a 30-second hang as "bash unusable", not "the
  script is broken".

## [0.8.7] - 2026-10-02

### Fixed

- **v0.8.6 shipped a broken wheel and this is the repair.** `.gitignore`'s `_*.py` rule
  (meant to discard ad-hoc probe scripts) also matched
  `src/mcptoon/_toon/__init__.py`. The file was present in the working tree, so the
  full suite passed locally, `git status` stayed empty (the file was *ignored*, not
  missing), and a locally built wheel was fine — all three hid it. Only a clean
  checkout exposed it. Anyone who installed **0.8.6 from PyPI** got a CLI that dies on
  startup:
  ```
  mcptoon --version
  ImportError: cannot import name 'ToonDecodeError' from 'mcptoon._toon'
  ```
  PyPI does not allow re-uploading a version, hence the hotfix. **Upgrade to 0.8.7 if
  you are on 0.8.6.**

- **Added the guard that would have caught it** (`tests/test_source_tracked.py`):
  every `.py` under `src/` must be tracked by git (naming the `.gitignore` rule that
  ate it when it isn't), every directory containing `.py` must have an `__init__.py`,
  and `_toon` must be importable from an installed package.
- The benchmark tests now skip per-test instead of per-module, so the collected test
  count no longer depends on whether tiktoken is installed. A module-level
  `importorskip` had made CI collect 1740 and this machine 1752, which turned the
  suite-total guard red on a green codebase.

## [0.8.6] - 2026-10-02

### Fixed

- **The TOON encoder was three releases out of date, and the spec document said it
  wasn't.** mcptoon vendored python-toon **v0.1.1** (2025-10-30) while upstream shipped
  **v0.2.0** (2026-09-29) whose release note reads *"conform to TOON spec 4.1"* — and
  `docs/TOON_SPEC.md` already claimed spec v4.1 alignment. The document described a
  conformance the shipped encoder did not have. This is what the toon maintainer meant
  when they closed our PR with "the TOON encoder it bundles is long out of date".
  0.1.1 emitted the spec's **retired comma length marker** (`rows[3,]{id,n}:`) and, in
  mixed arrays, **dropped the list-item prefix on nested arrays** — so `{"mixed":[1,{"a":1},[2],"str"]}`
  did not survive its own round-trip. Measured over 320 payloads: **0.2.0 round-trips
  320/320, 0.1.1 only 319/320**, and 77.2% of outputs are byte-identical — every one of
  the 73 differences is 0.1.1 producing non-conformant text. Output is never materially
  larger (1/320 grew by one token; net −2.76%).
- **`--toon` help text and the README quoted the wrong number.** "~34%" was measured on
  tool *schemas*; `--toon` encodes *call results*. Measured on both payloads:
  schemas 11.8%, call results 5.7% mixed and **1.8%–48.6% by result shape** (a list of
  records barely shrinks; a single record halves). 18 doc sites corrected.
- **The 34% was not reproducible by anyone, including us.** The script that produced it
  is gone (`bench_tokens.py` emits json/slim/compact but never had a TOON row) and the
  corpus was never committed, so the encoder moving 0.1.1 → 0.2.0 went unnoticed.
  `scripts/make_benchmark.py` now carries its corpus, seed and generator, and
  `tests/test_benchmark_repro.py` (12 tests) pins the assets to a fresh run, refuses to
  let the historical table be overwritten, and fails if any shipped doc attaches a flat
  percentage to `--toon`. It caught three missed sites the day it was written.
- **The footprint guard could not see subpackages.** `SRC.glob("*.py")` is not
  recursive, so `_toon/` — the repo's first `.py` subpackage — was invisible to it. Now
  recursive: 24,148 lines across 43 modules.
- **`--toon` no longer errors on input the old encoder accepted.** Decode is
  non-strict by default (upstream ships `strict=True`); empty input returns `{}`.

### Changed

- Wheel **308KB → 322KB** (329,878 bytes measured). The growth is packaging, not bloat:
  upstream's package layout plus a decoder that is 23.7KB of source. 308KB is retired
  from every live surface; `CHANGELOG.md` keeps saying 308KB because that is what 0.8.5
  actually shipped. 23,485 lines / 34 modules → **24,148 / 43**.
- `ruff` excludes `src/mcptoon/_toon/`. Vendored code is not ours to reformat; the
  upgrade path stays a straight replacement. Our wrapper is linted normally.

### Notes for downstreams

- TOON text produced by 0.8.5 and earlier in the retired `[N,]` form **cannot be decoded
  by 0.8.6**. That form was never spec-valid, so this only affects output that was
  already unreadable. Text produced by any spec-conformant encoder is unaffected.
- `VENDORED_VERSION` and `TOON_SPEC_VERSION` are now exported from
  `mcptoon.toon_vendored`, so the shipped version can be read instead of guessed from a
  doc string.

## [0.8.5] - 2026-09-30

### Added

- **`mcptoon import` — bring your servers over from another client.** The
  discovery layer already read Claude Desktop, Cursor, Cline and Windsurf
  configs, but only as a side effect of `discover`/`init --auto`, with no verb a
  migrating user would guess. `mcptoon import` names it: a dry-run report of what
  it found (`--from <client>` to narrow to one), `--write` to merge the results
  into your config (`--force` to overwrite), and `--file <path>` to import any
  exported `{"mcpServers"|"servers": {...}}` document — which covers
  `mcpm export` and hand-written files, not just the four known clients. Wheel
  304KB → 308KB; 34 modules, 23,485 lines.

### Fixed

- **`mcptoon add --http` accepted a value that cannot be an endpoint.** It wrote
  any string to config — `javascript:alert(1)`, `ftp://x`, `not a url`, or a
  host-less `http://` — so the mistake surfaced later as a confusing connection
  error instead of at the keyboard. It now rejects a non-http(s) scheme or a
  missing host, and nothing is written. The check is deliberately narrow: a typo
  in the path, or an unusual-but-real host, still passes.

- **A config file mcptoon could not read was silently discarded on the next
  write.** Ignoring a bad file is the right *read* behavior — one bad file must
  not break every command — but it was also silent data loss: the next `add`,
  `remove` or `import --write` rewrote the file from the merged defaults and the
  hand-edit vanished with no trace. The ignored original is now copied to
  `<config>.bak` (once, never clobbering an existing backup), so it is
  recoverable.

- **Shell completion could not suggest a third of the CLI.** The bash, zsh, fish
  and PowerShell scripts each hardcoded their own copy of the verb list, and all
  four had gone stale: `bench`, `config`, `footer-facts`, `off`, `plugin`,
  `report`, `restore`, `skills`, `stats`, `status`, `toggle`, `uninstall` and
  `update` were missing, so tab-completion silently offered 22 of the 35 verbs.
  A test that spot-checked five names let it pass. All four now embed one
  canonical list, and `tests/test_completion.py` reads the dispatch chain out of
  `cli.py` and fails if the two ever disagree — in either direction.

- **A hand-edited config that was valid JSON but the wrong shape crashed every
  command.** `load_config` caught parse errors but assumed the parsed value was a
  dict, so a config containing `[1, 2, 3]` (or `{"servers": [1, 2]}`) raised
  `AttributeError: 'list' object has no attribute 'get'` — a traceback on `list`,
  `status`, `doctor` and anything else that reads the config, right after a user
  fat-fingers their file. A wrong shape is now ignored the same way a syntax error
  is, matching the `isinstance(data, dict)` guard `load_settings` already had.
  A malformed file still degrades silently, as before.

- **`mcptoon config set welcome <typo>` stored the typo and exited 0.** `footer`
  and `lang` were checked by hand in the CLI, but `welcome` was validated nowhere,
  so `config set welcome maybe` wrote `"maybe"` to the settings file and reported
  success — and `welcome_enabled()` treats anything not in `("off","0","false","no")`
  as *on*, so the user's "off" typo left the first-run banner showing while they
  believed they had disabled it. `welcome` and `footer` now validate against an
  explicit on/off set in `set_setting`, so a bad value raises (exit 1) and nothing
  is written. `lang` stays deliberately lenient — a bad language only picks the
  wrong language for one printed line and already falls through to detection.

- **The landing pages advertised version 0.7.20 in their structured data.** The
  JSON-LD `softwareVersion` on `docs/index.html` and `docs/index-zh.html` — public
  metadata that crawlers read, deployed on every push — sat three releases behind
  (0.7.20 through 0.8.4) because it lives in HTML, outside every file the release
  ritual touches and outside every version guard. It now reads 0.8.5, and
  `tests/test_registry_sync.py` binds both pages to `pyproject.toml` so the next
  bump either updates them or fails CI.

- **`mcptoon remove` and `mcptoon config get` exited 0 when the target did not
  exist.** A miss is an error: `mcptoon remove foo && echo removed` printed
  "removed" when nothing was removed, and a scripted `config get <typo>` read as
  success while printing nothing useful. Both now exit 1, matching the sibling
  paths that already did (`update`, `toggle`, `config set`, `skills remove`).
  `policy set <unknown-server>` is intentionally left permissive — policies may
  be set before a server is configured (and a test pins that).

- **`python -m mcptoon.bench_tokens` named the wrong blocker on a fresh install.**
  It imported tiktoken before checking the schema cache, so a machine that had not
  run `mcptoon manifest` yet was told `pip install tiktoken` — even though the real
  first step is `mcptoon manifest`. The order is now cache first, tiktoken second,
  so the empty-cache hint is reachable exactly when it applies. (CI installs the
  tree without tiktoken, which is how the ordering bug surfaced: the whole 3×4 test
  matrix went red on a "tiktoken is required" line the developer machine never hit.)
  The two tests that depended on tiktoken being present are now hermetic — they
  simulate its absence explicitly instead of relying on the developer's environment.

- **The release smoke test waited on the wrong index.** `release-smoke.yml`
  polled PyPI's JSON API (`info.version`) before installing, but pip resolves
  from the *simple* index, which lags the API. On the 0.8.4 release the wait
  passed, `pip install mcptoon` pulled 0.8.3, and the job failed on the very bug
  0.8.4 fixed — a false red. It now polls the simple index and asserts the
  installed version equals the released tag, so a stale index fails loudly
  instead of silently testing the previous release.

### Changed

- **`mcptoon search` no longer dead-ends on a miss.** It searches only the
  servers you have configured, so a query for something you have not installed
  returned "No tools found" with tips that pointed back at local commands — the
  one moment a new user is most likely to give up. A miss now also points at the
  live registries: `mcptoon install --search '<query>'` (17,000+ MCP servers).
  Nothing is installed by the tip; it only makes the registry path discoverable
  from the obvious verb.

- **The token benchmark now ships in the package (`python -m mcptoon.bench_tokens`).**
  The reproduction path behind the README's fixed table used to live only in
  `scripts/`, which a `pip install mcptoon` user cannot run — so the number every
  doc and SVG points at was reproducible only by someone who already had a clone.
  The measurement moved into `src/mcptoon/bench_tokens.py` (cache path resolved
  through `MCPTOON_CACHE_DIR` like every other command); `scripts/bench_tokens.py`
  is now a thin shim so the two cannot drift. tiktoken stays optional and is
  named in the error when it is missing. Wheel 301KB → 304KB (one new module).

## [0.8.4] - 2026-09-29

### Fixed

- **`mcptoon install --pack <name>` crashed with a `TypeError` on every machine.**
  `packs.install_pack()` named its optional destination parameter `packs_root`,
  shadowing the module-level `packs_root()` function, so the default path
  `(packs_root or packs_root())` evaluated `None or None()` →
  `TypeError: 'NoneType' object is not callable`. The CLI calls
  `install_pack(pack)` with no destination, so the README's headline
  "one command to a working toolset" (`mcptoon install --pack essentials`)
  died with a raw traceback; only tests that passed an explicit destination were
  ever green, which is why the suite missed it. The parameter is now `root` and a
  regression test exercises the default path.

### Tests

- **The smoke tests no longer write to the developer's real agent configs.**
  The first cut redirected `HOME`/`USERPROFILE` to a temp dir, but the CLI's
  agent-config discovery reads `%APPDATA%` on Windows (`discover._appdata()`),
  which a HOME redirect does not move. Running the new agent-load test once wrote
  mcptoon's own gateway entry into the real Claude Desktop, Cline and VS Code
  configs. The env now redirects `APPDATA`/`LOCALAPPDATA` too, and two guard
  tests assert that every path the CLI resolves stays inside the temp home — one
  of them fails on the exact regression if the `APPDATA` line is dropped.
- **New agent-load test: the gateway entry is spawned and completes an MCP
  handshake.** Every other test stops at "the config file has the right JSON".
  This one registers a server, runs `sync --self`, parses the written entry out
  of the config, spawns that exact command, and speaks `initialize` + `tools/list`
  over stdio — so a wrong interpreter, a `serve` that will not start, or an empty
  tool list fails the suite instead of shipping.
- **Smoke tests run offline and in seconds.** `quickstart` spawns every
  zero-config server it discovers to list their tools; the first run downloads
  those npm/PyPI packages, which took **140 s** (vs 0.4 s for `discover`). The
  smoke env now strips `npx`/`uvx` from `PATH`, so the README-path check runs in
  ~3 s with no network and cannot flake on a slow registry.
- **The suite no longer writes the developer's real `~/.cache/mcptoon/usage.json`.**
  `usage._USAGE_FILE` is bound to `config.CACHE_DIR`, an import-time constant, so
  `MCPTOON_CACHE_DIR` does not move it — a test that records a usage entry grew
  the real file (found 2026-09-29: `test_serve_perf`/`test_envelope` added 171
  bytes). A new `tests/conftest.py` redirects `HOME`/`USERPROFILE`/`APPDATA`/
  `LOCALAPPDATA` at session scope, before any test imports `mcptoon`, so the
  import-time roots land in a temp dir too. The full suite now leaves the real
  `usage.json` byte-identical.

### Added

- **`mcptoon update` — refresh the tool surface mcptoon captured from each server.**
  MCP servers move underneath you: a tool gains a required argument, a server adds
  or retires a tool. mcptoon keeps a snapshot of each server's surface in two
  places — the schema cache (`manifest`/`call` serve it) and, for installed
  servers, the generated handler plus `pro_installed.json`. When the server moves,
  those snapshots go stale and an agent then calls a tool with the wrong
  arguments, or cannot see a tool that now exists. `mcptoon update` re-reads every
  configured server's live tool list, diffs it against what mcptoon is trusting,
  writes the fresh surface back, and reports exactly what moved (`+added` /
  `-removed` / `~changed`). `--check` reports drift only, writes nothing, and
  exits 1 when anything moved, so it drops into a script or a pre-flight step.
  `--json` gives the same result machine-readably. A server that is unreachable is
  reported as such and does not abort the sweep of the others.
  Deliberately not a pip upgrade: mcptoon's runners are unpinned (`npx -y <pkg>`,
  `uvx <pkg>`), so they already fetch the current release — the version is not
  what rots; the snapshot is.

## [0.8.3] - 2026-09-27

### Fixed

- **The packaged skill was not valid YAML, so every host silently dropped it.**
  `SKILL.md`'s frontmatter `description` was written as an unquoted plain scalar
  containing `": "` (a colon followed by a space), which YAML forbids in a plain
  scalar. A real YAML parser raises on it; the host then logs one warning and
  **skips the skill entirely** — so `pip install mcptoon` shipped a skill that
  Claude Code, DSH, Codex and Cursor never loaded. Nothing in this repo noticed,
  because mcptoon's own reader (`plugin.parse_skill_frontmatter`) splits on the
  *first* colon with `str.partition` and happily accepted the broken scalar. The
  fix is one pair of quotes around the description in all three distribution
  copies — `src/mcptoon/skill/SKILL.md` (the packaged one `install_self` copies
  out), `skills/mcptoon/SKILL.md`, and `claude-code-plugin/skills/mcptoon/SKILL.md`
  — which stay byte-identical.
- **A regression guard so this shape cannot ship again.**
  `tests/test_skill_package.py` gains `yaml_frontmatter_error()`, a zero-dependency
  rule that flags a plain scalar containing `": "` or ending in `:`, plus a
  `TestFrontmatterIsRealYaml` class that (a) parses every distribution copy's
  frontmatter, (b) proves the guard actually fires on the shape that shipped
  broken, and (c) proves it accepts the corrected, quoted description. The guard is
  hand-written rather than `import yaml` because the zero-dependency rule applies to
  the tests too.

## [0.8.2] - 2026-09-27

### Added

- **`mcptoon restore` — the real undo of a takeover.** `sync --takeover` is a
  subtraction: it removes the server entries mcptoon now serves itself and writes a
  `<config>.bak` holding the pre-mcptoon original first. `mcptoon off` removes the
  *gateway* entry but never reads that backup, so a user who took over and then ran
  `off` ended up with **neither** their original servers nor the gateway — the
  dropped entries survived only in the `.bak`. `restore` is the missing verb: it
  drops the gateway entry and puts the dropped servers back. `--dry` previews which
  files would change, `--agent <id>` narrows to one host, `--yes` skips the
  confirmation, and a host that also carries the skill-pointer leg has that block
  removed too (the same byte-reversible removal `off` uses). The CLI no longer tells
  users `off` is the undo — it was not.
- **`mcptoon restore` is surgical, never a file copy.** It removes only the gateway
  entry and re-adds only the servers the `.bak` holds that the live config has lost
  — never a server the user added *after* mcptoon's edit. A whole-file restore would
  have been a data-loss bug: this machine's own `~/.claude.json.bak` (written
  2026-09-24, when the file had no servers) sat next to a live file that had grown
  12 servers by 2026-09-26, so copying the `.bak` back would have deleted all 12. A
  file mcptoon created only to hold the gateway is deleted on restore (guarded on
  the `.bak`'s own evidence that the file was empty beforehand), so a host that had
  no config gets none back.
- **`mcptoon quickstart --takeover`.** The scripted form of the install-time offer:
  skips the prompt and applies takeover directly, for CI/automation that cannot
  answer.
- **Environment-sourced HTTP header values ([#24](https://github.com/activeing123/mcptoon/issues/24)).**
  A remote MCP server that needs `Authorization: Bearer <token>` could only be
  configured with the token written into the config file, the generated handler, or
  the command line — each of which leaves a credential on disk. A header *value* may
  now name an environment variable, resolved at request time:

  ```toml
  [servers.baizhi.headers]
  Authorization = "Bearer ${BAIZHI_TOKEN}"
  ```

  Four rules, each closing an unsafe alternative: a value with no `${` is untouched
  (existing literal configs render byte-for-byte); only whole-token `${NAME}` expands,
  with no shell involved, so the parse is identical on Windows and POSIX and a literal
  `${NAME}` is written `$${NAME}`; resolution happens at request time in
  `client.MCPClient`, never at load or save, so the secret reaches neither the config,
  the generated handler nor any output, and rotating the variable takes effect on the
  next call with no reinstall; and a missing or empty variable is a hard error naming
  the variable (`HEADER_ENV_MISSING`), never a silently empty header. `install --url`
  verification and later calls share the one resolution path, so a server cannot
  install with a working header and then fail every call. All in `src/mcptoon/headers.py`
  (standard library only); the 13 cases the reporter asked for — success, 401, missing
  vs empty, multiple/fixed headers, literal-config compatibility, the Windows path —
  are pinned in `tests/test_v081_env_headers.py`.


- **`--format smart` — structure-aware result compression, and a way back.** The
  existing formats only *re-encode* a payload: JSON becomes TOON and the same
  content costs ~8-34% fewer tokens. `smart` compresses the *content*: it keeps
  every dict key, every scalar type and the top-ranked items, and cuts the payload
  (long string values, redundant array tails, repeated log lines, low-relevance
  search rows). Measured on this machine, a 25-row search result drops from 6,327
  to 973 tokens (−85%); a real `filesystem directory_tree` result drops 95%. The
  model still sees the shape of the data, so it can reason about what it has.
- **`mcptoon_retrieve` — compression that is reversible.** A compressed result
  carries a handle (`… full text: mcptoon_retrieve handle=ab12cd34ef56`); the
  untruncated original is cached locally under a 5-minute TTL (`MCPTOON_CCR_TTL`,
  `MCPTOON_CCR_DIR`) and can be fetched back with the new ninth first-party tool.
  Compression is therefore lazy loading, not data loss — which is what makes it
  safe to leave on. Handles are content-addressed, so the store self-dedupes.
- **`smart` is a per-tool policy.** `mcptoon policy set <server> <tool> smart`
  pins it for one chatty tool without changing the bridge-wide default, exactly
  like the existing `raw`/`toon`/`slim` policies. Binary and base64 payloads are
  refused and passed through untouched.
- Two new modules (`compressor.py`, `ccr.py`) and three test files, all standard
  library — the zero-dependency rule is intact. The design follows
  `headroomlabs-ai/headroom` (Apache-2.0); Tree-sitter and the trained text model
  are deliberately left out, since both would break that rule.

- **The per-turn broadcast is three lines now, and it counts all three savings
  axes.** The footer counted the tool catalog and never mentioned skills — so the
  product's own headline (it manages both halves of a session's toolbox) was
  invisible on the surface users read most. The second line carries the skill
  count, the full-text cost, and what the agent gets instead (`1,030,628 → 39
  tokens`); the third carries result compression, the one *opt-in* axis. The
  skills line is omitted rather than zeroed when a machine has no skill catalog;
  the compression line always prints, because "off" is itself the fact the reader
  needs — the feature saves nothing until they turn it on, and a line that vanished
  when disabled would hide their only lever.
- **The tool line says how many tools the agent ends up with** (`96→9`)
  — the reduction a user actually experiences, where before the line only had the
  token pair, which is the same fact in a unit many readers do not think in.
- **`≈ saved so far` on the skills line.** Calls routed × the per-turn saving. This
  is the only *estimate* on any surface and it always carries `≈`, because it rests
  on an assumption (every routed call stands in for a turn that would have carried
  the full catalog) that makes it a **lower bound**. It rides on line 2 rather than
  line 1 since the 80-column redesign. See
  `docs/experience-checklist.md` §6b.
- **The skills figures are cached and revalidated at most once per TTL.** Measuring
  the catalog means tokenizing ~1,030,628 tokens (~481 ms here), and *validating*
  a cached measurement means a stat walk over ~9,800 files (~400 ms, because the
  skill roots are symlink farms). Neither belongs on a path every mcptoon command
  now pays for its footer, so the sidecar (`skills-tokens.json`) records when its
  signature was last checked and inside the 5-minute window the walk is skipped
  entirely: the common turn reads one small JSON file (~1 ms). Same window as the
  schema cache, so "how stale can the footer be?" has one answer.


### Changed

- **The install-time takeover offer now defaults to YES (`[Y/n]`).** The offer is
  the one moment the tradeoff is legible, the entries it will drop are listed right
  above the prompt, and the undo is now real (`mcptoon restore`) — so a bare Enter
  routes the servers through the gateway instead of leaving the install saving
  nothing. Only an explicit `n` keeps the alongside-mount. This does not weaken
  Write Consent (CONTEXT.md): the subtraction is still listed and still confirmed
  once, never silent; only the default answer moved, and it moved because the
  reverse gear now exists. `sync --takeover`'s own confirmation moved to `[Y/n]` to
  match; `sync` without `--takeover` and `--no-self` still add only.
- **`mcptoon sync --takeover` and the takeover plan no longer point at `off` as the
  undo.** They named `off` (or "restore the backup") where the working command is
  `mcptoon restore`.
- **The `/mcptoon` skill documents takeover and how to undo it.** The skill's
  install story stopped at "register the gateway"; it now has a "Install-time:
  takeover, and how to undo it" section — what takeover touches (only managed
  servers, never a hand-written one), that a `<config>.bak` is written first, and
  the difference between `off` (gateway entry only) and `restore` (pre-mcptoon
  state). This is the Skill-as-Explainer leg of the fix: the agent can now answer
  "how do I put it back" without the user reading docs.


- **Every broadcast line now fits 80 display columns.** The first three-line
  footer packed the raw token pair, two percentages and the running call count
  onto line 1; measured at **166 display columns** it wrapped to three terminal
  rows on every turn, which is what made the broadcast read as noise. Line 1 now
  carries one figure per unit — the reduction (`96→9`), the rate (`省 88%`), and
  the **cumulative** estimate with the running call count (`≈省 82M·4,407次`) — and
  the figures that no longer fit moved down a line or into `mcptoon report`.
  Nothing is lost: the raw token pair, the slim-schema percentage, the per-turn
  saving and the per-server split are all in `mcptoon report`. The cumulative
  estimate and its call counter replaced the per-turn constant on line 1 because
  a per-turn figure is the same number every turn, while the counter moves with
  every routed call — the line is meant to be *seen moving* turn over turn. Line 2
  now ends with two entry points (`mcptoon report` and `/mcptoon 技能`). The `≤80`
  budget is enforced mechanically by
  `tests/test_footer_broadcast.py::TestLineWidthBudget` across every state
  (normal, uncached, stale, no skills, no calls, fresh, and a grown catalog) in
  both languages.
- **The footer now says when it just compressed something.** Line 3 read the same
  "originals via `mcptoon_retrieve`" every turn regardless of whether anything was
  compressed. When *this run* actually compressed a result it changes to
  `本轮已压缩，失真问 /mcptoon 技能` / `compressed this turn; ask /mcptoon skill`,
  pointing at the explanation and the way back (the result itself already carries
  the retrieve handle, so repeating it there would spend columns on what the
  reader just saw). The two states are alternatives, not a base plus an append.
- **`/mcptoon` skill documents result compression and the way back.** The skill
  was stale on the whole result axis: no `smart`, no `mcptoon_retrieve`, no CCR,
  no off switch. It now has a "Result compression: on by default, and how to get
  the original back" section, and its frontmatter `description` gained the trigger
  phrase so the router can actually find it when a result looks truncated.
- **Result compression is now on by default (`compress = smart`).** A fresh
  install shrinks redundant tool results without anyone typing a flag — the
  point of a gateway is to cost less unprompted. `mcptoon config set compress
  off` restores verbatim output; an explicit `--json`/`--toon` and a per-tool
  `policy` still win. A safety gate (`compressor.is_compressible`) decides what
  is fair game: lists of records, nested JSON, repeated logs and many-key
  objects are compressed, while a lone source file, one long prose answer, or a
  binary/base64 blob passes through untouched. The footer's third line now reads
  "已启用（自动）" and names the retrieve path.
- **The line that had no gateway figure fits the budget too.** The `≤80` rule
  above was only ever *tested* on the gateway branch, and the fallback branch —
  a catalog smaller than the gateway footprint, a legacy `--json` dict, i.e. a
  fresh install — still printed the old `95 tools in 12 servers — 20,914 →
  15,719 tokens (saved 5,195, 25%) · 0 calls routed` string, measured at **143
  display columns**. It now renders the same shape as the gateway line (count,
  rate, live count, `[caliber]`) and keeps the omitted raw pair in
  `mcptoon report`.
- **The no-tiktoken caliber name is short again.** `chars/4 estimate (pip install
  tiktoken for the README caliber)` is 59 characters and pushed line 1 over
  budget on every machine without tiktoken — which is the default state of a
  plain `pip install`, where the fallback is always the active caliber. The
  suffix is now `chars/4 estimate`; the `pip install tiktoken` hint moved to
  `mcptoon bench`, where there is room to print it as its own line.


- **`mcptoon bench` counted a cache entry for a server that was no longer
  configured.** The schema cache keeps an entry after a server is removed, and
  `bench` read the file directly — so on the author's box it reported **557 tools
  while `status` reported 96**, the exact "same machine, two numbers" the product
  is supposed to have stopped doing. `_load_cached_tools()` now keeps only servers
  still in the config: the config is the source of truth for *what servers exist*,
  the cache only supplies their schemas.
- **`mcptoon bench`'s "native" row used a different caliber than `status`.** It
  stripped each tool down to name/description/inputSchema, dropping `annotations`,
  so it printed **16,641** where `status` printed **21,074**. It now counts the full
  schema, the same caliber the footer and `status` use, so the two commands cannot
  disagree about the same machine.
- **README and `docs/calibers.md` no longer attribute the 255-tool synthetic table
  to `mcptoon bench`.** `bench` measures *your* catalog; the fixed sample is recorded
  in `assets/benchmark_tiktoken.json` and reproduced by `scripts/bench_tokens.py`.


### Fixed

- **The undo no longer deletes a config it could not read.** `restore`/`off` would
  delete a host config when its `.bak` was missing, corrupt, JSONC, 0-byte, or a
  directory — the "delete an empty stub" guard inferred *"the `.bak` was empty"* from
  *"the `.bak` was unreadable"*, so a JSONC VS Code `settings.json` (its real format)
  was removed on restore. "Could not read" is now distinct from "empty": an
  unreadable `.bak` is never grounds for deletion, and a `.bak` that is a symlink or
  not a regular file is refused outright rather than importing another file's servers.
- **`sync` no longer clobbers a JSONC `settings.json`.** `_write_json_safe` merged
  into an empty dict for any file `json` could not parse and then rewrote it, dropping
  every editor setting and comment in VS Code's (JSONC) `settings.json`. It now
  refuses to overwrite a file that is not a plain JSON object and reports why.
- **The skill-pointer undo no longer eats user content appended below it.** Removing
  the pointer cut "until the next `## ` heading", so anything a user wrote *after*
  mcptoon's block (a paragraph, a `#` heading) was deleted. It now removes the block's
  exact text and leaves the rest — including a following section — untouched.
- **The undo no longer crashes on a malformed config.** A non-dict `mcpServers` /
  `mcp` / `servers`, or a top-level array, raised and aborted the whole restore run
  (leaving the gateway on every remaining host). Sections are now type-checked, and
  each host is restored independently so one bad file cannot stop the others.
- **A user's own server named `mcptoon` is no longer deleted.** `off`/`restore` removed
  the `mcptoon` key unconditionally; removal is now gated on the entry actually being
  the gateway (`<python> -m mcptoon serve`), so a user's own same-named server survives.
- **An interrupt or closed stdin at the takeover prompt no longer means "yes".** Ctrl-C
  / EOF (and Windows NUL stdin, which reports as a tty) fell through to applying the
  subtraction silently; an unanswered prompt now declines, like the prompt says.
- **`off` now points at `restore`.** `off` removes only the gateway entry, so a user
  who had taken over and then ran `off` was left with their servers still gone and no
  hint that `restore` was the way back. `off` now names `mcptoon restore` when a
  differing `.bak` exists, and the README, `--help` and `status` say the same.
- **Read-back verification checks both config shapes.** A clobbered VS Code
  `mcp.servers` write was reported as success because the check only looked at the
  Claude Code shape.
- **A copied skill is counted once, not once per agent folder.** Agent skill
  folders are not only *junctioned* onto one catalog; the first run **copies**
  mcptoon's own skill into every agent view. The catalog de-duplicated by real
  path, which catches junctions but not copies, so on a fresh `pip install` the
  index reported **4–6 identical `mcptoon` rows**, emitted a bogus
  `SKILL_DUPLICATE` warning, and quoted **12,163 tokens for one 3,130-token
  file** — the tool's own savings numbers, inflated ~4x on exactly the machine
  that had just installed it. Byte-identical copies (same slug, same bytes) now
  collapse to one row; a same-slug file with *different* bytes still warns, since
  that is a real conflict. `bench`'s figures and the `skills index` now agree by
  construction (one shared helper).
- **The skill index scans every folder the installer writes into.** `install_self`
  wrote the packaged skill into six agent views while the index scanned four, so
  two of them were written to and never read back. The two lists are now the same
  set, filtered only by existence.


- **The skills percentage rounded to a bare `100%`.** 39/1,030,628 is 99.9962%, and
  ordinary rounding printed "100%", which reads as a typo (nothing is ever fully
  free) and overstates the claim. It is floored at two decimals now: `99.99%`.
- **The footer's change gate compared only the first line.** With a second line
  added, a skills-only change would have been suppressed as a repeat. It now compares
  every figure line and still ignores the `note:` age that ticks each minute.

## [0.8.1] - 2026-09-25

A patch for two bugs found by people running mcptoon against real clients. Both
made a whole class of tools unusable rather than merely wrong, and neither was
visible from inside the repo: one only shows up when a client validates a
declared `outputSchema`, the other only when a client checks that a result
survives a JSON round trip.

### Fixed

- **`mcptoon serve` dropped the structured result of an upstream tool.** A tool whose
  `tools/list` entry advertises an `outputSchema` must answer with a matching
  `structuredContent` (MCP 2025-06-18+), but the gateway routed every call through
  `pool.call()`, which unwraps the envelope down to the payload — so the field never
  reached the client and strict hosts rejected the result even though the upstream
  server behaved correctly. `serve` now keeps the complete envelope and carries
  `structuredContent` through. Usage accounting and `--format` compression still run
  on the payload view, so neither the reported numbers nor the compressed text
  change; pools that predate `call_full` fall back to `call`. (issue #22)
- **`mcptoon_health` reported `uptimeSeconds: -0.0` right after startup.** A tiny
  negative elapsed time rounds to `-0.0`, which is legal JSON but not
  value-preserving for a JS client — `JSON.parse("-0.0")` is `-0`, which
  stringifies back to `"0"` — so hosts that round-trip a tool result to prove it is
  lossless rejected the whole response. Uptime is now clamped at 0. (issue #23)

Both were reported by `GIGIGIGIbaby` running mcptoon 0.7.23 under DSH 0.1.7-rc.1,
where #22 left **5 of 12** upstream tools callable — every failure was a tool that
declares an `outputSchema` — and #23 failed `mcptoon_health` on every call.

Worth recording: fixing #22 was not a one-line change. A payload that itself carries
a `content` key — which is what `filesystem`'s `list_directory` declares as its
output schema, and one of the reporter's own tools — is read by `_make_tool_result()`
as an already-wrapped result and returned as that same object, so attaching
`structuredContent` nested the result inside itself. The unit tests, which fake the
pool, could not reach that; an end-to-end test driving a real stdio MCP server did.

## [0.8.0] - 2026-09-25

The release that makes "installed" mean "saving tokens". A mounted gateway used to
add itself *alongside* a host's servers and save nothing; now it withholds the
upstream tool list by default, `sync --takeover` makes it the connection instead of
another server, and `quickstart` offers that switch at the one moment the tradeoff
is legible. Measured against a real `serve` handshake on a 12-server / 96-tool
machine (tiktoken cl100k_base): **18,686 → 2,607 tokens per turn (−86.0%)**.

### Changed

- **The gateway withholds the upstream tool list by default.** `serve` used to
  enumerate every upstream tool with a simplified schema — the cost that made a
  mounted gateway save ~0 on this machine once the host also listed its servers
  directly. `tools/list` now returns only mcptoon's own tools; upstream tools stay
  fully callable (`mcptoon_manifest` names them, `mcptoon_inspect` shows one
  schema, `mcptoon_call` runs it) but are no longer enumerated. Measured against a
  real `mcptoon serve` handshake on a 12-server / 96-tool machine, `tiktoken
  cl100k_base`: **18,686 → 2,607 tokens per turn (−86.0%)**. This is the "compact
  manifest" ADR 0004 originally promised ("Claude Code 只看到 1 个 MCP server")
  and ADR 0006's layered schemas had not delivered.
- The handshake now explains where the tools went, in a second directive
  independent of the savings line: `mcptoon config set footer off` no longer also
  hides the tool-location note, since under the new default that note is the only
  thing telling the model the user's MCP servers still exist.
- Roll back with one command — no host config edit, no reinstall:
  `mcptoon config set exposure full`. Both the setting's value and its default are
  validated, so a typo fails loudly instead of persisting a mode nothing honours.

### Added

- **Both legs now land on a host that can carry them.** `sync --self` already
  mounted `mcptoon serve` in every agent whose config holds MCP servers, and wrote
  a skill pointer for Codex. Claude Code can do both — it mounts servers in
  `~/.claude.json` *and* reads `~/.claude/CLAUDE.md` as machine-wide context on
  every session — so it now gets the mount and the pointer. The two are
  independent: the mount gives the host native tools, the pointer gives it the
  catalog in words, and neither is as good alone. `mcptoon off` removes both,
  restoring the memory file byte for byte (the block is heading-anchored and cut at
  the next `## `).
  A host is included only on evidence that its file is read **every** session:
  Codex (`AGENTS.md`) and Claude Code (`CLAUDE.md`). Cursor is deliberately left
  out — `~/.cursorrules` is the legacy form, so a pointer there could be a silent
  no-op, which is worse than not writing one. Windsurf, Cline and VS Code Copilot
  expose no dedicated global instruction file and stay MCP-only rather than risk
  editing a file the user shares with everything else.
- **mcptoon's own skill now ships in the wheel and installs itself.** The skill
  that explains the exposure presets, and what to do when a tool panel looks
  empty, existed in the repo but never reached a `pip install`: every builtin pack
  carried `"skills": []`, `install_pack` only wrote `PROMPT.md`, and the only
  channel that shipped it was the Claude Code plugin. `quickstart` now copies it
  into each agent's skill folder (best-effort — never fails onboarding), and
  `mcptoon skills install-self [--view DIR] [--dry]` repairs a machine where it is
  missing. Only a file whose frontmatter declares `name: mcptoon` is treated as
  ours: a missing one is created, and our own **stale** one is refreshed — otherwise
  an upgrading user keeps the copy from the release they first installed and never
  reads the new defaults. A view holding a *different* skill is still left
  completely alone, because another manager may own that folder and two managers
  writing one view is how a catalog gets clobbered.
  `tests/test_skill_package.py` pins the three distribution copies byte-identical
  and pins `skill/SKILL.md` into `package-data`.
- **The first command on a machine finishes the install `pip` could not.** A
  `pip install` runs no code, so it landed the package and nothing else: the skill
  sat in site-packages where no agent reads it, and no skill index existed, so a
  user who never ran `quickstart` stayed half-installed while the docs promised
  "pip install, then just use it". Now the first real command (anything but
  `serve`/`off`/`uninstall`/`demo`) installs the agent-visible skill and builds
  the skill index, then stops. It is the *additive* half of the write-consent
  rule: it creates a missing skill, refreshes our own stale copy, and never touches
  a skill that is not ours; it is silent for pipes and machine formats, like the
  welcome it rides beside. The marker records the installed skill's fingerprint, so
  a release that ships a new skill heals once more instead of being suppressed by
  the previous release's marker. `uninstall` clears the marker, so a clean
  reinstall self-heals again.
- **`exposure` setting (`compact` | `full`).** `compact` is the default and the
  cheaper preset; `full` restores the previous enumeration for a host whose tool
  panel reads `tools/list`, or a model that will not ask for the manifest first.
  Switching takes effect on the host's next connection.
- **`sync --takeover`: the gateway becomes the connection, not another server.**
  `quickstart` and `sync --self` registered `mcptoon serve` *alongside* every
  upstream server, so a host that already listed its servers kept loading all of
  their tool schemas directly — the gateway added a line and saved nothing, which
  is the opposite of what the tool exists for. `mcptoon sync --takeover` removes
  each server mcptoon manages from the host config and reaches it through the
  gateway instead (a server mcptoon does not manage is left alone, since the
  gateway cannot serve it). Implies `--self`. The change is reversible: the
  existing `<config>.bak` written on first change is the undo, and `mcptoon off`
  still removes only the gateway entry. `sync --dry` and the sync report now name
  how many direct entries were replaced (`−N direct, now via gateway`).

  Measured on a real 12-server / 96-tool catalog (this repo's own dev box, same
  tiktoken caliber `status` and `bench` use): mounting the upstreams directly
  costs **21,074** tokens of tool schemas, and the gateway entry added on top
  costs another **2,607** under the default compact exposure (**18,686** if
  `exposure=full`) — the same tools reaching the agent twice. Takeover drops the
  direct half, so the host's tool context goes **23,681 → 2,607** instead of
  growing. That is the difference between "installed" and "installed and worth
  installing".
  Takeover is a *subtraction* — it removes server entries the user wrote into a
  host config — so it now lists exactly what it will drop and asks once before
  doing it. `--dry` prints the plan and stops, `--yes` skips the prompt for
  scripted runs, and a declined or unanswerable prompt writes nothing. The
  additive `--self` stays silent: additions are reversible and lose nothing,
  removals are not.
- **`quickstart` now *offers* takeover instead of quietly saving nothing.** The
  additive default above is safe but near-worthless on a machine whose servers are
  already registered directly — the host keeps loading every upstream schema, so the
  install that promised savings delivers ~0. `quickstart` therefore ends onboarding
  with a **red warning** that says so, lists exactly which direct entries it would
  replace, and asks once: answering yes routes them through the gateway (via
  `sync --takeover --yes`), anything else keeps the safe default. It is an offer,
  never a default flip — the additive path is unchanged — and it obeys the same
  consent bounds as every other prompt here: silent under `--dry`, machine formats,
  `--no-self`, an empty removal plan, and `MCPTOON_NO_TAKEOVER_OFFER`; a
  non-interactive stdin is never asked and is pointed at `mcptoon sync --takeover`
  instead. The colour comes from one new choke point, `welcome.paint`, which returns
  plain text for a pipe or `NO_COLOR`, so no escape codes reach a captured
  transcript.
- **The skill catalog is now reachable over MCP.** `serve` published tools and
  `mcptoon skills` managed skills, but an agent connected to the gateway could not
  see or resolve a skill without shelling out to the CLI. Two first-party tools close
  that gap: `mcptoon_skills` lists the catalog (`slug` + one-line description), and
  `mcptoon_resolve_skills` takes a task and returns the best-matching skills from the
  same offline BM25 the CLI uses. Both are read-only and need no upstream servers, so a
  gateway that only ever proxied tools can now answer "which skill should I load?".
  The projection lives in `skills.catalog_rows` / `skills.resolve_shortlist`, shared by
  the CLI and the tools, so the two surfaces cannot rank differently; `resolve` also
  records the same usage counts, so `mcptoon skills list --usage` reflects MCP calls.

### Fixed

- **`mcptoon_inspect` and `mcptoon_call` now actually exist.** The compact
  exposure's whole safety argument is that withholding the tool list withholds
  *visibility*, not *capability* — "`mcptoon_manifest` names them,
  `mcptoon_inspect` shows one schema, and `mcptoon_call` runs it". The last two
  were named in the handshake directive, in the skill, and in ADR 0012, but had
  never been implemented: a real `tools/call` for either returned `Unknown tool`.
  Under the default preset an agent could therefore learn an upstream tool's
  *name* but not its *parameters*, so "the tools still work" held only if it
  guessed the arguments. Both are implemented now — `mcptoon_inspect` returns one
  upstream tool's full input schema, and `mcptoon_call` routes `{name, arguments}`
  back through the bridge's own call path, so it inherits schema validation,
  danger checks, output compression and usage tracking rather than forking them.
  The lesson is the test that was missing, not the code: the old test asserted the
  tool *index* still held the tool and never called one, so a green suite proved
  nothing about callability. `tests/test_native_tools.py::TestCallBridge` now
  performs real calls. The two tools cost **469** tokens per turn on the default
  path (2,138 → 2,607), which is why the skill and the ADR quote the new number.
- **`mcptoon config set` now exits non-zero when it rejects a value.** A bad value
  left the setting unchanged but still exited 0, so
  `mcptoon config set exposure compakt && restart` read as a successful preset
  change. A refusal is a failure and now reports like one.
- **`sync` verifies the gateway entry survived its own write.** A successful
  `write_text` is not proof the entry is there: Claude Code rewrites
  `~/.claude.json` on its own schedule, and an observed race dropped the
  `mcptoon` entry back out seconds after a sync that reported success. The write
  is now read back, and a lost gateway entry returns `written: False` with a
  warning naming the file — a silent loss only surfaces later, as a user
  wondering why their tools vanished.
- **`skills sync` no longer mistakes an agent view for the catalog.** With no
  source argument the command took the first default root (`~/.claude/skills` and
  friends) as its source — but those paths are exactly where the agent *views*
  live. On a machine whose view is a real directory rather than a link back to the
  catalog, a sync would read the view and republish it into every view, freezing a
  copy as if it were the truth, with nothing in the output to say so. A default
  root now counts as a source only when it is a link to the real catalog; a plain
  directory there is refused, and the caller is asked to name the source.
- **21 skills were invisible to the catalog, and a deleted skill never left it.**
  Found by running the new staleness probe against this machine's real 407-skill
  catalog rather than the fixtures:
  - The walk matched the manifest as `child / "SKILL.md"`. On Windows that found
    the 21 skills that spell it `skill.md` — but only because NTFS folds case;
    the same code on Linux would have dropped every one of them, and a stricter
    `== "SKILL.md"` comparison drops them everywhere. The manifest name is now
    matched case-insensitively, so the catalog is the same on every platform.
  - Staleness was "is any SKILL.md newer than the index file", which cannot see a
    *deletion* (the files that remain are not newer) — a hand-removed skill kept
    answering from the index. The index now stores a signature over the whole
    listing (path, size, mtime of every manifest) and compares against it, so an
    add, an edit and a delete are all detected. Verified against the real
    catalog: deleting a skill and re-resolving removed it (408 → 407) with no
    manual `skills index`.

- **Concurrent skill resolves lost their usage counts.** `record_skill_use` was a
  bare read-modify-write, and two callers reach it now — the CLI (`resolve`/`route`)
  and the MCP tool (`mcptoon_resolve_skills`). Measured 2026-09-24: 30 concurrent
  resolves recorded a count of 1, each thread having read the old file and written
  back the same `+1`. It is now serialized in-process and written atomically (unique
  tmp name + `os.replace`), the same discipline `usage._save_usage` already used, so a
  reader can never catch a torn file either. The count is what `list --usage` shows,
  so losing 29 of 30 was a visible lie about which skills earn their keep.

- **The skill index no longer needs a manual step, and the CLI-only hosts now
  actually get the pointer.** Four gaps that together meant "installed" did not
  mean "working":
  - `mcptoon skills index` was required before `resolve`/`route`/the MCP tools
    would answer anything, and a skill added afterwards stayed invisible until it
    was re-run. The index now builds itself on first use and rebuilds when the
    catalog on disk no longer matches the signature it was built from — a
    stat-only probe (measured 0.25s cold, 0.03s warm for this machine's 1,217
    manifests, against 0.4s for a full parse), so it rides every resolve.
    `list`/`stats` stay strict readers and never build one as a side effect.
    `mcptoon quickstart` also builds it at the end of onboarding, so the catalog
    is answerable the moment the install finishes.
  - The `codex` sync target wrote to `Path.cwd()/AGENTS.md` — the pointer landed
    in whichever project the user happened to be in, or nowhere — and its text
    named only `mcptoon manifest`, never the catalog. It now targets
    `~/.codex/AGENTS.md`, writes a skill pointer, is idempotent, and is gated on
    `--self` like the gateway registration. The undo (`mcptoon off`) removes
    exactly that block, byte-for-byte.
  - `codex` was not in `detect_installed_agents`, so the automatic path never
    reached it. It is now detected by the presence of its AGENTS.md.
  - **Claude Code** was not a sync target at all, though it is the host where the
    MCP handshake was verified working. `~/.claude.json` (flat `mcpServers`, the
    same shape as Cursor) now syncs, and it is detected when the file exists.

### Changed

- **The handshake now points at the skill tool, and costs less.** The `instructions`
  field of the initialize result is the one channel that reaches the model without a
  tool call, and it talked only about the savings line. It now opens by naming
  `mcptoon_resolve_skills`: a list of tools says nothing about *when* to reach for one,
  so an agent that never sees a skill list in its prompt had no reason to call a
  resolver. The same edit tightened the rest of the paragraph, so the whole block went
  from 351 to 314 tokens — the pointer was paid for out of prose, not added on top. The
  directive names the mounted tool rather than the shell command, because the reader
  always has this gateway and may have no shell.

## [0.7.23] - 2026-09-24

### Fixed

- **The nix package could not build 0.7.22.** `TestInstallByName`'s three tests call
  the real MCP Registry and Smithery APIs; the nix build sandbox has no network and no
  CA certificates, so they failed with `CERTIFICATE_VERIFY_FAILED` / DNS errors and
  turned `numtide/llm-agents.nix` PR #9829 red on all three platforms. The calls now
  retry twice and skip on a network-shaped failure only (OSError/RegistryError), so the
  suite passes offline while a genuine error still fails. 0.7.23 exists because that fix
  landed after the v0.7.22 tag; the tag is not moved (PyPI 0.7.22 is immutable).
- **The wheel-size sweep missed the agent-facing surfaces.** The 0.7.22 correction
  reached the READMEs, DEVELOPERS.md and two docs, but `skills/mcptoon/SKILL.md` (the
  copy published to ClawHub and read by other agents) still said 189KB, the live
  `docs/README-details.html` said 206KB / 26 modules / 17,058 lines, the Claude plugin
  command and session script said 189KB, and the two token-waste articles said ~250KB.
  All now state 227KB (28 modules / 18,475 lines where they name those).
  `test_footprint_claims` now covers `docs/README-details.md` and
  `skills/mcptoon/SKILL.md`, and retires every historical spelling
  (128/146/156/179/180/189/190/206/232/233KB) so none can return from an old draft.

## [0.7.22] - 2026-09-24

### Added

- **Four starter skill packs.** `mcptoon install --packs` lists them; `mcptoon install
  --pack essentials` installs one. Each pack is a named bundle of MCP tools plus a
  ready-to-use prompt — `essentials` (files, browser, memory, search), `web-research`,
  `code-review` and `docs`. The packs are **references only**: the wheel ships the pack
  manifest, never the tools, which are installed from npm/pip when you ask. Preview with
  `--dry`. Two research packs need no API key.
- **`mcptoon skills search <query>`** — search the open skills.sh index for a skill by
  what it does, then install the one you pick with `skills add <git-url>`. Falls back to
  the local index when the network is down. mcptoon hosts no marketplace of its own.

### Changed

- **Both READMEs rewritten around two reader paths** — "I just use AI tools" and "I build
  with MCP / agents" — with a plain-language explanation of the token saving up top, a
  CLI-vs-proxy rationale, and the third-party evidence (Anthropic, Firecrawl, Scalekit,
  MCP-Zero) promoted to the top. The five directory badges the rewrite had dropped
  (Manages, AllMCPs, MCPVault, AI Agents Listing, mcpservers.org) are restored.
- **`packs.json` ships in the wheel** via `[tool.setuptools.package-data]`, so the built-in
  packs work from an install and not only from a source checkout.
- **`pyproject.toml` description** now leads with the one-hub positioning.

### Fixed

- **The wheel-size claim was wrong on every surface.** `README` (both languages),
  `DEVELOPERS.md`, `docs/comparison.md` and `docs/tiktoken-benchmarks.md` said the wheel
  was 233KB. It is **227KB** — measured 2026-09-24 against the tree as CI builds it
  (`python -m build --wheel`, confirmed with `uv build --wheel`: 232,828 bytes). The old
  number came from a Windows checkout whose sources were CRLF and whose README was the
  pre-rewrite 581-line version; line endings alone added ~1.4KB of pure overhead inside
  the archive. The `test_footprint_claims` guard now pins 227KB and retires 233KB.
- **Three tests asserted one machine's environment and failed in CI.** The savings-caliber
  test rejected the honest `chars/4` label that appears when tiktoken is absent; the BM25
  legacy-index test read the developer's ambient `~/.mcptoon` index and glossary; the
  DEVNULL-refusal test accepted only the Windows refusal wording. Product behaviour is
  unchanged — the tests now hold on Windows, macOS and Linux, with or without tiktoken.

## [0.7.21] - 2026-09-21

### Fixed

- **mcptoon installed silently and left no trace on the machine.** `pip install`
  has no post-install hook, so the wheel cannot greet anyone, and the only
  self-announcing path was `install.sh` / `install.ps1` handing off to
  `quickstart` — which prints a table and exits. Worse, `sync` and `quickstart`
  only ever wrote *your* servers into each agent's config; mcptoon's own
  `mcptoon serve` gateway was never registered anywhere, so the MCP
  `instructions` field it uses to announce itself to the model fired zero times.
  From a user's seat that reads like a trojan: it installed, and nothing changed.
  Three channels now make its presence visible and verifiable:
  - **Human.** A one-time first-run note (`_maybe_welcome`) prints a short
    "here's what's configured / here's what to run next" block on the first
    interactive command. It stays silent for `--json` / `--toon` / `--slim` (a
    JSON consumer must get clean JSON, and a suppressed welcome does not consume
    the marker), for `serve` / `demo` / `demo-server` / `completion` / help, and
    when `mcptoon config set welcome off` is set.
  - **Agent.** `quickstart` now registers the gateway itself under the reserved
    name `mcptoon`, so agents can see mcptoon and the `initialize` handshake
    delivers its `instructions`. The entry uses `sys.executable -m mcptoon serve`
    rather than a bare `mcptoon`, because an agent may launch with a PATH that
    lacks the user Scripts directory. `quickstart` defaults it on (it is the
    install path, and its whole job is to leave a trace); `mcptoon sync` defaults
    it **off** and opts in with `--self`, because `sync` is routine and silently
    injecting a new server entry on every routine run would be a surprise.
    `mcptoon quickstart --no-self` skips it; a user server already named
    `mcptoon` is never clobbered. Any write that actually changes an agent
    config first drops a `<config>.bak` (only once, and only when the content
    differs), so the pre-mcptoon state is one copy away.
  - **Effect.** `mcptoon status` prints one screen: servers configured, tools
    indexed, the schema compression with its caliber label, calls recorded, and
    whether the gateway is wired into any agent config (`--json` for scripts).
    And `track_call` finally carries a real token count: every call site passed
    no tokens before, so `mcptoon usage` said `Tokens (est): 0` on every machine
    — a tool that sells token savings could never show one. The count now comes
    from `usage.count_tokens`, which delegates to `bench._tokenizer`, so the
    footer, `usage`, `stats` and `bench` quote one caliber, never two.
  29 tests (`tests/test_presence.py`), all local and offline.

### Added

- **The savings line now arrives on its own, on every surface mcptoon controls.**
  The per-turn footer was wired as a *request*: the agent-side directive asked the
  model to run `mcptoon footer-facts` and paste the result. That is a soft channel
  — it works only if an agent reads the directive, remembers it and complies — and
  on a harness that speaks no MCP (DSH, which is why this round exists) nothing
  appeared at all, so the tool whose entire job is compressing the context was
  itself invisible. The line is now *stamped* rather than requested, on the two
  payloads mcptoon already owns, behind one shared implementation:
  - **Every CLI command.** `cli.main()` prints the block to **stderr** once the
    command finishes, so any agent that can run a shell sees it — Codex, DSH,
    Gemini CLI, Aider, anything with a terminal — with no per-agent
    configuration. stderr rather than stdout on purpose: stdout is
    machine-readable for `--json` and `--toon`, and a courtesy line that breaks
    `mcptoon status --json | jq` would be a worse bug than the invisibility it
    fixes. Silent for the stdio servers (`serve`, `demo-server`), where one stray
    write can desynchronise the JSON-RPC stream; silent for `--version` and for
    `footer-facts`, which has already printed the same block on stdout; printed
    only on success, because after a failed command the terminal is already
    carrying a diagnostic. The wrapper catches `SystemExit` because 41 places in
    `cli.py` leave through `sys.exit()` — `mcptoon manifest` among them — and a
    raised `SystemExit` skips everything written after the dispatch.
  - **The first tool result of an MCP session.** `MCPServerBridge._stamp_footer`
    appends the block to the first successful result routed through
    `_make_tool_result`, the single funnel every proxied call passes through. That
    rides the protocol payload rather than a prompt, so it reaches Claude Desktop,
    Cursor, Cline, Windsurf, VS Code Copilot and any other MCP client without
    needing the model's cooperation. **Once per session, not once per call**: the
    block measures 32 tokens on the tiktoken cl100k_base caliber while a full
    catalog compression saves ~5,200, so stamping every result would break even at
    ~162 calls — and a feature that can eat the savings it advertises is not a
    feature. Error payloads are skipped, and an unanticipated upstream shape is
    passed through untouched rather than raising.
  - The new `footer` module is the single source of truth for all of it
    (`facts()` / `line()` / `note()` / `block()` / `enabled()`), and
    `cli._cmd_footer_facts` now delegates to it, so the CLI tail, the MCP stamp,
    `footer-facts` and the model's own line cannot quote different numbers.
    `config.footer_enabled()` still governs every surface at once. Measured cost of
    the CLI half: 171 ms of tiktoken work per command on this 12-server, 95-tool
    machine — accepted rather than memoised, because a cache-stamp key would still
    have had to keep the *age* half live, and 171 ms next to a 15-60 s `status` is
    not the failure mode this feature exists to avoid.
  - 15 new tests in `tests/test_reversible.py` pin the behaviour: the tail lands on
    stderr and not stdout, `--json` stays parseable, `--version` stays byte-clean,
    the stdio servers never stamp, `footer off` silences all of it, a broken footer
    cannot fail the command carrying it, the MCP stamp lands exactly once, and all
    four surfaces quote one identical line. Two of them exist because the first
    draft was wrong: the tail initially sat at the end of `main()`, where
    `sys.exit()` meant it never ran at all — `mcptoon manifest` printed nothing
    extra, which is exactly the bug being fixed.
  - **The line opens with a 🎉 mark.** A savings figure the user never notices is
    the same failure as no figure at all, and a single emoji is the cheapest way to
    make a line of numbers catch the eye. Kept as `footer.MARK` so it can be changed
    or dropped in one place; the text after it stays byte-identical to
    `footer-facts`, and the mark is confined to the human-facing line — `--json`
    bodies and `--version` stay undecorated.
- **`mcptoon footer-facts`** — one line of real savings numbers for a chat footer,
  read from the cached catalog without contacting any server. This exists because
  the agent-side directive asks the model to close a turn with a savings line, and
  the obvious implementation (`mcptoon status`) is unusable in a chat loop: `status`
  refreshes a stale schema cache by spawning every configured MCP server — measured
  at **23s cold against 1.9s warm** on a 12-server machine. A footer that
  occasionally costs 23 seconds is worse than no footer, so `footer-facts` serves
  whatever the cache holds, says how old it is, and stays under half a second even
  with an expired TTL (verified: 0.46s at `MCPTOON_CACHE_TTL=1`, where `status`
  took 15.6s). Its numbers come from the same tokenizer and the same per-tool sums
  as `status` and `stats`, so all three agree.
- **`mcptoon config set lang auto|zh|en`** — the savings line and its caveat now
  have a stated language instead of an implicit one. The question that exposed the
  gap was a plain one: *how does it decide Chinese or English?* It had no answer,
  because the machine's own signals disagree — measured on the author's box, the
  Windows UI language is Chinese (LANGID `0x804`) while the shell exports
  `LANG=en_US.UTF-8`, so "detect it" was a coin flip that could land differently in
  a terminal than under a scheduled task. `config.resolve_lang()` now owns one
  documented order, highest first: the explicit setting > `MCPTOON_LANG` (the same
  escape hatch as `MCPTOON_CACHE_DIR`) > the OS UI language — read from
  `GetUserDefaultUILanguage` on Windows, precisely because `locale.getlocale()` is
  the thing `LANG` overrides > `LC_ALL`/`LC_MESSAGES`/`LANG` > English. An
  unrecognised value falls through to the machine's answer rather than raising: a
  settings typo must not break a command whose whole job is to print a line.
  - Every surface follows the one setting, because they all render through
    `footer.line()` / `note()` / `block()`: the CLI tail, `mcptoon footer-facts`,
    and the first MCP tool result of a session.
  - **The machine-readable handles stay ASCII in both languages** — the `mcptoon:`
    prefix, the word `tokens`, the `[caliber]` suffix and the `note: ` label. A
    handle that changes with the language hands a parsing problem to consumers who
    never asked for one, and `--json` keeps its English note outright: a JSON body
    is data, not a message to a person.
  - The caveat is re-rendered from the figures already in hand (the raw inputs now
    travel with them), so translating the note never re-reads a cache — let alone
    contacts a server — to say the same sentence in another language.
  - 24 tests in `tests/test_lang.py` pin the order itself (including the measured
    `LANG`-versus-OS conflict), both renderings, and that neither language loses the
    handles other suites key on.

### Fixed

- **`MCPTOON_CACHE_DIR` was documented and silently ignored.** `cache.py` built its
  path from `config.CACHE_DIR`, frozen at import, so the setting moved
  `config._cache_dir()` and nothing else — a caller who relocated the cache still
  wrote to the real `~/.cache/mcptoon`. This is the third instance of the same
  class in this project (the destructive commands had it, and it cost a real
  `config.json` once); the path is resolved per call now, and `tests/test_cache.py`
  isolates through the env var instead of patching the constants that hid the bug.
- **The agent directive pointed at a command the model could not run.** It said
  "read mcptoon_usage for the exact figures" — not a command, so the natural
  substitute was `mcptoon status`, with the 23-second refresh above. It now names
  `mcptoon footer-facts`, says why not `status`, and still states the off switch in
  the same breath.
- **A stale figure could be reported as fresh.** `footer-facts` emits a `note` when
  the catalog is incomplete or old, and the first version tested those two conditions
  as `elif` branches — so on a machine with one server that never resolves, the note
  named the missing server and silently swallowed the staleness. Caught on the author's
  machine where the cache was 128 minutes old against a 5-minute TTL and the note read
  as though only the tool count were partial. The line is quoted verbatim into a chat
  turn, so a stale number presented as current is the one failure that matters; both
  caveats now print together.
- **The directive and the line had drifted, so the mark vanished in the wild.** The
  savings feature exists to be *noticed*, and `footer.MARK` was measured, pinned and
  printed — but `serve._INSTRUCTIONS` only asked the model to "quote it verbatim"
  without ever naming what "it" contains, and the DSH-side instruction block showed
  an example line with no mark in it. Measured consequence (2026-09-22): on a machine
  whose footer really printed `🎉 mcptoon: 95 个工具…`, two consecutive turns reported
  the line **without the 🎉** — the one element the feature exists to make noticeable,
  and the first thing a paraphrase drops. The directive now names the payload
  (`🎉 mcptoon:` on the first line plus the `note:` line when present, in whichever
  language it printed), forbids retyping from memory and translating it, and
  `test_instructions_pin_the_mark_and_the_note_line` fails the build if the directive
  ever stops naming `footer.MARK`. The lesson generalises: an instruction that says
  "quote X verbatim" without describing X is a licence to paraphrase it.

- **The exit door: `mcptoon off` and `mcptoon uninstall`.** Presence alone is not
  what makes a silent installer feel like a trojan — a tool you cannot get rid of
  is. The three channels above make mcptoon visible; these make it removable, which
  is the half that was still missing.
  - `mcptoon off` removes **only** the reserved `mcptoon` gateway entry from every
    agent config and nothing else: your own server definitions, comments and
    ordering in those files are untouched, and every file it changes keeps the
    `<config>.bak` that `sync` writes. `mcptoon sync --self` puts it back. `--dry`
    prints what would change without writing.
  - `mcptoon uninstall` prints its complete plan *before* it removes anything, then
    takes the gateway entries back and deletes mcptoon's own bookkeeping (settings,
    the first-run marker, toggles, compression policy) and its cache directory. It
    deliberately **keeps** `~/.mcptoon/config.json` and `config.toml`, because those
    hold the servers *you* configured — silently deleting a user's server list while
    claiming to clean up would be the worst possible version of the surprise this
    release exists to remove. `--no-keep-config` is the explicit opt-in to delete
    them too. `--dry` shows the same plan and stops. Without `--yes`, a
    non-interactive stdin makes it refuse rather than delete silently.
  - The two commands share `sync.remove_gateway_from_agent` / `remove_gateway_from_all`,
    which de-duplicate by the **resolved** file rather than by the reported path
    string: `detect_installed_agents` lists Cursor twice (global + project) and those
    can be the same file, so the old string comparison processed it twice and
    reported "removed from 6 agents" when five files had changed — its own small lie.
    Keying on the resolved path also let `remove_gateway_from_agent` take a `path`
    override, which fixes a real gap: `_agent_config_path("cursor")` only ever names
    the *global* file, so a project-level `.cursor/mcp.json` silently kept the gateway
    entry that `off` had just reported as removed. On this machine the reported count
    went from a wrong 6 to a correct 5, and both behaviours are pinned by tests that
    fail when the override is dropped (mutation-checked).
  - Uninstall resolves its paths through the new `config.state_paths()`, so the
    `MCPTOON_*_FILE` overrides it advertises are honoured by the command that deletes
    things — the one place getting it wrong is unrecoverable. It also split the
    paths into bookkeeping / servers / cache, which is what makes the
    keep-your-servers default expressible instead of implicit.
  - `_safe_rmtree` refuses to recursively delete any directory not named `mcptoon`
    (the only name this project creates) and reports the skip. A destructive command
    should not be one bad constant away from deleting a user's home: if
    `MCPTOON_CACHE_DIR` ever resolved to a parent, an unguarded `rmtree` would take
    everything with it.
- **A first draft of `uninstall` deleted a real `~/.mcptoon`, and the tests did it.**
  Recording this because it is the strongest argument for the rules above. The
  initial `_cmd_uninstall` read its paths from config.py's import-time constants
  (`cfg.CONFIG_DIR` / `cfg.CONFIG_FILE` / `cfg.SETTINGS_FILE`). Those are computed
  once at import, so they ignore the `MCPTOON_*_FILE` env overrides — and the unit
  test that exercises the destructive branch redirects *env vars*, not module
  attributes. The two never met: running `pytest tests/test_reversible.py` deleted
  the developer's real `config.json` (12 MCP server definitions) and `settings.json`.
  Recovery was possible only because `sync` leaves dated backups: the newest
  (`config.json.pre-auto-20260919-175947`) was verified field-by-field against the
  live agent configs — 11 servers, zero mismatches in command/args/env/url — and the
  single server it predated was recovered from Cursor's own config, restoring all 12
  servers and 95 tools. Two independent guards now stand between a test and that
  outcome, and both were mutation-tested (a dead `cfg.CONFIG_FILE` reference was
  added to `_cmd_off`, the guard was confirmed to fail, then the mutation was removed):
  - `_IsolatedHome.setUp` asserts every path `config.state_paths()` returns resolves
    inside the temp directory, and redirects the whole set by `MCPTOON_*` env
    (including the previously non-overridable `MCPTOON_COMPRESSION_FILE`) rather than
    by patching module attributes.
  - `TestDestructiveCommandsReadPathsLate` inspects the source of `_cmd_uninstall`,
    `_cmd_off` and `_cmd_status` and fails if any of them names one of config.py's
    import-time path constants. Reading the source catches a reintroduction even when
    the running environment happens to make the paths look correct.
- **A real front door for the CLI.** `mcptoon --help` now opens with a wordmark and
  a four-command "Start here" block (`quickstart`, `status`, `off`, `uninstall`)
  before the full command list, so the first thing a new user reads includes how to
  see what it did and how to undo it. `mcptoon status` gained the same closing
  section, and `mcptoon sync --self` now prints the undo command on success.
- **`sync` no longer reports agents it did not write.** The same phantom as the
  removal fix above, on the other side of the command: `sync_to_all` iterated agent
  *rows* and called `sync_to_agent(agent["id"])`, but an id maps to one file — for
  Cursor, the global one. So the project-level row produced a second "✓ 13 servers"
  line for a file already written once, and a full run reported "6 agents updated,
  78 servers" where five files and 65 servers is the truth. It now de-duplicates on
  the file it will actually write, which also keeps sync off a project-level
  `.cursor/mcp.json` it would otherwise have to create — writing into whatever
  directory the user is standing in is exactly the kind of unasked-for side effect
  this release exists to remove.
- **`off` and `uninstall` no longer greet you on the way out.** Both joined
  `_WELCOME_EXEMPT`: a first-run note saying "here's what I configured for you",
  printed immediately above an uninstall, is its own small joke.
- **End-to-end tests for the destructive commands, in a home that is not yours.**
  `tests/test_uninstall_end_to_end.py` (10 tests) runs `python -m mcptoon uninstall
  --yes` and `mcptoon off` as real subprocesses against a fabricated home —
  `USERPROFILE` and `APPDATA` relocate the agent paths, `MCPTOON_*` relocate
  mcptoon's own — then asserts the user's server definitions survived on both sides,
  that `--no-keep-config` really deletes them, that a refusal removes nothing, that a
  second uninstall does not crash, that `off → sync --self` is a round trip, and that
  `off` leaves a `<config>.bak` still holding the pre-change state. A shared guard
  re-reads the developer's real `~/.mcptoon/config.json`, `settings.json` and Cursor
  config afterwards and fails if they changed at all — the check whose absence let
  the original incident through.
- **The non-interactive guard is a courtesy, not the safety property.** Pinned
  because finding it out was the hard way: on Windows the NUL device is a character
  device, so `isatty()` returns True for `stdin=DEVNULL` and the
  `not sys.stdin.isatty()` check does not fire. The prompt then runs, `input()` raises
  `EOFError`, the answer becomes empty — which is not "yes" — and it refuses there
  instead. Both routes refuse and neither deletes, and both are now tested separately
  so that "is it safe to run uninstall in a script" never rests on `isatty()`.
- 58 tests (`tests/test_reversible.py`): the surgical undo keeps user servers,
  leaves a `.bak`, writes nothing on `--dry`, tolerates the VS Code `mcp.servers`
  shape, collapses rows that name the same file (in both directions), uninstall
  survives `--dry`, `--yes` and a non-interactive refusal, the sandbox asserts it
  cannot reach outside itself, and the destructive functions are pinned to call-time
  path resolution. It also pins the per-turn footer's two obligations — its numbers
  agree with `status`/`stats`, and it cannot be made to wait on a server — plus the
  cache-dir env var that `MCPTOON_CACHE_DIR` only pretended to honour. 5 more in
  `tests/test_native_tools.py` pin the agent-side
  directive below; 10 more at the process level in
  `tests/test_uninstall_end_to_end.py`.

### Fixed

- **Three commands existed that no user could find.** `mcptoon config`,
  `mcptoon stats` and `mcptoon toggle` were fully implemented, reachable, and
  absent from `--help` and from both READMEs (grep: zero mentions in either).
  `config` is the worst of the three to have lost — it is how a user silences the
  per-turn savings line, so the release that promised "you can switch this off"
  shipped with the switch unfindable. All three are now in `--help`, in both
  READMEs, and on the AI-facing surface (`docs/llms.txt`), which also did not
  mention them. Every existing guard started from `_print_help()` and looked
  outward, quietly assuming the help was complete; the missing direction —
  dispatcher → help — is now covered by
  `tests/test_command_coverage.py::test_every_dispatched_command_is_either_advertised_or_a_declared_alias`,
  with an explicit alias table so it cannot be satisfied by hiding a command.
- **`stats` and `status` disagreed about how much mcptoon saves.** `mcptoon stats`
  — literally titled the token savings dashboard — measured with
  `len(json) // 4  # rough token estimate` while `mcptoon status` used
  `tiktoken cl100k_base`. On the real machine that read 20,306 / 15,292 against
  20,914 / 15,719 for the same catalog. `stats` now shares the one tokenizer, prints
  the caliber, and carries `token_caliber` in its JSON. Nobody had noticed for as
  long as it was true, because `stats` was not in `--help`: the only way to find the
  discrepancy was to already know both commands existed, which is the same
  discoverability failure wearing a different hat.
- **`mcptoon --help` listed `off` twice** and `uninstall` twice (bare, and again as
  `--dry`), and its description column had drifted into two alignment groups —
  everything down to `install` padded to column 42, the rest to 41 — visible as a
  ragged edge in the one block whose whole job is to look like a front door.
  `uninstall` now appears once, in the `Start here` block where a newcomer needs it,
  and the padding is uniform and guarded by a test.
- **cli.py carried a second, drifted copy of the help text as its module
  docstring.** 68 lines, printed by nothing, and already wrong: it still advertised
  `mcptoon uninstall` in its Usage block, listed `policy` twice, and had never heard
  of `config`, `stats` or `toggle`. Replaced with a pointer to `_print_help()`, the
  single source of truth. Two copies of a front door is one copy too many, and the
  stale one is the one people read.

### Changed

- **`status` and `bench` now quote one tokenizer, not two.** `status` measured
  savings with `len(json) // 4` while `bench` used `tiktoken cl100k_base`, so the two
  commands a user runs back-to-back disagreed about the same catalog — `status` said
  `-25%` where `bench` said `-88.3%`. Two calibers for "how much did you save" is how
  a tool loses the argument that its numbers are real, and the smaller number is the
  one that looks like the honest one. `status` now calls `bench._tokenizer`
  directly, labels the figure with the caliber it used (`chars/4` only as a stated
  fallback when tiktoken is absent), and its `--json` gained `tokens_full`,
  `tokens_slim` and `token_caliber` so both sides of the saving are auditable.
- **The agent-side savings line is now expected rather than permitted.** The
  `initialize` `instructions` field asked the model to *maybe* close with one line,
  which in practice meant turns silently dropped it — the same invisibility this
  release is fixing, one layer down. It now says to end every tool-using turn with
  the figure, to take the number from `mcptoon_usage` and never invent it, to load
  the `mcptoon` skill for the per-server breakdown (so "saved compared to what?" has
  a reachable answer), and how to switch the line off
  (`mcptoon config set footer off`) in the same breath as asking for it. A line the
  user cannot silence is the reason it would read as spam.
- **README's first-push path is now `quickstart`, not `bench`.** The 30-second
  "your own numbers" pitch still points at `bench`, but a fresh reader is sent to
  the command that actually configures the machine and announces itself. Both
  READMEs also now state the undo path next to the gateway paragraph.
- Both READMEs, `DEVELOPERS.md`, `ROADMAP.md`, the landing pages and the benchmark
  post carry re-measured footprint numbers (206KB wheel, 16,839 lines, 1194 tests).
  The wheel byte growth was attributed to this session's source changes by comparing
  the deflate delta of `src/mcptoon/*.py`, so the number is not a toolchain artifact.

## [0.7.20] - 2026-09-20

### Fixed

- **HTTP transport announced `Python-urllib/3.x`, and bot filters 403'd it.**
  `urllib` sets `Python-urllib/3.x` when no `User-Agent` is given. Public hosted
  MCP endpoints sit behind bot filters (Cloudflare error 1010 and friends) that
  reject that signature outright — so `mcptoon add <name> --http <url>` configured
  fine, but every later `manifest` / `call` died with `HTTP_ERROR 403` that read
  like a transport bug. The transport now announces `mcptoon/<version>` by
  default, in both `_http_request` and `_http_notify`. A caller-supplied
  `User-Agent` (via `headers=` / `--header`) still wins, and `extra_headers` are
  untouched, so nothing changes for anyone already setting their own UA. 9 tests
  (`tests/test_http_user_agent.py`), mocked opener, no network. Contributed by
  [@mouse-value-add](https://github.com/mouse-value-add) in
  [#20](https://github.com/activeing123/mcptoon/pull/20).

### Changed

- **The package description now names both halves of the toolbox.** It said
  "MCP client … Sync MCP servers across agents"; it now says "MCP tools + agent
  skills … Sync both across agents". The skills half shipped in 0.7.19's README
  and `mcptoon skills`, but the one-line metadata on PyPI, in `server.json` and
  in `gemini-extension.json` still described tools only. No behavior change.
- **`server.json` now points at the measured claim** — "MCP tools + agent skills
  in one zero-dependency CLI: 71,929 -> 581 tokens (-99.2%, measured)" — instead
  of the older "581-token listings, not 71,929" phrasing.

Suite total 1069 passed + 1 skipped; wheel 190KB; zero dependencies.

## [0.7.19] - 2026-09-18

### Changed

- **README opening rewritten for a first-time reader.** The lede now says what
  mcptoon is in plain words — a 189KB CLI that takes over every MCP tool and
  skill on the machine and keeps both out of the context window — instead of
  naming the category. The call to action leads with the command that proves the
  claim on the reader's own machine (`pip install mcptoon && mcptoon bench`, ~30s).
- **Two duplicated intro paragraphs dropped.** The paragraphs under the opening
  code block repeated what the "why" and "how" sections already say (tools are
  not pre-installed, removal is a no-op, the decoupling layer). The sections keep
  the detail; the duplication is gone.
- **The opening code block shows two commands, not four.** `mcptoon add …` and
  `mcptoon manifest` left the hero block because the 30-second quickstart just
  below already teaches both.
- **The three external benchmarks now link to their sources.** The Anthropic,
  Firecrawl and Scalekit figures under "This is not just us talking" each link
  to the original write-up.

No behavior change — docs only. The wheel size and the suite total are unchanged
(189KB, 1059 passed + 1 skipped).

## [0.7.18] - 2026-09-18

### Fixed

- **`mcptoon quickstart` proposed five dead npm packages.** The zero-config list
  sent `npx` after names that no longer exist on the npm registry —
  `@modelcontextprotocol/server-fetch`, `-time`, `-git`, `-docker` and
  `-sqlite` — so on a clean machine the very first `quickstart` came back with
  `npm error 404` / `PROCESS_DIED` for five of the eight servers it had just
  recommended. The official reference servers are split by ecosystem:
  `filesystem`, `memory` and `sequential-thinking` are npm packages, while
  `fetch`, `time`, `git` and `sqlite` are Python packages on PyPI. The npm list
  now contains only packages verified to exist there, the Python servers are
  offered through `uvx` and only when `uvx` is installed, the unmaintained
  `docker` guess is gone, and `mcptoon init`'s sample config no longer ships the
  dead `fetch` entry. This was the same bug class as the 2026-09-05 `demo.py`
  fix; that fix deliberately left the discovery candidates alone, which is why
  `quickstart` kept advertising them.
- **A server that logged more than one pipe buffer deadlocked the `spec="auto"`
  probe (#19).** `_spawn_stdio()` opened the child with
  `stderr=subprocess.PIPE`, and nothing read that pipe while the server was
  alive: a server logging more than a few KB blocked inside `write()`, stopped
  reading stdin and stopped answering stdout, and every request then timed out
  as `RESPONSE_TIMEOUT ... server went silent`. One `server/discover` probe was
  enough to trigger it — the Python reference servers answer that unknown method
  with ~6.8 KB of pydantic validation warnings (measured: 6,793 bytes from
  `uvx mcp-server-time`) — which made `uvx mcp-server-fetch|time|git` look dead
  on a fresh machine while `spec="legacy"` worked, because legacy never probes.
  stderr is now drained continuously on a background thread, in 8 KB chunks via
  `read1` (so a single huge line with no newline is drained too, which line
  iteration would not), and the bounded drained ring feeds `_stderr_tail()`.
  The post-mortem pipe read it replaces was both the reader that was missing and
  a race against process exit.

The release also re-pins the footprint claims, because the fixes moved them: the
wheel is **189KB** (194,028 bytes) and `src/mcptoon/*.py` is **15,697** physical
lines, and the suite total moves to **1,061 tests** (1,060 passed, 1 skipped).
Both README badges, the landing pages, `DEVELOPERS.md`, `ROADMAP.md`,
`docs/comparison.md`, `docs/tiktoken-benchmarks.md` and the shipped skill cards
were updated together — the footprint guard reads all of them, so a partial
update is a red CI.

## [0.7.17] - 2026-09-18

### Added

- **`mcptoon bench` — prove the savings on your own machine, in one command.**
  The README's token claims had a proof, but it needed a clone: the scripts live
  in `scripts/`, which the wheel does not ship. `bench` is inside the wheel, so
  `pip install mcptoon && mcptoon bench` measures both halves at once — tool
  schemas against the name index, and every `SKILL.md` against the resident
  pointer and one lookup. tiktoken is used when present (exact numbers, the ones
  the README quotes); without it the table says "estimate" rather than passing a
  guess off as a measurement. It is read-only: it reads the schema cache and the
  skill index and never writes the usage ledger.
  - The skill half counts one level deep, excludes `_index`, and **de-duplicates
    roots by real path**. On a machine whose agent folders are junctions onto one
    catalog — the common multi-agent layout, and this one — a naive walk counted
    the same catalog four times (3,710,031 tokens instead of 931,339). The skipped
    duplicate count is printed, not hidden.
  - `mcptoon bench --json` emits the same numbers for scripts; `--roots` points
    it at any catalog.

### Changed

- **Both READMEs were rewritten around the two halves of one toolbox.** The old
  text led with MCP and treated skills as an add-on bolted on later. The
  subtitle, the definition, `How it works` and `Works with every AI agent` now
  describe one gateway managing both, in the same words, and a new Technical
  specification section pairs the two sides feature by feature.
  - The self-proof block no longer tells a reader to `git clone`; it runs
    `mcptoon bench`.
  - Three evidence links (Anthropic's engineering blog, Firecrawl, Scalekit)
    became plain-text citations: the evidence stays, the outbound clicks do not.
    No competitor product page is linked anywhere in the README.

### Fixed

- **The wheel-size claim said 180KB; the wheel is 188KB.** This release adds
  `src/mcptoon/bench.py` (~13KB) on top of `skills.py`, and the README — which is
  embedded in the wheel METADATA — grew by ~10KB when it began documenting the
  skills family. `python -m build` now yields 192,988 bytes (188.46 KB),
  identical across builds. All eighteen surfaces that stated the old figure are
  corrected, including the two shipped `SKILL.md` cards and the Claude plugin.
- **The suite total was stale on eight surfaces** after `bench` brought tests of
  its own: `README.md`, `README.zh-CN.md`, `DEVELOPERS.md`, `ROADMAP.md`, both
  landing pages and `docs/tiktoken-benchmarks.md` now read 1049 passed, 1 skipped
  (the passed count, matching the badge convention), and the module/line counts
  moved to 25 / 15,656.


- **Skills became a managed catalog, not just a search index.** v0.7.16 taught
  `mcptoon skills` to index and route a skill catalog. This release adds the
  other half — distribution and lifecycle — so the same one-source-of-truth
  model that already governs MCP servers now governs skills too:
  - `mcptoon skills sync [SRC] [VIEW ...]` distributes a source catalog into
    every agent's skill folder. Views are **links** (a junction on Windows, no
    admin needed), so one edit at the source is instantly visible everywhere and
    there is no second copy to drift. `--copy` forces real directories, `--dry`
    prints the plan without writing. A real directory where a link belongs is
    **archived, never deleted**; removal happens at the source and the views
    follow; a link owned by another manager is reported and left untouched.
  - `mcptoon skills add <name> [--desc D]` and `mcptoon skills remove <name>`
    manage the source. Removal **moves** the skill into a dated archive beside
    the source — a wrong removal is a `mv` back, not a re-clone.
  - `mcptoon skills list [--usage] [--all]` lists the catalog; `--usage` adds
    per-skill hit counts. Counts cover skills mcptoon routed (via
    `resolve`/`route`); a skill an agent loaded directly is invisible, and the
    output says so rather than implying full coverage.

- **The gateway now has a voice.** `serve` returns an `instructions` field from
  the MCP initialize handshake — the protocol's official channel for a server to
  brief the model — so every client that honours it learns what mcptoon is
  without anyone editing a system prompt. The one-line end-of-turn disclosure it
  steers ("mcptoon saved ~N tokens this session") is backed by a new first-party
  tool, `mcptoon_usage`, which returns the real figures, so the model never has
  to estimate them. Turn it off with `mcptoon config set footer off`; the setting
  persists and suppresses the field entirely on the next connection.

- **`mcptoon config [get|set]`** reads and writes gateway settings
  (`~/.mcptoon/settings.json`, separate from server config so a settings write
  can never corrupt a server definition). Unknown keys fail loudly.

- **The catalog manager reached parity with the script it replaces.** Taking over
  from a long-running sync script means matching it byte for byte, not just
  approximately — a derived view that differs by a line ending is a diff the next
  sync has to fight. Four capabilities close the gap, each one learned from a real
  failure in that lineage:
  - `mcptoon skills sync --version-gate` blocks a skill whose content changed but
    whose frontmatter `version` did not, and prints why. It reads the **same**
    ledger file the other manager wrote (`skill_versions.json`, overridable with
    `MCPTOON_SKILLS_LEDGER`), so during a hand-over both reach the same verdict on
    the same bytes. `--force` is the escape hatch (lets the change through and
    rebaselines); a skill with no `version` is warned about rather than blocked;
    the ledger's own files are excluded from the hash so the tool that owns the
    ledger cannot gate itself forever.
  - `mcptoon skills sync --derived roo|opencode|all` regenerates the flat
    `<slug>.md` views (plus each skill's `.py` attachments as `<slug>_<file>.py`)
    that Roo and OpenCode read. Output is byte-identical to the incumbent's — 422
    files per view verified against the live folders — including the platform line
    endings a text-mode write produces. Stale entries are moved to the graveyard,
    never deleted.
  - `mcptoon skills remove --tombstone` commits the removal so a two-way git sync
    cannot resurrect a deleted skill. The commit is **path-scoped**; a whole-repo
    `git add -A` is refused on purpose, because the repo holding a real skill
    source routinely has hundreds of unrelated edits in flight and sweeping them
    into a "tombstone" is how one manager silently commits another session's work.
  - `--archive DIR` points drift and removals at a shared graveyard, so a
    rollback is the same `mv` whichever manager performed the removal.

### Fixed

- **`mcptoon skills` was invisible in `mcptoon help`.** The command family worked
  and was tested, but the top-level usage block never listed it — so the headline
  feature of this release could not be discovered from the CLI at all. The block
  now carries the four common forms (`list`, `resolve`, `sync`, `add|remove`), and
  `tests/test_command_coverage.py` fails the build if a command the help advertises
  is missing from either README.

- **Both READMEs never documented the skills catalog.** The `skills` family was
  absent from the "All commands" block and had no section of its own, even though
  it is what this release is about. `discover`, `init`, `health` and `policy` were
  missing from the list too. All are now documented, and the new coverage guard
  keeps the README and the CLI in step.

- **The wheel size claim said 156KB; the wheel is 179KB.** This release adds
  `src/mcptoon/skills.py`, a new ~68KB module, which grew the wheel from 155.5 KB
  to 179.4 KB (measured with `python -m build`, identical across builds). Thirty-odd
  surfaces still advertised the old figure — README (both languages), the landing
  pages, `docs/comparison.md`, `docs/tiktoken-benchmarks.md`, the shipped skill card
  and the Claude plugin scripts. All are corrected, and the footprint guard's
  `WHEEL_KB` constant with them, so the guard stops pinning a stale number.

- **The landing pages advertised v0.7.16 to crawlers.** Both `docs/index.html` and
  `docs/index-zh.html` still carried `"softwareVersion": "0.7.16"` in their JSON-LD
  block while the visible copy said 0.7.17.

- **`_index` is no longer published as a skill.** The vault keeps its index card
  at `skills/_index/SKILL.md`; it carries a SKILL.md but is not a skill. mcptoon
  walked into it and would have written a phantom `_index.md` into every derived
  view — caught by the byte-parity check against the live `~/.roo/commands`, which
  had 371 files to mcptoon's 372. The name is now skipped everywhere a tree is
  walked, matching the incumbent's behaviour in all 13 of its walkers.

- **The footprint guard could not see a comma-glued test total.** Its regex
  required whitespace before the separator, so a line reading `956 passed, 1
  skipped` never matched and a stale suite total hid in the README for two days.
  The pattern now tolerates optional whitespace on both sides, and a regression
  test pins every separator spelling.

## [0.7.16] - 2026-09-17

### Fixed

- **A dead server now reports why it died.** When a configured server's command
  fails at startup — the common case being `npx` on a package that no longer
  exists on npm (E404) — the write to its dead stdin raised `[Errno 22]` on
  Windows, and the real cause was sliced away by three stacked truncations: the
  stderr reader kept the *first* 500 bytes, the error cell capped at 100 chars,
  and the manifest printer at 60. A failing `npx` prints a wall of Node
  `NODE_TLS_REJECT_UNAUTHORIZED` warnings first and its `npm error 404` last, so
  users saw the warning and never the diagnostic. `client._salient_stderr()`
  now drops that boilerplate and keeps the end of stderr (where process errors
  are printed), and the caps are widened to 300/200. Found 2026-09-17 during the
  Windows first-install field test, where 3 of 13 configured servers died this
  way. Pinned by `tests/test_dead_server_diagnostics.py`.

## [0.7.15] - 2026-09-17

### Added

- **`docs/llms.txt` is published on the Pages site.** Agents that look for the
  llms.txt convention can now discover the project, the measured numbers and the
  canonical entry points without scraping the landing page.
- **`server.json` now carries `title` and `websiteUrl`.** The MCP Registry record had
  only the five required-ish keys; the schema also defines `title` (display name) and
  `websiteUrl` (homepage), and the landing page now exists to point at. Note for the
  next teardown: the schema has **no `license` field** — an earlier note that said to
  add one was reading a different registry's schema. Both new fields are pinned by
  `tests/test_registry_sync.py` so a later edit cannot quietly drop them.
- **Both READMEs carry the mcpservers.org badge.** The directory approved the listing
  on 2026-09-15 and asks listed projects to show the badge; it was deliberately held
  back until a release so the README was not touched outside one.

### Changed

- **Both READMEs lead with the two things a reader is deciding on.** The hero now
  states the two pain points — tool schemas eating the context window, and the same
  MCP servers being configured once per agent — before the badges, and the install
  line sits directly under them. Everything below is unchanged in substance.
- **The demo no longer contradicts itself.** One screen used to promise "Install
  1,000 MCP tools, 0 token schemas" while the table below it measured 255 tools at
  581 tokens. The banner now carries the measured pair, each tier keeps its own
  number, and a guard fails if the retired claim comes back.

### Fixed

- **The suite total was stale on six surfaces.** `README.md`, `README.zh-CN.md`,
  `DEVELOPERS.md`, `ROADMAP.md` and both landing pages advertised `925 passed` while
  the suite had moved on — the guard added in the previous change brought tests of its
  own. All six now read the current total; the two landing pages were regenerated
  through the documented pipeline rather than hand-edited.
- **The suite-total guards now allow only what a skip can explain (one),** down from a
  gap of five. The wide gap was what let the stale total above pass unnoticed, and the
  tighter bound caught a second drift while this change was being written. Both the
  README badge guard and the all-surfaces guard were tightened. The number they judge
  is the collection count, so it does not vary with which tests a given OS skips.
- **A version guard no longer breaks Python 3.10.** The check added on 2026-09-17 read
  `pyproject.toml` with `tomllib`, which only exists on 3.11+, so CI went red on the
  two 3.10 jobs the moment it landed. It now parses the version with a regex, the way
  `test_registry_sync.py` already did for exactly this reason.

## [0.7.14] - 2026-09-14

### Added

- **`serve` now publishes three tools of its own.** `mcptoon_manifest`, `mcptoon_servers`
  and `mcptoon_health` answer from state the bridge already holds: no upstream servers, no
  API keys, no subprocesses, all three declared `readOnlyHint`. Until now `tools/list`
  carried only what configured servers exposed, so a gateway started with an empty config
  - every first run, and every registry that introspects us - looked like a tool-less
  server. An upstream tool that claims one of these names still wins.
- **The demo server's eleven tools declare what they return.** Each carries an
  `outputSchema` whose fields are documented one sentence at a time, and answers
  `tools/call` with `structuredContent` beside the text block, as MCP pairs them. The
  notes are short so that they pass the gateway's budget whole and reach a client
  unchanged. Tests assert the schema against the handlers, so a field that stops being
  returned fails the suite rather than shipping as a lie.

### Changed
- **`tools/list` descriptions are no longer cut to their first sentence.** The old rule
  kept one sentence and hard-cut at 120 characters, which deleted the guidance an agent
  selects tools with — "when to use it", "call the other tool instead", "this will not
  tell you X" are never the first sentence — and could stop mid-word, leaving a fragment
  that was no longer a claim. The budget is now two tiers: 360 characters / up to 3
  sentences for a tool, 200 / up to 2 for a parameter (a schema repeats that allowance
  once per property). Sentences are taken in the server's own order and only whole ones,
  short text passes through byte-identical, and no keyword ranking is used, because
  scoring on English words would quietly rank non-English descriptions lower. Measured
  on this repo's demo corpus (tiktoken `cl100k_base`): `tools/list` costs 83.9% of the
  native listing instead of 76.7% — 7.2 points of savings traded for more than double
  the surviving description text. Schema keys are still stripped, `call_tool` still
  validates against the full schema, and the `--slim` / `--compact` CLI figures are
  untouched (`slim_toon` never carried descriptions). ADR 0006 carries the amendment.

### Fixed
- **`serve` stops erasing declared MCP fields from `tools/list`.** The compactor
  rebuilt every definition from three fields, so a server's `title`, its
  `outputSchema` and the `openWorldHint` annotation vanished in transit: the client
  asked for the contract and got a shorter version of it instead, with the return
  shape left to guesswork. Those fields now pass through (the schema inside
  `outputSchema` is still compacted, and a server that declares nothing gains
  nothing).

## [0.7.12] — 2026-09-14

### Added
- **`mcptoon demo-server` — a built-in MCP server that needs nothing but Python.**
  Eleven tools, standard library only, speaking MCP over stdio: echo, TOON
  encode/decode, format comparison, token estimation, tool-schema slimming, manifest
  indexing, benchmark rows, agent config targets, config validation, runtime
  description. Add it with
  `mcptoon add demo --stdio python -m mcptoon demo-server`.

  Why it is in the package at all: hosted quality scores are computed by a sandbox
  that starts your server and calls `tools/list`. Ours was seeded with
  `npx -y @modelcontextprotocol/server-everything`, and the Python-only image has no
  Node in it — the seed resolved to **zero tools**, so the exam was handed a blank
  sheet (measured 2026-09-14). The same sandbox, same PATH, same empty home directory:
  the old seed lists 0 tools, `demo-server` lists 11.

  It changes nothing about the architecture. It registers no server, writes no
  config, opens no file, spawns no process, and touches no network; `mcptoon serve`
  with an empty config still lists zero tools, because the bridge is still a proxy and
  not a runtime. Both properties are pinned by tests, not by promises. The tool
  descriptions were written against the published TDQS rubric (verb first, a named
  sibling as the boundary, parameters described, limits disclosed) and the mechanical
  part of that rubric is now asserted in CI.

### Changed
- Footprint claims refreshed to measured values: 146KB wheel (was 128KB), 22 modules
  (was 21), 12,634 physical lines (was 11,750). Both READMEs, `DEVELOPERS.md`,
  `docs/`, the skill files and `tests/test_footprint_claims.py` move together.
- Both READMEs state the one exception to "mcptoon bundles nothing": the package ships
  a self-demo, and it reaches your context only if you add it deliberately.

### Testing
- `tests/test_demo_server.py` — 43 cases, 104 subtests: handshake, protocol fallback,
  notifications, stateless `tools/list`, every tool called in-process, the error paths,
  a real subprocess over stdio (including non-ASCII under a cp1252 console), the TDQS
  hard gates with a negative control proving the guard fires, the inlined benchmark
  rows compared against `assets/benchmark_tiktoken.json`, and a source-level check that
  the module imports no I/O, process or config machinery.

## [0.7.11] — 2026-09-14

### Fixed
- **`--help` no longer runs the command you asked about.** `mcptoon quickstart --help`
  executed the entire onboarding flow and wrote what it discovered straight into
  `~/.mcptoon/config.json` (measured on this machine: 4 servers in, 13 out);
  `mcptoon manifest --help` ignored the flag too and went out to every configured
  server, still running two minutes later. A newcomer probing the CLI was mutating
  their machine, or waiting on a network round trip, before reading a single line of
  help. Any `-h`/`--help` after a command now prints help and returns; `demo` and
  `serve` keep their own, richer help pages. (`cli.py`, `tests/test_help_shortcircuit.py`)
- **Real flags stopped being warned about.** `demo --quick`, `demo --keep` and
  `serve --auth` are implemented inside their own modules but were absent from the
  central registry, so `mcptoon demo --quick` — the exact line the demo prints as its
  own usage — opened with `mcptoon: unknown option '--quick' ignored`. `KNOWN_FLAGS`
  is now pinned against flag literals across the whole package, not just `cli.py`.
- **The copy-paste example on the front page installed a package that no longer
  exists.** `@modelcontextprotocol/server-fetch` is gone from npm (E404 confirmed
  against registry.npmjs.org on 2026-09-14), yet it was still the "add any MCP
  server — one command" line in both READMEs, in `docs/tiktoken-benchmarks.md`, in
  `DEVELOPERS.md`, and in the two places the CLI itself tells a server-less user what
  to run next. `demo.py` has carried a comment forbidding it since 2026-09-05; nothing
  kept the *prose* honest. Examples now use `@modelcontextprotocol/server-everything`
  (npm 2026.8.31), each one re-run end to end before it was written down.
- `serve`'s non-loopback refusal named a `--host` flag that has never existed; it
  names `--listen`, which is what it gates.

### Added
- README (EN + zh-CN) prints the **verbatim output of `mcptoon demo --quick`** — the
  30-second proof can now be read before it has to be trusted.

### Documentation
- `DEVELOPERS.md` (stuck on v0.7.5 / 730 tests) and `ROADMAP.md` (stuck on v0.7.2)
  headers refreshed; test-count badges follow the suite.

## [0.7.10] — 2026-09-12

### Fixed
- `manifest --full` now surfaces each parameter's `enum` and `default`
  (`{url|back|forward|reload}`, `=png`). Before, the human-readable full view
  dropped them, so an agent could emit a syntactically-valid but *semantically
  inert* call — e.g. `navigate_page` without `type=url`, a silent no-op. Costs
  +87 tokens on `--full` (still ~68% under native); the default compact/`--slim`
  tiers are unchanged.

### Added
- `validate_args` now rejects a scalar value that is not in the property's
  `enum` (previously required + type only), closing a serve-mode gateway blind
  spot where a wrong discriminator (`colorScheme:"PINK"`) was forwarded verbatim.
- Schema cache now stores a **content fingerprint** (sha256 of tool names +
  required-arg lists, hardened against malformed/`null` schemas).
  `set_cached_tools` reports whether the callable surface actually changed, and
  `serve`'s parallel manifest refresh logs tool-set drift from that signal — no
  payload diffing. (`cache.py`, `serve.py`, `tests/test_cache.py`)

## [0.7.9] — 2026-09-11

### Fixed
- `mcptoon health` no longer crashes on HTTP-transport servers: health passed
  `http_url=` to `MCPClient`, which only accepts `http=`, so every HTTP server
  check died with `TypeError` instead of reporting a status (#18, reported by
  @examosa). Regression tests now construct a real `MCPClient` with the exact
  kwargs health passes — the old suite stubbed the whole class, which is how
  this slipped past 792 green tests.

### Added
- `mcptoon doctor` prints a one-time GitHub star hint after a fully healthy
  run. Human output only: at most once per machine (cache marker), never in
  CI, suppressible via `MCPTOON_NO_STAR_HINT=1`; failing runs and structured
  outputs stay untouched.

## [0.7.8] — 2026-09-09

### Added
- `mcptoon demo` next-steps now push `mcptoon sync` (push the config into the
  agents you already run) before the star ask — the trial→adoption move from
  the conversion playbook. Pinned by `tests/test_demo.py`.
- **Per-tool compression policy** (`mcptoon policy`): pin how each tool's
  results are compressed — `raw`/`json` protects results that must never be
  compressed (images, base64, binary), `toon`/`compact`/`slim` forces a shape
  for one chatty tool, `server:*` sets a server-wide default. Applies to
  explicit `mcptoon call` runs and to the `mcptoon serve` bridge; explicit
  format flags always win. Stored in `~/.mcptoon/compression.json`
  (`MCPTOON_COMPRESSION_FILE` redirects it).
- README (EN+zh): "The industry converged on the same answer" — Anthropic's
  advanced-tool-use numbers (TST -85% definitions, PTC -37% orchestration) and
  MuleSoft's gateway adopting TOON as external validation, with source links.
- `skills/mcptoon/SKILL.md` at the repo root: the cross-agent distribution
  copy of the plugin skill (skills.sh-compatible layout), guarded to stay in
  sync with the plugin's trigger surface.

### Fixed
- publish-mcp.yml now waits for PyPI to list the released version before
  publishing the registry record — kills the race that needed manual
  workflow_dispatch retries on 0.7.6 and 0.7.7.

## [0.7.7] — 2026-09-08

### Fixed — the 0.7.6 wheel reported the wrong version

`pip install mcptoon==0.7.6` produced a wheel whose metadata said 0.7.6 but
whose `mcptoon --version` printed 0.7.5: the release bumped
`pyproject.toml` and `server.json` but missed the hardcoded `__version__`
in `src/mcptoon/__init__.py`. Caught by the post-release smoke test (fresh
venv against the official index) — which is now part of the written
release checklist, not just habit.

- `__version__` is 0.7.7 and matches the packaged metadata.
- `tests/test_registry_sync.py` now pins `mcptoon.__version__` against
  pyproject, so the next bump updates all of them or fails CI.

## [0.7.6] — 2026-09-08

### Added — stateless-first serve bridge + SEP-2549 CacheableResult (2026-07-28 GA server surface)

v0.7.0 brought the client side of the 2026-07-28 revision (spec negotiation,
`_meta` requests, `Mcp-Method`/`Mcp-Name` headers, MRTR). The GA spec's
server-side surface is now covered by the bridge (`mcptoon serve`):

- **Stateless-first**: the initialize handshake is no longer required. A
  modern client may call `tools/list` without ever sending `initialize`
  (the handshake still works for legacy clients, unchanged). Requests are
  self-describing: `_meta` with `io.modelcontextprotocol/protocolVersion`
  (or the pre-GA draft `protocolVersion` key) is honored on any request,
  and an unsupported version there is rejected with `-32022`
  (UnsupportedProtocolVersionError).
- **`server/discover` RPC** (SEP-2575): advertises `protocolVersions`,
  `capabilities` (with the GA `extensions` field) and `serverInfo`. No
  config load, no server startup — safe to probe up front.
- **CacheableResult (SEP-2549)**: `tools/list`, `prompts/list`,
  `resources/list` and `resources/read` results carry `ttlMs` and
  `cacheScope`. Defaults: 300000 ms / `public`; override via
  `MCPTOON_LIST_TTL_MS` and `MCPTOON_LIST_CACHE_SCOPE` (invalid values fall
  back safely). Clients can cache tool catalogs across reconnects, keeping
  upstream prompt caches stable.
- **`resultType: "complete"`** on every ordinary result (initialize,
  discover, ping, health, tools/list, prompts/list, resources/list,
  resources/read, tool call results and tool errors) per the GA results
  taxonomy. `input_required` (MRTR) behavior is a client-side concern and
  unchanged.
- 19 new tests (`tests/test_v076_stateless_serve.py`); README badges and
  counts updated.

### Added — official Claude Code plugin (`claude-code-plugin/`)

The whole mcptoon experience, installable inside Claude Code in one line:

```
/plugin marketplace add activeing123/mcptoon
```

- **SessionStart hook** (`scripts/session_setup.py`): reports CLI status on
  every session start; on the very first session auto-installs the
  zero-dependency wheel via pip (seconds, nothing else pulled in) and
  writes a one-time marker. Never raises - a broken environment cannot
  break the session. Cross-platform: `commandWindows` ships in
  `hooks/hooks.json` for native Windows sessions.
- **`.mcp.json`** wires the `mcptoon serve` bridge into the host session,
  so tool discovery arrives pre-compressed.
- **`skills/mcptoon/SKILL.md`** teaches the agent when and how to use the
  CLI (`manifest` / `inspect` / `search` / `call --auto` / `doctor`),
  including the rule to never quote savings numbers it did not observe.
- **`/mcptoon-setup`** command for guided manual setup and repair.
- Root `.claude-plugin/marketplace.json` turns this repository into a
  one-command marketplace. Guarded by `tests/test_claude_plugin_package.py`
  (10 tests): JSON validity, Windows hook variant mandatory, frontmatter
  trigger words, canonical-claims-only (banned-number blacklist shared
  with `test_footprint_claims.py`).

### Changed — 0.7.5 compatibility layer rollout to 0.7.6

Nothing to roll back; see the entries above. Test count grew 759 → 769.

## [0.7.5] — 2026-09-05

### Fixed — the documented way to reproduce the numbers did not exist

`mcptoon manifest --compact --tokens` was quoted in README.md, README.zh-CN.md,
DEVELOPERS.md, both articles, `assets/benchmark.html` and both token charts as the
way to verify the headline figures. `--tokens` was never implemented, and the parser
dropped unknown long options silently — so the command printed a listing and no
count, and nobody noticed.

- Unknown long options now warn on stderr
  (`mcptoon: unknown option '--tokens' ignored - see 'mcptoon --help'`) and are still
  passed through unchanged, so no existing behaviour shifts.
- `tests/test_cli_flags.py` pins the allowlist against the CLI source in both
  directions: a new option missing from `KNOWN_FLAGS` fails, and a dead entry fails.
- `scripts/bench_tokens.py` is the real reproduction path. It measures the tool lists
  cached on your machine with tiktoken (`cl100k_base` and `o200k_base`) across raw
  JSON, `--slim` and `--compact`, and prints the savings per format. tiktoken is a
  dev-only import; the runtime package is still stdlib-only.
- Every "reproduce it yourself" line now points at that script.
- `mcptoon --version` / `-V` print the installed version; they used to fall through to
  "Unknown command: --version".

### Fixed — stale savings figures in shipped text

- `--slim` was described as saving 93% (the pre-2026-08-12 artifact figure) in three
  `cli.py` help strings, in `output.py`, in `docs/integrations/codex.md` and in the
  `mcptoon demo` next-steps hint. Measured it is **88.5%**.
- `--compact` was described as "~20 tokens for 96 tools"; measured it is
  **~2.3 tokens per tool** (581 for 255).
- `docs/tiktoken-benchmarks.md`: removed the row "Compact (30 names) = 63 tokens,
  99.8%", which measured a listing truncated at 30 entries, and labelled its 39,964
  baseline as *Sample A* against the canonical *Sample B* (71,929 → 581).
- `assets/benchmark.svg` still charted 90,804 → 117 ("99.9%"); every bar is now
  regenerated from `assets/benchmark_tiktoken.json`.

### Fixed — README links and images were dead on PyPI

Warehouse resolves relative targets against the project page, so all 15 relative
links and images in README.md resolved to `https://pypi.org/project/mcptoon/<file>`
and 404'd. They are absolute now, and `tests/test_readme_links.py` keeps them that way.

### Changed — the English README no longer embeds Chinese-language assets

- `assets/token-savings-en.svg`: English chart for README.md (the Chinese original
  stays with README.zh-CN.md).
- `assets/demo-en.gif`: English terminal demo, rendered from a real
  `pip install mcptoon` + `mcptoon demo` transcript captured on a clean virtualenv;
  `scripts/make_demo_gif.py` holds the transcript and does the rendering, so only the
  frame pacing is synthetic.
- `assets/benchmark.html` carries a "superseded snapshot" banner pointing at the
  current caliber instead of silently showing old numbers.

### Fixed — Windows-only flake in the HTTP auth suite

`tests/test_v073_http_security.py` failed about one run in five on Windows with
`ConnectionAbortedError [WinError 10053]`. The scenario is the point of the test: the
server answers 401 *before* reading the request body, and the Windows stack aborts the
connection while the client is still uploading, so urllib surfaces a transport error
instead of `HTTPError`. `_do()` now retries that abort — bare, or wrapped in `URLError`
— with a short backoff, keeping the assertion about the response the server produced
rather than how the transport reported a rejected upload. 15 consecutive green runs
verified.

## [0.7.4] — 2026-09-05

### Fixed — `mcptoon demo` broken on every machine without a stale npm cache

`demo.py` spawned `npx -y @modelcontextprotocol/server-fetch`, a package
that no longer exists on the npm registry (E404, verified 2026-09-05).
The server died instantly; the client surfaced a bare
`PROCESS_DIED failed writing ... [Errno 22]` (Windows) or broken pipe
(POSIX) with the real `npm error 404` swallowed by the error path.

- demo now runs the official `@modelcontextprotocol/server-everything`
  reference server and its `echo` tool — self-contained, no API key,
  no network fetch.
- `PROCESS_DIED` from the stdio write path now includes the server's
  stderr tail. The tail is drained once and cached (`_stderr_tail`) so
  every failure along the probe → legacy-handshake fallback chain
  carries the same diagnostic; the read runs in a 1s-capped helper
  thread so a live server can never block the request path.
- demo benchmark table aligned with `assets/benchmark_tiktoken.json`
  (255 tools: 71,929 → 581 tokens, −99.2%); the old hardcoded
  90,804 → 117 numbers predated the 2026-08-12 honest re-benchmark.

Tests: `tests/test_demo_dead_package.py` (6).

### Fixed — `mcptoon manifest --compact` truncated the tool index

For a manifest-shaped input (`{server: [tool names]}`), the compact encoder
fell through to `json.dumps(...)[:200]`, producing a headless JSON fragment
with ~9 tool names, no closing brace and no "more" hint — an agent using
`--compact` for discovery silently saw only the first handful of tools.
The manifest shape now expands to the FULL `server: n1, n2 · …` name index
(no truncation, no JSON), matching the documented −99.2% claim (581 tokens
for 255 tools). Scalar/dict-without-name behavior is unchanged.

Tests: `tests/test_output.py::TestRender` (3 regression tests).

### Docs — benchmark numbers unified to the measured 581 / −99.2% caliber

The "255 tools = 123 tokens" figure was a 30-item truncation artifact from
the benchmark harness; the full name index of the same 255-tool config
measures 581 tokens (−99.2% vs 71,929 raw JSON). README (en/zh), FAQ,
DEVELOPERS.md, comparison.md, articles (en/zh), token-savings.svg,
benchmark_tiktoken.json, server.json, plugin skill copy, pyproject
description and the demo table now all carry the measured 581 / 99.2%
figures. Historical CHANGELOG entries are preserved as-is.

### Fixed — stdio hang: silent servers can no longer freeze the client

Root cause found on 2026-09-03 while investigating "tool calls broke after
the v0.7.3 update": the update was innocent. The real defect was old —
`_stdio_request()` read server responses with a blocking
`stdout.readline()` that had **no deadline**. A server that stays silent on
the `server/discover` probe (e.g. `mcp_server_fetch` 2026.8.18, which sends
nothing at all — not even a `-32601` error) hung the client **forever**.
Any command that enumerates every configured server (`doctor`, `manifest`,
`discover`, `--auto`) could be permanently stuck by one dead config entry.

- **Response pump thread**: a background thread now owns stdout and routes
  every JSON-RPC response to a per-id queue (`_stdio_pump`, module-level
  and directly testable). Requests wait on the queue with a deadline —
  silence now surfaces as `MCPError("RESPONSE_TIMEOUT")` instead of a
  lifetime hang. Late responses for timed-out requests are parked in a
  lost-and-found deque instead of poisoning the next request.
- **EOF wakes all waiters**: a dead server process fails fast with
  `PROCESS_DIED` instead of holding requests until their full timeout.
- **Probe deadline capped at 10s**: `server/discover` probing uses
  `min(timeout, 10s)`, so `spec="auto"` fallback to the legacy handshake
  costs seconds, not the full request timeout. Servers answering the probe
  within 10s still negotiate modern mode (slow-but-alive is preserved).
- **Request-level timeout plumbing**: `_stdio_request(payload, timeout=)`
  accepts the per-request deadline (HTTP transport already did).

Tests: `tests/test_v074_stdio_timeout.py` (12) — real-subprocess
reproductions of the silent-server hang, EOF fail-fast, slow-probe
negotiation (3s stays modern / 12s falls back), lost-and-found parking,
plus fake-process pump routing unit tests. Suite total: 682 (+12).

## [0.7.3] — 2026-09-02

### Security — HTTP serve hardening (red-team findings, 2026-09-02)

Findings from an adversarial security review of `mcptoon serve --http`.
Found via line-level code audit; each fix ships with reproduction tests
(`tests/test_v073_http_security.py`, 30 tests).

- **Loopback-by-default binding**: bare `--http` / `--listen :8080` now binds
  `127.0.0.1` instead of `0.0.0.0`. A network-exposed, unauthenticated MCP
  gateway is no longer one flag away by accident.
- **Non-loopback bind requires auth**: `--listen 0.0.0.0:9090` without
  `--auth` is now refused outright (exit 2) instead of silently serving your
  tools to the whole LAN. The risky combination can no longer be constructed.
- **Bearer `--auth` without value auto-generates** a secure token
  (`secrets.token_urlsafe(32)`), printed to stderr exactly once
  (Jupyter-style). `MCPTOON_AUTH_TOKEN` env var still honored.
- **Auth checked on GET too, before body parsing**: `/health`, `/status`, `/`
  previously skipped the token check; POST parsed the request body before
  verifying auth. Both closed — a bad token now short-circuits with 401
  before any body is read.
- **Browser CSRF / DNS-rebinding guard**: `Origin` and `Host` headers are
  validated on every request (403 when they don't belong). curl, agents and
  scripts that send neither header are unaffected; the attack surface is
  browser pages, which always send both. Extra hostnames can be allowlisted
  via `MCPTOON_ALLOWED_HOSTS`.
- **Content-Type gate**: POST with `text/plain` or `multipart/form-data`
  (browser form-post CSRF carriers) → 415. `application/json`, absent
  headers and curl-style raw posts still accepted.
- **`prompts/get` poisoning guard**: plugin SKILL.md bodies returned by
  `prompts/get` previously bypassed the injection scanner entirely. The same
  heuristic now runs; a poisoned skill raises MCPError -32003.
- **`_check_poisoning` hardening**: full-text scan (the old first-5000-chars
  truncation was a bypass), NFKC normalization (defeats fullwidth homoglyphs),
  zero-width character stripping + density signal (defeats `ig\u200bnore`
  splitting), and a Chinese indicator list. Still documented as a heuristic
  safety net, not a security boundary.

### Changed

- `run_serve --help` exits via `SystemExit(0)` (was plain return)
- New test-suite total: 660 passed (+30 security tests)

## [0.7.2] — 2026-09-01

### Added — first-run delight (beginner-friendly output)

- **`mcptoon quickstart` celebration**: after a successful setup, quickstart now
  closes with a big-number payoff — "🎉 N tools ready across M servers!" —
  followed by a two-command "Now you can" block (`sync` to write configs into
  every agent, `serve` to expose all servers as one stdio gateway).
  `--dry` mode stays sober (no celebration, plain next-steps only).
- **`mcptoon demo` before/after headline**: the token comparison now leads with
  one plain sentence — "📊 SAME data, X% fewer tokens: 12,400 → 117" — before
  the detailed table, and the benchmark ends with a "Now you can" checklist
  (one config for every agent, one gateway, zero schema tokens).
- **One-line installers**: `install.sh` (macOS/Linux/WSL, pipx → pip --user →
  PEP 668 venv fallback) and `install.ps1` (Windows, py launcher detection,
  PATH fix-up) — both end by handing off to `mcptoon quickstart`:
  ```bash
  curl -fsSL https://raw.githubusercontent.com/activeing123/mcptoon/main/install.sh | bash
  ```
  ```powershell
  irm https://raw.githubusercontent.com/activeing123/mcptoon/main/install.ps1 | iex
  ```
- **Official first-party plugin** `plugin/mcptoon-skills`: three SKILL.md files
  (connect / authoring / triage) that teach any agent how to drive mcptoon.
  Install it and the skills appear as MCP prompts through `mcptoon serve` —
  mcptoon eats its own Agent Plugins dog food.

### Fixed

- Plugin skills are exposed as MCP prompts by `mcptoon serve`
  (`prompts/list`, `prompts/get`; capability advertised in initialize) —
  shipped in 0.7.1 codebase, documented from 0.7.2.

## [0.7.1] — 2026-08-31

### Added — Agent Plugins Specification 1.0.0 support

mcptoon now installs, validates and manages the new cross-vendor AI agent
plugin standard (https://agent-plugins.org — backed by Amazon, Cursor,
Microsoft, OpenAI and Vercel). The spec deliberately leaves installation,
distribution and cross-agent sync undefined — mcptoon fills exactly that gap:
install once, every agent can use it.

- **`mcptoon plugin scan <dir>`**: strict read-only validation per spec 1.0.0 —
  closed manifest schema (`$schema` pinned to 1.0.0; 1.1.0 drafts rejected),
  name rules (1-64 chars, no `--`/`..`), three-variant closed union for
  `mcpServers` (stdio / streamable-http / sse), single-token commands
  (no shell strings, no expansion), HTTPS-only non-loopback URLs, no
  credentials in headers, path-escape checks on `./` commands.
  Failure boundaries follow the spec: structural problems are fatal;
  a broken server entry skips that entry only.
- **`mcptoon plugin install <dir> [--force] [--no-sync]`**: scan → copy to
  `~/.mcptoon/plugins/<name>/` → merge `mcpServers` into `config.json` under
  collision-free `<plugin>:<server>` namespaces → trigger the existing sync
  flow to every agent. **The pivot**: mcptoon is the installer, so
  `${PLUGIN_ROOT}` / `${PLUGIN_DATA}` are pre-expanded into absolute paths at
  merge time — agents need zero plugin-loader support.
- **`mcptoon plugin list` / `mcptoon plugin remove <name>`**: registry-backed
  (`~/.mcptoon/plugins.json`); removal prunes the namespaced entries from
  mcptoon config AND every agent config it reached (sync merges, it never
  deletes — pruning closes that gap). The persistent data dir
  `~/.mcptoon/plugins-data/<name>/` is kept across `--force` upgrades and
  removal, per spec §PLUGIN_DATA.
- **stdio `cwd` support** end to end: config entries may carry `cwd`, the
  client passes it to the spawned process, and sync forwards it to agent
  configs (needed by plugins that pin a working directory).
- **Env-var injection**: plugin servers get `PLUGIN_ROOT` / `PLUGIN_DATA`
  injected at start, as the spec requires.
- 41 new tests (610 total) + 19-point acceptance livefire: scan → install →
  list → verify expanded absolute paths in a real Claude Desktop config →
  remove → verify everything cleaned. README (EN + zh-CN) carries an
  Agent Plugins badge and section.

## [0.7.0] — 2026-08-29

### Added — MCP 2026-07-28 support (latest spec, stateless revision)

- **MCP Registry ready**: the package README now carries the
  `mcp-name: io.github.activeing123/mcptoon` ownership marker required by the
  official MCP Registry (registry.modelcontextprotocol.io).
- serve help text: replaced an internal tool name with a neutral description
  ("for Claude Code and other local agents").

- **Automatic version negotiation** (`spec="auto"`, the new default): the client
  probes every server with the 2026-07-28 `server/discover` RPC first. Servers
  that answer get stateless modern semantics; anything that rejects the probe
  silently falls back to the classic `initialize` handshake (now declaring
  `2025-06-18` instead of `2024-11-05`). Zero configuration change for
  existing users — mixed fleets of new and old servers just work.
- **Stateless request annotation**: in modern mode every request carries
  `_meta` with `io.modelcontextprotocol/protocolVersion`,
  `io.modelcontextprotocol/clientCapabilities` and
  `io.modelcontextprotocol/clientInfo` — no initialize handshake, no session.
- **Streamable HTTP 2026-07-28 headers**: requests carry the required
  `Mcp-Method` (and `Mcp-Name` for `tools/call`); `Mcp-Session-Id` is never
  sent in modern mode. Legacy mode keeps session capture/replay.
- **MRTR — Multi Round-Trip Requests** (SEP-2322): a `resultType:
  "input_required"` result raises `MCPInputRequired` (code `INPUT_REQUIRED`)
  carrying `input_requests` / `request_state`. Answer and retry with
  `call_tool(..., input_responses=..., request_state=...)` (API) or
  `mcptoon call <server> <tool> --input-responses '<json>'
  --request-state <token>` (CLI) — the retry echoes `params.requestState`
  so a stateless server can correlate the two rounds. The router error
  envelope exposes the same detail for Agent integrations.
- **`UnsupportedProtocolVersionError` handling** (`-32022`): in auto mode the
  client falls back to the legacy handshake once and replays the request.
- **Per-server spec pinning**: `spec: "auto" | "2026-07-28" | "legacy"` in
  `~/.mcptoon/config.json`; `spec="2026-07-28"` fails loudly
  (`NO_MODERN_SUPPORT`) when a server can't keep up instead of guessing.
- `MCPClient.server_info` / `MCPClient.server_capabilities` now populated in
  both modes; `PROTOCOL_VERSION` alias moved to `2025-06-18` (was
  `2024-11-05`); new constants `LATEST_PROTOCOL_VERSION`,
  `LEGACY_PROTOCOL_VERSION`, `SUPPORTED_PROTOCOL_VERSIONS`.
- 21 new tests (`tests/test_v07_spec2026.py`): negotiation, stateless shaping,
  header/session semantics, MRTR raise + retry (incl. `requestState` echo),
  -32022 fallback, pool spec config, string-command leniency. Live-fire
  battery against a spec-accurate 2026-07-28 HTTP server, a real stdio
  subprocess server and `mcptoon serve`: 10/10. Suite: **569 passed**.

### Fixed

- `MCPClientPool._make_client` accepts a bare string `"command": "python"`
  (wrapped as `["python"]`) instead of crashing with `TypeError: can only
  concatenate str (not "list") to str` — the old failure surfaced downstream
  as a silent `0 tools` tool index in `mcptoon serve`.
- `MCPClientPool.call/call_full` only forward `input_responses`/
  `request_state` when provided, keeping subclasses with pre-0.7 signatures
  working.

## [0.6.1] — 2026-08-27

### Added — Latest MCP spec compatibility (2025-06-18)

- **`structuredContent` native parsing**: when a new-spec server returns
  structured output, `call_tool()` now prefers it over text content
  automatically — no flags needed. Old-spec servers behave exactly as before.
- **`mcptoon call <server> <tool> --envelope`**: new flag returning the
  complete MCP `tools/call` result envelope as JSON — `structuredContent`,
  `_meta`, `resultType`, `isError`, `content` all intact. Works with
  `--auto` routing too.
- **Library API**: `MCPClient.call_tool_full()` and `MCPClientPool.call_full()`
  for envelope-level access from Python.
- 8 new tests (548 total). README (EN + zh-CN) documents the compatibility
  matrix with a prominent spec badge.

## [0.6.0] — 2026-08-26

### Added — Usage dashboard & per-tool toggle

- **`mcptoon stats`**: token-savings dashboard with per-server/per-tool breakdowns.
- **`mcptoon toggle <server> <tool>`**: flip a single tool on/off without touching
  the server config; `toggle --list` shows what is disabled. Tool-level control
  no competitor offers at the CLI layer.
- `TOGGLE_FILE` (`~/.mcptoon/toggles.json`) with safe-load defaults.

## [0.5.6] — 2026-08-26

### Changed — Error envelope & usage-tracking hardening

- **Richer error envelope**: `make_error()` now records which component
  raised the error (`component`, legacy `source=` accepted as alias) and
  groups extra keyword context under `_error.detail` instead of spreading
  it at the top level of the result dict.
- **New helpers**: `error_code(obj)` / `error_message(obj)` for reading
  the envelope without touching its internals (`error_message` aliases
  `get_error_message`).
- **Concurrent-safe usage tracking**: `track_call()` is now guarded by a
  thread lock and writes atomically (unique tmp file + `os.replace`), so
  concurrent agent processes can never corrupt `usage.json`; tracking
  failures are swallowed so they never break a live tool call.

## [0.5.5] — 2026-08-25

### Added — Continuous sync (`mcptoon sync --watch`)

- **`--watch` flag**: `mcptoon sync --watch` keeps every detected agent's MCP
  config aligned with `~/.mcptoon/config.json`. Pure-stdlib polling
  (os.stat fingerprinting) — no watchdog dependency, identical behavior on
  Windows, macOS and Linux.
- **Drift detection**: external edits to agent config files are detected.
  Merge mode (default) re-syncs while preserving manually-added servers;
  `--watch-mode strict` warns instead of touching the file.
- **Debounced writes**: burst saves from editors collapse into one sync round.
- **Failure guard**: aborts with exit code 1 after 5 consecutive failed rounds.
- **Flags**: `--interval N`, `--quiet`, `--watch-mode merge|strict`.
- 18 new tests (total 531).
- New docs page: `docs/comparison.md` — setup, token and safety numbers for
  every approach to cross-agent MCP management, category by category.
- README rewritten in English and Chinese: zero-setup positioning,
  tiktoken-verified benchmarks, illustrated how-it-works diagram.
- PyPI/repo description aligned to the measured 99.8% figure (was 99.9%).

## [0.5.4] — 2026-08-24

### Added

- **`sync` command**: write mcptoon's unified config to each detected agent's
  native format (Claude Desktop, Cursor, Cline, Windsurf, VS Code Copilot,
  Codex), merging without clobbering manual entries.
- **`health` command**: check all configured servers with per-server timeout;
  JSON output plus non-zero exit code for CI/CD pipelines.
- Shell completion fixes.

## [0.5.3] — 2026-08-22

### Fixed — PyPI publish workflow

- **PyPI API Token BOM fix**: GitHub Secret `PYPI_API_TOKEN` was corrupted with a BOM character (`\ufeff`) causing `UnicodeEncodeError: 'latin-1' codec can't encode character` during publish. Token re-imported from Bitwarden without BOM.
- **Version sync**: `pyproject.toml` and `__init__.py` both updated to 0.5.3.
- Removed stale `# -*- coding: utf-8 -*-` from source files (Python 3 default).
- Trailing whitespace cleanup in `output.py`.

## [0.5.2] — 2026-08-20

### Fixed — README and PyPI metadata corrections

- **Test count corrected**: README badge and text updated from 427 → 486 (tests added in v0.5.1 but count not updated)
- **Benchmark reference fixed**: Removed reference to non-existent `_benchmark.py` script
- **PyPI metadata fixed**:
  - `pyproject.toml` description updated to match GitHub description (99.87% token savings, not outdated 97%)
  - `[project.urls]` added with Homepage, Repository, Documentation, Changelog, Issues, PyPI links (was missing entirely)
  - TOML structure fixed: `requires-python`, `keywords`, `classifiers`, `dependencies` were incorrectly placed under `[project.urls]` section
- **GitHub repo description updated**: From "97% less tokens" to "99.87% less tokens on tool discovery"

## [0.5.1] — 2026-08-19

### Added — serve HTTP mode + demo command + 20 critical bug fixes

- **`mcptoon serve --listen` HTTP mode** — mcptoon serve now supports HTTP mode for remote/multi-agent access. Agents can connect via HTTP POST to `/mcp` endpoint. Health check at `/health`.
  ```bash
  mcptoon serve --listen :8080          # HTTP mode on port 8080
  mcptoon serve --http                   # Shorthand for --listen :8080
  mcptoon serve --listen 0.0.0.0:9090   # Bind to all interfaces
  ```
  - Multiple agents can connect simultaneously (unlike stdio which is single-connection)
  - JSON-RPC over HTTP, compatible with MCP HTTP transport
  - Health check: `GET /health` returns `{"status":"ok","servers":N,"tools":N}`

- **`mcptoon demo` command** — Zero-config one-command demo for the "aha moment":
  1. Starts a demo MCP server (fetch, no API key needed)
  2. Calls a tool and shows JSON vs TOON vs SLIM token comparison
  3. Shows the 255 tools benchmark (90,804 → 117 tokens)
  ```bash
  mcptoon demo                # Full demo, step by step
  mcptoon demo --quick        # Fast: skip step-by-step
  mcptoon demo --keep         # Keep demo server in config
  ```

- **Parallel manifest loading** — `MCPServerBridge` now uses `ThreadPoolExecutor` with 20 concurrent workers for manifest loading. 100 servers load in ~5s instead of 500s serial.
- **Per-call timeout** — Each tool call has a 30s timeout (configurable via `MCPTOON_CALL_TIMEOUT`), preventing hung servers from blocking the bridge.
- **Remote MCP support** — HTTP/SSE MCP servers are now handled transparently by the bridge.
- **18 new tests** for demo command — Total: 425 tests.

### Changed
- **Removed all 23 bundled server profiles** — mcptoon now ships zero bundled content. Users add exactly the servers they want via `mcptoon add` / `mcptoon install`. The `mcp/` directory and `_match_profiles()` discovery layer have been removed. This eliminates cognitive overhead: nothing pre-configured, nothing to ignore, nothing to explain.
- Discovery reduced from 5-layer to 4-layer (removed profile matching layer).
- Architecture simplified from 3-layer to 2-layer (CLI + actual MCP servers).
- `MCPClientPool._get_client` refactored to move `client.initialize()` outside the lock, allowing parallel server initializations.

### Fixed — 20 critical bug fixes

- **`installer.py` TypeError** — Removed invalid `name=` argument passed to `MCPClient()` constructor (2 call sites).
- **Version mismatch** — `pyproject.toml` was stuck at `0.2.3` while `__init__.py` had `0.5.0`. Synced to `0.5.0`.
- **HTTP serve stdout race condition** — Replaced global `sys.stdout` swap with thread-local `_response_capture` buffer. Concurrent HTTP requests no longer clobber each other's responses.
- **Streamable HTTP support** — `_parse_http_body()` now handles multi-event SSE streams (picks last response with `result`/`error`). `_http_request()` checks `Content-Type` header and handles both `text/event-stream` and `application/json`.
- **HTTP error handling** — `HTTPError` responses now parsed as JSON error objects before raising, allowing structured error propagation.
- **`resources/read` and `prompts/get`** — Bridge now responds to these MCP methods (previously returned `method not found`).
- **`logging/setLevel`** — Bridge acknowledges client logging level changes.
- **JSON-RPC batch support** — HTTP handler now accepts arrays of requests and returns array of responses.
- **`notifications/cancelled`** — Bridge now handles cancellation notifications gracefully.
- **HTTP authentication** — Added `--auth <token>` flag and `MCPTOON_AUTH_TOKEN` env var. When set, requests must include `Authorization: Bearer <token>` header.
- **Connection pool resource leak** — When two threads race to create the same client, the losing client is now properly closed (was: silently leaked subprocess).
- **`router.py` pool reuse** — Router now reuses a global `MCPClientPool` instead of creating a new pool (spawning all subprocesses) on every `call_tool()` invocation.
- **Cache file locking** — `cache.py` rewritten with in-process `threading.Lock` + atomic file writes (`os.replace`). Prevents data corruption from concurrent writes.
- **stdio multi-line response** — `_stdio_request()` now reads lines in a loop until it finds a JSON-RPC response with an `id` field, skipping notification lines and debug output. Previously only read one line, breaking on multi-line responses.
- **Auto-reconnect for stdio** — `_reconnect_if_dead()` checks if process has exited before each request and restarts it automatically. Clears tools cache on reconnect.
- **`close()` robustness** — Added `proc.wait(timeout=1)` after `kill()` and `finally: self._proc = None` to ensure cleanup even on exception.
- **Timeout subprocess kill** — When a tool call times out, the underlying subprocess is now killed (was: thread abandoned but subprocess kept running).
- **Demo token counting** — `_show_token_comparison()` now uses `tiktoken` if available for accurate token counts, with `len//4` fallback. Previously used only `len//4`.
- **Health endpoint honesty** — `_handle_health()` now returns `"starting"` when not initialized, `"degraded"` when some servers failed, `"error"` when all failed. Previously always returned `"ok"`.
- **Handler template imports** — Generated handler files now import from `mcptoon.client.MCPClient` instead of non-existent `daemon.py`/`mcp_client.py` modules.
- **Server alias resolution** — `resolve_server_name()` now checks config dynamically for prefix matches (e.g. `fs` → `filesystem`), not just static aliases.
- **`.gitignore`** — Added `local/`, `__pycache__/`, `_*.py`, `_*.txt` to prevent temp files and private layer from being committed.
- **Cleaned 40+ temporary scripts** — Removed `_1000stars.py`, `_benchmark.py`, `_check_shadowban.py`, etc. from project root.
- **`test_v02_features.py` syntax error** — Fixed method name with space (`test_slim_format Renders_tools` → `test_slim_format_renders_tools`).
- **`test_serve.py` health test** — Updated to accept `"starting"` status for uninitialized bridges.

### Planned
- awesome-mcp-clients PR submission
- `--watch` mode for long-running tool calls
- Connection pool reuse (keep stdio processes alive across calls)

## [0.5.0] — 2026-08-17

### Added — Install command + local handler architecture + forwarding layer

- **`mcptoon install` command** — One-command MCP server installation with auto-handler generation. Connects to the server, discovers tools, generates a Python handler, and registers it. No restart needed.
  ```bash
  mcptoon install brave-search --npm @anthropic/mcp-server-brave-search
  mcptoon install my-tool --pip mcp-my-tool
  mcptoon install remote-api --url https://example.com/mcp
  mcptoon install --list
  mcptoon install --remove brave-search
  ```

- **Local handler architecture** — Public core (`src/mcptoon/`) + private layer (`local/`) separation. The `local/` directory contains:
  - `cli_pro.py` — Enhanced CLI entry point with handler injection
  - `handlers/` — 30+ auto-generated handlers for MCP servers
  - `router.py` — Bridge router that checks local handlers before falling back to MCP
  - `daemon.py` — Background daemon for connection pooling
  - `core.py` — Remote execution core for SSH-based MCP calls

- **Forwarding layer** — `universal_call.py` forwards old CLI commands to the new `cli_pro.py` entry point, ensuring zero-disruption migration for existing skills and scripts.

- **`call --auto` now searches local handlers first** — Router prioritizes local handlers before MCP servers, ensuring faster response for registered tools.

- **Daemon fallback** — If daemon fails to start, `call` automatically falls back to single-shot mode for maximum reliability.

- **Skill Direct-Invoke mode** — Skills can directly call CLI commands without loading MCP schemas into context, achieving 0-token MCP usage.

- **ADR documentation** — Architecture Decision Records added in `docs/adr/`:
  - `0001-cli-mode-over-mcp-protocol.md` — Why CLI mode beats MCP protocol injection
  - `0002-public-core-private-layer-separation.md` — Dual-track architecture decision
  - `0003-toon-format-as-primary-output.md` — TOON as the default output format
  - `0004-forwarding-layer-for-backward-compatibility.md` — Forwarding layer for seamless transition

- **E2E test suite** — 10/10 tests passing, covering: echo, gbrain search, gbrain list_pages, servers, doctor, manifest, inspect (×2), call --auto, forwarding layer, install --list.

### Changed
- Bumped version to 0.5.0
- `router.py` now checks local handlers before MCP servers in `call_tool_auto`
- `daemon.py` startup path fixed for Windows, wait time reduced
- `installer.py` moved from `local/` to `src/mcptoon/` (public core)
- `installer.py` adapted to use `MCPClient` from public core

### Fixed
- Daemon startup path error on Windows
- `call --auto` not searching local handlers
- `UNKNOWN_SERVER` errors for gbrain, exa, tinyfish, github
- Double `try/except` nesting in handler bridge
- SSH remote script path for Windows targets

## [0.4.1] — 2026-08-14

### Added — Zero-config discovery + cross-server search + auto-routing + fallback-json + TOML

- **`discover.py` module** — Five-layer auto-discovery of MCP servers, zero dependency:
  1. **Config scanning** — imports from Claude Desktop, Cursor, Cline, Windsurf configs
  2. **Environment detection** — detects `GITHUB_TOKEN`, `BRAVE_API_KEY`, `EXA_API_KEY`, etc.
  3. **Local tool detection** — checks `npx`/`uvx`/`docker`/`sqlite3` in PATH, git repo
  4. **HTTP endpoint detection** — checks `MCP_HTTP_URL` env var for HTTP MCP endpoints
  5. **Profile matching** — matches bundled profiles against satisfied env vars

- **`mcptoon search <query>`** — Cross-server tool search with multi-factor scoring
- **`mcptoon call --auto <tool> [args]`** — Cross-server auto-routing
- **`--fallback-json` flag** — Degradation safety net
- **TOML config support** — `~/.mcptoon/config.toml`
- **`quickstart` command** — One-command onboarding
- **`init --auto` command** — Zero-config setup

### Tests — 97 new tests (309 → 407 total)

### Changed
- Bumped version to 0.4.1
- `discover` command now runs full auto-discovery (was: health check only)
- `init` command now accepts `--auto` flag for zero-config setup

## [0.4.0] — 2026-08-12

### Added
- **Standard TOON adoption** — Implemented `toon_encode()` / `toon_decode()` following the [TOON (Token-Oriented Object Notation)](https://github.com/toon-format/toon) spec. Uses YAML-style indentation for objects and CSV-style tabular layout for uniform arrays. Round-trip safe: `decode(encode(x)) == x`.
  ```python
  from mcptoon.output import toon_encode, toon_decode
  toon_encode({"name": "search", "count": 3})
  # → "name: search\ncount: 3"
  toon_encode([{"id": 1, "name": "Alice"}, {"id": 2, "name": "Bob"}])
  # → "[2]{id,name}:\n  1,Alice\n  2,Bob"
  ```
- **TOON decoder** — `toon_decode()` reverses `toon_encode()`. Handles all types: strings (with CSV quoting/escaping), numbers, booleans, null, nested objects, uniform arrays, scalar arrays, mixed arrays.
- **31 cross-validation tests** — `tests/test_toon_cross_validate.py` validates TOON spec conformance: object encoding, scalar values, string escaping, array CSV-style, round-trip safety, token efficiency. Total tests: 293.
- **CLI flag separation** — `--toon` and `--mcptoon` are now properly separated in the CLI arg parsing chain (fixed `if` → `elif` bug).
- **`__main__.py` support** — `python -m mcptoon` now works as an alternative to the `mcptoon` command. Required for some CI/CD environments and Docker containers.
- **Error fix suggestions** — CLI errors now include actionable fix suggestions. 10 error codes covered: `SERVER_NOT_FOUND`, `CONFIG_MISSING`, `TOOL_NOT_FOUND`, `UNKNOWN_TOOL`, `CONNECTION_FAILED`, `TIMEOUT`, `DANGEROUS_OP`, `CREDENTIAL_LEAK`, `TOOL_POISONING`, `PARSE_ERROR`.
  ```bash
  $ mcptoon call nonexistent tool '{}'
  Error [SERVER_NOT_FOUND]: Server not found: nonexistent
    Fix: Try: mcptoon list | mcptoon add <name> --stdio npx -y <package> | mcptoon doctor
  ```
- **16 new tests** — `tests/test_v04_features.py` covers `__main__.py` and error fix suggestions. Total tests: 309.

### Changed
- Bumped version to 0.4.0
- `output.py` now exports `toon_encode` / `toon_decode` as the standard TOON API, alongside legacy `mcptoon_encode` / `mcptoon_decode`
- `pyproject.toml` classifier updated to `Production/Stable`
- Benchmark updated to v4: now compares 5 formats (JSON vs Standard TOON vs mcptoon vs SLIM vs Compact)
- CI lint step updated to use `toon_encode` / `mcptoon_encode` instead of deprecated `toon` alias
- `errors.py` copyright year updated to 2025-2026

### Fixed
- **cli.py flag parsing bug** — `--toon` was parsed with `if` instead of `elif`, causing it to be in a separate if-chain from `--json`/`--compact`. Fixed to `elif`.
- **Legacy mcptoon format data loss** — Strings containing colons, pipes, or newlines were corrupted. Now properly escaped with `\c` (colon), `\p` (pipe), `\\` (backslash), `\n` (newline). Round-trip safe with `mcptoon_decode()`.

### Benchmark Results (v4, 255 tools)

| Tools | JSON | Std TOON | mcptoon | SLIM | Compact |
|-------|------|----------|---------|------|---------|
| 5 | 1,897 | 981 (-48%) | 785 (-59%) | 111 (-94%) | 16 (-99%) |
| 50 | 17,790 | 8,776 (-51%) | 6,981 (-61%) | 1,203 (-93%) | 117 (-99%) |
| 93 | 33,191 | 16,426 (-51%) | 13,086 (-61%) | 2,231 (-93%) | 117 (-100%) |
| 255 | 90,804 | 44,863 (-51%) | 35,735 (-61%) | 6,174 (-93%) | 117 (-100%) |

## [0.3.0] — 2026-08-12

### Fixed
- **TOON scalar substitution honesty** — Removed `∅` (null→∅) and `↲` (newline→↲) substitutions that tiktoken-verified as **worse** than original (2 tokens vs 1). Kept `true`/`false` as-is (1 token either way). Savings now come from structural compression only (removing JSON braces, quotes, brackets). Verified with tiktoken o200k_base + cl100k_base.
- **README benchmark data** — Updated all TOON savings claims with tiktoken-verified numbers. Added tokenizer version notes. Honest about what saves tokens (structure) vs what doesn't (scalar substitution).

### Changed
- `_toon_scalar()`: `null` stays `null` (not `∅`), `true`/`false` stay as-is (not `T`/`F`), newlines kept as-is (not `↲`), colons → `_` (not `＿`)

## [0.2.3] — 2026-08-12

### Added
- **Credential leak detection** — Scans tool results for 12 credential patterns (AWS Access Keys, AWS Secret Keys, GitHub PATs, GitHub Fine-grained PATs, OpenAI API Keys, Anthropic API Keys, Slack Tokens, Google API Keys, Private Key Blocks, Generic Credentials, Bearer Tokens, JWT Tokens). Blocks results before they reach agent context. Credentials are masked in error messages (`sk-abc...wxyz`).
  ```bash
  $ mcptoon call github get_file --toon
  # Error: CREDENTIAL_LEAK — potential OpenAI API Key leak detected: sk-abc...wxyz
  ```
- **23 security-audited MCP server profiles** — Each profile now includes a `security` block declaring `credential_safe`, `env_vars_required` (with sensitivity levels), and `permissions` (read/write scope). 3 new profiles added: `aws`, `cloudflare`, `tmux`.
- **Benchmark data with SVG chart** — Measured benchmark across 255 tools / 23 servers. 99.87% token reduction on tool discovery. SVG chart and interactive HTML page in `assets/`.
- **Third-party research citations** — README now references Anthropic, OpenAI, Cursor, Latent Space, and Simon Willison sources validating the token waste problem.
- **46 credential leak detection tests** — Full coverage of all 12 patterns, masking behavior, false positive edge cases. Total tests: 187.

### Changed
- Bumped version to 0.2.3
- `call_tool()` in `router.py` now scans results for credential leaks in both custom handler and MCP protocol paths
- `pyproject.toml` description updated to reflect credential leak detection feature
- README test count updated from 160 to 187
- README line count updated to ~2,500

### Security
- Credential leak detection prevents API keys, tokens, and private keys from entering agent context via MCP tool results

## [0.2.2] — 2026-08-11

### Added
- **`--slim` output format** — Ultra-compact tool manifest encoding (`tool_name|param:type*`). 93% token savings vs JSON for full tool schemas. Types: `s`=string, `n`=number, `b`=boolean, `a[type]`=array, `o{keys}`=object. `*` marks required params.
  ```bash
  mcptoon manifest --slim
  # → search|q:s*|n:n
  # → fetch|url:s*
  ```
- **20 unit tests for `slim_toon()`** — Full coverage of all type encodings, required markers, union types, array item types, nested objects. Total tests: 160.
- **README documentation** — `--slim` added to output format table, SLIM mode section with usage examples
- **CLI help text** — `--slim` flag documented in both docstring and `_print_help()`

### Changed
- Bumped version to 0.2.2
- `render()` function now supports `fmt="slim"` in addition to `json`/`toon`/`compact`/`raw`
- Test count updated from 98 to 160

## [0.2.1] — 2026-08-11

### Added
- **`completion` command** — Generate shell auto-completion scripts for bash, zsh, fish, and PowerShell. Auto-completes subcommands, server names (from config), and `--format` values.
  ```bash
  mcptoon completion bash >> ~/.bashrc
  mcptoon completion zsh >> ~/.zshrc
  mcptoon completion fish > ~/.config/fish/completions/mcptoon.fish
  mcptoon completion powershell | Out-File -Append $PROFILE
  ```

## [0.2.0] — 2026-08-11

### Added — Battle-tested features from production use

- **`--stdin` flag** — Read JSON arguments from stdin, bypassing OS command-line length limits (32,767 chars on Windows, ARG_MAX on Unix). Essential for large payloads like page content, code files, or multi-document operations.
  ```bash
  echo '{"content":"...30KB+..."}' | mcptoon call server tool --stdin --toon
  ```
- **`doctor` command** — Self-diagnose: checks Python version, config file, cache directory, server connectivity, and environment. One command to verify your entire mcptoon setup.
  ```bash
  mcptoon doctor
  ```
- **`discover` command** — Server discovery with health check. Lists all configured servers with their transport type, tool count, and connectivity status.
  ```bash
  mcptoon discover
  mcptoon discover exa    # filter by name
  ```
- **`--format` export** — Export tool manifest in agent-specific formats for cross-agent compatibility:
  - `--format openai` → OpenAI function calling definitions
  - `--format openapi` → OpenAPI 3.0 specification
  - `--format mcp` → MCP `tools/list` format
  - `--format json` → Raw JSON
  - `--format human` → Human-readable
  ```bash
  mcptoon manifest --format openai > functions.json
  mcptoon manifest --format openapi > openapi-spec.json
  ```
- **Tool poisoning guard** — Detects prompt injection patterns in MCP tool results (e.g., "ignore previous instructions", hidden `<!-- assistant:` directives, `[INST]` tags). Returns `TOOL_POISONING` error instead of passing injection to the agent. Can be bypassed with `skip_poisoning_check=True` for trusted sources.
- **Fuzzy match "Did you mean?"** — When a tool name is not found, suggests similar tool names using Levenshtein distance. Both in `inspect` and `call` commands.
  ```
  $ mcptoon call exa sarch '{"query":"AI"}'
  Error [METHOD_NOT_FOUND]: Unknown tool: sarch
  Did you mean: search, search_all
  ```
- **`inspect` server-level listing** — `mcptoon inspect <server>` (without tool name) now lists all tools for that server.
- **Enhanced error envelope** — All errors now include `server` and `tool` context fields for better debugging.

### Changed
- Bumped version to 0.2.0
- `--format` flag takes priority over `--toon`/`--json`/`--compact` when specified
- Natural language fallback now recognizes `discover`, `doctor`, `诊断`, `检查` keywords

### Real-world motivation

These features were battle-tested in production with 255+ MCP tools across 23+ servers. Key lessons:
- **`--stdin`**: Real MCP calls with document content or code snippets regularly exceed OS command-line limits. This is the #1 issue users hit.
- **Tool poisoning**: MCP servers return arbitrary content. Without a guard, a malicious or compromised server can inject instructions into the agent's context.
- **`doctor`**: When something doesn't work, users need a single command to check everything — not 5 different commands.
- **Fuzzy match**: Tool names from different MCP servers follow no naming convention. `search` vs `search_all` vs `web_search` — the agent needs help.
- **Export formats**: Users want to use mcptoon with non-CLI agents (OpenAI function calling, OpenAPI-based tools). Export makes this trivial.

## [0.1.0] — 2025-07-27

### Added
- **TOON output format** — Token-Optimized Object Notation, saves 40-60% tokens vs JSON
- **Dual transport support** — stdio (subprocess JSON-RPC) and HTTP (SSE + session)
- **Universal MCP client** — `MCPClient` class with context manager support
- **Connection pool** — `MCPClientPool` for managing multiple MCP servers
- **CLI interface** — `mcptoon` command with `init`, `list`, `manifest`, `inspect`, `call`, `add`, `remove`, `usage`
- **Server configuration** — `~/.mcptoon/config.json` with project-level override (`.mcptoon.json`)
- **Schema cache** — 5-minute TTL to avoid repeated `list_tools` round-trips
- **Usage tracking** — local-only call statistics per server and tool
- **Safety guard** — blocks dangerous operations (delete, remove, drop, etc.) unless `--destructive` flag is passed
- **Custom handlers** — `@register` decorator to bypass MCP for specific servers
- **Windows compatibility** — automatic `.cmd` resolution for npx/node executables
- **Adaptive format** — `MCPTOON_AGENT_TYPE` env var auto-selects output format per agent type
- **Output truncation** — `--max-chars N` and `--full` flags for output length control
- **98 unit tests** — full coverage of output encoding, client parsing, router, and config
- **Zero dependencies** — pure Python 3.10+ standard library
- Apache 2.0 license with NOTICE file for attribution protection

### Known Limitations
- HTTP transport does not support streaming responses (only first SSE event is processed)
- No reconnection logic for dropped stdio connections
- Schema cache is not invalidated when server config changes
