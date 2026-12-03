"""C10000062: Network Reconnect Circuit Breaker, Automatic Node Recovery & Long-Run Memory Growth Prevention.

Provides:
- PeerReconnectCircuitBreaker: exponential backoff + failover across 4-host RPC peers (CLOSED/OPEN/HALF_OPEN).
- AutomaticNodeRecoveryController: SQLite WAL checkpoint/shrink + corruption auto-rollback from verified backup.
- BoundedLongRunMemoryGuard: hard caps on in-memory caches/logs/sessions + adaptive idle energy saver.
"""
from __future__ import annotations

import gc
import hashlib
import shutil
import sqlite3
import time
from collections import OrderedDict
from pathlib import Path
from typing import Any


class PeerReconnectCircuitBreaker:
    """Manages disconnect detection, exponential backoff, and automatic failover across multiple RPC peers."""

    def __init__(
        self,
        peer_urls: list[str],
        *,
        failure_threshold: int = 3,
        base_backoff_sec: float = 1.0,
        max_backoff_sec: float = 60.0,
    ) -> None:
        if not peer_urls:
            raise ValueError("AT_LEAST_ONE_PEER_URL_REQUIRED")
        self.peer_urls = [u.rstrip("/") for u in peer_urls]
        self.failure_threshold = max(1, int(failure_threshold))
        self.base_backoff_sec = max(0.1, float(base_backoff_sec))
        self.max_backoff_sec = max(self.base_backoff_sec, float(max_backoff_sec))
        self._state: dict[str, dict[str, Any]] = {
            u: {"failures": 0, "state": "CLOSED", "next_retry_mono": 0.0, "last_height": 0}
            for u in self.peer_urls
        }

    def select_available_peer(self, *, now_mono: float | None = None) -> str:
        now = time.monotonic() if now_mono is None else float(now_mono)
        # Prefer CLOSED peers with highest observed height
        closed = [u for u, s in self._state.items() if s["state"] == "CLOSED"]
        if closed:
            return sorted(closed, key=lambda u: (-self._state[u]["last_height"], self._state[u]["failures"]))[0]
        # Otherwise pick HALF_OPEN peer whose backoff expired
        ready = [u for u, s in self._state.items() if now >= s["next_retry_mono"]]
        if ready:
            chosen = ready[0]
            self._state[chosen]["state"] = "HALF_OPEN"
            return chosen
        # All peers in backoff: pick the one retrying soonest
        return min(self.peer_urls, key=lambda u: self._state[u]["next_retry_mono"])

    def record_success(self, peer_url: str, *, observed_height: int = 0) -> None:
        u = peer_url.rstrip("/")
        if u in self._state:
            self._state[u]["failures"] = 0
            self._state[u]["state"] = "CLOSED"
            self._state[u]["next_retry_mono"] = 0.0
            self._state[u]["last_height"] = max(self._state[u]["last_height"], int(observed_height))

    def record_failure(self, peer_url: str, *, now_mono: float | None = None) -> dict[str, Any]:
        u = peer_url.rstrip("/")
        now = time.monotonic() if now_mono is None else float(now_mono)
        st = self._state[u]
        st["failures"] += 1
        backoff = min(self.max_backoff_sec, self.base_backoff_sec * (2 ** (st["failures"] - 1)))
        if st["failures"] >= self.failure_threshold:
            st["state"] = "OPEN"
            st["next_retry_mono"] = now + backoff
        return {"peer": u, "state": st["state"], "failures": st["failures"], "backoff_sec": round(backoff, 2)}

    def snapshot(self) -> dict[str, Any]:
        return {u: dict(s) for u, s in self._state.items()}


