"""Shared support for pre-commit hook tests."""

# ============================================================================
# Imports
# ============================================================================

import importlib.util
import sys
from importlib.machinery import SourceFileLoader
from pathlib import Path

# ============================================================================
# Helpers
# ============================================================================


def _load_pre_commit_module():
    root = Path(__file__).resolve().parents[3]
    hooks_dir = root / '.githooks'
    script_path = hooks_dir / 'pre-commit'
    sys.path.insert(0, str(hooks_dir))
    try:
        loader = SourceFileLoader('pre_commit_hook', str(script_path))
        spec = importlib.util.spec_from_loader('pre_commit_hook', loader)
        if spec is None or spec.loader is None:
            raise RuntimeError(f'Unable to load pre-commit hook at {script_path}')
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        return module
    finally:
        sys.path.pop(0)


pre_commit_hook = _load_pre_commit_module()
