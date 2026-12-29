# Update check, panel self-update, and install counting

mcptoon checks once a day (at most) whether a newer release exists. The same
request also lets the project count roughly how many installs are out there.
This page lists exactly what is sent, what is stored, and how to turn it off.

## What is sent

`POST https://mcptoon-panel-api.cyber-translator.workers.dev/v1/ping` with:

```json
{
  "install_id": "0123456789abcdef0123456789abcdef",
  "version": "0.8.62",
  "platform": "win32",
  "arch": "AMD64",
  "lang": "zh"
}
```

- `install_id` is a random UUID4 (32 hex chars) created locally the first time
  and kept in `<state dir>/install-id` (usually `~/.mcptoon/install-id`). It is
  not derived from hardware, hostname, account, or any other identifier.
- `version` is the mcptoon version; `platform`, `arch` and `lang` are the
  platform triple and the resolved UI language.
- Nothing else is sent: no MCP server names, skill names, file paths, prompts,
  tool arguments, tokens, or IP address is stored.

## What the server stores

The service is a Cloudflare Worker + Durable Object SQLite database; source in
[`panel-api/`](../panel-api/). Two tables:

- `pings(day, install_id, version, platform, arch, lang)` — one row per install
  per UTC day (primary key `(day, install_id)`), so repeated checks on the same
  day are deduplicated.
- `installs(install_id, first_seen, last_seen, version, platform, arch, lang)` —
  one row per `install_id`, updated on each check.

`GET /v1/stats` (requires a bearer token) reports:

| Field | Meaning |
|---|---|
| `total` | distinct `install_id`s ever seen |
| `active_30d` | distinct `install_id`s seen in the last 30 days — the "installs" figure |
| `long_term` | `install_id`s seen in at least 4 distinct weeks over the last 8 weeks |
| `versions` | version distribution of the last 30 days |
| `daily` | rows per day for the last 14 days |

These are **installs, not users**: one machine that reinstalls or deletes its
state directory counts again; a machine that stays installed counts once.

## How to turn it off

Any of these stops the check completely:

- environment variable `MCPTOON_NO_UPDATE_CHECK=1`
- environment variable `DO_NOT_TRACK=1`
- `"update_check": false` in `settings.json` (`~/.mcptoon/settings.json`)
- deleting `<state dir>/install-id` (a new random id is created on the next
  check, unless one of the switches above is set)

When the check is off, no request is made and no manifest is fetched.

## Panel self-update

The release workflow attaches two assets to every GitHub Release:

- `mcptoon-panel.exe` — the Windows panel binary
- `panel-manifest.json` — `{"version", "sha256", "size", "url"}`

When the daily check returns a manifest whose `sha256` differs from the
installed exe, mcptoon downloads the exe, verifies the sha256, stops the panel,
replaces the file and starts it again. The same happens without network access
when the package ships a newer bundled exe than the installed one (for example
after `pip install -U mcptoon`).

Manual control:

```
mcptoon desktop update          # check and apply now
mcptoon desktop update --check  # report only
mcptoon desktop update --json   # machine-readable
```

## Visible update entry

When the last check found a newer release, the panel shows it:

- collapsed capsule: a compact `↑ vX.Y.Z` chip next to the mode line
- expanded header: a `有新版 vX.Y.Z` / `Update vX.Y.Z` pill

Clicking it runs `mcptoon upgrade --yes` (updates the package and syncs the
bundled panel) when the CLI itself is behind, or `mcptoon desktop update` when
only the panel exe differs. The badge is fed by `mcptoon footer-facts --json`
→ `update: {available, latest, cli, panel}`, which only reads local caches;
the network check stays the once-a-day detached `mcptoon upgrade --check --quiet`.

## Manual check button

The expanded header always has a check-for-updates button (download icon). It
runs `mcptoon desktop update --check --json` right away, which checks the panel
manifest and PyPI, refreshes the local caches, and tells you either "up to date"
or "vX available · click to update" (the update pill/chip then appears).