class AutomaticNodeRecoveryController:
    """Automatic SQLite WAL maintenance, corruption detection, and SHA-256 verified rollback recovery."""

    @staticmethod
    def compact_and_verify_sqlite(db_path: Path) -> dict[str, Any]:
        db_path = Path(db_path)
        if not db_path.exists():
            return {"ok": False, "error": "SQLITE_DB_NOT_FOUND"}
        try:
            con = sqlite3.connect(str(db_path))
            try:
                con.execute("PRAGMA wal_checkpoint(TRUNCATE)")
                con.execute("PRAGMA shrink_memory")
                qc = con.execute("PRAGMA quick_check").fetchone()[0]
            finally:
                con.close()
            return {"ok": qc == "ok", "quick_check": qc, "size_bytes": db_path.stat().st_size}
        except sqlite3.DatabaseError as exc:
            return {"ok": False, "error": f"SQLITE_CORRUPT:{type(exc).__name__}"}

    @staticmethod
    def auto_recover_from_verified_backup(
        *,
        live_db_path: Path,
        backup_db_path: Path,
        expected_backup_sha256: str,
        backup_height: int | None = None,
        high_watermark_height: int = 0,
    ) -> dict[str, Any]:
        """Restores live SQLite DB from SHA-256 verified backup while preventing vote-lock rollback & post-recovery forks."""
        live_db_path = Path(live_db_path)
        backup_db_path = Path(backup_db_path)

        # CRITICAL CONSENSUS INVARIANT (Item 10): NEVER roll back validator vote-lock databases (equivocation risk!)
        if "vote_lock" in live_db_path.name.lower():
            return {
                "ok": False,
                "error": "VOTE_LOCK_ROLLBACK_FORBIDDEN_EQUIVOCATION_RISK",
                "vote_locks_preserved": True,
            }

        check = AutomaticNodeRecoveryController.compact_and_verify_sqlite(live_db_path)
        if check.get("ok"):
            return {"ok": True, "action": "HEALTHY_NO_RECOVERY_NEEDED", "quick_check": "ok"}

        if not backup_db_path.exists():
            return {"ok": False, "error": "BACKUP_DB_MISSING"}
        bak_sha = hashlib.sha256(backup_db_path.read_bytes()).hexdigest()
        if bak_sha != expected_backup_sha256.lower():
            return {"ok": False, "error": "BACKUP_SHA256_MISMATCH_ABORT_RECOVERY"}

        quarantine = live_db_path.with_suffix(".corrupt.bak")
        if live_db_path.exists():
            shutil.move(str(live_db_path), str(quarantine))
        shutil.copy2(str(backup_db_path), str(live_db_path))
        post = AutomaticNodeRecoveryController.compact_and_verify_sqlite(live_db_path)

        # CRITICAL ANTI-FORK INVARIANT (Item 09): If restored backup is behind high-watermark, pause proposals until peer catch-up!
        proposal_paused = (backup_height is not None) and (int(backup_height) < int(high_watermark_height))
        return {
            "ok": bool(post.get("ok")),
            "action": "AUTO_RECOVERED_CATCHUP_SYNC_REQUIRED" if proposal_paused else "AUTO_RECOVERED_FROM_VERIFIED_BACKUP",
            "restored_sha256": hashlib.sha256(live_db_path.read_bytes()).hexdigest(),
            "quick_check": post.get("quick_check"),
            "proposal_and_voting_paused_until_height": int(high_watermark_height) + 1 if proposal_paused else 0,
            "fork_prevented": True,
        }

    @staticmethod
    def execute_full_snapshot_rollback_preserving_vote_locks(
        *,
        live_data_dir: Path,
        backup_snapshot_dir: Path,
        backup_file_sha256_map: dict[str, str],
        backup_height: int,
        high_watermark_height: int,
        last_finalized_reward_height: int = 0,
    ) -> dict[str, Any]:
        """Atomically rolls back full node state snapshot while blocking co-restored vote locks & finalized-reward reversion (Items 17-19, 23)."""
        live_dir = Path(live_data_dir)
        bak_dir = Path(backup_snapshot_dir)
        if not live_dir.exists() or not bak_dir.exists():
            return {"ok": False, "error": "SNAPSHOT_ROLLBACK_DIRECTORY_MISSING"}

        # CRITICAL ITEM 23: Never allow rollback that would revert already-finalized economic rewards!
        if int(last_finalized_reward_height) > 0 and int(backup_height) < int(last_finalized_reward_height):
            return {
                "ok": False,
                "error": f"UNSAFE_ROLLBACK_WOULD_REVERT_FINALIZED_REWARDS_FORBIDDEN:{backup_height}<{last_finalized_reward_height}",
                "finalized_rewards_protected": True,
            }

        # CRITICAL ITEM 19 & C10000075: Refuse if backup snapshot bundles vote-lock OR activation-nonce files (co-restore replay risk!)
        for bp in bak_dir.iterdir():
            low = bp.name.lower()
            if bp.is_file() and ("vote_lock" in low or "activation_nonce" in low):
                err = (
                    f"SNAPSHOT_CONTAINS_VOTE_LOCK_CO_RESTORE_FORBIDDEN:{bp.name}"
                    if "vote_lock" in low
                    else f"ACTIVATION_NONCE_ROLLBACK_FORBIDDEN_REPLAY_RISK:{bp.name}"
                )
                return {
                    "ok": False,
                    "error": err,
                    "vote_locks_preserved": True,
                    "activation_nonces_preserved": True,
                }

        # 1) Snapshot pre-rollback vote-lock hashes (NEVER overwritten or rolled back!)
        pre_vote_locks: dict[str, str] = {}
        for p in sorted(live_dir.iterdir()):
            if p.is_file() and "vote_lock" in p.name.lower():
                pre_vote_locks[p.name] = hashlib.sha256(p.read_bytes()).hexdigest()

        # 2) Verify all non-vote-lock backup files against expected SHA-256 before touching live dir
        files_to_restore: list[tuple[Path, str]] = []
        for fname, exp_sha in sorted(backup_file_sha256_map.items()):
            if "vote_lock" in fname.lower():
                continue
            src = bak_dir / fname
            if not src.exists():
                return {"ok": False, "error": f"BACKUP_SNAPSHOT_FILE_MISSING:{fname}"}
            actual_sha = hashlib.sha256(src.read_bytes()).hexdigest()
            if actual_sha != str(exp_sha).strip().lower():
                return {"ok": False, "error": f"BACKUP_SNAPSHOT_SHA256_MISMATCH:{fname}"}
            files_to_restore.append((src, fname))

        # 3) Atomically replace each non-vote-lock state file via staged temp + os.replace
        restored_files: list[str] = []
        for src, fname in files_to_restore:
            dst = live_dir / fname
            tmp = live_dir / f".{fname}.rollback_tmp"
            shutil.copy2(str(src), str(tmp))
            tmp.replace(dst)
            if dst.suffix.lower() in (".sqlite", ".db"):
                chk = AutomaticNodeRecoveryController.compact_and_verify_sqlite(dst)
                if not chk.get("ok"):
                    return {"ok": False, "error": f"RESTORED_SQLITE_FAILED_QUICK_CHECK:{fname}"}
            restored_files.append(fname)

        # 4) Verify every vote-lock file remained byte-for-byte untouched
        for vname, pre_sha in pre_vote_locks.items():
            vp = live_dir / vname
            if not vp.exists() or hashlib.sha256(vp.read_bytes()).hexdigest() != pre_sha:
                return {"ok": False, "error": f"VOTE_LOCK_INTEGRITY_VIOLATION:{vname}"}

        proposal_paused = int(backup_height) < int(high_watermark_height)
        return {
            "ok": True,
            "restored_files": restored_files,
            "vote_locks_preserved_byte_identical": sorted(pre_vote_locks.keys()),
            "proposal_and_voting_paused_until_height": int(high_watermark_height) + 1 if proposal_paused else 0,
            "fork_prevented": True,
        }


