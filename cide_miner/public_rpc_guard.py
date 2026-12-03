"""Restricted Public RPC Allowlist & Non-Custodial Security Guard (Apache-2.0).

Enforces:
1. Only public CIDE Network RPC endpoints (or explicit local loopback for testing).
2. Only strictly allowlisted mining & read-only status/reward/balance RPC paths.
3. Zero access to private keys, seed phrases, 24-word mnemonics, or financial signing.
4. Strict TLS 1.2+ certificate verification on all HTTPS connections.
"""
from __future__ import annotations

import re
import ssl
from typing import Any
from urllib.parse import urlparse

DEFAULT_PUBLIC_RPC_URL = "https://rpc.cidenetwork.com"
ALLOWED_PUBLIC_RPC_HOSTS: frozenset[str] = frozenset({
    "rpc.cidenetwork.com",
    "cidenetwork.com",
    "www.cidenetwork.com",
    "127.0.0.1",
    "localhost",
})

# OSS-HIGH-02: Exact 1:1 (HTTP method, path) allowlist matching AG6LiveRPCClient
# and AG1's authorized mining/read-only RPC endpoints.
# Financial tx signing/submission, vault, exchange, AI, NFT, and admin routes are FORBIDDEN.
ALLOWED_PUBLIC_MINER_RPC_METHODS: dict[str, frozenset[str]] = {
    "/v1/rpc/health": frozenset({"GET"}),
    "/v1/rpc/chain/status": frozenset({"GET"}),
    "/v1/rpc/chain/identity": frozenset({"GET"}),
    "/v1/rpc/mining/template": frozenset({"GET"}),
    "/v1/rpc/mining/status": frozenset({"GET"}),
    "/v1/rpc/mining/submit-contribution": frozenset({"POST"}),
    "/v1/rpc/mining/submit-pow-pos-work": frozenset({"POST"}),
    "/v1/rpc/wallet/balance": frozenset({"GET"}),
    "/v1/rpc/explorer/rewards": frozenset({"GET"}),
}
ALLOWED_PUBLIC_MINER_RPC_PATHS: tuple[str, ...] = tuple(ALLOWED_PUBLIC_MINER_RPC_METHODS.keys())

FORBIDDEN_FINANCIAL_OR_PRIVATE_PATHS: tuple[str, ...] = (
    "/v1/rpc/tx/submit",
    "/v1/rpc/tx/prepare",
    "/v1/rpc/transfer",
    "/v1/rpc/dex/",
    "/v1/rpc/vault/",
    "/v1/rpc/nft/",
    "/v1/rpc/tokens/",
    "/v1/rpc/admin/",
    "/api/v51/exchange",
    "/api/v51/ai",
)

FORBIDDEN_SECRET_FIELDS: tuple[str, ...] = (
    "priv_hex",
    "private_key",
    "seed",
    "seed_phrase",
    "mnemonic",
    "24_words",
    "recovery_phrase",
    "password",
    "passphrase",
    "secret_key",
    "keystore",
    "kurtarma",
)


def build_strict_tls_context() -> ssl.SSLContext:
    ctx = ssl.create_default_context()
    ctx.minimum_version = ssl.TLSVersion.TLSv1_2
    ctx.check_hostname = True
    ctx.verify_mode = ssl.CERT_REQUIRED
    return ctx


def validate_public_rpc_url(url: str, *, allow_loopback: bool = True) -> dict[str, Any]:
    raw = (url or "").strip()
    if not raw:
        return {"ok": False, "error": "RPC_URL_EMPTY"}
    if "mainnet" in raw.lower():
        return {"ok": False, "error": "MAINNET_RPC_BLOCKED"}
    parsed = urlparse(raw)
    if parsed.username or parsed.password:
        return {"ok": False, "error": "RPC_URL_CREDENTIALS_FORBIDDEN"}
    scheme = (parsed.scheme or "").lower()
    host = (parsed.hostname or "").lower()
    if host not in ALLOWED_PUBLIC_RPC_HOSTS:
        return {"ok": False, "error": f"RPC_HOST_NOT_IN_PUBLIC_ALLOWLIST:{host}"}
    is_local = host in ("127.0.0.1", "localhost")
    if is_local:
        if not allow_loopback:
            return {"ok": False, "error": "LOOPBACK_RPC_DISABLED"}
        if scheme not in ("http", "https"):
            return {"ok": False, "error": f"INVALID_RPC_SCHEME:{scheme}"}
    else:
        if scheme != "https":
            return {"ok": False, "error": "PUBLIC_RPC_REQUIRES_HTTPS_TLS"}
        if parsed.port not in (None, 443, 8443):
            return {"ok": False, "error": f"NON_STANDARD_PUBLIC_RPC_PORT_FORBIDDEN:{parsed.port}"}
    return {"ok": True, "url": raw.rstrip("/"), "host": host, "is_local": is_local}


