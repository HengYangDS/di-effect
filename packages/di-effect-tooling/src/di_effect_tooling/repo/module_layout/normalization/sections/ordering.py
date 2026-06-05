"""Module-layout section-ordering helpers.

Responsibility: Map raw section names onto canonical context-aware names and reorder merged sections.
Usage: Import from normalization control helpers.
Boundary: Section naming and ordering only; rendering and filesystem behavior stay elsewhere.
"""

# ============================================================================
# Imports
# ============================================================================

from di_effect_tooling.repo.module_layout.context.sections import helper_section_for_context
from di_effect_tooling.repo.module_layout.normalization.sections.partition import has_real_content
from di_effect_tooling.repo.module_layout.policy_parsing import context_spec

# ============================================================================
# Types and Constants
# ============================================================================

_PROOF_SECTION_CONTEXTS = {'test', 'scenario_suite', 'pytest_plugin', 'test_support'}
_RETIRED_PROOF_SECTION_NAMES = {'Compatibility Surface', 'Direct Delegations'}

# ============================================================================
# Public API
# ============================================================================


def reorder_sections(
    sections: list[tuple[str, list[str]]],
    context: str,
    schema: dict,
) -> tuple[list[tuple[str, list[str]]], list[str]]:
    """Return canonical module-layout sections reordered for one context."""
    issues: list[str] = []
    resolved_context = context_spec(schema, context)
    if resolved_context is None:
        return sections, issues
    order = [str(item) for item in resolved_context.get('order', []) if isinstance(item, str)]
    allow_unknown = bool(resolved_context.get('allow_unknown', False))

    merged_sections: dict[str, list[str]] = {}
    section_order: dict[str, int] = {}
    for name, content in sections:
        canonical = _proof_section_name(
            name,
            content,
            context=context,
            order=tuple(order),
            schema=schema,
        )
        if canonical not in order:
            if not allow_unknown:
                issues.append(f'Unknown section "{canonical}" for context "{context}"')
            sort_index = len(order)
        else:
            sort_index = order.index(canonical)

        existing = merged_sections.get(canonical)
        if existing is None:
            merged_sections[canonical] = list(content)
            section_order[canonical] = sort_index
            continue
        if has_real_content(existing) and has_real_content(content):
            existing.append('')
        existing.extend(content)

    normalized = [(name, content, section_order[name]) for name, content in merged_sections.items()]
    normalized.sort(key=lambda item: item[2])
    return [(name, content) for name, content, _sort_index in normalized], issues


# ============================================================================
# Private Helpers
# ============================================================================


def _canonicalize_section_name(name: str, context: str, schema: dict) -> str:
    aliases = schema.get('aliases', {})
    canonical = str(aliases.get(name, name))
    if canonical not in ('Helpers', 'Private Helpers'):
        return canonical
    helper_section = helper_section_for_context(schema, context)
    return canonical if helper_section is None else helper_section


def _section_contains_test_definition(lines: list[str]) -> bool:
    for line in lines:
        if line != line.lstrip():
            continue
        stripped = line.strip()
        if stripped.startswith(('def test_', 'async def test_', 'class Test')):
            return True
    return False


def _section_contains_fake_definition(lines: list[str]) -> bool:
    for line in lines:
        if line != line.lstrip():
            continue
        stripped = line.strip()
        if stripped.startswith(
            ('def Fake', 'def Dummy', 'def Stub', 'class Fake', 'class Dummy', 'class Stub')
        ):
            return True
    return False


def _proof_section_name(
    name: str,
    content: list[str],
    *,
    context: str,
    order: tuple[str, ...],
    schema: dict,
) -> str:
    canonical = _canonicalize_section_name(name, context, schema)
    if context not in _PROOF_SECTION_CONTEXTS or canonical in order:
        return canonical

    helper_section = helper_section_for_context(schema, context) or 'Private Helpers'
    lowered = canonical.lower()
    retired = canonical in _RETIRED_PROOF_SECTION_NAMES
    if canonical in {'Types and Constants', 'Config'} and 'Test Data' in order:
        return 'Test Data'
    if canonical in {'Exports', 'Public API'}:
        return helper_section if helper_section in order else 'Private Helpers'
    if (
        not retired
        and any(token in lowered for token in ('stub', 'double', 'fake'))
        and 'Fakes' in order
    ):
        return 'Fakes'
    if not retired and _section_contains_fake_definition(content) and 'Fakes' in order:
        return 'Fakes'
    if not retired and _section_contains_test_definition(content) and 'Tests' in order:
        return 'Tests'
    if not retired and helper_section in order:
        return helper_section
    return canonical
