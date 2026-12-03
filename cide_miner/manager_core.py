"""C10000047: CIDE PoW & PoS Manager Core Controller (OS Resource Limiting, Thermal Guard, 3 Wallet Connectors, Real PoW/PoS Integration)."""
from __future__ import annotations

import base64
import ctypes
import hashlib
import hmac
import json
import os
import re
import secrets
import threading
import time
from pathlib import Path
from typing import Any

from cide_miner.process_telemetry import (
    measure_process_cpu_seconds,
    measure_windows_process_memory,
)
from cide_miner.pow_host_guard import (
    BoundedRealPoWMiner,
    check_pow_host_authorization,
)
from cide_miner.ag6_reward_contract import (
    AG6CanonicalRewardLedger,
    AG6LiveRPCClient,
    CANONICAL_POS_SHARE_MICRO_CIDE,
    CANONICAL_POW_SHARE_MICRO_CIDE,
    MICRO_CIDE_PER_CIDE,
    compute_canonical_block_reward_micro_cide,
    compute_dynamic_difficulty_bits,
)
from cide_miner.i18n_60_languages import (
    REQUIRED_UI_KEYS,
    SUPPORTED_60_LOCALES,
    UI_STRINGS_60,
    audit_60_language_translation_coverage,
)
from cide_miner.network_resilience_and_memory_guard import (
    BoundedLongRunMemoryGuard,
    PeerReconnectCircuitBreaker,
)
from cide_miner.os_resource_governor import (
    WindowsJobObjectResourceEnforcer,
    measure_real_load_resource_control,
    probe_windows_thermal_sensor,
    verify_five_power_profiles_real_measurement,
)
from cide_miner.qr_iso18004 import generate_iso18004_qr

FULLY_TRANSLATED_LOCALES: tuple[str, ...] = SUPPORTED_60_LOCALES

FORBIDDEN_WALLET_SECRETS: tuple[str, ...] = (
    "priv_hex", "private_key", "seed", "mnemonic", "password", "passphrase", "secret_key", "kurtarma"
)

UI_STRINGS: dict[str, dict[str, str]] = UI_STRINGS_60


