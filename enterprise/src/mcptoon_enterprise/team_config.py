# search-first: 搜过=本机仓库 候选=无 结论=自建 理由=企业版团队仓库校验/锁定/漂移为新功能
"""Team configuration: signed team repo, lock file, drift detection.

A team repo is a directory (or git URL) with team.json (or team.yaml), a
manifest.json listing every file's sha256 plus an Ed25519 signature, and the
referenced servers/skills/policies files. init/pull verify the signature and
every hash before installing a snapshot; check verifies a repo without
installing; status reports drift between the installed snapshot and the repo.
"""

from __future__ import annotations

import hashlib
import json
import os
import re
import shutil
import subprocess
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from . import ed25519

MANIFEST_NAME = "manifest.json"
LOCK_NAME = "lock.json"
SNAPSHOT_DIR = "snapshot"
REPO_DIR = "repo"
LOCK_VERSION = 1
TEAM_FILE_NAMES = ("team.json", "team.yaml", "team.yml")
POLICY_MODES = ("observe", "enforce")

SECRET_PATTERNS: list[tuple[str, re.Pattern[str]]] = [
    ("aws_access_key", re.compile(r"AKIA[0-9A-Z]{16}")),
    ("github_token", re.compile(r"ghp_[A-Za-z0-9]{36}")),
    ("github_pat", re.compile(r"github_pat_[A-Za-z0-9_]{22,}")),
    ("openai_key", re.compile(r"sk-[A-Za-z0-9_-]{20,}")),
    ("slack_token", re.compile(r"xox[baprs]-[A-Za-z0-9-]{10,}")),
    ("private_key", re.compile(r"-----BEGIN (?:RSA |EC |OPENSSH )?PRIVATE KEY-----")),
]


class TeamConfigError(Exception):
    """Raised when a team repo, manifest, lock file or signature is invalid."""


