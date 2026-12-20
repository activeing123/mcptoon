# search-first: 搜过=本机仓库 候选=无 结论=自建 理由=企业版哈希链审计日志为新功能
"""Audit log: append-only JSONL with a sha256 hash chain.

Each line is one JSON object::

    {"v": 1, "seq": 1, "ts": "...", "prev": "", "actor": "...",
     "client": "cli", "agent": "", "server": "s", "tool": "t",
     "args_digest": "<sha256>", "args_preview": "...", "decision": "allow",
     "rule": "...", "mode": "enforce", "duration_ms": 12, "result": "ok",
     "error": "", "hash": "<sha256 of canonical json without hash>"}

``prev`` is the previous entry's hash ("" for the first entry), so removing,
reordering or editing any line breaks verification from that point on.
"""

from __future__ import annotations

import contextlib
import hashlib
import json
import os
import re
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from .policy import REDACTED, canonical_json

AUDIT_NAME = "audit.jsonl"
AUDIT_VERSION = 1
EXPORT_FORMATS = ("jsonl", "json")

_SENSITIVE_KEY = re.compile(
    r"(password|passwd|pwd|secret|token|api[_-]?key|apikey|authorization|cookie|private[_-]?key)",
    re.IGNORECASE,
)
_SECRET_VALUE = re.compile(
    r"(sk-[A-Za-z0-9_-]{8,}|ghp_[A-Za-z0-9]{20,}|github_pat_[A-Za-z0-9_]{10,}"
    r"|AKIA[0-9A-Z]{16}|xox[baprs]-[A-Za-z0-9-]{10,}"
    r"|-----BEGIN [A-Z ]*PRIVATE KEY-----)"
)


def _now_iso() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def audit_path(root: Path | str) -> Path:
    return Path(root) / AUDIT_NAME


def _scrub(value: Any) -> Any:
    if isinstance(value, dict):
        out = {}
        for k, v in value.items():
            out[k] = REDACTED if _SENSITIVE_KEY.search(str(k)) else _scrub(v)
        return out
    if isinstance(value, list):
        return [_scrub(v) for v in value]
    if isinstance(value, str):
        return _SECRET_VALUE.sub(REDACTED, value)
    return value


def safe_args_preview(args: Any, max_len: int = 300) -> str:
    """A short, secret-scrubbed JSON preview of tool arguments for the audit log."""
    try:
        text = json.dumps(_scrub(args), ensure_ascii=False, sort_keys=True, default=str)
    except (TypeError, ValueError):
        text = str(args)
    if len(text) > max_len:
        text = text[: max_len - 1] + "…"
    return text


def args_digest(args: Any) -> str:
    return hashlib.sha256(canonical_json(args)).hexdigest()


@contextlib.contextmanager
def _locked(fh):
    try:
        import msvcrt  # type: ignore
    except ImportError:
        import fcntl  # type: ignore

        fcntl.flock(fh.fileno(), fcntl.LOCK_EX)
        try:
            yield
        finally:
            fcntl.flock(fh.fileno(), fcntl.LOCK_UN)
        return
    fh.seek(0)
    msvcrt.locking(fh.fileno(), msvcrt.LK_LOCK, 1)
    try:
        yield
    finally:
        fh.seek(0)
        msvcrt.locking(fh.fileno(), msvcrt.LK_UNLCK, 1)


def _read_lines(path: Path) -> list[str]:
    if not path.is_file():
        return []
    return [ln for ln in path.read_text(encoding="utf-8", errors="replace").splitlines() if ln.strip()]


def append(root: Path | str, record: dict) -> dict:
    """Append one record to the hash chain and return the stored entry."""
    path = audit_path(root)
    path.parent.mkdir(parents=True, exist_ok=True)
    rec = dict(record)
    with path.open("a+b") as fh:
        with _locked(fh):
            fh.seek(0)
            raw = fh.read().decode("utf-8", errors="replace")
            lines = [ln for ln in raw.splitlines() if ln.strip()]
            prev = ""
            seq = 1
            if lines:
                try:
                    last = json.loads(lines[-1])
                    prev = str(last.get("hash", ""))
                    seq = int(last.get("seq", 0)) + 1
                except (json.JSONDecodeError, ValueError, AttributeError):
                    prev = ""
                    seq = len(lines) + 1
            entry: dict[str, Any] = {
                "v": AUDIT_VERSION,
                "seq": seq,
                "ts": rec.pop("ts", None) or _now_iso(),
                "prev": prev,
            }
            entry.update(rec)
            body = {k: v for k, v in entry.items() if k != "hash"}
            entry["hash"] = hashlib.sha256(canonical_json(body)).hexdigest()
            fh.seek(0, 2)
            fh.write((json.dumps(entry, ensure_ascii=False, sort_keys=True) + "\n").encode("utf-8"))
            fh.flush()
            os.fsync(fh.fileno())
    return entry


def read_entries(root: Path | str) -> list[dict]:
    """Return all audit entries in file order; malformed lines are skipped."""
    out: list[dict] = []
    for line in _read_lines(audit_path(root)):
        try:
            entry = json.loads(line)
        except json.JSONDecodeError:
            continue
        if isinstance(entry, dict):
            out.append(entry)
    return out


def verify(root: Path | str) -> dict:
    """Verify seq/prev/hash continuity of the whole audit log."""
    path = audit_path(root)
    lines = _read_lines(path)
    prev = ""
    expected_seq = 1
    count = 0
    for lineno, line in enumerate(lines, 1):
        try:
            entry = json.loads(line)
        except json.JSONDecodeError as exc:
            return {"ok": False, "entries": count, "error": f"line {lineno}: invalid JSON: {exc}", "bad_seq": expected_seq}
        if not isinstance(entry, dict):
            return {"ok": False, "entries": count, "error": f"line {lineno}: not an object", "bad_seq": expected_seq}
        if entry.get("seq") != expected_seq:
            return {
                "ok": False,
                "entries": count,
                "error": f"line {lineno}: seq {entry.get('seq')!r} != expected {expected_seq}",
                "bad_seq": expected_seq,
            }
        if entry.get("prev") != prev:
            return {
                "ok": False,
                "entries": count,
                "error": f"line {lineno}: prev hash mismatch (entry seq {entry.get('seq')})",
                "bad_seq": expected_seq,
            }
        body = {k: v for k, v in entry.items() if k != "hash"}
        expected_hash = hashlib.sha256(canonical_json(body)).hexdigest()
        if entry.get("hash") != expected_hash:
            return {
                "ok": False,
                "entries": count,
                "error": f"line {lineno}: hash mismatch (entry seq {entry.get('seq')})",
                "bad_seq": expected_seq,
            }
        prev = str(entry["hash"])
        expected_seq += 1
        count += 1
    return {"ok": True, "entries": count, "error": None, "bad_seq": None}


def export_audit(root: Path | str, out_path: Path | str, fmt: str = "jsonl") -> dict:
    """Write the audit log to out_path as JSONL or a JSON array."""
    if fmt not in EXPORT_FORMATS:
        raise ValueError(f"format must be one of {EXPORT_FORMATS}")
    entries = read_entries(root)
    out = Path(out_path)
    out.parent.mkdir(parents=True, exist_ok=True)
    if fmt == "jsonl":
        out.write_text(
            "".join(json.dumps(e, ensure_ascii=False, sort_keys=True) + "\n" for e in entries),
            encoding="utf-8",
        )
    else:
        out.write_text(json.dumps(entries, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return {"entries": len(entries), "out": str(out), "format": fmt}
