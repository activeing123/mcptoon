# search-first: 搜过=本机仓库 候选=无 结论=自建 理由=企业版命令行入口为新功能
"""mcptoon-enterprise command line: team config, policy, audit, report, license, plugin.

Commands: init, pull, check, status, keygen, sign, policy show|test,
audit verify|export, report, license show|verify|activate|sign, plugin build.
"""

from __future__ import annotations

import argparse
import json
import os
import sys
import uuid
from datetime import datetime, timedelta, timezone
from pathlib import Path

from . import __version__, audit, ed25519, hooks, plugin_build, team_config, team_report
from . import license as license_mod
from .license import LicenseError
from .policy import PolicyError
from .team_config import TeamConfigError


def _default_root() -> Path:
    try:
        from mcptoon.config import CONFIG_DIR

        return Path(CONFIG_DIR) / "team"
    except Exception:  # noqa: BLE001 - standalone fallback
        return Path.home() / ".mcptoon" / "team"


def _emit(data: dict, as_json: bool) -> None:
    if as_json:
        print(json.dumps(data, indent=2, sort_keys=True, ensure_ascii=False))
    else:
        for key, value in data.items():
            print(f"{key}: {value}")


def _cmd_init(args: argparse.Namespace) -> int:
    root = Path(args.home) if args.home else _default_root()
    try:
        lock = team_config.team_init(args.repo, args.public_key, root)
    except TeamConfigError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1
    _emit(
        {
            "installed": True,
            "root": str(root),
            "team": lock["team"]["name"],
            "version": lock["team"]["version"],
            "files": len(lock["files"]),
            "commit": lock.get("commit") or "-",
            "policy_mode": lock["team"]["default_policy_mode"],
        },
        args.json,
    )
    return 0


def _cmd_pull(args: argparse.Namespace) -> int:
    root = Path(args.home) if args.home else _default_root()
    try:
        result = team_config.team_pull(root)
    except TeamConfigError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1
    changes = result["changes"]
    _emit(
        {
            "team": result["team"]["name"],
            "version": result["team"]["version"],
            "commit": result["lock"].get("commit") or "-",
            "added": changes["added"],
            "removed": changes["removed"],
            "changed": changes["changed"],
        },
        args.json,
    )
    return 0


def _cmd_check(args: argparse.Namespace) -> int:
    root = Path(args.home) if args.home else _default_root()
    try:
        result = team_config.team_check(root, repo=args.repo, public_key_hex=args.public_key)
    except TeamConfigError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1
    _emit(
        {
            "ok": True,
            "repo": result["repo"],
            "team": result["team"]["name"],
            "version": result["team"]["version"],
            "extras": result["extras"],
        },
        args.json,
    )
    return 0


def _cmd_status(args: argparse.Namespace) -> int:
    root = Path(args.home) if args.home else _default_root()
    try:
        result = team_config.team_status(root)
    except TeamConfigError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1
    lock = result["lock"]
    drift = result["drift"]
    _emit(
        {
            "team": lock["team"]["name"],
            "installed_version": lock["team"]["version"],
            "source": lock["source"],
            "commit": lock.get("commit") or "-",
            "policy_mode": lock["team"]["default_policy_mode"],
            "has_drift": drift["has_drift"],
            "signature_valid": drift["signature_valid"],
            "added": drift["added"],
            "removed": drift["removed"],
            "changed": drift["changed"],
            "manifest_changed": drift["manifest_changed"],
        },
        args.json,
    )
    return 0


def _cmd_keygen(args: argparse.Namespace) -> int:
    pair = team_config.generate_keypair()
    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(pair, indent=2) + "\n", encoding="utf-8")
    try:
        os.chmod(out, 0o600)
    except OSError:
        pass
    if args.json:
        _emit({"public_key": pair["public"], "key_file": str(out)}, True)
        return 0
    print(f"public_key: {pair['public']}")
    print(f"key_file: {out}")
    print("Keep the seed private; never commit it to the team repo.")
    return 0


