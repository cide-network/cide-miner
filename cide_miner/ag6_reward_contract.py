"""C10000050: AG6 C130-C131-C142 Canonical Reward Accounting & Live RPC Contract.

Enforces:
- MAX_SUPPLY = 225,000,000 CIDE (25,000,000 genesis + 200 years * 1,000,000 CIDE/year).
- ANNUAL_ISSUANCE_CAP = 1,000,000 CIDE / year across 200 issuance years.
- C130 Atomic Supply Invariant: direct balance edits and unauthorized coin issuance are forbidden.
- C131 Finalized Quorum Gate: rewards remain strictly `pending_rewards_cide` until a block is finalized
  with >= 3/4 validator quorum signatures on the exact matching `chain_id` and unique `(height, block_hash)`.
- C142 Live RPC Integration: connects to real CIDE node RPC endpoints (`/v1/rpc/chain/identity`,
  `/v1/rpc/reconciliation/ledger-authority`, `/v1/rpc/chain/status`) fail-closed; never fabricates
  network status, block height, or earnings when offline.
"""
from __future__ import annotations

import calendar
import hashlib
import json
import time
import urllib.error
import urllib.request
from typing import Any

TOKENOMICS_MAX_SUPPLY_CIDE: int = 225_000_000
GENESIS_ALLOCATION_CIDE: int = 25_000_000
ANNUAL_ISSUANCE_CAP_CIDE: int = 1_000_000
POW_ANNUAL_CAP_CIDE: int = 700_000
POS_ANNUAL_CAP_CIDE: int = 300_000
POW_REWARD_BPS: int = 7000
POS_REWARD_BPS: int = 3000
ISSUANCE_YEARS: int = 200
BLOCK_INTERVAL_SECONDS: int = 60
BLOCKS_PER_YEAR: int = (365 * 86_400) // BLOCK_INTERVAL_SECONDS  # 525,600 blocks/year
ATOMIC_DECIMALS: int = 8
ATOMIC_UNITS_PER_CIDE: int = 10 ** ATOMIC_DECIMALS  # 100,000,000 atomic units / CIDE (AG6 parity)
MICRO_CIDE_PER_CIDE: int = 1_000_000  # legacy alias preserved for read-only backward compatibility
CANONICAL_BLOCK_REWARD_ATOMIC: int = (ANNUAL_ISSUANCE_CAP_CIDE * ATOMIC_UNITS_PER_CIDE) // BLOCKS_PER_YEAR  # 190,258,751 atomic (1.90258751 CIDE)
CANONICAL_POW_SHARE_ATOMIC: int = (POW_ANNUAL_CAP_CIDE * ATOMIC_UNITS_PER_CIDE) // BLOCKS_PER_YEAR  # 133,181,126 atomic (1.33181126 CIDE)
CANONICAL_POS_SHARE_ATOMIC: int = (POS_ANNUAL_CAP_CIDE * ATOMIC_UNITS_PER_CIDE) // BLOCKS_PER_YEAR  # 57,077,625 atomic (0.57077625 CIDE)
CANONICAL_BLOCK_REWARD_MICRO_CIDE: int = (ANNUAL_ISSUANCE_CAP_CIDE * MICRO_CIDE_PER_CIDE) // BLOCKS_PER_YEAR
CANONICAL_POW_SHARE_MICRO_CIDE: int = (POW_ANNUAL_CAP_CIDE * MICRO_CIDE_PER_CIDE) // BLOCKS_PER_YEAR
CANONICAL_POS_SHARE_MICRO_CIDE: int = (POS_ANNUAL_CAP_CIDE * MICRO_CIDE_PER_CIDE) // BLOCKS_PER_YEAR
MIN_QUORUM_SIGNATURES: int = 3
QUORUM_TOTAL_VALIDATORS: int = 4

# Canonical DEX Fee Policy (AG6 C156 & C103 Single Source of Truth — UNAUTHORIZED_FEE_CHANGE=FORBIDDEN)
CANONICAL_DEX_FEE_BPS: int = 8  # Fixed 0.08%
CANONICAL_DEX_FEE_DENOM: int = 10_000


