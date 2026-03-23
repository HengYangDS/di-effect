#!/usr/bin/env python
"""Shared hook access to canonical repo tool-stack defaults."""

# ============================================================================
# Imports
# ============================================================================

import importlib.util
from pathlib import Path
from types import ModuleType
from types import SimpleNamespace
from typing import Union

# ============================================================================
# Config
# ============================================================================

_REPO_ROOT = Path(__file__).resolve().parent.parent
_DEFAULTS_MODULE_PATH = (
    _REPO_ROOT
    / 'packages'
    / 'di-effect-tooling'
    / 'src'
    / 'di_effect_tooling'
    / 'repo'
    / 'tool_stack_defaults.py'
)
_FALLBACKS = SimpleNamespace(
    AUTONOMY_COMPOSE_PROJECT_NAME='di-effect-autonomy',
    AUTONOMY_COMPOSE_REL='tools/autonomy/docker-compose.autonomy-dev.yml',
)

# ============================================================================
# Helpers
# ============================================================================


def _load_defaults_module() -> Union[ModuleType, SimpleNamespace]:
    """Load canonical tool-stack defaults by path with safe fallbacks."""
    try:
        spec = importlib.util.spec_from_file_location(
            '_repo_tool_stack_defaults',
            _DEFAULTS_MODULE_PATH,
        )
        if spec is None or spec.loader is None:
            return _FALLBACKS
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        return module
    except (AttributeError, FileNotFoundError, OSError, ValueError):
        return _FALLBACKS


_DEFAULTS = _load_defaults_module()

# ============================================================================
# Exports
# ============================================================================

AUTONOMY_COMPOSE_PROJECT_NAME = str(
    getattr(_DEFAULTS, 'AUTONOMY_COMPOSE_PROJECT_NAME', _FALLBACKS.AUTONOMY_COMPOSE_PROJECT_NAME)
)
AUTONOMY_COMPOSE_RELATIVE = Path(
    str(getattr(_DEFAULTS, 'AUTONOMY_COMPOSE_REL', _FALLBACKS.AUTONOMY_COMPOSE_REL))
)
