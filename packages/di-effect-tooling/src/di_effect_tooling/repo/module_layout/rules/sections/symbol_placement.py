"""Section-placement rules for public symbol governance.

Responsibility: enforce canonical section placement for public library symbols in divider modules.
Usage: imported by the module-layout checker when validating section-local public/private layout.
Boundary: section placement only; export-surface and helper-section rules stay in sibling modules.
"""

# ============================================================================
# Imports
# ============================================================================

import ast
from typing import List
from typing import Optional

from di_effect_tooling.repo.module_layout.policy_parsing import context_spec
from di_effect_tooling.repo.module_layout.rules.definitions import _collect_binding_records
from di_effect_tooling.repo.module_layout.rules.definitions import _public_definition_records
from di_effect_tooling.repo.module_layout.rules.definitions import _public_reference_binding_records
from di_effect_tooling.repo.module_layout.rules.definitions import _public_symbol_records

from .parsing import extract_sections
from .parsing import normalize_section_name

# ============================================================================
# Types and Constants
# ============================================================================

_PUBLIC_BEHAVIOR_SECTIONS = {'Exceptions', 'Protocols', 'Public API', 'Type Checking'}

# ============================================================================
# Public API
# ============================================================================


def symbol_section_violations(
    tree: ast.Module,
    lines: List[str],
    context: str,
    schema: dict,
    *,
    targeted: bool = False,
) -> List[str]:
    """Return public-symbol section-placement violations for one divider module."""
    if context != 'library' or not targeted:
        return []
    resolved_context = context_spec(schema, context) if isinstance(schema, dict) else None
    if not isinstance(resolved_context, dict):
        return []
    order = resolved_context.get('order')
    if not isinstance(order, list):
        return []
    aliases = schema.get('aliases', {}) if isinstance(schema, dict) else {}
    if not isinstance(aliases, dict):
        aliases = {}

    issues: List[str] = []
    public_definitions = {name for name, _lineno in _public_definition_records(tree)}
    public_behavior_aliases = {
        name
        for name, _lineno in _public_reference_binding_records(tree)
        if name not in public_definitions
    }
    for name, line in _public_symbol_records(tree):
        section = _section_name_for_line(
            lines,
            line,
            context=context,
            order=order,
            aliases=aliases,
        )
        if section is None:
            continue
        if name in public_definitions:
            issue = _definition_section_issue(name, section)
        elif name in public_behavior_aliases:
            issue = _behavior_section_issue(name, section)
        else:
            issue = _value_symbol_section_issue(name, section)
        if issue is not None:
            issues.append(issue)
    return issues


def private_symbol_section_violations(
    tree: ast.Module,
    lines: List[str],
    context: str,
    schema: dict,
    *,
    targeted: bool = False,
) -> List[str]:
    """Return private-symbol violations in public API sections."""
    if context != 'library' or not targeted:
        return []
    resolved_context = context_spec(schema, context) if isinstance(schema, dict) else None
    if not isinstance(resolved_context, dict):
        return []
    order = resolved_context.get('order')
    if not isinstance(order, list):
        return []
    aliases = schema.get('aliases', {}) if isinstance(schema, dict) else {}
    if not isinstance(aliases, dict):
        aliases = {}

    issues: List[str] = []
    for name, line in _collect_binding_records(tree.body):
        if not _is_private_surface_name(name):
            continue
        section = _section_name_for_line(
            lines,
            line,
            context=context,
            order=order,
            aliases=aliases,
        )
        if section == 'Public API':
            issues.append(f'Private symbol "{name}" must not live in the Public API section')
    return issues


# ============================================================================
# Private Helpers
# ============================================================================


def _section_name_for_line(
    lines: List[str],
    line: int,
    *,
    context: str,
    order: List[str],
    aliases: dict,
) -> Optional[str]:
    line_index = line - 1
    for name, start, end in extract_sections(lines):
        if start + 3 <= line_index < end:
            return normalize_section_name(name, context=context, order=order, aliases=aliases)
    return None


def _definition_section_issue(name: str, section: str) -> Optional[str]:
    if section in _PUBLIC_BEHAVIOR_SECTIONS or section == 'Private Helpers':
        return None
    return f'Public definition "{name}" must live in Public API, Exceptions, or Protocols'


def _behavior_section_issue(name: str, section: str) -> Optional[str]:
    if section in _PUBLIC_BEHAVIOR_SECTIONS or section == 'Private Helpers':
        return None
    return f'Public behavior "{name}" must live in Public API, Exceptions, or Protocols'


def _value_symbol_section_issue(name: str, section: str) -> Optional[str]:
    if section in {'Module State', 'Private Helpers', 'Types and Constants'}:
        return None
    return f'Public symbol "{name}" must live in the Types and Constants section'


def _is_private_surface_name(name: str) -> bool:
    return name.startswith('_') and not name.startswith('__')
