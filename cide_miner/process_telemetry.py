"""Standalone process CPU and memory telemetry (Apache-2.0, stdlib-only)."""
from __future__ import annotations

import ctypes
import os
from typing import Any

if os.name == "nt":
    from ctypes import wintypes
else:
    wintypes = None  # type: ignore[assignment]


def _open_win_process_handle(pid: int | None = None) -> tuple[Any, int, bool]:
    k32 = ctypes.WinDLL("kernel32", use_last_error=True)
    if pid is None or int(pid) == os.getpid():
        return k32, int(k32.GetCurrentProcess()), False
    PROCESS_QUERY_LIMITED_INFORMATION = 0x1000
    h = int(k32.OpenProcess(PROCESS_QUERY_LIMITED_INFORMATION, False, int(pid)))
    return k32, h, bool(h)


def measure_windows_process_memory(pid: int | None = None) -> dict[str, Any]:
    """Fail-closed 64-bit Windows process memory telemetry (WorkingSet RSS)."""
    if os.name != "nt":
        return {"ok": False, "error": "UNSUPPORTED_NON_WINDOWS_OS", "rss_mb": None}
    k32, hproc, must_close = _open_win_process_handle(pid)
    if not hproc:
        return {
            "ok": False,
            "error": "OPEN_PROCESS_FAILED",
            "win32_error": ctypes.get_last_error(),
            "pid": pid if pid is not None else os.getpid(),
            "rss_mb": None,
        }
    try:
        class _PROCESS_MEMORY_COUNTERS(ctypes.Structure):
            _fields_ = [
                ("cb", wintypes.DWORD),
                ("PageFaultCount", wintypes.DWORD),
                ("PeakWorkingSetSize", ctypes.c_size_t),
                ("WorkingSetSize", ctypes.c_size_t),
                ("QuotaPeakPagedPoolUsage", ctypes.c_size_t),
                ("QuotaPagedPoolUsage", ctypes.c_size_t),
                ("QuotaPeakNonPagedPoolUsage", ctypes.c_size_t),
                ("QuotaNonPagedPoolUsage", ctypes.c_size_t),
                ("PagefileUsage", ctypes.c_size_t),
                ("PeakPagefileUsage", ctypes.c_size_t),
            ]

        psapi = ctypes.WinDLL("psapi", use_last_error=True)
        pmc = _PROCESS_MEMORY_COUNTERS()
        pmc.cb = ctypes.sizeof(pmc)
        ok = bool(psapi.GetProcessMemoryInfo(ctypes.c_void_p(hproc), ctypes.byref(pmc), pmc.cb))
        if not ok:
            return {"ok": False, "error": "GET_PROCESS_MEMORY_INFO_FAILED", "rss_mb": None}
        rss_mb = round(float(pmc.WorkingSetSize) / (1024.0 * 1024.0), 3)
        peak_mb = round(float(pmc.PeakWorkingSetSize) / (1024.0 * 1024.0), 3)
        return {
            "ok": True,
            "pid": pid if pid is not None else os.getpid(),
            "rss_mb": rss_mb,
            "peak_rss_mb": peak_mb,
            "private_mb": round(float(pmc.PagefileUsage) / (1024.0 * 1024.0), 3),
        }
    finally:
        if must_close and hproc:
            k32.CloseHandle(ctypes.c_void_p(hproc))


def measure_process_cpu_seconds(pid: int | None = None) -> dict[str, Any]:
    """Fail-closed 64-bit Windows process CPU time (kernel + user seconds)."""
    if os.name != "nt":
        return {"ok": False, "error": "UNSUPPORTED_NON_WINDOWS_OS", "cpu_sec": None}
    k32, hproc, must_close = _open_win_process_handle(pid)
    if not hproc:
        return {"ok": False, "error": "OPEN_PROCESS_FAILED", "cpu_sec": None}
    try:
        ct = wintypes.FILETIME()
        et = wintypes.FILETIME()
        kt = wintypes.FILETIME()
        ut = wintypes.FILETIME()
        ok = bool(
            k32.GetProcessTimes(
                ctypes.c_void_p(hproc),
                ctypes.byref(ct),
                ctypes.byref(et),
                ctypes.byref(kt),
                ctypes.byref(ut),
            )
        )
        if not ok:
            return {"ok": False, "error": "GET_PROCESS_TIMES_FAILED", "cpu_sec": None}
        k_100ns = (int(kt.dwHighDateTime) << 32) | int(kt.dwLowDateTime)
        u_100ns = (int(ut.dwHighDateTime) << 32) | int(ut.dwLowDateTime)
        cpu_sec = round((k_100ns + u_100ns) / 10_000_000.0, 4)
        return {
            "ok": True,
            "pid": pid if pid is not None else os.getpid(),
            "cpu_sec": cpu_sec,
        }
    finally:
        if must_close and hproc:
            k32.CloseHandle(ctypes.c_void_p(hproc))
