"""Python module discovery helpers.

Responsibility: Check optional Python module availability for tooling scripts.
Usage: Use module_available/require_module before optional module invocations.
Boundary: Module lookup only; does not import execution-time dependencies.
"""

# ============================================================================
# Imports
# ============================================================================

import importlib.util

from di_effect_tooling.cli.output import emit_line

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'module_available',
    'require_module',
]

# ============================================================================
# Public API
# ============================================================================


def module_available(module: str) -> bool:
    """Return whether a Python module can be imported.

    Args:
        module (str): Module import path.

    Returns:
        bool: True when the module can be resolved.
    """
    return importlib.util.find_spec(module) is not None


def require_module(module: str, *, install_hint: str) -> bool:
    """Validate module availability and emit a hint when missing.

    Args:
        module (str): Module import path.
        install_hint (str): User hint when module is missing.

    Returns:
        bool: True when the module is available.
    """
    if module_available(module):
        return True
    emit_line(install_hint)
    return False