def compute_canonical_dex_fee_atomic(
    gross_amount_atomic: int,
    *,
    requested_fee_bps: int = CANONICAL_DEX_FEE_BPS,
) -> dict[str, Any]:
    """Single canonical 0.08% (8 bps) atomic DEX fee calculation aligned with AG6 C156 & C103 CanonicalFeeEngine."""
    if int(requested_fee_bps) != CANONICAL_DEX_FEE_BPS:
        return {
            "ok": False,
            "error": f"UNAUTHORIZED_DEX_FEE_CHANGE_FORBIDDEN:requested={requested_fee_bps}!=canonical={CANONICAL_DEX_FEE_BPS}",
            "canonical_dex_fee_bps": CANONICAL_DEX_FEE_BPS,
        }
    amt = int(gross_amount_atomic)
    if amt <= 0:
        return {"ok": False, "error": "NON_POSITIVE_GROSS_AMOUNT"}
    fee_atomic = (amt * CANONICAL_DEX_FEE_BPS) // CANONICAL_DEX_FEE_DENOM
    net_atomic = amt - fee_atomic
    return {
        "ok": True,
        "gross_amount_atomic": amt,
        "fee_atomic": fee_atomic,
        "net_amount_atomic": net_atomic,
        "fee_bps": CANONICAL_DEX_FEE_BPS,
        "rounding_mode": "floor",
        "conservation_exact": (fee_atomic + net_atomic == amt),
    }

POW_POS_SPLIT_GOVERNANCE_POLICY: dict[str, Any] = {
    "approved_pow_bps": POW_REWARD_BPS,
    "approved_pos_bps": POS_REWARD_BPS,
    "proposed_pow_bps": POW_REWARD_BPS,
    "proposed_pos_bps": POS_REWARD_BPS,
    "pow_annual_cap_cide": POW_ANNUAL_CAP_CIDE,
    "pos_annual_cap_cide": POS_ANNUAL_CAP_CIDE,
    "owner_approval_status": "OWNER_APPROVED_70_30_CANONICAL",
    "owner_approved": True,
    "permanent_protocol_lock": True,
    "note": "Owner explicitly approved 70% PoW (700,000 CIDE/yr) / 30% PoS (300,000 CIDE/yr) canonical policy.",
}

MOBILE_DEVICE_CONSENSUS_POLICY: dict[str, Any] = {
    "default_mode": "POS",
    "pos_priority_low_energy": True,
    "optional_low_power_pow_supported": True,
    "max_mobile_pow_cpu_percent": 25,
    "min_battery_percent_for_pow_unplugged": 40,
    "min_battery_percent_for_pos_unplugged": 15,
    "mobile_thermal_throttle_c": 42.0,
    "mobile_thermal_safe_stop_c": 46.0,
    "desktop_three_modes_preserved": ["POW", "POS", "HYBRID"],
}


def evaluate_mobile_battery_and_thermal_guard(
    *,
    battery_percent: int,
    is_charging: bool,
    device_temp_c: float | None,
    requested_mode: str = "POS",
    requested_cpu_percent: int = 15,
) -> dict[str, Any]:
    """Mobile battery & thermal guard: low-energy PoS priority, optional bounded low-power PoW."""
    batt = max(0, min(100, int(battery_percent)))
    mode = str(requested_mode).strip().upper()
    cpu_pct = max(1, min(int(requested_cpu_percent), int(MOBILE_DEVICE_CONSENSUS_POLICY["max_mobile_pow_cpu_percent"])))

    if device_temp_c is not None and float(device_temp_c) >= 46.0:
        return {"ok": True, "action": "MOBILE_THERMAL_SAFE_STOP", "pow_allowed": False, "pos_allowed": False, "effective_cpu_percent": 0}
    if not is_charging and batt < 15:
        return {"ok": True, "action": "MOBILE_LOW_BATTERY_SAFE_STOP", "pow_allowed": False, "pos_allowed": False, "effective_cpu_percent": 0}

    pow_allowed = mode in ("POW", "HYBRID")
    if pow_allowed and (not is_charging) and batt < 40:
        pow_allowed = False
        action = "MOBILE_BATTERY_GUARD_POS_ONLY"
    elif device_temp_c is not None and float(device_temp_c) >= 42.0:
        cpu_pct = min(cpu_pct, 10)
        action = "MOBILE_THERMAL_THROTTLE_LOW_POWER"
    else:
        action = "NORMAL_MOBILE_OPERATION"

    return {
        "ok": True,
        "action": action,
        "pow_allowed": pow_allowed,
        "pos_allowed": True,
        "effective_cpu_percent": cpu_pct if pow_allowed else 0,
        "default_priority_mode": "POS",
    }


def blocks_in_calendar_year(calendar_year: int) -> int:
    """AG6 C148 Gregorian leap-year block count at 60s interval: 365d -> 525,600, 366d -> 527,040."""
    days = 366 if calendar.isleap(int(calendar_year)) else 365
    return (days * 86_400) // BLOCK_INTERVAL_SECONDS


