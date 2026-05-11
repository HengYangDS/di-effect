"""Divider-governed section-content rules.

Responsibility: validate empty sections plus governed section order and repetition.
Usage: import from the module-layout checker and focused divider-rule tests.
Boundary: section-content semantics only; divider requirement and spacing stay in sibling modules.
"""

# ============================================================================
# Imports
# ============================================================================

import ast
from typing import Dict
from typing import List
from typing import Optional

from di_effect_tooling.repo.module_layout.policy_parsing import context_spec
from di_effect_tooling.repo.module_layout.rules.bootstrap import MAIN_IMPORT_BOUND_CONTEXTS
from di_effect_tooling.repo.module_layout.rules.bootstrap import has_main_guard
from di_effect_tooling.repo.module_layout.rules.bootstrap import main_import_line
from di_effect_tooling.repo.module_layout.rules.sections.parsing import extract_sections
from di_effect_tooling.repo.module_layout.rules.sections.parsing import normalize_section_name

# ============================================================================
# Public API
# ============================================================================


def empty_section_violations(
    lines: List[str],
    *,
    tree: Optional[ast.Module] = None,
    context: str = '',
) -> List[str]:
    """Return empty-section violations."""
    issues: List[str] = []
    for name, start, end in extract_sections(lines):
        content_start = start + 3
        has_content = False
        for line in lines[content_start:end]:
            stripped = line.strip()
            if not stripped or stripped.startswith('#'):
                continue
            has_content = True
            break
        if not has_content and _allows_import_bound_main_section(name, tree=tree, context=context):
            continue
        if not has_content:
            issues.append(f'Empty section "{name}" is not allowed')
    return issues


def section_order_violations(
    lines: List[str],
    context: str,
    schema: Optional[dict] = None,
) -> List[str]:
    """Return section-order violations."""
    issues: List[str] = []
    policy = schema or {}
    resolved_context = context_spec(policy, context) if isinstance(policy, dict) else None
    if resolved_context is None:
        return issues
    order = resolved_context.get('order', [])
    allow_unknown = bool(resolved_context.get('allow_unknown', False))
    aliases = policy.get('aliases', {}) if isinstance(policy, dict) else {}
    section_names = [
        normalize_section_name(name, context=context, order=order, aliases=aliases)
        for name, _, _ in extract_sections(lines)
    ]
    last_index = -1
    for name in section_names:
        if name not in order:
            if not allow_unknown:
                issues.append(f'Unknown section "{name}" for context "{context}"')
            continue
        index = order.index(name)
        if index < last_index:
            issues.append(f'Section order violation: "{name}" appears out of order')
            continue
        last_index = index
    return issues


def section_repeat_violations(
    lines: List[str],
    context: str = 'other',
    schema: Optional[dict] = None,
) -> List[str]:
    """Return repeated-section violations."""
    issues: List[str] = []
    policy = schema or {}
    resolved_context = context_spec(policy, context) if isinstance(policy, dict) else None
    order = resolved_context.get('order', []) if isinstance(resolved_context, dict) else []
    aliases = policy.get('aliases', {}) if isinstance(policy, dict) else {}
    seen: Dict[str, int] = {}
    for name, _, _ in extract_sections(lines):
        canonical = normalize_section_name(name, context=context, order=order, aliases=aliases)
        seen[canonical] = seen.get(canonical, 0) + 1
    for name, count in seen.items():
        if count > 1:
            issues.append(f'Section "{name}" must not repeat within a module')
    return issues


# ============================================================================
# Private Helpers
# ============================================================================


def _allows_import_bound_main_section(
    name: str,
    *,
    tree: Optional[ast.Module],
    context: str,
) -> bool:
    if name != 'Main' or tree is None:
        return False
    if context not in MAIN_IMPORT_BOUND_CONTEXTS:
        return False
    return has_main_guard(tree) and main_import_line(tree) is not None
