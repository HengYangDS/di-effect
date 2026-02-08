"""Bootstrap helpers for repo scripts."""

import sys
from pathlib import Path


def configure_pycache_prefix(script_root: Path) -> None:
    sys.dont_write_bytecode = True
    pycache_root = script_root / "var" / "cache" / "pycache"
    if hasattr(sys, "pycache_prefix") and sys.version_info < (3, 14):
        if sys.pycache_prefix:
            sys.dont_write_bytecode = False
            return
        try:
            pycache_root.mkdir(parents=True, exist_ok=True)
        except OSError:
            return
        try:
            sys.pycache_prefix = str(pycache_root)
        except Exception:
            return
        sys.dont_write_bytecode = False