def validate_public_miner_rpc_path(path: str, *, method: str = "GET") -> dict[str, Any]:
    clean = (path or "").split("?", 1)[0].strip()
    norm_method = (method or "GET").strip().upper()
    for bad in FORBIDDEN_FINANCIAL_OR_PRIVATE_PATHS:
        if clean.startswith(bad):
            return {"ok": False, "error": f"FORBIDDEN_NON_MINER_RPC_PATH:{clean}"}
    allowed_methods = ALLOWED_PUBLIC_MINER_RPC_METHODS.get(clean)
    if allowed_methods is None:
        return {"ok": False, "error": f"RPC_PATH_NOT_IN_MINER_ALLOWLIST:{clean}"}
    if norm_method not in allowed_methods:
        return {"ok": False, "error": f"RPC_METHOD_NOT_ALLOWED:{norm_method}:{clean}"}
    return {"ok": True, "path": clean, "method": norm_method}


def assert_zero_secret_material(payload: Any) -> dict[str, Any]:
    """Rejects any dict/string containing private keys, seeds, or 24-word mnemonics."""
    text = str(payload).lower()
    for bad in FORBIDDEN_SECRET_FIELDS:
        if bad in text:
            return {"ok": False, "error": f"FORBIDDEN_SECRET_MATERIAL_DETECTED:{bad}"}

    def _scan_values(obj: Any) -> str | None:
        if isinstance(obj, str):
            stripped = obj.strip()
            words = [w for w in stripped.split() if w.isalpha()]
            if len(words) in (12, 24):
                return "FORBIDDEN_MNEMONIC_PHRASE_REJECTED"
            if re.fullmatch(r"[0-9a-fA-F]{64}|[0-9a-fA-F]{128}", stripped):
                return "FORBIDDEN_RAW_HEX_KEY_MATERIAL_REJECTED"
            return None
        if isinstance(obj, dict):
            for k, v in obj.items():
                if str(k).lower() in (
                    "pub_hex",
                    "signature_hex",
                    "sha256",
                    "block_hash",
                    "hash",
                    "genesis_hash",
                    "prev_hash",
                    "pow_hash",
                    "proof_hash",
                    "header_hash",
                    "state_root",
                    "merkle_root",
                    "tx_hash",
                ):
                    continue
                hit = _scan_values(v)
                if hit:
                    return hit
            return None
        if isinstance(obj, (list, tuple, set)):
            for item in obj:
                hit = _scan_values(item)
                if hit:
                    return hit
        return None

    hit = _scan_values(payload)
    if hit:
        return {"ok": False, "error": hit}
    return {"ok": True}


def verify_artifact_sha256(file_path: str, expected_sha256: str) -> dict[str, Any]:
    """Fail-closed SHA-256 integrity verifier against tampered binaries or malicious updates."""
    import hashlib
    from pathlib import Path

    p = Path(file_path)
    exp = (expected_sha256 or "").strip().lower()
    if not p.is_file() or len(exp) != 64:
        return {"ok": False, "error": "INVALID_ARTIFACT_OR_EXPECTED_SHA256"}
    h = hashlib.sha256()
    with p.open("rb") as fh:
        for chunk in iter(lambda: fh.read(65536), b""):
            h.update(chunk)
    actual = h.hexdigest().lower()
    if actual != exp:
        return {
            "ok": False,
            "error": "ARTIFACT_SHA256_MISMATCH_TAMPER_DETECTED",
            "expected": exp,
            "actual": actual,
        }
    return {"ok": True, "sha256": actual}
