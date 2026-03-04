"""Shared process lifecycle helpers for autonomy service scripts."""

# ============================================================================
# Imports
# ============================================================================

import os

if os.name == 'nt':  # pragma: no cover - imported only on Windows
    import ctypes
    from ctypes import wintypes

# ============================================================================
# Public API
# ============================================================================


def pid_is_alive(pid: int) -> bool:
    """Return True when PID appears alive on the current platform."""
    if pid <= 0:
        return False
    if pid == os.getpid():
        return True
    if os.name == 'nt':
        return _windows_pid_is_alive(pid)
    return _posix_pid_is_alive(pid)


# ============================================================================
# Platform Implementations
# ============================================================================


def _posix_pid_is_alive(pid: int) -> bool:
    """Best-effort POSIX PID liveness check."""
    try:
        os.kill(pid, 0)
    except ProcessLookupError:
        return False
    except PermissionError:
        return True
    except OSError:
        return False
    return True


def _windows_pid_is_alive(pid: int) -> bool:
    """Windows PID liveness check via process handle + exit code."""
    process_query_limited_information = 0x1000
    still_active = 259
    kernel32 = ctypes.WinDLL('kernel32', use_last_error=True)
    handle = kernel32.OpenProcess(process_query_limited_information, False, int(pid))
    if not handle:
        return False
    try:
        code = wintypes.DWORD()
        ok = bool(kernel32.GetExitCodeProcess(handle, ctypes.byref(code)))
        if not ok:
            return False
        return int(code.value) == still_active
    finally:
        kernel32.CloseHandle(handle)