def _cmd_sign(args: argparse.Namespace) -> int:
    repo = Path(args.repo)
    key_file = Path(args.key_file)
    try:
        seed = json.loads(key_file.read_text(encoding="utf-8"))["seed"]
        manifest = team_config.write_manifest(repo, seed, signer=args.signer or "")
    except (OSError, KeyError, ValueError, json.JSONDecodeError, TeamConfigError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1
    _emit(
        {
            "signed": True,
            "repo": str(repo),
            "files": len(manifest["files"]),
            "signature": manifest["signature"][:16] + "...",
        },
        args.json,
    )
    return 0


def _root(args: argparse.Namespace) -> Path:
    return Path(args.home) if args.home else _default_root()


def _cmd_policy_show(args: argparse.Namespace) -> int:
    root = _root(args)
    try:
        policy = hooks.load_installed_policy(root)
    except PolicyError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1
    if policy is None:
        _emit({"installed": False, "reason": "no team policy installed"}, args.json)
        return 0
    _emit(
        {
            "installed": True,
            "mode": policy.mode,
            "default": policy.default,
            "source": policy.source,
            "rules": len(policy.rules),
        },
        args.json,
    )
    if not args.json:
        for rule in policy.rules:
            print(f"  - {rule['id']}: {rule['action']}  {rule.get('reason', '')}")
    return 0


def _cmd_policy_test(args: argparse.Namespace) -> int:
    root = _root(args)
    try:
        policy = hooks.load_installed_policy(root)
    except PolicyError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1
    if policy is None:
        print("error: no team policy installed", file=sys.stderr)
        return 1
    try:
        call_args = json.loads(args.args) if args.args else {}
    except json.JSONDecodeError as exc:
        print(f"error: --args is not valid JSON: {exc}", file=sys.stderr)
        return 1
    if not isinstance(call_args, dict):
        print("error: --args must be a JSON object", file=sys.stderr)
        return 1
    decision = policy.evaluate(args.server, args.tool, call_args)
    _emit(
        {
            "decision": decision["decision"],
            "rule": decision["rule"] or "(default)",
            "reason": decision["reason"],
            "mode": decision["mode"],
            "enforced": decision["enforced"],
        },
        args.json,
    )
    return 0


def _cmd_audit_verify(args: argparse.Namespace) -> int:
    root = _root(args)
    result = audit.verify(root)
    _emit(result, args.json)
    return 0 if result["ok"] else 1


def _cmd_audit_export(args: argparse.Namespace) -> int:
    root = _root(args)
    try:
        result = audit.export_audit(root, args.out, args.format)
    except ValueError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1
    _emit(result, args.json)
    return 0


def _cmd_report(args: argparse.Namespace) -> int:
    root = _root(args)
    try:
        license_mod.require_feature(root, "report")
    except LicenseError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1
    report = team_report.build_report(root, activity_path=args.activity)
    if args.out:
        out = Path(args.out)
        out.parent.mkdir(parents=True, exist_ok=True)
        if out.suffix.lower() in (".md", ".markdown"):
            out.write_text(team_report.render_markdown(report), encoding="utf-8")
        else:
            out.write_text(json.dumps(report, indent=2, sort_keys=True, ensure_ascii=False) + "\n", encoding="utf-8")
    if args.json:
        print(json.dumps(report, indent=2, sort_keys=True, ensure_ascii=False))
    else:
        print(team_report.render_markdown(report))
    return 0


def _cmd_license_show(args: argparse.Namespace) -> int:
    root = _root(args)
    status = license_mod.license_status(root, public_key=getattr(args, "public_key", None))
    payload = status.get("payload") or {}
    _emit(
        {
            "present": status["present"],
            "valid": status["valid"],
            "grace": status["grace"],
            "reason": status["reason"],
            "days_left": status["days_left"],
            "free_edition": status.get("free_edition", False),
            "licensee": payload.get("licensee", ""),
            "plan": payload.get("plan", ""),
            "expires_at": payload.get("expires_at", ""),
            "features": payload.get("features", []),
        },
        args.json,
    )
    return 0


def _cmd_license_verify(args: argparse.Namespace) -> int:
    try:
        doc = json.loads(Path(args.file).read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        print(f"error: license file is unreadable: {exc}", file=sys.stderr)
        return 1
    result = license_mod.verify_license(doc, public_key=args.public_key)
    _emit(
        {
            "valid": result["valid"],
            "grace": result["grace"],
            "reason": result["reason"],
            "days_left": result["days_left"],
        },
        args.json,
    )
    if not result["valid"] and not args.public_key:
        print(
            f"hint: pass --public-key <hex> (or set {license_mod.PUBLIC_KEY_ENV}) when the license "
            "was signed with a key that is not the embedded vendor key",
            file=sys.stderr,
        )
    return 0 if result["valid"] else 1


def _cmd_license_activate(args: argparse.Namespace) -> int:
    root = _root(args)
    try:
        result = license_mod.activate_license(args.file, root, public_key=args.public_key)
    except LicenseError as exc:
        print(f"error: {exc}", file=sys.stderr)
        if not args.public_key:
            print(
                f"hint: pass --public-key <hex> (or set {license_mod.PUBLIC_KEY_ENV}) when the license "
                "was signed with a key that is not the embedded vendor key",
                file=sys.stderr,
            )
        return 1
    _emit(result, args.json)
    return 0


def _cmd_license_sign(args: argparse.Namespace) -> int:
    try:
        seed = json.loads(Path(args.key_file).read_text(encoding="utf-8"))["seed"]
    except (OSError, KeyError, json.JSONDecodeError) as exc:
        print(f"error: key file is unreadable: {exc}", file=sys.stderr)
        return 1
    issued = args.issued or datetime.now(timezone.utc).strftime("%Y-%m-%d")
    if args.days:
        base = datetime.strptime(issued, "%Y-%m-%d").replace(tzinfo=timezone.utc)
        expires = (base + timedelta(days=args.days)).strftime("%Y-%m-%d")
    else:
        expires = args.expires
    if not expires:
        print("error: pass --expires YYYY-MM-DD or --days N", file=sys.stderr)
        return 1
    features = [f.strip() for f in (args.features or "").split(",") if f.strip()]
    payload = {
        "v": 1,
        "license_id": uuid.uuid4().hex[:16],
        "licensee": args.licensee,
        "plan": args.plan,
        "issued_at": issued,
        "expires_at": expires,
        "seats": args.seats,
        "features": features,
    }
    try:
        doc = license_mod.build_license(payload, seed)
    except LicenseError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1
    if args.out:
        out = Path(args.out)
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(json.dumps(doc, indent=2, sort_keys=True, ensure_ascii=False) + "\n", encoding="utf-8")
        public_hex = ed25519.public_key(bytes.fromhex(seed)).hex()
        _emit(
            {
                "signed": True,
                "out": str(out),
                "licensee": args.licensee,
                "expires_at": expires,
                "public_key": public_hex,
                "verify_with": f"mcptoon-enterprise license verify --file {out} --public-key {public_hex}",
            },
            args.json,
        )
    else:
        print(json.dumps(doc, indent=2, sort_keys=True, ensure_ascii=False))
    return 0


def _cmd_plugin_build(args: argparse.Namespace) -> int:
    root = _root(args)
    try:
        license_mod.require_feature(root, "plugin")
        result = plugin_build.build_plugin(root, args.out, name=args.name)
    except (LicenseError, TeamConfigError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1
    _emit(
        {
            "built": True,
            "out": result["out"],
            "name": result["name"],
            "version": result["version"],
            "skills": result["skills"],
            "scan_ok": result["scan_ok"],
        },
        args.json,
    )
    return 0 if result["scan_ok"] is not False else 1


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="mcptoon-enterprise",
        description="mcptoon team edition: signed team config, policy, audit, report, offline license.",
    )
    parser.add_argument("--version", action="version", version=f"mcptoon-enterprise {__version__}")
    parser.add_argument("--home", help="team config root directory (default: <mcptoon config>/team)")
    parser.add_argument("--json", action="store_true", help="print JSON output")
    sub = parser.add_subparsers(dest="command", required=True)

    p_init = sub.add_parser("init", help="verify and install a team repo")
    p_init.add_argument("--repo", required=True, help="team repo path or git URL")
    p_init.add_argument("--public-key", required=True, help="Ed25519 public key (hex)")
    p_init.set_defaults(func=_cmd_init)

    p_pull = sub.add_parser("pull", help="re-fetch and verify the team repo; update the snapshot")
    p_pull.set_defaults(func=_cmd_pull)

    p_check = sub.add_parser("check", help="verify a team repo signature and file hashes")
    p_check.add_argument("--repo", help="repo path or URL (default: installed repo)")
    p_check.add_argument("--public-key", help="Ed25519 public key (hex)")
    p_check.set_defaults(func=_cmd_check)

    p_status = sub.add_parser("status", help="show installed team config and drift")
    p_status.set_defaults(func=_cmd_status)

    p_keygen = sub.add_parser("keygen", help="generate an Ed25519 key pair for signing a team repo")
    p_keygen.add_argument("--out", required=True, help="key file to write (keep private)")
    p_keygen.set_defaults(func=_cmd_keygen)

    p_sign = sub.add_parser("sign", help="write manifest.json for a team repo")
    p_sign.add_argument("--repo", required=True, help="team repo directory")
    p_sign.add_argument("--key-file", required=True, help="key file written by keygen")
    p_sign.add_argument("--signer", default="", help="signer name recorded in the manifest")
    p_sign.set_defaults(func=_cmd_sign)

    p_policy = sub.add_parser("policy", help="show or test the installed team policy")
    policy_sub = p_policy.add_subparsers(dest="policy_command", required=True)
    p_policy_show = policy_sub.add_parser("show", help="show the installed policy")
    p_policy_show.set_defaults(func=_cmd_policy_show)
    p_policy_test = policy_sub.add_parser("test", help="evaluate one call against the policy")
    p_policy_test.add_argument("--server", required=True)
    p_policy_test.add_argument("--tool", required=True)
    p_policy_test.add_argument("--args", default="", help="JSON object of tool arguments")
    p_policy_test.set_defaults(func=_cmd_policy_test)

    p_audit = sub.add_parser("audit", help="verify or export the audit log")
    audit_sub = p_audit.add_subparsers(dest="audit_command", required=True)
    p_audit_verify = audit_sub.add_parser("verify", help="verify the hash chain")
    p_audit_verify.set_defaults(func=_cmd_audit_verify)
    p_audit_export = audit_sub.add_parser("export", help="export audit entries")
    p_audit_export.add_argument("--out", required=True)
    p_audit_export.add_argument("--format", choices=audit.EXPORT_FORMATS, default="jsonl")
    p_audit_export.set_defaults(func=_cmd_audit_export)

    p_report = sub.add_parser("report", help="build the team usage report (requires a license)")
    p_report.add_argument("--activity", help="path to mcptoon activity.jsonl (default: cache dir)")
    p_report.add_argument("--out", help="write the report to this file (.md or .json)")
    p_report.set_defaults(func=_cmd_report)

    p_license = sub.add_parser("license", help="offline license: show, verify, activate, sign")
    license_sub = p_license.add_subparsers(dest="license_command", required=True)
    p_license_show = license_sub.add_parser("show", help="show the installed license status")
    p_license_show.add_argument(
        "--public-key", default=None, help="vendor public key (hex) to verify against; default: embedded/ENV"
    )
    p_license_show.set_defaults(func=_cmd_license_show)
    p_license_verify = license_sub.add_parser("verify", help="verify a license file")
    p_license_verify.add_argument("--file", required=True)
    p_license_verify.add_argument(
        "--public-key", default=None, help="vendor public key (hex) to verify against; default: embedded/ENV"
    )
    p_license_verify.set_defaults(func=_cmd_license_verify)
    p_license_activate = license_sub.add_parser("activate", help="verify and install a license file")
    p_license_activate.add_argument("--file", required=True)
    p_license_activate.add_argument(
        "--public-key", default=None, help="vendor public key (hex) to verify against; default: embedded/ENV"
    )
    p_license_activate.set_defaults(func=_cmd_license_activate)
    p_license_sign = license_sub.add_parser("sign", help="vendor: sign a new license with a private key")
    p_license_sign.add_argument("--key-file", required=True)
    p_license_sign.add_argument("--licensee", required=True)
    p_license_sign.add_argument("--plan", choices=license_mod.PLANS, default="team")
    p_license_sign.add_argument("--issued", default="", help="YYYY-MM-DD (default: today UTC)")
    p_license_sign.add_argument("--expires", default="", help="YYYY-MM-DD")
    p_license_sign.add_argument("--days", type=int, default=0, help="alternative to --expires: valid N days from issued")
    p_license_sign.add_argument("--seats", type=int, default=5)
    p_license_sign.add_argument("--features", default="report,plugin")
    p_license_sign.add_argument("--out", help="write the license JSON to this file")
    p_license_sign.set_defaults(func=_cmd_license_sign)

    p_plugin = sub.add_parser("plugin", help="build the Agent Plugins 1.0.0 package (requires a license)")
    plugin_sub = p_plugin.add_subparsers(dest="plugin_command", required=True)
    p_plugin_build = plugin_sub.add_parser("build", help="build the plugin package from the installed team snapshot")
    p_plugin_build.add_argument("--out", required=True, help="output directory")
    p_plugin_build.add_argument("--name", default=plugin_build.DEFAULT_PLUGIN_NAME)
    p_plugin_build.set_defaults(func=_cmd_plugin_build)
    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    return int(args.func(args))


if __name__ == "__main__":
    raise SystemExit(main())
