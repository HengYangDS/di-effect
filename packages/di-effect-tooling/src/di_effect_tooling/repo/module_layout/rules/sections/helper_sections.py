"""Helper-section rules for module-layout governance.

Responsibility: enforce helper section naming and public-definition placement discipline.
Usage: import from module-layout checker code when evaluating helper-section structure.
Boundary: helper-section structure only; script helper visibility lives in execution rules.
"""

# ============================================================================
# Imports
# ============================================================================

import ast
from typing import Dict
from typing import List
from typing import Tuple

from di_effect_tooling.repo.module_layout.context.sections import context_helpers_private_only
from di_effect_tooling.repo.module_layout.context.sections import helper_section_for_context
from di_effect_tooling.repo.module_layout.policy_parsing import context_spec
from di_effect_tooling.repo.module_layout.rules.definitions import _public_symbol_records

from .parsing import extract_sections
from .parsing import normalize_section_name

# ============================================================================
# Public API
# ============================================================================


def public_in_helpers_violations(
    tree: ast.Module,
    lines: List[str],
    context: str,
    schema: dict,
    *,
    targeted: bool = False,
) -> List[str]:
    """Return public-symbol violations inside helper sections."""
    if not context_helpers_private_only(schema, context):
        return []
    target_section = helper_section_for_context(schema, context)
    if target_section is None:
        return []
    order, aliases = _section_normalization_context(schema, context)

    issues: List[str] = []
    for name, start, end in extract_sections(lines):
        normalized = normalize_section_name(
            name,
            context=context,
            order=order,
            aliases=aliases,
        )
        if normalized != target_section:
            continue
        content_start = start + 3
        symbol_records = (
            _public_symbol_records(tree) if targeted else _public_definition_records(tree)
        )
        for symbol_name, line in symbol_records:
            if content_start <= line - 1 < end:
                issues.append(
                    f'Public symbol "{symbol_name}" must not live in the {target_section} section'
                )
        break
    return issues


def helper_section_name_violations(lines: List[str], context: str, schema: dict) -> List[str]:
    """Return helper-section naming violations."""
    expected = helper_section_for_context(schema, context)
    if expected is None:
        return []
    order, aliases = _section_normalization_context(schema, context)
    sections = {
        normalize_section_name(name, context=context, order=order, aliases=aliases)
        for name, _, _ in extract_sections(lines)
    }
    wrong_names = {'Helpers', 'Private Helpers'} - {expected}
    if sections.isdisjoint(wrong_names):
        return []
    return [f'Helper sections must use "{expected}"; helper section aliases are not allowed']


# ============================================================================
# Private Helpers
# ============================================================================


def _public_definition_records(tree: ast.Module) -> List[tuple]:
    records: List[tuple] = []
    for node in tree.body:
        if not isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
            continue
        if node.name.startswith('_'):
            continue
        records.append((node.name, int(getattr(node, 'lineno', 1))))
    return records


def _section_normalization_context(schema: dict, context: str) -> Tuple[List[str], Dict[str, str]]:
    spec = context_spec(schema, context) if isinstance(schema, dict) else None
    order = list(spec.get('order', [])) if isinstance(spec, dict) else []
    aliases = schema.get('aliases', {}) if isinstance(schema, dict) else {}
    if not isinstance(aliases, dict):
        aliases = {}
    return order, aliases
