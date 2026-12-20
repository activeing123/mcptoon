# search-first: 搜过=本机仓库 候选=无 结论=自建 理由=零依赖 Ed25519 验签/签名实现
"""Pure-Python Ed25519 (RFC 8032) sign/verify, standard library only.

Used by the team repo manifest and the offline license file. Not constant-time;
intended for local offline signature checks, not for side-channel sensitive use.
"""

from __future__ import annotations

import hashlib

P = 2**255 - 19
L = 2**252 + 27742317777372353535851937790883648493
D = -121665 * pow(121666, P - 2, P) % P
I = pow(2, (P - 1) // 4, P)


def _xrecover(y: int) -> int:
    xx = (y * y - 1) * pow(D * y * y + 1, P - 2, P)
    x = pow(xx, (P + 3) // 8, P)
    if (x * x - xx) % P != 0:
        x = (x * I) % P
    if (x * x - xx) % P != 0:
        raise ValueError("point is not on the curve")
    if x % 2 != 0:
        x = P - x
    return x


def _isoncurve(pt: tuple[int, int]) -> bool:
    x, y = pt
    return (-x * x + y * y - 1 - D * x * x * y * y) % P == 0


def _edwards(p1: tuple[int, int], p2: tuple[int, int]) -> tuple[int, int]:
    x1, y1 = p1
    x2, y2 = p2
    t = D * x1 * x2 * y1 * y2
    x3 = (x1 * y2 + x2 * y1) * pow(1 + t, P - 2, P)
    y3 = (y1 * y2 + x1 * x2) * pow(1 - t, P - 2, P)
    return (x3 % P, y3 % P)


def _scalarmult(pt: tuple[int, int], e: int) -> tuple[int, int]:
    if e == 0:
        return (0, 1)
    q = _scalarmult(pt, e // 2)
    q = _edwards(q, q)
    if e & 1:
        q = _edwards(q, pt)
    return q


def _encodepoint(pt: tuple[int, int]) -> bytes:
    x, y = pt
    return (y | ((x & 1) << 255)).to_bytes(32, "little")


def _decodepoint(data: bytes) -> tuple[int, int]:
    if len(data) != 32:
        raise ValueError("point must be 32 bytes")
    y = int.from_bytes(data, "little") & ((1 << 255) - 1)
    if y >= P:
        raise ValueError("y out of range")
    x = _xrecover(y)
    if (x & 1) != (data[31] >> 7):
        x = P - x
    pt = (x, y)
    if not _isoncurve(pt):
        raise ValueError("point is not on the curve")
    return pt


_BY = 4 * pow(5, P - 2, P) % P
_B = (_xrecover(_BY), _BY)


def _h(data: bytes) -> bytes:
    return hashlib.sha512(data).digest()


def public_key(seed: bytes) -> bytes:
    """Derive the 32-byte public key from a 32-byte seed."""
    if len(seed) != 32:
        raise ValueError("seed must be 32 bytes")
    h = _h(seed)
    a = (int.from_bytes(h[:32], "little") & ((1 << 254) - 8)) | (1 << 254)
    return _encodepoint(_scalarmult(_B, a))


def sign(seed: bytes, message: bytes) -> bytes:
    """Return the 64-byte Ed25519 signature of message under seed."""
    if len(seed) != 32:
        raise ValueError("seed must be 32 bytes")
    h = _h(seed)
    a = (int.from_bytes(h[:32], "little") & ((1 << 254) - 8)) | (1 << 254)
    pub = _encodepoint(_scalarmult(_B, a))
    r = int.from_bytes(_h(h[32:] + message), "little") % L
    r_enc = _encodepoint(_scalarmult(_B, r))
    k = int.from_bytes(_h(r_enc + pub + message), "little") % L
    s = (r + k * a) % L
    return r_enc + s.to_bytes(32, "little")


def verify(public: bytes, message: bytes, signature: bytes) -> bool:
    """Return True if signature is valid for message under public."""
    if len(public) != 32 or len(signature) != 64:
        return False
    try:
        a_pt = _decodepoint(public)
        r_pt = _decodepoint(signature[:32])
    except ValueError:
        return False
    s = int.from_bytes(signature[32:], "little")
    if s >= L:
        return False
    k = int.from_bytes(_h(signature[:32] + public + message), "little") % L
    return _scalarmult(_B, s) == _edwards(r_pt, _scalarmult(a_pt, k))