def detect_device_capacity() -> dict[str, Any]:
    cores = max(1, int(os.cpu_count() or 1))
    total_ram_mb = 4096
    if os.name == "nt":
        class _MEMORYSTATUSEX(ctypes.Structure):
            _fields_ = [
                ("dwLength", ctypes.c_ulong),
                ("dwMemoryLoad", ctypes.c_ulong),
                ("ullTotalPhys", ctypes.c_ulonglong),
                ("ullAvailPhys", ctypes.c_ulonglong),
                ("ullTotalPageFile", ctypes.c_ulonglong),
                ("ullAvailPageFile", ctypes.c_ulonglong),
                ("ullTotalVirtual", ctypes.c_ulonglong),
                ("ullAvailVirtual", ctypes.c_ulonglong),
                ("ullAvailExtendedVirtual", ctypes.c_ulonglong),
            ]
        st = _MEMORYSTATUSEX()
        st.dwLength = ctypes.sizeof(_MEMORYSTATUSEX)
        if ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(st)):
            total_ram_mb = max(512, int(st.ullTotalPhys // (1024 * 1024)))
    return {"cpu_cores": cores, "total_ram_mb": total_ram_mb}


def build_power_profile(profile_name: str, capacity: dict[str, Any] | None = None) -> dict[str, Any]:
    cap = capacity or detect_device_capacity()
    cores = int(cap["cpu_cores"])
    max_ram = max(256, int(cap["total_ram_mb"] * 0.75))
    p = profile_name.strip().upper()
    if p == "ECONOMIC":
        return {"profile": "ECONOMIC", "cpu_percent": 25, "cpu_cores": 1, "ram_limit_mb": min(256, max_ram)}
    if p == "BALANCED":
        return {"profile": "BALANCED", "cpu_percent": 50, "cpu_cores": max(1, cores // 2), "ram_limit_mb": min(512, max_ram)}
    if p == "MAXIMUM":
        return {"profile": "MAXIMUM", "cpu_percent": 90, "cpu_cores": max(1, cores - 1), "ram_limit_mb": min(1024, max_ram)}
    return {"profile": "CUSTOM", "cpu_percent": 50, "cpu_cores": max(1, cores // 2), "ram_limit_mb": min(512, max_ram)}


def validate_power_settings(
    *,
    cpu_percent: int,
    cpu_cores: int,
    ram_limit_mb: int,
    capacity: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Blocks settings exceeding device capacity (Item 23)."""
    cap = capacity or detect_device_capacity()
    max_cores = int(cap["cpu_cores"])
    max_ram = int(cap["total_ram_mb"])
    faults: list[str] = []
    if not (1 <= int(cpu_percent) <= 100):
        faults.append("CPU_PERCENT_OUT_OF_RANGE_1_100")
    if not (1 <= int(cpu_cores) <= max_cores):
        faults.append(f"CPU_CORES_EXCEEDS_DEVICE_CAPACITY:{cpu_cores}>{max_cores}")
    if not (128 <= int(ram_limit_mb) <= int(max_ram * 0.85)):
        faults.append(f"RAM_LIMIT_EXCEEDS_SAFE_DEVICE_CAPACITY:{ram_limit_mb}")
    return {"ok": len(faults) == 0, "faults": faults, "capacity": cap}


def apply_os_resource_limits(*, cpu_percent: int, cpu_cores: int) -> dict[str, Any]:
    """Applies real OS-level priority class and CPU affinity mask on Windows (Item 13)."""
    if os.name != "nt":
        return {"ok": True, "os_applied": False, "note": "non_windows"}
    k32 = ctypes.WinDLL("kernel32", use_last_error=True)
    k32.GetCurrentProcess.restype = ctypes.c_void_p
    k32.SetPriorityClass.argtypes = [ctypes.c_void_p, ctypes.c_ulong]
    k32.SetPriorityClass.restype = ctypes.c_int
    k32.SetProcessAffinityMask.argtypes = [ctypes.c_void_p, ctypes.c_size_t]
    k32.SetProcessAffinityMask.restype = ctypes.c_int

    hproc = k32.GetCurrentProcess()
    prio = 0x00000040 if cpu_percent <= 30 else (0x00004000 if cpu_percent <= 75 else 0x00000020)
    prio_ok = bool(k32.SetPriorityClass(hproc, prio))
    max_c = max(1, int(os.cpu_count() or 1))
    eff_c = max(1, min(int(cpu_cores), max_c))
    mask = (1 << eff_c) - 1
    aff_ok = bool(k32.SetProcessAffinityMask(hproc, mask))
    return {"ok": prio_ok and aff_ok, "priority_class": hex(prio), "affinity_mask": hex(mask), "cores_bound": eff_c}


def evaluate_thermal_protection(
    *,
    temp_celsius: float | None,
    current_cpu_percent: int,
    throttle_temp_c: float = 80.0,
    safe_stop_temp_c: float = 90.0,
) -> dict[str, Any]:
    """Automatic thermal protection: throttles at >=80C and safe-stops at >=90C (Items 17-19)."""
    if temp_celsius is None:
        return {"action": "NONE", "sensor_available": False, "new_cpu_percent": current_cpu_percent}
    t = float(temp_celsius)
    if t >= safe_stop_temp_c:
        return {"action": "THERMAL_SAFE_STOP", "sensor_available": True, "temp_c": t, "new_cpu_percent": 0}
    if t >= throttle_temp_c:
        reduced = max(10, int(current_cpu_percent // 2))
        return {"action": "THERMAL_THROTTLE", "sensor_available": True, "temp_c": t, "new_cpu_percent": reduced}
    return {"action": "NORMAL", "sensor_available": True, "temp_c": t, "new_cpu_percent": current_cpu_percent}


class WalletConnectionManager:
    """Three secure wallet connection methods (QR one-time TTL, Manual public address, wallet.txt public-only)."""

    def __init__(self, *, chain_id: str = "cide-testnet-v5-private-4host") -> None:
        self.chain_id = chain_id
        self.connected_address: str | None = None
        self.connection_method: str | None = None
        self.single_active_device_id: str = secrets.token_hex(8)
        self._qr_sessions: dict[str, dict[str, Any]] = {}

    @staticmethod
    def _validate_public_address(address: str) -> str:
        addr = str(address or "").strip()
        low = addr.lower()
        if any(s in low for s in FORBIDDEN_WALLET_SECRETS):
            raise ValueError("PRIVATE_KEY_OR_SEED_UPLOAD_FORBIDDEN")
        words = [w for w in addr.split() if w.isalpha()]
        if len(words) in (12, 24):
            raise ValueError("PRIVATE_KEY_OR_SEED_UPLOAD_FORBIDDEN")
        if re.fullmatch(r"[0-9a-fA-F]{64}|[0-9a-fA-F]{128}", addr):
            raise ValueError("RAW_PRIVATE_KEY_HEX_FORBIDDEN")
        if not re.fullmatch(r"cide1[0-9a-z]{16,64}", addr):
            raise ValueError("INVALID_PUBLIC_CIDE1_ADDRESS")
        return addr

    def create_qr_pairing_session(self, *, ttl_sec: int = 180) -> dict[str, Any]:
        nonce = secrets.token_hex(16)
        now = int(time.time())
        exp = now + max(30, min(600, int(ttl_sec)))
        qr_uri = (
            f"cide://pair?chain_id={self.chain_id}&nonce={nonce}"
            f"&device={self.single_active_device_id}&exp={exp}&scope=LOGIN_ONLY"
        )
        self._qr_sessions[nonce] = {
            "nonce": nonce,
            "expires_at": exp,
            "used": False,
            "chain_id": self.chain_id,
            "device_id": self.single_active_device_id,
            "scope": "LOGIN_ONLY",
        }
        return {
            "ok": True,
            "nonce": nonce,
            "device_id": self.single_active_device_id,
            "expires_at": exp,
            "qr_uri": qr_uri,
            "scope": "LOGIN_ONLY",
            "single_use": True,
            "ed25519_ownership_proof_required": True,
        }

    @staticmethod
    def build_qr_ownership_challenge_message(
        *,
        chain_id: str,
        nonce: str,
        device_id: str,
        expires_at: int,
        wallet_address: str,
        scope: str = "LOGIN_ONLY",
    ) -> bytes:
        return (
            f"CIDE-QR-WALLET-OWNERSHIP-V1|{scope}|{chain_id}|{nonce}|"
            f"{device_id}|{int(expires_at)}|{wallet_address.strip()}"
        ).encode("utf-8")

    @staticmethod
    def derive_canonical_cide1_address(pub_hex: str) -> str:
        """AG1 canonical Ed25519 pub_hex -> cide1 address derivation:
        'cide1' + sha256(bytes.fromhex(pub_hex)).hexdigest()[:40].
        """
        raw_hex = str(pub_hex or "").strip().lower()
        if len(raw_hex) != 64:
            raise ValueError("INVALID_ED25519_PUB_HEX_LENGTH")
        pub_bytes = bytes.fromhex(raw_hex)
        return "cide1" + hashlib.sha256(pub_bytes).hexdigest()[:40]

    @classmethod
    def derive_canonical_cide1_addresses(cls, pub_hex: str, *, chain_id: str = "cide-testnet-v5-private-4host") -> dict[str, str]:
        """Derives all authorized canonical CIDE public addresses bound to an Ed25519 pub_hex:
        - ag1_canonical: 'cide1' + sha256(pub_bytes)[:40]
        - ag2_cide409_v1: 'cide1' + sha256(b'CIDE409_ADDR_V1\\x00' + pub_bytes)[:40]
        - ag1_c54_testnet: 'cide1t' + base32(sha256(b'CIDE-TESTNET-ADDR-V1|' + pub_bytes)[:20]) + 6-char checksum
        """
        raw_hex = str(pub_hex or "").strip().lower()
        if len(raw_hex) != 64:
            raise ValueError("INVALID_ED25519_PUB_HEX_LENGTH")
        pub_bytes = bytes.fromhex(raw_hex)
        ag1_addr = "cide1" + hashlib.sha256(pub_bytes).hexdigest()[:40]
        ag2_addr = "cide1" + hashlib.sha256(b"CIDE409_ADDR_V1\x00" + pub_bytes).hexdigest()[:40]
        body_digest = hashlib.sha256(b"CIDE-TESTNET-ADDR-V1|" + pub_bytes).digest()[:20]
        body_b32 = base64.b32encode(body_digest).decode("ascii").lower().rstrip("=")
        out = {
            "ag1_canonical": ag1_addr,
            "ag2_cide409_v1": ag2_addr,
        }
        for cid_label, cid_val in (("ag1_c54_lab1", "cide-testnet-lab-1"), ("ag1_c54_chain", chain_id)):
            chk_digest = hashlib.sha256(
                b"CIDE-CHK|" + cid_val.encode("utf-8") + b"|" + body_b32.encode("ascii")
            ).digest()[:4]
            chk_b32 = base64.b32encode(chk_digest).decode("ascii").lower().rstrip("=")[:6]
            out[cid_label] = f"cide1t{body_b32}{chk_b32}"
        return out

    def confirm_qr_pairing(
        self,
        *,
        nonce: str,
        wallet_address: str,
        chain_id: str,
        scope: str = "LOGIN_ONLY",
        pub_hex: str | None = None,
        signature_hex: str | None = None,
        now_unix: int | None = None,
    ) -> dict[str, Any]:
        """OSS-HIGH-01 & MINER-R124-04: Requires BOTH canonical pub_hex->cide1 derivation match
        AND Ed25519 signature verification over the one-time LOGIN_ONLY QR challenge.
        """
        from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey

        if str(scope or "").strip().upper() != "LOGIN_ONLY":
            return {"ok": False, "error": "QR_SCOPE_MUST_BE_LOGIN_ONLY", "ed25519_ownership_verified": False}
        sess = self._qr_sessions.get(nonce)
        if not sess:
            return {"ok": False, "error": "QR_SESSION_NOT_FOUND", "ed25519_ownership_verified": False}
        if sess["used"]:
            return {"ok": False, "error": "QR_SESSION_REPLAY_FORBIDDEN", "ed25519_ownership_verified": False}
        now = int(time.time()) if now_unix is None else int(now_unix)
        if now > sess["expires_at"]:
            return {"ok": False, "error": "QR_SESSION_EXPIRED", "ed25519_ownership_verified": False}
        if chain_id != self.chain_id:
            return {"ok": False, "error": "CHAIN_ID_MISMATCH", "ed25519_ownership_verified": False}
        try:
            addr = self._validate_public_address(wallet_address)
        except ValueError as exc:
            return {"ok": False, "error": str(exc), "ed25519_ownership_verified": False}

        p_hex = str(pub_hex or "").strip().lower()
        s_hex = str(signature_hex or "").strip().lower()
        if not p_hex or not s_hex:
            return {"ok": False, "error": "MISSING_ED25519_OWNERSHIP_PROOF", "ed25519_ownership_verified": False}
        if len(p_hex) != 64 or len(s_hex) != 128:
            return {"ok": False, "error": "INVALID_ED25519_OWNERSHIP_PROOF_FORMAT", "ed25519_ownership_verified": False}

        # OSS-HIGH-01: Cryptographically bind pub_hex to wallet_address using canonical AG1/AG2 derivation.
        # Rejects any random attacker keypair signing a challenge for a victim's cide1 address.
        try:
            derived_map = self.derive_canonical_cide1_addresses(p_hex, chain_id=self.chain_id)
        except Exception:
            return {"ok": False, "error": "INVALID_ED25519_PUB_HEX_FORMAT", "ed25519_ownership_verified": False}
        matched_scheme = ""
        for scheme_name, cand_addr in derived_map.items():
            if hmac.compare_digest(cand_addr, addr.lower()):
                matched_scheme = scheme_name
                break
        if not matched_scheme:
            return {
                "ok": False,
                "error": "PUBKEY_ADDRESS_DERIVATION_MISMATCH",
                "ed25519_ownership_verified": False,
            }

        msg = self.build_qr_ownership_challenge_message(
            chain_id=self.chain_id,
            nonce=nonce,
            device_id=str(sess["device_id"]),
            expires_at=int(sess["expires_at"]),
            wallet_address=addr,
            scope="LOGIN_ONLY",
        )
        try:
            Ed25519PublicKey.from_public_bytes(bytes.fromhex(p_hex)).verify(bytes.fromhex(s_hex), msg)
        except Exception:
            return {"ok": False, "error": "INVALID_ED25519_OWNERSHIP_SIGNATURE", "ed25519_ownership_verified": False}

        sess["used"] = True
        self.connected_address = addr
        self.connection_method = "MOBILE_QR_PAIRING_ED25519_VERIFIED"
        self.connected_pub_hex = p_hex
        return {
            "ok": True,
            "address": addr,
            "pub_hex": p_hex,
            "chain_id": self.chain_id,
            "scope": "LOGIN_ONLY",
            "qr_permission_scope": "LOGIN_ONLY",
            "transfer_authority": False,
            "vault_authority": False,
            "financial_signing_allowed": False,
            "vault_unlock_allowed": False,
            "method": self.connection_method,
            "ed25519_ownership_verified": True,
            "single_active_device_policy": True,
        }

    def connect_manual_address(self, *, wallet_address: str, chain_id: str) -> dict[str, Any]:
        if chain_id != self.chain_id:
            return {"ok": False, "error": "CHAIN_ID_MISMATCH"}
        try:
            addr = self._validate_public_address(wallet_address)
        except ValueError as exc:
            return {"ok": False, "error": str(exc)}
        self.connected_address = addr
        self.connection_method = "MANUAL_PUBLIC_ADDRESS"
        return {"ok": True, "address": addr, "chain_id": self.chain_id, "method": self.connection_method, "pow_private_key_required": False}

    def save_wallet_txt(self, path: Path, *, wallet_address: str, chain_id: str) -> dict[str, Any]:
        addr = self._validate_public_address(wallet_address)
        if chain_id != self.chain_id:
            return {"ok": False, "error": "CHAIN_ID_MISMATCH"}
        content = f"address={addr}\nchain_id={chain_id}\n"
        Path(path).write_text(content, encoding="utf-8")
        self.connected_address = addr
        self.connection_method = "WALLET_TXT"
        return {"ok": True, "path": str(path), "address": addr, "chain_id": chain_id}

    def load_wallet_txt(self, path: Path) -> dict[str, Any]:
        raw = Path(path).read_text(encoding="utf-8")
        low = raw.lower()
        if any(s in low for s in FORBIDDEN_WALLET_SECRETS):
            return {"ok": False, "error": "WALLET_TXT_SECRET_FORBIDDEN"}
        kv: dict[str, str] = {}
        for line in raw.splitlines():
            if "=" in line:
                k, v = line.split("=", 1)
                kv[k.strip().lower()] = v.strip()
        addr = self._validate_public_address(kv.get("address", ""))
        cid = kv.get("chain_id", self.chain_id)
        if cid != self.chain_id:
            return {"ok": False, "error": "CHAIN_ID_MISMATCH"}
        self.connected_address = addr
        self.connection_method = "WALLET_TXT"
        return {"ok": True, "address": addr, "chain_id": cid, "method": self.connection_method}


class CIDEPoWPoSManagerController:
    """Unified controller powering CIDE PoW & PoS Manager GUI and headless smoke acceptance."""

    def __init__(
        self,
        *,
        config_dir: Path,
        chain_id: str = "cide-testnet-v5-private-4host",
        rpc_url: str = "",
        peer_rpc_urls: list[str] | None = None,
        network_profile: str | None = None,
    ) -> None:
        from cide_miner.public_rpc_guard import DEFAULT_PUBLIC_RPC_URL

        self.config_dir = Path(config_dir)
        self.config_dir.mkdir(parents=True, exist_ok=True)
        self.config_path = self.config_dir / "manager_config.json"
        self.config_backup_path = self.config_dir / "manager_config.json.bak"
        self.config_integrity_status: str = "OK"
        self.capacity = detect_device_capacity()
        self.wallet = WalletConnectionManager(chain_id=chain_id)
        self.reward_ledger = AG6CanonicalRewardLedger(chain_id=chain_id)

        # Public OSS Miner: strictly restricted public HTTPS RPC (or explicit loopback test target)
        if peer_rpc_urls is not None:
            peers = [u.strip().rstrip("/") for u in peer_rpc_urls if u.strip()]
        elif rpc_url:
            peers = [rpc_url.strip().rstrip("/")]
        else:
            peers = [DEFAULT_PUBLIC_RPC_URL]
        eff_profile = network_profile or "GLOBAL_PUBLIC_TESTNET"

        self.network_profile = eff_profile
        primary_rpc = peers[0] if peers else ""
        self.rpc_client = AG6LiveRPCClient(
            rpc_url=primary_rpc,
            expected_chain_id=chain_id,
            expected_genesis_hash="0f0c4b09d519be65c82c86f3fb40aa8aeb576e4432b7952bdf428ae7649ca6cf",
            network_profile=eff_profile,
        )
        self.rpc_breaker = PeerReconnectCircuitBreaker(peer_urls=list(dict.fromkeys(peers))) if peers else None
        self.memory_guard = BoundedLongRunMemoryGuard(max_entries=2048, max_rss_mb=512.0)
        self._job_enforcer = WindowsJobObjectResourceEnforcer()
        self.chain_id = chain_id
        self.hashrate_history: list[float] = []
        self.technical_logs: list[str] = []

        default_prof = build_power_profile("BALANCED", self.capacity)
        self.settings: dict[str, Any] = {
            "mode": "POW",  # POW | POS | HYBRID
            "profile": default_prof["profile"],
            "cpu_percent": default_prof["cpu_percent"],
            "cpu_cores": default_prof["cpu_cores"],
            "ram_limit_mb": default_prof["ram_limit_mb"],
            "pos_stake_amount_cide": 0,
            "theme": "DARK",  # DARK | LIGHT | SYSTEM
            "locale": "tr",
            "autostart_on_boot": False,
            "run_in_background": False,
            "thermal_throttle_c": 80.0,
            "thermal_safe_stop_c": 90.0,
            "host_label": "W1_SADRAZAM",
            "provider_mining_tos_approved": False,
        }
        self._load_config()

        self._running = False
        self._stop_event = threading.Event()
        self._lock = threading.Lock()
        self._worker_thread: threading.Thread | None = None
        self._pos_thread: threading.Thread | None = None
        self._started_mono: float = 0.0
        self.metrics: dict[str, Any] = {
            "state": "STOPPED",
            "hashes_per_sec": 0.0,
            "accepted_proofs": 0,
            "rejected_proofs": 0,
            "verified_blocks": 0,
            "pos_signed_attestations": 0,
            "pos_verified_blocks": 0,
            "pos_last_verify_latency_ms": 0.0,
            "pos_reserved_cores": 1,
            "pos_reserved_ram_mb": 128,
            "pow_effective_cores": int(default_prof["cpu_cores"]),
            "finalized_rewards_cide": 0,
            "pending_rewards_cide": 0,
            "pow_pending_cide": 0,
            "pos_pending_cide": 0,
            "total_earned_cide": 0,
            "uptime_sec": 0.0,
            "rss_mb": 0.0,
            "cpu_sec": 0.0,
            "cpu_temp_c": None,
            "thermal_sensor_available": False,
            "thermal_status": "SENSOR_UNAVAILABLE_SAFE_MODE",
            "live_rpc_connected": False,
            "live_chain_height": 0,
            "current_difficulty_bits": 11,
            "template_source": "DISCONNECTED",
            "pos_stake_amount_cide": int(self.settings.get("pos_stake_amount_cide", 0)),
            "mining_pool_required": False,
            "estimated_earnings_disclaimer": UI_STRINGS["tr"]["disclaimer"],
        }
        self._log("Controller initialized (AG6 C130-C131-C142 · 225M max supply · 1M/yr cap · MAINNET=BLOCKED)")

    def _log(self, msg: str) -> None:
        ts = time.strftime("%H:%M:%S")
        self.technical_logs.append(f"[{ts}] {msg}")
        if len(self.technical_logs) > 300:
            self.technical_logs = self.technical_logs[-300:]

    def set_pos_stake_amount(self, stake_cide: int) -> dict[str, Any]:
        """Updates PoS stake amount strictly independent of CPU power settings (Item 16)."""
        amt = int(stake_cide)
        if amt < 0:
            return {"ok": False, "error": "POS_STAKE_NEGATIVE_FORBIDDEN"}
        self.settings["pos_stake_amount_cide"] = amt
        self.metrics["pos_stake_amount_cide"] = amt
        self.save_config()
        self._log(f"PoS stake updated independently of CPU power: {amt} CIDE")
        return {"ok": True, "pos_stake_amount_cide": amt, "cpu_percent_unchanged": self.settings["cpu_percent"]}

    def refresh_live_rpc_status(self) -> dict[str, Any]:
        """R063-WIN-02 & R065-GLOBAL-01: Queries AG6 C142 RPC with circuit-breaker failover; fails closed if unprovisioned."""
        if self.rpc_breaker is None:
            self.metrics["live_rpc_connected"] = False
            self.metrics["template_source"] = "GLOBAL_PUBLIC_RPC_NOT_PROVISIONED_NO_FAKE_ENDPOINTS"
            return {"ok": False, "error": "GLOBAL_PUBLIC_RPC_NOT_PROVISIONED_NO_FAKE_ENDPOINTS"}
        last_res: dict[str, Any] = {"ok": False, "error": "C142_RPC_UNREACHABLE"}
        for _ in range(len(self.rpc_breaker.peer_urls)):
            peer = self.rpc_breaker.select_available_peer()
            self.rpc_client.rpc_url = peer
            tpl = self.rpc_client.fetch_canonical_block_template(
                previous_difficulty_bits=int(self.metrics.get("current_difficulty_bits", 11)),
            )
            if tpl.get("ok"):
                self.rpc_breaker.record_success(peer, observed_height=int(tpl["live_chain_height"]))
                self.metrics["live_rpc_connected"] = True
                self.metrics["live_chain_height"] = int(tpl["live_chain_height"])
                self.metrics["current_difficulty_bits"] = int(tpl["difficulty_bits"])
                self.metrics["template_source"] = f"{tpl['canonical_source']}@{peer}"
                self._log(f"AG6 C142 RPC connected ({peer}): height={tpl['live_chain_height']} diff_bits={tpl['difficulty_bits']}")
                return tpl
            self.rpc_breaker.record_failure(peer)
            last_res = tpl
        self.metrics["live_rpc_connected"] = False
        self.metrics["template_source"] = str(last_res.get("error", "C142_RPC_UNREACHABLE"))
        return last_res

    def _load_config(self) -> None:
        """V178-DEF-04 Closure: Never silently accept corrupt config; quarantine corrupt JSON and restore from .bak if valid."""
        if not self.config_path.exists():
            return
        try:
            saved = json.loads(self.config_path.read_text(encoding="utf-8"))
            if not isinstance(saved, dict):
                raise ValueError("CONFIG_ROOT_NOT_DICT")
            for k in self.settings:
                if k in saved:
                    self.settings[k] = saved[k]
            self.config_integrity_status = "OK"
        except Exception:
            quarantine = self.config_dir / f"manager_config.json.corrupt.{int(time.time())}"
            try:
                os.replace(self.config_path, quarantine)
            except OSError:
                pass
            if self.config_backup_path.exists():
                try:
                    bak = json.loads(self.config_backup_path.read_text(encoding="utf-8"))
                    if isinstance(bak, dict):
                        for k in self.settings:
                            if k in bak:
                                self.settings[k] = bak[k]
                        self.config_integrity_status = "CORRUPT_QUARANTINED_RESTORED_FROM_BACKUP"
                        self.save_config()
                        return
                except Exception:
                    pass
            self.config_integrity_status = "CORRUPT_QUARANTINED_SAFE_DEFAULTS"
            self.save_config()

    def save_config(self) -> None:
        """Atomic fsync + os.replace config write with verified .bak snapshot (V178-DEF-04)."""
        payload = json.dumps(self.settings, indent=2, sort_keys=True) + "\n"
        tmp = self.config_dir / f"manager_config.json.tmp.{os.getpid()}"
        with tmp.open("w", encoding="utf-8") as f:
            f.write(payload)
            f.flush()
            os.fsync(f.fileno())
        if self.config_path.exists():
            try:
                # Preserve last known good config as .bak
                self.config_backup_path.write_text(self.config_path.read_text(encoding="utf-8"), encoding="utf-8")
            except OSError:
                pass
        os.replace(tmp, self.config_path)

    def update_settings(self, **updates: Any) -> dict[str, Any]:
        cand = dict(self.settings)
        cand.update(updates)
        if cand["locale"] not in SUPPORTED_60_LOCALES:
            return {"ok": False, "error": "UNSUPPORTED_LOCALE"}
        v = validate_power_settings(
            cpu_percent=int(cand["cpu_percent"]),
            cpu_cores=int(cand["cpu_cores"]),
            ram_limit_mb=int(cand["ram_limit_mb"]),
            capacity=self.capacity,
        )
        if not v["ok"]:
            return v
        self.settings = cand
        self.save_config()
        if self._running:
            apply_os_resource_limits(cpu_percent=int(self.settings["cpu_percent"]), cpu_cores=int(self.settings["cpu_cores"]))
            self._job_enforcer.apply_limits(
                cpu_percent=int(self.settings["cpu_percent"]),
                ram_limit_mb=int(self.settings["ram_limit_mb"]),
                assign_self=False,
            )
        return {"ok": True, "settings": dict(self.settings)}

    def verify_on_chain_wallet_and_pos_stake(self) -> dict[str, Any]:
        """MINER-R124-04: Queries authoritative AG1 RPC for real on-chain balance & locked PoS stake."""
        if not self.wallet.connected_address:
            return {"ok": False, "error": "WALLET_NOT_LINKED"}
        if self.rpc_breaker is None:
            return {"ok": False, "error": "POS_RPC_UNREACHABLE_STAKE_UNVERIFIED"}
        last_err = "POS_RPC_UNREACHABLE_STAKE_UNVERIFIED"
        for _ in range(len(self.rpc_breaker.peer_urls)):
            peer = self.rpc_breaker.select_available_peer()
            self.rpc_client.rpc_url = peer
            bal = self.rpc_client.fetch_wallet_balance_and_pos_stake(self.wallet.connected_address)
            if bal.get("ok"):
                self.metrics["on_chain_available_cide_atomic"] = int(bal["available_cide_atomic"])
                self.metrics["on_chain_pos_staked_cide_atomic"] = int(bal["pos_staked_cide_atomic"])
                self.metrics["pos_stake_amount_cide"] = int(bal["pos_staked_cide_atomic"])
                return bal
            last_err = str(bal.get("error", last_err))
        return {"ok": False, "error": last_err}

    def refresh_finalized_rewards(self) -> dict[str, Any]:
        """MINER-R124-02: Queries ONLY finalized Blockchain rewards aligned with AG6 7d216a08 (never local counters)."""
        if not self.wallet.connected_address or self.rpc_breaker is None:
            self.metrics["finalized_rewards_cide"] = 0
            self.metrics["total_earned_cide"] = 0
            return {"ok": False, "finalized_rewards_cide": 0, "error": "WALLET_OR_RPC_NOT_AVAILABLE"}
        for _ in range(len(self.rpc_breaker.peer_urls)):
            peer = self.rpc_breaker.select_available_peer()
            self.rpc_client.rpc_url = peer
            rw = self.rpc_client.fetch_finalized_rewards(self.wallet.connected_address)
            if rw.get("ok"):
                fin = rw["finalized_rewards_cide"]
                self.metrics["finalized_rewards_cide"] = fin
                # MINER-R124-02: Display ONLY finalized on-chain reward as real earnings (NEVER local pending counter!)
                self.metrics["total_earned_cide"] = fin
                self.metrics["reward_contract_compat"] = "AG6_7D216A08_INTEGRATED_CANONICAL_REWARDS"
                return rw
        return {"ok": False, "finalized_rewards_cide": self.metrics.get("finalized_rewards_cide", 0), "error": "REWARDS_RPC_UNREACHABLE"}

    def start(self) -> dict[str, Any]:
        if self._running:
            return {"ok": True, "state": "ALREADY_RUNNING"}
        if self.settings["mode"] in ("POW", "HYBRID"):
            auth = check_pow_host_authorization(
                str(self.settings["host_label"]),
                provider_tos_approved=bool(self.settings.get("provider_mining_tos_approved", False)),
            )
            if not auth["ok"]:
                return auth
        if self.settings["mode"] in ("POS", "HYBRID"):
            # MINER-R124-04: Mandate real on-chain balance & locked PoS stake verification before PoS start!
            if not self.wallet.connected_address:
                return {"ok": False, "error": "POS_WALLET_NOT_LINKED"}
            stake_v = self.verify_on_chain_wallet_and_pos_stake()
            if not stake_v.get("ok"):
                return {"ok": False, "error": stake_v.get("error", "POS_RPC_UNREACHABLE_STAKE_UNVERIFIED")}
            if int(stake_v.get("pos_staked_cide_atomic", 0)) <= 0:
                return {"ok": False, "error": "INSUFFICIENT_ONCHAIN_POS_STAKE", "on_chain_pos_staked_cide_atomic": 0}
        pow_cores = int(self.settings["cpu_cores"])
        if self.settings["mode"] == "HYBRID" and pow_cores > 1:
            # Reserve 1 core for PoS verification so PoW load never starves PoS (Items 08-09)
            pow_cores = max(1, pow_cores - 1)
        self.metrics["pow_effective_cores"] = pow_cores
        apply_os_resource_limits(cpu_percent=int(self.settings["cpu_percent"]), cpu_cores=int(self.settings["cpu_cores"]))
        self._job_enforcer.apply_limits(
            cpu_percent=int(self.settings["cpu_percent"]),
            ram_limit_mb=int(self.settings["ram_limit_mb"]),
            assign_self=False,
        )
        self._stop_event.clear()
        self._running = True
        self._started_mono = time.monotonic()
        self.metrics["state"] = "RUNNING"
        self._worker_thread = threading.Thread(target=self._run_loop, name="cide-pow-engine", daemon=True)
        self._pos_thread = threading.Thread(target=self._run_pos_loop, name="cide-pos-engine", daemon=True)
        self._worker_thread.start()
        self._pos_thread.start()
        return {"ok": True, "state": "RUNNING", "mode": self.settings["mode"], "independent_engines": ["POW", "POS"]}

    def stop(self) -> dict[str, Any]:
        self._stop_event.set()
        if self._worker_thread and self._worker_thread.is_alive():
            self._worker_thread.join(timeout=3.0)
        if self._pos_thread and self._pos_thread.is_alive():
            self._pos_thread.join(timeout=3.0)
        self._running = False
        self.metrics["state"] = "STOPPED"
        return {"ok": True, "state": "STOPPED"}

    def restart(self) -> dict[str, Any]:
        self.stop()
        return self.start()

    def _run_loop(self) -> None:
        """MINER-R124-01/02/03: Real authoritative AG1 block template mining & contribution submission (ZERO local synthetic chain)."""
        miner = BoundedRealPoWMiner(
            miner_id=self.wallet.connected_address or "cide-testnet-unlinked-miner",
            host_label=str(self.settings["host_label"]),
            max_hashes_per_call=50_000,
        )
        self.metrics["client_difficulty_override_forbidden"] = True
        self.metrics["local_synthetic_chain_removed"] = True

        def _bg_thermal() -> None:
            th = probe_windows_thermal_sensor()
            self.metrics["thermal_sensor_available"] = bool(th.get("sensor_available", False))
            self.metrics["cpu_temp_c"] = th.get("temp_c")
            self.metrics["thermal_status"] = "NORMAL" if th.get("sensor_available") else "SENSOR_UNAVAILABLE_SAFE_MODE"

        threading.Thread(target=_bg_thermal, daemon=True).start()

        while not self._stop_event.is_set():
            if self.settings["mode"] in ("POW", "HYBRID"):
                # MINER-R124-01 & R124-03: Always fetch REAL authoritative AG1 block template; NEVER mine a local synthetic chain!
                tpl = self.refresh_live_rpc_status()
                if not tpl.get("ok") or tpl.get("chain_id") != self.chain_id:
                    self.metrics["live_rpc_connected"] = False
                    self.metrics["template_source"] = "DISCONNECTED_NO_SYNTHETIC_MINING"
                else:
                    h_idx = int(tpl["height"])
                    prev_h = str(tpl["prev_hash"])
                    state_root = str(tpl["state_root"])
                    gen_h = str(tpl.get("genesis_hash", ""))
                    diff_bits = int(tpl["difficulty_bits"])
                    diff_prefix = str(tpl.get("consensus_difficulty_prefix") or "00").strip().lower() or "00"
                    w_addr = self.wallet.connected_address or "cide-testnet-unlinked-miner"
                    # Mine real canonical double-SHA256 PoW proof matching AG1 HYBRID_BLOCK_REWARD_SETTLE
                    t0_m = time.perf_counter()
                    found_nonce = ""
                    found_hash = ""
                    hashes_tried = 0
                    start_n = secrets.randbelow(1_000_000) + 1
                    for step_i in range(50_000):
                        if self._stop_event.is_set():
                            break
                        n_s = str(start_n + step_i)
                        hdr_b = f"CIDE_POW_DOUBLE_SHA256_V1|{self.chain_id}|{gen_h}|{h_idx}|{prev_h}|{w_addr}|{n_s}".encode("utf-8")
                        cand_h = hashlib.sha256(hashlib.sha256(hdr_b).digest()).hexdigest()
                        hashes_tried += 1
                        if cand_h.startswith(diff_prefix):
                            found_nonce = n_s
                            found_hash = cand_h
                            break
                    elapsed = max(1e-6, time.perf_counter() - t0_m)
                    hps = round(hashes_tried / elapsed, 2)
                    if found_hash:
                        self.metrics["current_difficulty_bits"] = diff_bits
                        self.metrics["hashes_per_sec"] = hps
                        self.hashrate_history.append(float(hps))
                        if len(self.hashrate_history) > 60:
                            self.hashrate_history = self.hashrate_history[-60:]
                        # MINER-R124-01 / AG1-efc5f85e-SEC-01: Submit canonical PoW contribution to authoritative AG1 node!
                        if self.wallet.connected_address:
                            sub = self.rpc_client.submit_mining_contribution({
                                "chain_id": self.chain_id,
                                "genesis_hash": gen_h,
                                "mode": "POW",
                                "wallet_address": self.wallet.connected_address,
                                "height": h_idx,
                                "prev_hash": prev_h,
                                "state_root": state_root,
                                "difficulty_bits": diff_bits,
                                "pow_nonce": found_nonce,
                                "nonce": found_nonce,
                                "pow_hash": found_hash,
                            })
                            if sub.get("ok") and sub.get("accepted"):
                                with self._lock:
                                    self.metrics["accepted_proofs"] += 1
                                    self.metrics["verified_blocks"] += 1
                                # MINER-R124-02: Refresh ONLY finalized Blockchain rewards (NEVER local earnings counter!)
                                self.refresh_finalized_rewards()
                            else:
                                self.metrics["rejected_proofs"] += 1
                    else:
                        self.metrics["rejected_proofs"] += 1
            mem = measure_windows_process_memory()
            cpu = measure_process_cpu_seconds()
            if mem.get("ok"):
                self.metrics["rss_mb"] = mem["rss_mb"]
            if cpu.get("ok"):
                self.metrics["cpu_sec"] = cpu["cpu_sec"]
            self.metrics["uptime_sec"] = round(time.monotonic() - self._started_mono, 2)
            sleep_s = max(0.05, (100 - int(self.settings["cpu_percent"])) / 100.0)
            self._stop_event.wait(timeout=sleep_s)

    def _run_pos_loop(self) -> None:
        """Non-custodial read-only PoS observer loop (ZERO private key generation or financial signing)."""
        while not self._stop_event.is_set():
            if self.settings["mode"] in ("POS", "HYBRID"):
                t0 = time.perf_counter()
                tpl = self.refresh_live_rpc_status()
                stake_v = self.verify_on_chain_wallet_and_pos_stake() if tpl.get("ok") else {"ok": False}
                on_chain_pos = int(stake_v.get("pos_staked_cide_atomic", 0)) if stake_v.get("ok") else 0
                if tpl.get("ok") and stake_v.get("ok") and on_chain_pos > 0 and self.wallet.connected_address:
                    lat_ms = round((time.perf_counter() - t0) * 1000.0, 3)
                    with self._lock:
                        self.metrics["pos_verified_blocks"] += 1
                        self.metrics["pos_last_verify_latency_ms"] = lat_ms
                    self.refresh_finalized_rewards()
            self._stop_event.wait(timeout=0.5)

    def snapshot_status(self) -> dict[str, Any]:
        return {
            "ok": True,
            "chain_id": self.chain_id,
            "wallet_address": self.wallet.connected_address,
            "wallet_method": self.wallet.connection_method,
            "settings": dict(self.settings),
            "metrics": dict(self.metrics),
            "ag6_reward_ledger": self.reward_ledger.snapshot(),
            "mainnet_status": "BLOCKED",
            "real_signing_enabled": False,
        }