def _now_iso() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def canonical_json(obj: Any) -> bytes:
    return json.dumps(obj, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode("utf-8")


def sha256_hex(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def iter_repo_files(repo: Path) -> list[str]:
    """Every file under repo (posix relative paths), skipping .git."""
    out: list[str] = []
    repo = Path(repo)
    for p in sorted(repo.rglob("*")):
        if not p.is_file():
            continue
        rel = p.relative_to(repo).as_posix()
        if rel == ".git" or rel.startswith(".git/"):
            continue
        out.append(rel)
    return out


def load_doc(path: Path) -> dict:
    """Load a JSON (or YAML, when PyYAML happens to be installed) object file."""
    path = Path(path)
    text = path.read_text(encoding="utf-8")
    if path.suffix.lower() in (".yaml", ".yml"):
        try:
            import yaml  # type: ignore
        except ImportError as exc:
            raise TeamConfigError(
                f"{path.name} is YAML but PyYAML is not installed; use JSON instead"
            ) from exc
        try:
            data = yaml.safe_load(text)
        except Exception as exc:  # noqa: BLE001 - PyYAML error types vary
            raise TeamConfigError(f"{path.name} is not valid YAML: {exc}") from exc
    else:
        try:
            data = json.loads(text)
        except json.JSONDecodeError as exc:
            raise TeamConfigError(f"{path.name} is not valid JSON: {exc}") from exc
    if not isinstance(data, dict):
        raise TeamConfigError(f"{path.name} must contain an object")
    return data


def read_team_config(repo: Path) -> dict:
    """Read and validate team.json (or team.yaml) from a repo."""
    repo = Path(repo)
    team_path = None
    for name in TEAM_FILE_NAMES:
        candidate = repo / name
        if candidate.is_file():
            team_path = candidate
            break
    if team_path is None:
        raise TeamConfigError("team.json (or team.yaml) not found in repo")
    data = load_doc(team_path)
    name = data.get("name")
    version = data.get("version")
    if not isinstance(name, str) or not name.strip():
        raise TeamConfigError("team config: name is required")
    if not isinstance(version, str) or not version.strip():
        raise TeamConfigError("team config: version is required")
    mode = data.get("default_policy_mode", "observe")
    if mode not in POLICY_MODES:
        raise TeamConfigError(f"team config: default_policy_mode must be one of {POLICY_MODES}")
    servers = data.get("servers", [])
    skills = data.get("skills", [])
    if not isinstance(servers, list) or not all(isinstance(s, str) and s for s in servers):
        raise TeamConfigError("team config: servers must be a list of paths")
    if not isinstance(skills, list) or not all(isinstance(s, str) and s for s in skills):
        raise TeamConfigError("team config: skills must be a list of paths")
    policy = data.get("policy")
    if policy is not None and (not isinstance(policy, str) or not policy):
        raise TeamConfigError("team config: policy must be a path")
    referenced = list(servers) + list(skills) + ([policy] if policy else [])
    for rel in referenced:
        if not (repo / rel).exists():
            raise TeamConfigError(f"team config: referenced path missing: {rel}")
    return {
        "name": name.strip(),
        "version": version.strip(),
        "min_mcptoon": str(data.get("min_mcptoon", "") or ""),
        "default_policy_mode": mode,
        "servers": list(servers),
        "skills": list(skills),
        "policy": policy,
    }


def scan_secrets(repo: Path) -> list[dict]:
    """Find high-confidence plaintext secret patterns in a repo."""
    findings: list[dict] = []
    for rel in iter_repo_files(repo):
        if rel == MANIFEST_NAME:
            continue
        try:
            text = (Path(repo) / rel).read_text(encoding="utf-8", errors="ignore")
        except OSError:
            continue
        for lineno, line in enumerate(text.splitlines(), 1):
            for kind, rx in SECRET_PATTERNS:
                if rx.search(line):
                    findings.append({"path": rel, "line": lineno, "kind": kind})
    return findings


def build_manifest(repo: Path, private_key_hex: str, signer: str = "") -> dict:
    """Hash every repo file (except manifest.json) and sign the manifest."""
    repo = Path(repo)
    files = {
        rel: sha256_hex((repo / rel).read_bytes())
        for rel in iter_repo_files(repo)
        if rel != MANIFEST_NAME
    }
    body = {"version": 1, "files": files, "signed_by": signer, "created_at": _now_iso()}
    signature = ed25519.sign(bytes.fromhex(private_key_hex), canonical_json(body))
    return {**body, "signature": signature.hex()}


def write_manifest(repo: Path, private_key_hex: str, signer: str = "") -> dict:
    manifest = build_manifest(repo, private_key_hex, signer)
    (Path(repo) / MANIFEST_NAME).write_text(
        json.dumps(manifest, indent=2, sort_keys=True) + "\n", encoding="utf-8"
    )
    return manifest


def load_manifest(repo: Path) -> dict:
    path = Path(repo) / MANIFEST_NAME
    if not path.is_file():
        raise TeamConfigError(f"{MANIFEST_NAME} not found in repo")
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        raise TeamConfigError(f"{MANIFEST_NAME} is not valid JSON: {exc}") from exc
    if not isinstance(data, dict) or not isinstance(data.get("files"), dict) or not isinstance(data.get("signature"), str):
        raise TeamConfigError(f"{MANIFEST_NAME} is malformed")
    return data


def verify_signature(repo: Path, public_key_hex: str) -> bool:
    """Check only the manifest signature (not the file hashes)."""
    try:
        manifest = load_manifest(repo)
        public = bytes.fromhex(public_key_hex)
        signature = bytes.fromhex(manifest["signature"])
    except (TeamConfigError, ValueError):
        return False
    body = {k: v for k, v in manifest.items() if k != "signature"}
    return ed25519.verify(public, canonical_json(body), signature)


def verify_manifest(repo: Path, public_key_hex: str) -> dict:
    """Verify manifest signature and every listed file hash. Raises TeamConfigError."""
    repo = Path(repo)
    manifest = load_manifest(repo)
    try:
        public = bytes.fromhex(public_key_hex)
    except ValueError as exc:
        raise TeamConfigError("public key is not valid hex") from exc
    try:
        signature = bytes.fromhex(manifest["signature"])
    except ValueError as exc:
        raise TeamConfigError("manifest signature is not valid hex") from exc
    body = {k: v for k, v in manifest.items() if k != "signature"}
    if not ed25519.verify(public, canonical_json(body), signature):
        raise TeamConfigError("manifest signature is invalid (wrong public key or tampered manifest)")
    files: dict[str, str] = manifest["files"]
    missing: list[str] = []
    mismatched: list[str] = []
    for rel, expected in files.items():
        p = repo / rel
        if not p.is_file():
            missing.append(rel)
        elif sha256_hex(p.read_bytes()) != expected:
            mismatched.append(rel)
    extras = [
        rel for rel in iter_repo_files(repo) if rel != MANIFEST_NAME and rel not in files
    ]
    if missing or mismatched:
        raise TeamConfigError(
            f"manifest hash check failed: missing={missing} mismatched={mismatched}"
        )
    return {"manifest": manifest, "files": files, "extras": extras}


def check_repo(repo: Path, public_key_hex: str) -> dict:
    """Full repo check: signature, hashes, secret scan, team config."""
    repo = Path(repo)
    if not repo.is_dir():
        raise TeamConfigError(f"repo directory not found: {repo}")
    result = verify_manifest(repo, public_key_hex)
    secrets = scan_secrets(repo)
    if secrets:
        raise TeamConfigError(f"possible plaintext secrets in repo: {secrets[:5]}")
    result["team"] = read_team_config(repo)
    result["ok"] = True
    return result


def _is_git_url(source: str) -> bool:
    return source.startswith(("http://", "https://", "git@", "ssh://", "git://", "file://")) or source.endswith(".git")


def _run_git(args: list[str], cwd: Path | None = None) -> None:
    try:
        proc = subprocess.run(
            ["git", *args],
            cwd=str(cwd) if cwd else None,
            capture_output=True,
            text=True,
            timeout=120,
        )
    except FileNotFoundError as exc:
        raise TeamConfigError("git is not installed") from exc
    except subprocess.TimeoutExpired as exc:
        raise TeamConfigError("git timed out") from exc
    if proc.returncode != 0:
        detail = (proc.stderr or proc.stdout or "").strip()
        raise TeamConfigError(f"git {' '.join(args)} failed: {detail}")


def fetch_repo(source: str, root: Path) -> Path:
    """Return a local directory for the team repo; clone/fetch when source is a git URL."""
    if not _is_git_url(source):
        path = Path(source).expanduser()
        if not path.is_dir():
            raise TeamConfigError(f"repo directory not found: {path}")
        return path.resolve()
    dest = Path(root) / REPO_DIR
    if (dest / ".git").is_dir():
        _run_git(["fetch", "--depth", "1", "origin"], cwd=dest)
        _run_git(["reset", "--hard", "FETCH_HEAD"], cwd=dest)
    else:
        if dest.exists():
            shutil.rmtree(dest)
        dest.parent.mkdir(parents=True, exist_ok=True)
        _run_git(["clone", "--depth", "1", source, str(dest)])
    return dest


def commit_of(repo: Path) -> str | None:
    if not (Path(repo) / ".git").exists():
        return None
    try:
        proc = subprocess.run(
            ["git", "rev-parse", "HEAD"],
            cwd=str(repo),
            capture_output=True,
            text=True,
            timeout=30,
        )
    except (OSError, subprocess.TimeoutExpired):
        return None
    return proc.stdout.strip() if proc.returncode == 0 else None


def read_lock(root: Path) -> dict:
    lock_path = Path(root) / LOCK_NAME
    if not lock_path.is_file():
        raise TeamConfigError(f"no team config installed at {root} (run init first)")
    try:
        data = json.loads(lock_path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        raise TeamConfigError(f"{LOCK_NAME} is malformed: {exc}") from exc
    if not isinstance(data, dict) or not isinstance(data.get("files"), dict):
        raise TeamConfigError(f"{LOCK_NAME} is malformed")
    return data


def write_lock(root: Path, lock: dict) -> None:
    root = Path(root)
    root.mkdir(parents=True, exist_ok=True)
    tmp = root / (LOCK_NAME + ".tmp")
    tmp.write_text(json.dumps(lock, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    tmp.replace(root / LOCK_NAME)


def _copy_snapshot(repo: Path, files: dict[str, str], root: Path) -> None:
    root = Path(root)
    root.mkdir(parents=True, exist_ok=True)
    tmp = root / f"{SNAPSHOT_DIR}.new"
    old = root / f"{SNAPSHOT_DIR}.old"
    snap = root / SNAPSHOT_DIR
    if tmp.exists():
        shutil.rmtree(tmp)
    for rel in files:
        src = Path(repo) / rel
        dst = tmp / rel
        dst.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(src, dst)
    if old.exists():
        shutil.rmtree(old)
    if snap.exists():
        snap.rename(old)
    tmp.rename(snap)
    if old.exists():
        shutil.rmtree(old)


def diff_files(base: Path, other: Path) -> dict:
    """Compare two dirs (base = snapshot, other = repo). manifest.json is ignored."""
    base = Path(base)
    other = Path(other)

    def _hashes(root: Path) -> dict[str, str]:
        if not root.is_dir():
            return {}
        return {
            rel: sha256_hex((root / rel).read_bytes())
            for rel in iter_repo_files(root)
            if rel != MANIFEST_NAME
        }

    a = _hashes(base)
    b = _hashes(other)
    return {
        "added": sorted(set(b) - set(a)),
        "removed": sorted(set(a) - set(b)),
        "changed": sorted(rel for rel in set(a) & set(b) if a[rel] != b[rel]),
    }


def team_init(source: str, public_key_hex: str, root: Path) -> dict:
    """Verify a team repo and install its snapshot + lock file into root."""
    root = Path(root)
    if not _is_git_url(source):
        source = str(Path(source).expanduser().resolve())
    repo = fetch_repo(source, root)
    result = check_repo(repo, public_key_hex)
    manifest = result["manifest"]
    _copy_snapshot(repo, manifest["files"], root)
    lock = {
        "version": LOCK_VERSION,
        "source": source,
        "public_key": public_key_hex,
        "commit": commit_of(repo),
        "team": result["team"],
        "files": manifest["files"],
        "manifest_signature": manifest.get("signature", ""),
        "installed_at": _now_iso(),
    }
    write_lock(root, lock)
    return lock


def team_pull(root: Path) -> dict:
    """Re-fetch and verify the team repo; update snapshot + lock only when valid."""
    root = Path(root)
    lock = read_lock(root)
    repo = fetch_repo(lock["source"], root)
    result = check_repo(repo, lock["public_key"])
    manifest = result["manifest"]
    changes = diff_files(root / SNAPSHOT_DIR, repo)
    _copy_snapshot(repo, manifest["files"], root)
    new_lock = {
        **lock,
        "commit": commit_of(repo),
        "team": result["team"],
        "files": manifest["files"],
        "manifest_signature": manifest.get("signature", ""),
        "installed_at": _now_iso(),
    }
    write_lock(root, new_lock)
    return {"lock": new_lock, "changes": changes, "team": result["team"]}


def team_check(root: Path, repo: str | None = None, public_key_hex: str | None = None) -> dict:
    """Verify a repo (default: the installed repo) without installing it."""
    root = Path(root)
    lock = read_lock(root) if (root / LOCK_NAME).is_file() else None
    if repo is None:
        if lock is None:
            raise TeamConfigError("no team config installed; pass --repo and --public-key")
        repo = lock["source"]
        public_key_hex = public_key_hex or lock.get("public_key")
    if public_key_hex is None:
        if lock is None or not lock.get("public_key"):
            raise TeamConfigError("--public-key is required")
        public_key_hex = lock["public_key"]
    if _is_git_url(repo):
        repo_dir = fetch_repo(repo, root)
    else:
        repo_dir = Path(repo).expanduser()
    result = check_repo(repo_dir, public_key_hex)
    return {"ok": True, "repo": str(repo_dir), "team": result["team"], "extras": result["extras"]}


def team_status(root: Path) -> dict:
    """Show installed lock info and drift between snapshot and the current repo."""
    root = Path(root)
    lock = read_lock(root)
    repo = fetch_repo(lock["source"], root)
    drift: dict[str, Any] = diff_files(root / SNAPSHOT_DIR, repo)
    drift["manifest_changed"] = False
    try:
        manifest = load_manifest(repo)
        drift["manifest_changed"] = manifest.get("signature") != lock.get("manifest_signature")
    except TeamConfigError:
        drift["manifest_changed"] = True
    drift["signature_valid"] = verify_signature(repo, lock["public_key"])
    drift["has_drift"] = bool(
        drift["added"] or drift["removed"] or drift["changed"] or drift["manifest_changed"]
    )
    return {"lock": lock, "drift": drift, "repo": str(repo)}


def generate_keypair() -> dict:
    seed = os.urandom(32)
    return {"seed": seed.hex(), "public": ed25519.public_key(seed).hex()}
