"""Threshold rules for module-layout governance.

Responsibility: evaluate size and split-trigger thresholds for one module surface.
Usage: import from the module-layout checker when validating module breadth.
Boundary: threshold analysis only; no AST bootstrap classification, IO, or reporting behavior.
"""

# ============================================================================
# Imports
# ============================================================================

import ast
from typing import List
from typing import Tuple

from di_effect_tooling.repo.module_layout.context.size import context_size_levels
from di_effect_tooling.repo.module_layout.context.size import context_size_limits
from di_effect_tooling.repo.module_layout.context.split_triggers import context_split_trigger_level
from di_effect_tooling.repo.module_layout.context.split_triggers import context_split_trigger_limits
from di_effect_tooling.repo.module_layout.rules.definitions import _public_class_defs
from di_effect_tooling.repo.module_layout.rules.definitions import _public_function_defs

# ============================================================================
# Public API
# ============================================================================


def module_size_violations(
    lines: List[str],
    context: str,
    schema: dict,
    *,
    targeted: bool,
) -> Tuple[List[str], List[str]]:
    """Return size-threshold issues and warnings."""
    soft_limit, hard_limit = context_size_limits(schema, context)
    soft_level, hard_level = context_size_levels(schema, context)
    line_count = _non_empty_line_count(lines)
    issues: List[str] = []
    warnings: List[str] = []
    if hard_limit and line_count > hard_limit:
        _append_severity_message(
            issues,
            warnings,
            level=hard_level or 'error',
            message=f'Module exceeds hard size threshold for {context}: {line_count} > {hard_limit} non-empty lines',
        )
        return issues, warnings
    if soft_limit and line_count > soft_limit:
        _append_severity_message(
            issues,
            warnings,
            level=soft_level or ('error' if targeted else 'warning'),
            message=f'Module exceeds soft size threshold for {context}: {line_count} > {soft_limit} non-empty lines',
        )
    return issues, warnings


def module_surface_violations(
    tree: ast.Module,
    context: str,
    schema: dict,
) -> Tuple[List[str], List[str]]:
    """Return split-trigger issues and warnings for one module surface."""
    max_public_classes, max_public_functions = context_split_trigger_limits(
        schema,
        context,
    )
    level = context_split_trigger_level(schema, context) or 'error'
    issues: List[str] = []
    warnings: List[str] = []
    public_classes = _public_class_defs(tree)
    if max_public_classes and len(public_classes) > max_public_classes:
        _append_severity_message(
            issues,
            warnings,
            level=level,
            message=f'Module exceeds public class split trigger for {context}: {len(public_classes)} > {max_public_classes}',
        )
    public_functions = _public_function_defs(tree)
    if max_public_functions and len(public_functions) > max_public_functions:
        _append_severity_message(
            issues,
            warnings,
            level=level,
            message=f'Module exceeds public function split trigger for {context}: {len(public_functions)} > {max_public_functions}',
        )
    return issues, warnings


# ============================================================================
# Private Helpers
# ============================================================================


def _non_empty_line_count(lines: List[str]) -> int:
    return sum(1 for line in lines if line.strip())


def _append_severity_message(
    issues: List[str],
    warnings: List[str],
    *,
    level: str,
    message: str,
) -> None:
    if level == 'warning':
        warnings.append(message)
        return
    issues.append(message)
