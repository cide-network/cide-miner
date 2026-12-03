"""Standalone bounded SHA-256 PoW helper and host authorization guard (Apache-2.0)."""
from __future__ import annotations

import hashlib
import time
from typing import Any


def check_pow_host_authorization(
    host_label: str,
    *,
    provider_tos_approved: bool = False,
) -> dict[str, Any]:
    """Verifies whether local desktop/workstation PoW mining is permitted by host policy."""
    label = (host_label or "LOCAL_DESKTOP").strip().upper()
    restricted_cloud_prefixes = ("VPS", "CLOUD", "SHARED_HOST", "POS_ONLY")
    if any(label.startswith(p) for p in restricted_cloud_prefixes) and not provider_tos_approved:
        return {
            "ok": False,
            "error": f"POW_REQUIRES_PROVIDER_TOS_APPROVAL:{label}",
            "host_label": label,
        }
    return {"ok": True, "host_label": label, "pow_enabled": True}


class BoundedRealPoWMiner:
    """Bounded double-SHA256 PoW worker with strict per-call hash cap."""

    def __init__(
        self,
        *,
        miner_id: str,
        host_label: str = "LOCAL_DESKTOP",
        max_hashes_per_call: int = 50_000,
    ) -> None:
        self.miner_id = str(miner_id or "cide-oss-miner").strip()
        self.host_label = str(host_label or "LOCAL_DESKTOP").strip()
        self.max_hashes_per_call = max(1, min(int(max_hashes_per_call), 250_000))

    def mine_slice(
        self,
        *,
        header_prefix: str,
        difficulty_prefix: str = "00",
        start_nonce: int = 1,
    ) -> dict[str, Any]:
        target = (difficulty_prefix or "00").strip().lower() or "00"
        t0 = time.perf_counter()
        tried = 0
        for i in range(self.max_hashes_per_call):
            nonce = str(start_nonce + i)
            raw = f"{header_prefix}|{nonce}".encode("utf-8")
            digest = hashlib.sha256(hashlib.sha256(raw).digest()).hexdigest()
            tried += 1
            if digest.startswith(target):
                elapsed = max(0.0001, time.perf_counter() - t0)
                return {
                    "ok": True,
                    "found": True,
                    "nonce": nonce,
                    "hash": digest,
                    "hashes_tried": tried,
                    "hashrate_hps": round(tried / elapsed, 2),
                }
        elapsed = max(0.0001, time.perf_counter() - t0)
        return {
            "ok": True,
            "found": False,
            "nonce": "",
            "hash": "",
            "hashes_tried": tried,
            "hashrate_hps": round(tried / elapsed, 2),
        }
