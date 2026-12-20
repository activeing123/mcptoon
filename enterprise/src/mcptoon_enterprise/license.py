# search-first: 搜过=本机仓库 候选=无 结论=自建 理由=企业版离线许可证验签为新功能
"""Offline license: an Ed25519-signed JSON payload with a feature list.

License file shape::

    {"payload": {"v": 1, "licensee": "Acme", "plan": "team",
                 "issued_at": "2026-12-20", "expires_at": "2027-12-20",
                 "features": ["report", "plugin"], "seats": 5},
     "signature": "<hex>"}

The signature covers ``canonical_json(payload)``. Verification is offline
against the embedded vendor public key (override with the environment variable
MCPTOON_ENTERPRISE_LICENSE_PUBLIC_KEY, e.g. in tests). An expired license
stays valid for a 30-day grace period; beyond that it is invalid.
"""

from __future__ import annotations

import json
import os
from datetime import datetime, timezone
from pathlib import Path

from . import ed25519
from .policy import canonical_json

LICENSE_NAME = "license.json"
GRACE_DAYS = 30
PLANS = ("team", "enterprise")
FEATURES = ("team_config", "policy", "audit", "report", "plugin")
# Vendor public key (Ed25519, hex). The matching private seed is kept offline
# and never committed; replace this constant with your own public key.
EMBEDDED_PUBLIC_KEY = "ea1d45ad2b63ada09f05c374c3c937f12cb9b93d239aa2417ae8210eaf4c5adb"
PUBLIC_KEY_ENV = "MCPTOON_ENTERPRISE_LICENSE_PUBLIC_KEY"
# The 0.1.x line is free: report and plugin build run without a license.
# Set this to False (or ship a paid build) to require a signed license again.
FREE_EDITION = True


class LicenseError(Exception):
    """Raised when a license is invalid or a feature is not licensed."""


def public_key_hex() -> str:
    return os.environ.get(PUBLIC_KEY_ENV) or EMBEDDED_PUBLIC_KEY


def _parse_when(value) -> datetime | None:
    if not isinstance(value, str) or not value.strip():
        return None
    text = value.strip()
    try:
        if len(text) == 10:
            return datetime.strptime(text, "%Y-%m-%d").replace(tzinfo=timezone.utc)
        if text.endswith("Z"):
            text = text[:-1] + "+00:00"
        dt = datetime.fromisoformat(text)
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=timezone.utc)
        return dt.astimezone(timezone.utc)
    except ValueError:
        return None


def build_license(payload: dict, seed_hex: str) -> dict:
    """Sign a license payload with the vendor private seed (hex)."""
    if not isinstance(payload, dict):
        raise LicenseError("license payload must be an object")
    signature = ed25519.sign(bytes.fromhex(seed_hex), canonical_json(payload))
    return {"payload": payload, "signature": signature.hex()}


def verify_license(doc, public_key: str | None = None, now: datetime | None = None) -> dict:
    """Verify signature, validity window and grace period.

    Returns {"valid", "reason", "grace", "payload", "days_left"}.
    """
    now = now or datetime.now(timezone.utc)
    if now.tzinfo is None:
        now = now.replace(tzinfo=timezone.utc)
    result = {"valid": False, "reason": "", "grace": False, "payload": None, "days_left": None}
    if not isinstance(doc, dict):
        result["reason"] = "license must be an object"
        return result
    payload = doc.get("payload")
    signature_hex = doc.get("signature")
    if not isinstance(payload, dict):
        result["reason"] = "license payload missing"
        return result
    if not isinstance(signature_hex, str):
        result["reason"] = "license signature missing"
        return result
    try:
        public = bytes.fromhex(public_key or public_key_hex())
        signature = bytes.fromhex(signature_hex)
    except ValueError:
        result["reason"] = "public key or signature is not valid hex"
        return result
    if not ed25519.verify(public, canonical_json(payload), signature):
        result["reason"] = "license signature is invalid"
        return result
    expires = _parse_when(payload.get("expires_at"))
    if expires is None:
        result["reason"] = "expires_at is missing or invalid"
        return result
    not_before = _parse_when(payload.get("not_before")) if payload.get("not_before") else None
    if not_before is not None and now < not_before:
        result["reason"] = f"license not valid before {payload.get('not_before')}"
        return result
    if now > expires:
        days_over = (now - expires).days
        if days_over > GRACE_DAYS:
            result["reason"] = f"license expired {days_over} days ago (grace period is {GRACE_DAYS} days)"
            return result
        result.update(
            valid=True,
            grace=True,
            reason=f"license expired {days_over} days ago; in {GRACE_DAYS}-day grace period",
            payload=payload,
            days_left=0,
        )
        return result
    result.update(
        valid=True,
        reason="valid",
        payload=payload,
        days_left=max(0, (expires - now).days),
    )
    return result


def _license_status_raw(root: Path | str, public_key: str | None = None) -> dict:
    """Read root/license.json and verify it; never raises for a bad file."""
    path = Path(root) / LICENSE_NAME
    if not path.is_file():
        return {
            "present": False,
            "valid": False,
            "grace": False,
            "reason": "no license installed",
            "payload": None,
            "days_left": None,
        }
    try:
        doc = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        return {
            "present": True,
            "valid": False,
            "grace": False,
            "reason": f"{LICENSE_NAME} is unreadable: {exc}",
            "payload": None,
            "days_left": None,
        }
    result = verify_license(doc, public_key=public_key)
    result["present"] = True
    return result


def license_status(root: Path | str, public_key: str | None = None) -> dict:
    """License status plus the current edition flag (free until FREE_EDITION flips)."""
    result = _license_status_raw(root, public_key=public_key)
    result["free_edition"] = FREE_EDITION
    return result


def activate_license(license_file: Path | str, root: Path | str, public_key: str | None = None) -> dict:
    """Verify a license file and install it as root/license.json."""
    path = Path(license_file)
    try:
        doc = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise LicenseError(f"license file is unreadable: {exc}") from exc
    result = verify_license(doc, public_key=public_key)
    if not result["valid"]:
        raise LicenseError(f"license is not valid: {result['reason']}")
    root_path = Path(root)
    root_path.mkdir(parents=True, exist_ok=True)
    tmp = root_path / (LICENSE_NAME + ".tmp")
    tmp.write_text(json.dumps(doc, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    tmp.replace(root_path / LICENSE_NAME)
    return {
        "activated": True,
        "licensee": result["payload"].get("licensee", ""),
        "plan": result["payload"].get("plan", ""),
        "grace": result["grace"],
        "days_left": result["days_left"],
    }


def has_feature(root: Path | str, feature: str) -> bool:
    if FREE_EDITION:
        return True
    status = license_status(root)
    if not status["valid"]:
        return False
    payload = status.get("payload") or {}
    features = payload.get("features") or []
    return feature in features


def require_feature(root: Path | str, feature: str) -> dict:
    """Return the license status when feature is licensed, else raise LicenseError."""
    status = license_status(root)
    if FREE_EDITION:
        return status
    if not status["valid"]:
        raise LicenseError(f"feature {feature!r} requires a valid license ({status['reason']})")
    payload = status.get("payload") or {}
    features = payload.get("features") or []
    if feature not in features:
        raise LicenseError(f"feature {feature!r} is not included in this license")
    return status