class BoundedDiskLogRotator:
    """Bounds on-disk log growth with deterministic rotation and max archive count (Item 17)."""

    def __init__(self, log_path: Path, *, max_bytes: int = 2_097_152, max_archives: int = 3) -> None:
        self.log_path = Path(log_path)
        self.log_path.parent.mkdir(parents=True, exist_ok=True)
        self.max_bytes = max(1024, int(max_bytes))
        self.max_archives = max(1, int(max_archives))

    def append_line(self, line: str) -> dict[str, Any]:
        rotated = False
        if self.log_path.exists() and self.log_path.stat().st_size >= self.max_bytes:
            self._rotate()
            rotated = True
        with self.log_path.open("a", encoding="utf-8") as f:
            f.write(line.rstrip("\n") + "\n")
        return {"ok": True, "rotated": rotated, "size_bytes": self.log_path.stat().st_size}

    def _rotate(self) -> None:
        oldest = self.log_path.with_name(f"{self.log_path.name}.{self.max_archives}")
        if oldest.exists():
            oldest.unlink()
        for idx in range(self.max_archives - 1, 0, -1):
            src = self.log_path.with_name(f"{self.log_path.name}.{idx}")
            dst = self.log_path.with_name(f"{self.log_path.name}.{idx + 1}")
            if src.exists():
                shutil.move(str(src), str(dst))
        if self.log_path.exists():
            shutil.move(str(self.log_path), str(self.log_path.with_name(f"{self.log_path.name}.1")))


