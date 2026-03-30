"""Python module discovery helpers.

Responsibility: Check optional Python module availability for tooling scripts.
Usage: Use module_available/require_module before optional module invocations.
Boundary: Module lookup only; does not import execution-time dependencies.
"""

# ============================================================================
# Imports
# ============================================================================

import importlib.util

from di_effect_tooling.cli.output import emit_report
from di_effect_tooling.cli.presentation import render_report_payload
from di_effect_tooling.cli.presentation import section_payload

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
    sections = [
        section_payload('Summary', rows=[('Module', module)]),
        section_payload('Hint', bullets=[install_hint]),
    ]
    emit_report(
        render_report_payload('Python Module Not Available', sections),
        level='error',
        report_type='python_module_missing',
        report_title='Python Module Not Available',
        report_sections=sections,
    )
    return False
