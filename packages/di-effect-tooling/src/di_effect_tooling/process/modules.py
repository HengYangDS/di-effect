"""Python module discovery helpers.

Responsibility: Check optional Python module availability for package-owned tooling workflows.
Usage: Use module_available/require_module before optional module invocations.
Boundary: Module lookup only; does not import execution-time dependencies.
"""

# ============================================================================
# Imports
# ============================================================================

import importlib.util

from di_effect_tooling.cli.reporting.presentation import section_payload
from di_effect_tooling.cli.reporting.structured import emit_structured_report

# ============================================================================
# Public API
# ============================================================================


def module_available(module: str) -> bool:
    """Return whether a Python module can be imported."""
    return importlib.util.find_spec(module) is not None


def require_module(module: str, *, install_hint: str) -> bool:
    """Validate module availability and emit a hint when missing."""
    if module_available(module):
        return True
    sections = [
        section_payload('Summary', rows=[('Module', module)]),
        section_payload('Hint', bullets=[install_hint]),
    ]
    emit_structured_report(
        'Python Module Not Available',
        sections,
        level='error',
        report_type='python_module_missing',
    )
    return False
