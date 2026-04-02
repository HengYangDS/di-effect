"""Tests for the ``.githooks/_tool_stack_defaults.py`` module."""

# ============================================================================
# Imports
# ============================================================================

import importlib.util
import sys
from importlib.machinery import SourceFileLoader
from pathlib import Path

from di_effect_tooling.repo.tool_stack.defaults import AUTONOMY_COMPOSE_PROJECT_NAME
from di_effect_tooling.repo.tool_stack.defaults import AUTONOMY_COMPOSE_REL

# ============================================================================
# Helpers
# ============================================================================


def _load_tool_stack_defaults_module():
    root = Path(__file__).resolve().parents[3]
    hooks_dir = root / '.githooks'
    module_path = hooks_dir / '_tool_stack_defaults.py'
    sys.path.insert(0, str(hooks_dir))
    try:
        loader = SourceFileLoader('hook_tool_stack_defaults', str(module_path))
        spec = importlib.util.spec_from_loader('hook_tool_stack_defaults', loader)
        if spec is None or spec.loader is None:
            raise RuntimeError(f'Unable to load hook module at {module_path}')
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        return module
    finally:
        sys.path.pop(0)


hook_defaults = _load_tool_stack_defaults_module()

# ============================================================================
# Tests
# ============================================================================


def test_hook_helper_fallbacks_match_canonical_defaults():
    assert hook_defaults._FALLBACKS.AUTONOMY_COMPOSE_PROJECT_NAME == AUTONOMY_COMPOSE_PROJECT_NAME  # noqa: SLF001
    assert hook_defaults._FALLBACKS.AUTONOMY_COMPOSE_REL == AUTONOMY_COMPOSE_REL  # noqa: SLF001
