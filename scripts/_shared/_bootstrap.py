"""Bootstrap helpers for repo scripts."""

# ============================================================================
# Imports
# ============================================================================

import os
import sys
from pathlib import Path

# ============================================================================
# Helpers
# ============================================================================


def configure_pycache_prefix(script_root: Path) -> None:
    sys.dont_write_bytecode = True
    pycache_root = script_root / 'var' / 'cache' / 'pycache'
    if hasattr(sys, 'pycache_prefix') and sys.version_info < (3, 14):
        if sys.pycache_prefix:
            os.environ.setdefault('PYTHONPYCACHEPREFIX', sys.pycache_prefix)
            sys.dont_write_bytecode = False
            return
        try:
            pycache_root.mkdir(parents=True, exist_ok=True)
        except OSError:
            return
        os.environ.setdefault('PYTHONPYCACHEPREFIX', str(pycache_root))
        try:
            sys.pycache_prefix = str(pycache_root)
        except (AttributeError, TypeError, ValueError):
            return
        sys.dont_write_bytecode = False


def bootstrap_script(script_path: Path) -> Path:
    """Return script root after configuring sys.path and pycache."""
    script_root = script_path.resolve().parents[2]
    root_value = str(script_root)
    if root_value not in sys.path:
        sys.path.insert(0, root_value)
    configure_pycache_prefix(script_root)
    return script_root
