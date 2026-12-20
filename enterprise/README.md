# mcptoon-enterprise

Optional team/enterprise add-on for [mcptoon](../README.md). It adds a signed
team config source, local policy enforcement, a hash-chained audit log, a team
usage report, an offline license, and an Agent Plugins 1.0.0 package builder.

The core `mcptoon` package stays Apache-2.0 and zero-dependency. This package is
a separate distribution (`mcptoon-enterprise`) with its own license, and it is
completely optional: without it installed, or without a team config installed,
`mcptoon` behaves exactly as before.

## Install

From a checkout:

```powershell
python -m pip install -e .\enterprise --no-build-isolation
mcptoon-enterprise --version
```

Requires `mcptoon>=0.8.53`. No third-party dependencies (pure-Python Ed25519).

## How it hooks into mcptoon

When this package is installed and a team config is installed at
`<mcptoon config dir>/team` (default `~/.mcptoon/team`, override with `--home`
or `MCPTOON_HOME`):

- `mcptoon call ...` (`router.call_tool` / `call_tool_auto`) and `mcptoon serve`
  (`_handle_call_tool`) evaluate the team policy before the upstream call.
- Denied calls are blocked with `POLICY_DENIED` / `APPROVAL_REQUIRED`; redacted
  calls get their matching arguments rewritten to `[REDACTED]`; allowed calls
  get an audit record with the outcome.
- If the policy file is missing or malformed, the call fails closed.
- Without a team config (no `lock.json`), the hooks are a no-op.

Environment variables:

| Variable | Meaning |
|---|---|
| `MCPTOON_ENTERPRISE_APPROVE=1` | approve a call that matched an `approval` rule |
| `MCPTOON_ENTERPRISE_AGENT` | name recorded as the calling agent in the audit log |
| `MCPTOON_ENTERPRISE_LICENSE_PUBLIC_KEY` | override the embedded license public key (tests) |

## Quick start

```powershell
# 1. Create a signing key pair (keep the seed file private)
mcptoon-enterprise keygen --out team-key.json

# 2. Create a team repo (see "Team repo format" below), then sign it
mcptoon-enterprise sign --repo .\team-repo --key-file team-key.json --signer acme

# 3. Install (or pull) the signed config on a machine
mcptoon-enterprise init --repo .\team-repo --public-key <hex public key>
mcptoon-enterprise status
mcptoon-enterprise pull
mcptoon-enterprise check --repo .\team-repo --public-key <hex public key>
```

Every command supports `--home DIR` (team config root) and `--json`.

## Team repo format

```
team-repo/
  team.json            # name, version, default_policy_mode, servers, skills, policy
  manifest.json        # version + files{rel: sha256} + signed_by + signature (excluded from itself)
  policies/default.json
  servers/             # optional server config fragments
  skills/              # optional skill directories (copied into the plugin package)
```

`team.json`:

```json
{
  "name": "acme-platform",
  "version": "2026.12.1",
  "min_mcptoon": "0.8.53",
  "default_policy_mode": "enforce",
  "servers": [],
  "skills": [],
  "policy": "policies/default.json"
}
```

YAML works only when PyYAML is already installed; JSON needs nothing extra.
`init`/`pull` verify the manifest signature (Ed25519) and every file hash, scan
for high-confidence plaintext secrets, and atomically replace the snapshot. A
failed pull keeps the previous snapshot.

## Policy

`policies/default.json`:

```json
{
  "mode": "enforce",
  "default": "allow",
  "rules": [
    {
      "id": "no-sql-writes",
      "action": "deny",
      "reason": "read-only SQL",
      "match": {"server": "postgres", "tool": "query", "arg_regex": "(?i)\\b(insert|update|delete|drop)\\b"}
    },
    {
      "id": "redact-secrets",
      "action": "redact",
      "match": {"arg_paths": ["password", "token"], "arg_regex": ".+"}
    },
    {
      "id": "review-deploy",
      "action": "approval",
      "reason": "production deploy needs approval",
      "match": {"tool": "deploy_prod"}
    }
  ]
}
```

- `mode`: `observe` (record the decision, never change the call) or `enforce`.
- `action`: `allow`, `deny`, `approval`, `redact`.
- `match`: `server` / `tool` (glob string or list), `arg_regex` (string or list),
  `arg_equals` (argument path -> JSON value), `arg_paths` (paths rewritten by
  `redact`).
- First matching rule wins; no match falls back to `default`.

```powershell
mcptoon-enterprise policy show
mcptoon-enterprise policy test --server postgres --tool query --args '{"sql":"drop table x"}'
```

## Audit log

`<team root>/audit.jsonl` is append-only JSONL; each line carries `seq`,
`prev` and `hash` (sha256 over the canonical JSON without `hash`), so editing,
reordering or removing a line breaks verification. Arguments are recorded as a
sha256 digest plus a secret-scrubbed preview.

```powershell
mcptoon-enterprise audit verify
mcptoon-enterprise audit export --out audit-export.json --format json
```

## Report (free in 0.1.x)

Aggregates the audit log and mcptoon's `activity.jsonl` (calls, tokens, top
tools, per server/host/day):

```powershell
mcptoon-enterprise report --out team-report.md
mcptoon-enterprise report --out team-report.json
```

## Offline license

Ed25519-signed JSON, verified against the embedded public key with no network
call. 30-day grace after expiry. `policy`, `audit` and team config always run
without a license.

The 0.1.x line is **free**: `FREE_EDITION = True` in
`src/mcptoon_enterprise/license.py`, so `report` and `plugin build` run without
a license. The license mechanism is already in place for later paid builds:
flip `FREE_EDITION` to `False` (or set it to `False` when building a paid
release) and those two commands require a signed license with the matching
feature.

```powershell
# vendor side: sign a license
mcptoon-enterprise license sign --key-file team-key.json --licensee "Acme" --plan team --days 365 --seats 5 --features report,plugin --out acme.json
# prints the signing public key and a ready-to-run verify command

# customer side: verify against the vendor public key
#   (the embedded key by default; pass --public-key or set
#    MCPTOON_ENTERPRISE_LICENSE_PUBLIC_KEY for your own key)
mcptoon-enterprise license verify --file acme.json --public-key <hex public key>
mcptoon-enterprise license activate --file acme.json --public-key <hex public key>
mcptoon-enterprise license show
```

## Plugin package (free in 0.1.x)

Builds an Agent Plugins 1.0.0 directory with `plugin.json`, `mcp.json`
(`mcptoon serve` as a stdio server) and the team's skills, validated with
`mcptoon.plugin.scan_plugin`:

```powershell
mcptoon-enterprise plugin build --out .\mcptoon-enterprise-plugin
```

## Tests

```powershell
python -m pytest enterprise/tests -q
python -m ruff check enterprise/
```

## License and disclaimer

This package is proprietary (see [LICENSE](LICENSE)). It is provided "AS IS"
without warranty of any kind; use is at your own risk and the authors accept no
liability for damages. Policy and audit features are assistive tools, not a
security or compliance certification. The full text is in
[DISCLAIMER.md](DISCLAIMER.md). The core `mcptoon` package remains Apache-2.0.

## Free and paid

- **0.1.x is free for everyone**: every command works without a license.
- Future paid builds can require a license for `report` and the plugin package
  builder (set `FREE_EDITION = False`); `policy`, `audit`, and the team config
  source stay free.
- The core `mcptoon` distribution stays Apache-2.0.