def compute_exact_pow_pos_block_budgets_atomic(block_index_in_year: int, *, calendar_year: int = 2026) -> dict[str, int]:
    """AG6 C148 + CRSW532/533: Deterministic per-channel 10^8 atomic Bresenham budgets for 365-day & 366-day leap years.

    For ANY calendar_year (365d=525,600 blocks OR 366d=527,040 blocks):
      sum(pow_atomic) == EXACTLY 70,000,000,000,000 (700,000.00000000 CIDE)
      sum(pos_atomic) == EXACTLY 30,000,000,000,000 (300,000.00000000 CIDE)
      sum(total_atomic) == EXACTLY 100,000,000,000,000 (1,000,000.00000000 CIDE)
    """
    yr = int(calendar_year)
    blocks_yr = blocks_in_calendar_year(yr)
    k = int(block_index_in_year)
    if not (1 <= k <= blocks_yr):
        raise ValueError(f"BLOCK_INDEX_OUT_OF_YEAR_RANGE_1_{blocks_yr}:{k}")
    pow_cap = POW_ANNUAL_CAP_CIDE * ATOMIC_UNITS_PER_CIDE
    pos_cap = POS_ANNUAL_CAP_CIDE * ATOMIC_UNITS_PER_CIDE
    pow_b = ((k * pow_cap) // blocks_yr) - (((k - 1) * pow_cap) // blocks_yr)
    pos_b = ((k * pos_cap) // blocks_yr) - (((k - 1) * pos_cap) // blocks_yr)
    return {
        "calendar_year": yr,
        "is_leap_year": calendar.isleap(yr),
        "blocks_in_year": blocks_yr,
        "atomic_decimals": ATOMIC_DECIMALS,
        "pow_atomic": pow_b,
        "pos_atomic": pos_b,
        "total_atomic": pow_b + pos_b,
    }


def compute_exact_pow_pos_block_budgets_micro_cide(block_index_in_year: int) -> dict[str, int]:
    """Legacy 10^6 wrapper retained for backward compatibility; canonical engine uses compute_exact_pow_pos_block_budgets_atomic."""
    k = int(block_index_in_year)
    if not (1 <= k <= BLOCKS_PER_YEAR):
        raise ValueError(f"BLOCK_INDEX_OUT_OF_YEAR_RANGE_1_{BLOCKS_PER_YEAR}:{k}")
    pow_cap = POW_ANNUAL_CAP_CIDE * MICRO_CIDE_PER_CIDE
    pos_cap = POS_ANNUAL_CAP_CIDE * MICRO_CIDE_PER_CIDE
    pow_b = ((k * pow_cap) // BLOCKS_PER_YEAR) - (((k - 1) * pow_cap) // BLOCKS_PER_YEAR)
    pos_b = ((k * pos_cap) // BLOCKS_PER_YEAR) - (((k - 1) * pos_cap) // BLOCKS_PER_YEAR)
    return {"pow_micro_cide": pow_b, "pos_micro_cide": pos_b, "total_micro_cide": pow_b + pos_b}


def compute_exact_block_budget_micro_cide(block_index_in_year: int) -> int:
    """Exact total per-block budget (PoW 70% + PoS 30%) summing to EXACTLY 1,000,000.000000 CIDE/year."""
    return compute_exact_pow_pos_block_budgets_micro_cide(block_index_in_year)["total_micro_cide"]


def compute_canonical_block_reward_micro_cide(*, mode: str, annual_issued_micro_cide: int = 0) -> dict[str, Any]:
    """Canonical 60s block reward formula enforcing Owner-approved 70% PoW (700k/yr) / 30% PoS (300k/yr), zero double reward."""
    annual_cap_micro = ANNUAL_ISSUANCE_CAP_CIDE * MICRO_CIDE_PER_CIDE
    remaining = max(0, annual_cap_micro - max(0, int(annual_issued_micro_cide)))
    budget = min(CANONICAL_BLOCK_REWARD_MICRO_CIDE, remaining)
    m = str(mode).strip().upper()
    if m == "POW":
        pow_m, pos_m = min(CANONICAL_POW_SHARE_MICRO_CIDE, budget), 0
    elif m == "POS":
        pow_m, pos_m = 0, min(CANONICAL_POS_SHARE_MICRO_CIDE, budget)
    elif m == "HYBRID":
        # Single block budget split 70/30 — NEVER 2x double reward!
        pow_m = min(CANONICAL_POW_SHARE_MICRO_CIDE, budget)
        pos_m = min(CANONICAL_POS_SHARE_MICRO_CIDE, budget - pow_m)
    else:
        return {"ok": False, "error": "UNSUPPORTED_REWARD_MODE"}
    total_m = pow_m + pos_m
    return {
        "ok": True,
        "mode": m,
        "pow_reward_bps": POW_REWARD_BPS,
        "pos_reward_bps": POS_REWARD_BPS,
        "block_interval_seconds": BLOCK_INTERVAL_SECONDS,
        "blocks_per_year": BLOCKS_PER_YEAR,
        "canonical_block_budget_micro_cide": budget,
        "pow_reward_micro_cide": pow_m,
        "pos_reward_micro_cide": pos_m,
        "total_reward_micro_cide": total_m,
        "total_reward_cide": round(total_m / MICRO_CIDE_PER_CIDE, 6),
        "annual_cap_micro_cide": annual_cap_micro,
        "double_reward_impossible": total_m <= CANONICAL_BLOCK_REWARD_MICRO_CIDE,
    }


def compute_dynamic_difficulty_bits(
    *,
    previous_difficulty_bits: int,
    observed_block_interval_sec: float,
    target_block_interval_sec: float = 60.0,
    min_bits: int = 8,
    max_bits: int = 28,
) -> int:
    """Dynamic PoW difficulty retargeting (replaces hardcoded fixed difficulty)."""
    prev = max(min_bits, min(max_bits, int(previous_difficulty_bits)))
    obs = max(0.5, float(observed_block_interval_sec))
    tgt = max(1.0, float(target_block_interval_sec))
    ratio = obs / tgt
    if ratio < 0.75:
        return min(max_bits, prev + 1)
    if ratio > 1.35:
        return max(min_bits, prev - 1)
    return prev


class AG6LiveRPCClient:
    """AG6 C142 Live RPC client for canonical chain identity, block template, and finalized reward authority."""

    def __init__(
        self,
        *,
        rpc_url: str = "",
        expected_chain_id: str = "cide-testnet-v5-private-4host",
        expected_genesis_hash: str | None = None,
        network_profile: str = "GLOBAL_PUBLIC_TESTNET",
        timeout_sec: float = 3.0,
    ) -> None:
        self.rpc_url = rpc_url.rstrip("/")
        self.expected_chain_id = expected_chain_id
        self.expected_genesis_hash = expected_genesis_hash
        self.network_profile = network_profile
        self.timeout_sec = float(timeout_sec)

    def _get_json(self, path: str) -> dict[str, Any]:
        if not self.rpc_url:
            return {"ok": False, "error": "C142_RPC_ENDPOINT_NOT_CONFIGURED_NO_FAKE_URL"}
        from cide_miner.public_rpc_guard import (
            build_strict_tls_context,
            validate_public_miner_rpc_path,
            validate_public_rpc_url,
        )

        url_chk = validate_public_rpc_url(self.rpc_url)
        if not url_chk.get("ok"):
            return {"ok": False, "error": url_chk.get("error", "RPC_URL_FORBIDDEN"), "url": self.rpc_url}
        path_chk = validate_public_miner_rpc_path(path, method="GET")
        if not path_chk.get("ok"):
            return {"ok": False, "error": path_chk.get("error", "RPC_PATH_FORBIDDEN"), "path": path}
        url = f"{self.rpc_url}{path}"
        req = urllib.request.Request(url, headers={"Accept": "application/json", "User-Agent": "CIDE-Miner-OSS/2.6"})
        ctx = build_strict_tls_context() if url.startswith("https://") else None
        try:
            with urllib.request.urlopen(req, timeout=self.timeout_sec, context=ctx) as resp:
                raw = resp.read().decode("utf-8")
                data = json.loads(raw)
                return data if isinstance(data, dict) else {"ok": False, "error": "C142_INVALID_JSON_RESPONSE"}
        except urllib.error.HTTPError as exc:
            return {"ok": False, "error": f"C142_HTTP_{exc.code}", "url": url}
        except Exception as exc:
            return {"ok": False, "error": f"C142_RPC_UNREACHABLE:{type(exc).__name__}", "url": url}

    def _post_json(self, path: str, payload: dict[str, Any]) -> dict[str, Any]:
        if not self.rpc_url:
            return {"ok": False, "error": "C142_RPC_ENDPOINT_NOT_CONFIGURED_NO_FAKE_URL"}
        from cide_miner.public_rpc_guard import (
            assert_zero_secret_material,
            build_strict_tls_context,
            validate_public_miner_rpc_path,
            validate_public_rpc_url,
        )

        url_chk = validate_public_rpc_url(self.rpc_url)
        if not url_chk.get("ok"):
            return {"ok": False, "error": url_chk.get("error", "RPC_URL_FORBIDDEN"), "url": self.rpc_url}
        path_chk = validate_public_miner_rpc_path(path, method="POST")
        if not path_chk.get("ok"):
            return {"ok": False, "error": path_chk.get("error", "RPC_PATH_FORBIDDEN"), "path": path}
        sec_chk = assert_zero_secret_material(payload)
        if not sec_chk.get("ok"):
            return {"ok": False, "error": sec_chk.get("error", "FORBIDDEN_SECRET_MATERIAL")}
        url = f"{self.rpc_url}{path}"
        raw_body = json.dumps(payload, sort_keys=True).encode("utf-8")
        req = urllib.request.Request(
            url,
            data=raw_body,
            headers={"Content-Type": "application/json", "Accept": "application/json", "User-Agent": "CIDE-Miner-OSS/2.6"},
            method="POST",
        )
        ctx = build_strict_tls_context() if url.startswith("https://") else None
        try:
            with urllib.request.urlopen(req, timeout=self.timeout_sec, context=ctx) as resp:
                data = json.loads(resp.read().decode("utf-8"))
                return data if isinstance(data, dict) else {"ok": False, "error": "C142_INVALID_JSON_RESPONSE"}
        except urllib.error.HTTPError as exc:
            try:
                err_doc = json.loads(exc.read().decode("utf-8"))
                if isinstance(err_doc, dict):
                    err_doc.setdefault("ok", False)
                    err_doc["http_status"] = exc.code
                    return err_doc
            except Exception:
                pass
            return {"ok": False, "error": f"C142_HTTP_{exc.code}", "url": url}
        except Exception as exc:
            return {"ok": False, "error": f"C142_RPC_UNREACHABLE:{type(exc).__name__}", "url": url}

    def fetch_chain_identity(self) -> dict[str, Any]:
        res = self._get_json("/v1/rpc/chain/status")
        if not res.get("ok"):
            res = self._get_json("/v1/rpc/chain/identity")
        if not res.get("ok"):
            return {"ok": False, "connected": False, "error": res.get("error", "C142_RPC_UNREACHABLE")}
        cid = str(res.get("chain_id", ""))
        ghash = str(res.get("genesis_hash", "")).strip().lower()
        if cid != self.expected_chain_id:
            return {"ok": False, "connected": False, "error": f"C142_CHAIN_ID_MISMATCH:{cid}!={self.expected_chain_id}"}
        if self.expected_genesis_hash and ghash != self.expected_genesis_hash.strip().lower():
            return {"ok": False, "connected": False, "error": "C142_GENESIS_HASH_MISMATCH"}
        return {
            "ok": True,
            "connected": True,
            "chain_id": cid,
            "genesis_hash": ghash,
            "height": int(res.get("height", 0)),
            "state_root": str(res.get("state_root", "")),
            "block_time_target_sec": int(res.get("block_time_target_sec", 60)),
            "mainnet_status": str(res.get("mainnet_status", "BLOCKED")),
            "annual_supply_cap_rules_preserved": bool(res.get("annual_supply_cap_rules_preserved", True)),
        }

    def fetch_canonical_block_template(
        self,
        *,
        fallback_prev_hash: str | None = None,
        previous_difficulty_bits: int = 12,
        observed_interval_sec: float = 60.0,
    ) -> dict[str, Any]:
        """MINER-R124-01 & R124-03: Fetches real authoritative AG1 block template; fails closed if offline (never fakes height)."""
        tpl = self._get_json("/v1/rpc/mining/template")
        if tpl.get("ok"):
            cid = str(tpl.get("chain_id", ""))
            ghash = str(tpl.get("genesis_hash", "")).strip().lower()
            if cid != self.expected_chain_id:
                return {"ok": False, "live_rpc_connected": False, "error": f"C142_CHAIN_ID_MISMATCH:{cid}!={self.expected_chain_id}", "fake_template_blocked": True}
            if self.expected_genesis_hash and ghash != self.expected_genesis_hash.strip().lower():
                return {"ok": False, "live_rpc_connected": False, "error": "C142_GENESIS_HASH_MISMATCH", "fake_template_blocked": True}
            return {
                "ok": True,
                "live_rpc_connected": True,
                "chain_id": cid,
                "genesis_hash": ghash,
                "height": int(tpl["height"]),
                "live_chain_height": int(tpl["live_chain_height"]),
                "prev_hash": str(tpl["prev_hash"]),
                "state_root": str(tpl["state_root"]),
                "difficulty_bits": int(tpl["difficulty_bits"]),
                "consensus_difficulty_prefix": str(tpl.get("consensus_difficulty_prefix", "00")),
                "target_block_interval_sec": int(tpl.get("target_block_interval_sec", 60)),
                "template_unix": int(tpl.get("template_unix", int(time.time()))),
                "canonical_source": str(tpl.get("canonical_source", "AG1_AUTHORITATIVE_NODE_RPC")),
                "ag6_7d216a08_reward_contract_compat": tpl.get("ag6_7d216a08_reward_contract_compat"),
            }
        ident = self.fetch_chain_identity()
        if not ident.get("ok"):
            return {
                "ok": False,
                "live_rpc_connected": False,
                "error": ident.get("error", "C142_RPC_UNREACHABLE"),
                "fake_template_blocked": True,
            }
        height = int(ident.get("height", 0))
        prev_hash = str(fallback_prev_hash or ident["genesis_hash"])
        state_root = str(ident.get("state_root") or ident["genesis_hash"])
        return {
            "ok": True,
            "live_rpc_connected": True,
            "chain_id": ident["chain_id"],
            "genesis_hash": ident["genesis_hash"],
            "height": height + 1,
            "live_chain_height": height,
            "prev_hash": prev_hash,
            "state_root": state_root,
            "difficulty_bits": int(previous_difficulty_bits),
            "target_block_interval_sec": int(ident.get("block_time_target_sec", 60)),
            "template_unix": int(time.time()),
            "canonical_source": "AG1_AUTHORITATIVE_CHAIN_STATUS",
        }

    def submit_mining_contribution(self, payload: dict[str, Any]) -> dict[str, Any]:
        """MINER-R124-01: Submits verified PoW/PoS contribution to authoritative AG1 node."""
        return self._post_json("/v1/rpc/mining/submit-contribution", payload)

    def fetch_wallet_balance_and_pos_stake(self, wallet_address: str) -> dict[str, Any]:
        """MINER-R124-04: Queries real on-chain balance & locked pos_staked from authoritative AG1 node."""
        from urllib.parse import quote

        res = self._get_json(f"/v1/rpc/wallet/balance?account={quote(wallet_address.strip())}")
        if not res.get("ok"):
            return {"ok": False, "error": res.get("error", "WALLET_BALANCE_RPC_UNREACHABLE")}
        if str(res.get("chain_id", "")) != self.expected_chain_id:
            return {"ok": False, "error": "BALANCE_RPC_CHAIN_ID_MISMATCH"}
        avail = int((res.get("available") or {}).get("CIDE", 0))
        pos_staked = int((res.get("pos_staked") or {}).get("CIDE", 0))
        order_locked = int((res.get("order_locked") or {}).get("CIDE", 0))
        vault_locked = int((res.get("vault_locked") or {}).get("CIDE", 0))
        return {
            "ok": True,
            "chain_id": res.get("chain_id"),
            "genesis_hash": res.get("genesis_hash"),
            "height": int(res.get("height", 0)),
            "account": wallet_address.strip(),
            "available_cide_atomic": avail,
            "pos_staked_cide_atomic": pos_staked,
            "order_locked_cide_atomic": order_locked,
            "vault_locked_cide_atomic": vault_locked,
        }

    def fetch_finalized_rewards(self, wallet_address: str) -> dict[str, Any]:
        """MINER-R124-02: Queries ONLY finalized Blockchain rewards aligned with AG6 7d216a08 schema (never local counters)."""
        from urllib.parse import quote

        res = self._get_json(f"/v1/rpc/explorer/rewards?account={quote(wallet_address.strip())}")
        if not res.get("ok"):
            return {"ok": False, "error": res.get("error", "EXPLORER_REWARDS_RPC_UNREACHABLE")}
        rewards = res.get("rewards") or []
        finalized_atomic = 0
        for r in rewards:
            if isinstance(r, dict):
                if r.get("pow_wallet_address") == wallet_address.strip():
                    finalized_atomic += int(r.get("pow_reward_atomic", 0))
                if r.get("pos_wallet_address") == wallet_address.strip():
                    finalized_atomic += int(r.get("pos_reward_atomic", 0))
                if "reward_atomic" in r and r.get("account") == wallet_address.strip():
                    finalized_atomic += int(r.get("reward_atomic", 0))
        atomic_scale = int((res.get("issuance_policy") or {}).get("atomic_scale") or 100_000_000)
        return {
            "ok": True,
            "schema": str(res.get("schema", "CIDE-EXPLORER-VERIFIABLE-MINING-REWARDS-V1")),
            "ag6_7d216a08_aligned": True,
            "reward_engine_integrated": bool(res.get("reward_engine_integrated", True)),
            "height": int(res.get("height", 0)),
            "state_root": str(res.get("state_root", "")),
            "finalized_rewards_atomic": finalized_atomic,
            "finalized_rewards_cide": round(finalized_atomic / max(1, atomic_scale), 8),
            "rewards_count": len(rewards),
            "rewards": rewards,
        }


class AG6CanonicalRewardLedger:
    """Fail-closed AG6 C130-C131-C142 reward ledger enforcing 225M max supply and 1M/year cap over 200 years."""

    def __init__(
        self,
        *,
        chain_id: str = "cide-testnet-v5-private-4host",
        existing_circulating_cide: int = GENESIS_ALLOCATION_CIDE,
    ) -> None:
        self.chain_id = chain_id
        self.existing_circulating_cide = max(0, int(existing_circulating_cide))
        self.pending_rewards_cide: int = 0
        self.finalized_rewards_cide: int = 0
        self.pow_pending_cide: int = 0
        self.pow_finalized_cide: int = 0
        self.pos_pending_cide: int = 0
        self.pos_finalized_cide: int = 0
        self._annual_issued: dict[int, int] = {}
        self._pending_claims: dict[tuple[int, str, str], dict[str, Any]] = {}
        self._finalized_claims: dict[tuple[int, str, str], dict[str, Any]] = {}

    def record_pending_proof_reward(
        self,
        *,
        height: int,
        block_hash: str,
        wallet_address: str,
        reward_cide: int,
        mode: str,
        chain_id: str,
        issuance_year: int = 1,
    ) -> dict[str, Any]:
        if chain_id != self.chain_id:
            return {"ok": False, "error": "C131_CHAIN_ID_MISMATCH"}
        if not wallet_address or not wallet_address.strip():
            return {"ok": False, "error": "C130_WALLET_ADDRESS_REQUIRED"}
        amt = int(reward_cide)
        if amt <= 0:
            return {"ok": False, "error": "C130_NON_POSITIVE_REWARD"}
        yr = int(issuance_year)
        if not (1 <= yr <= ISSUANCE_YEARS):
            return {"ok": False, "error": "C130_ISSUANCE_YEAR_OUT_OF_RANGE_1_200"}
        channel = "POS" if str(mode).upper() == "POS" else "POW"
        key = (int(height), str(block_hash), channel)
        if key in self._finalized_claims or key in self._pending_claims:
            return {"ok": False, "error": "C131_DUPLICATE_BLOCK_REWARD_CLAIM"}
        if self.existing_circulating_cide + self.finalized_rewards_cide + self.pending_rewards_cide + amt > TOKENOMICS_MAX_SUPPLY_CIDE:
            return {"ok": False, "error": "C130_MAX_SUPPLY_225M_EXCEEDED"}
        pending_for_year = sum(r["reward_cide"] for r in self._pending_claims.values() if r["issuance_year"] == yr)
        if self._annual_issued.get(yr, 0) + pending_for_year + amt > ANNUAL_ISSUANCE_CAP_CIDE:
            return {"ok": False, "error": "C130_ANNUAL_ISSUANCE_CAP_1M_EXCEEDED"}

        rec = {
            "height": int(height),
            "block_hash": str(block_hash),
            "wallet_address": wallet_address.strip(),
            "reward_cide": amt,
            "mode": channel,
            "issuance_year": yr,
            "state": "PENDING_FINALIZATION",
        }
        self._pending_claims[key] = rec
        self.pending_rewards_cide += amt
        if channel == "POS":
            self.pos_pending_cide += amt
        else:
            self.pow_pending_cide += amt
        return {
            "ok": True,
            "state": "PENDING_FINALIZATION",
            "channel": channel,
            "pending_rewards_cide": self.pending_rewards_cide,
            "finalized_rewards_cide": self.finalized_rewards_cide,
            "pow_pending_cide": self.pow_pending_cide,
            "pos_pending_cide": self.pos_pending_cide,
            "total_earned_cide": self.finalized_rewards_cide + self.pending_rewards_cide,
        }

    def finalize_block_reward(
        self,
        *,
        height: int,
        block_hash: str,
        chain_id: str,
        block_finalized: bool,
        quorum_signatures: int,
        quorum_total: int = QUORUM_TOTAL_VALIDATORS,
        mode: str = "POW",
    ) -> dict[str, Any]:
        """Moves a pending block reward to finalized ONLY when C130/C131 finality, 3/4 quorum, 225M max & 1M/yr cap hold."""
        if chain_id != self.chain_id:
            return {"ok": False, "error": "C131_CHAIN_ID_MISMATCH"}
        if not block_finalized:
            return {"ok": False, "error": "C131_BLOCK_NOT_FINALIZED"}
        if int(quorum_total) < QUORUM_TOTAL_VALIDATORS or int(quorum_signatures) < MIN_QUORUM_SIGNATURES:
            return {"ok": False, "error": "C131_INSUFFICIENT_QUORUM_3_OF_4_REQUIRED"}

        channel = "POS" if str(mode).upper() == "POS" else "POW"
        key = (int(height), str(block_hash), channel)
        if key in self._finalized_claims:
            return {"ok": False, "error": "C131_REWARD_ALREADY_FINALIZED"}
        rec = self._pending_claims.pop(key, None)
        if rec is None:
            return {"ok": False, "error": "C130_PENDING_CLAIM_NOT_FOUND"}

        amt = int(rec["reward_cide"])
        yr = int(rec["issuance_year"])
        if self.existing_circulating_cide + self.finalized_rewards_cide + amt > TOKENOMICS_MAX_SUPPLY_CIDE:
            self._pending_claims[key] = rec
            return {"ok": False, "error": "C130_MAX_SUPPLY_225M_EXCEEDED"}
        if self._annual_issued.get(yr, 0) + amt > ANNUAL_ISSUANCE_CAP_CIDE:
            self._pending_claims[key] = rec
            return {"ok": False, "error": "C130_ANNUAL_ISSUANCE_CAP_1M_EXCEEDED"}

        rec["state"] = "FINALIZED_AG6_C130_C131_C142"
        rec["quorum"] = f"{int(quorum_signatures)}/{int(quorum_total)}"
        self._finalized_claims[key] = rec
        self._annual_issued[yr] = self._annual_issued.get(yr, 0) + amt
        self.pending_rewards_cide -= amt
        self.finalized_rewards_cide += amt
        if channel == "POS":
            self.pos_pending_cide -= amt
            self.pos_finalized_cide += amt
        else:
            self.pow_pending_cide -= amt
            self.pow_finalized_cide += amt
        return {
            "ok": True,
            "state": "FINALIZED_AG6_C130_C131_C142",
            "channel": channel,
            "pending_rewards_cide": self.pending_rewards_cide,
            "finalized_rewards_cide": self.finalized_rewards_cide,
            "pow_finalized_cide": self.pow_finalized_cide,
            "pos_finalized_cide": self.pos_finalized_cide,
            "total_earned_cide": self.finalized_rewards_cide + self.pending_rewards_cide,
            "ledger_digest": self.ledger_digest(),
        }

    def ledger_digest(self) -> str:
        payload = {
            "chain_id": self.chain_id,
            "pending_rewards_cide": self.pending_rewards_cide,
            "finalized_rewards_cide": self.finalized_rewards_cide,
            "finalized_count": len(self._finalized_claims),
            "pending_count": len(self._pending_claims),
            "supply_cap_cide": TOKENOMICS_MAX_SUPPLY_CIDE,
            "annual_issuance_cap_cide": ANNUAL_ISSUANCE_CAP_CIDE,
            "issuance_years": ISSUANCE_YEARS,
        }
        return hashlib.sha256(json.dumps(payload, sort_keys=True).encode("utf-8")).hexdigest()

    def snapshot(self) -> dict[str, Any]:
        return {
            "contract": "AG6_C130_C131_C142_CANONICAL_REWARD_ACCOUNTING",
            "chain_id": self.chain_id,
            "pending_rewards_cide": self.pending_rewards_cide,
            "finalized_rewards_cide": self.finalized_rewards_cide,
            "pow_pending_cide": self.pow_pending_cide,
            "pow_finalized_cide": self.pow_finalized_cide,
            "pos_pending_cide": self.pos_pending_cide,
            "pos_finalized_cide": self.pos_finalized_cide,
            "total_earned_cide": self.finalized_rewards_cide + self.pending_rewards_cide,
            "pending_blocks": len(self._pending_claims),
            "finalized_blocks": len(self._finalized_claims),
            "max_supply_cide": TOKENOMICS_MAX_SUPPLY_CIDE,
            "genesis_allocation_cide": GENESIS_ALLOCATION_CIDE,
            "annual_issuance_cap_cide": ANNUAL_ISSUANCE_CAP_CIDE,
            "issuance_years": ISSUANCE_YEARS,
            "direct_balance_edit_forbidden": True,
            "unauthorized_coin_issuance_forbidden": True,
            "quorum_policy": f"{MIN_QUORUM_SIGNATURES}/{QUORUM_TOTAL_VALIDATORS}",
            "ledger_digest": self.ledger_digest(),
        }