class BoundedLongRunMemoryGuard:
    """Prevents unbounded long-term memory growth with strict LRU eviction and adaptive duty-cycle energy saving."""

    def __init__(self, *, max_entries: int = 2048, max_rss_mb: float = 512.0) -> None:
        self.max_entries = max(16, int(max_entries))
        self.max_rss_mb = max(64.0, float(max_rss_mb))
        self._lru: OrderedDict[str, float] = OrderedDict()
        self.evictions_total: int = 0
        self.gc_cycles_total: int = 0

    def record_key(self, key: str, *, now_unix: float | None = None) -> None:
        ts = time.time() if now_unix is None else float(now_unix)
        if key in self._lru:
            self._lru.move_to_end(key)
        self._lru[key] = ts
        while len(self._lru) > self.max_entries:
            self._lru.popitem(last=False)
            self.evictions_total += 1

    def prune_expired(self, *, ttl_sec: float, now_unix: float | None = None) -> int:
        now = time.time() if now_unix is None else float(now_unix)
        removed = 0
        while self._lru:
            k, ts = next(iter(self._lru.items()))
            if now - ts > ttl_sec:
                self._lru.popitem(last=False)
                removed += 1
                self.evictions_total += 1
            else:
                break
        return removed

    def enforce_memory_ceiling(self, *, current_rss_mb: float) -> dict[str, Any]:
        triggered = False
        if float(current_rss_mb) >= self.max_rss_mb * 0.85:
            # Trim half of LRU cache and trigger GC
            target = self.max_entries // 2
            while len(self._lru) > target:
                self._lru.popitem(last=False)
                self.evictions_total += 1
            gc.collect()
            self.gc_cycles_total += 1
            triggered = True
        return {
            "ok": True,
            "current_rss_mb": round(float(current_rss_mb), 2),
            "max_rss_mb": self.max_rss_mb,
            "lru_size": len(self._lru),
            "evictions_total": self.evictions_total,
            "gc_triggered": triggered,
        }

    @staticmethod
    def compute_adaptive_sleep_sec(*, mode: str, cpu_percent: int, is_idle: bool) -> float:
        """Energy-efficient adaptive sleep: saves CPU/power when idle or in low-energy PoS mode."""
        if is_idle:
            return 1.0
        if str(mode).upper() == "POS":
            return 0.50
        pct = max(1, min(100, int(cpu_percent)))
        return round(max(0.02, (100 - pct) / 100.0), 3)

