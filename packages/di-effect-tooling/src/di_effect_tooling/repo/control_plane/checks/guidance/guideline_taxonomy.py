"""Validate guideline taxonomy ownership and physical layout.

Responsibility: Keep guideline split documents aligned with the taxonomy owner.
Usage: Called by the agent guide contract checker after loading visible paths.
Boundary: Guideline taxonomy only; generic rules-tree contracts live in guide.py.
"""

# ============================================================================
# Imports
# ============================================================================

from collections.abc import Sequence

from di_effect_tooling.repo.control_plane.checks.guidance.guideline_route import (
    collect_guideline_route_issues,
)
from di_effect_tooling.repo.runtime.arguments.namespace import RuntimeNamespace

# ============================================================================
# Public API
# ============================================================================


def collect_guideline_taxonomy_issues(
    *,
    visible_paths: Sequence[str],
    documents: dict[str, str],
    policy: RuntimeNamespace,
) -> list[str]:
    """Return guideline taxonomy, layout, route, and line-budget issues."""
    issues: list[str] = []
    memberships = _guideline_taxonomy_memberships(policy)
    visible_guidelines = set(_guideline_split_paths(visible_paths))
    declared_guidelines = set(memberships)

    for rel_path in sorted(visible_guidelines.difference(declared_guidelines)):
        issues.append(
            f'{rel_path}: guideline document is not classified by guideline_taxonomy; '
            'add it to index_paths, decision_paths, metadata_paths, or reference_paths'
        )
    for rel_path in sorted(declared_guidelines.difference(visible_guidelines)):
        issues.append(f'{rel_path}: guideline_taxonomy declares a missing guideline document')
    for rel_path, categories in sorted(memberships.items()):
        if len(categories) <= 1:
            continue
        issues.append(
            f'{rel_path}: guideline document has overlapping guideline_taxonomy categories '
            f'{list(categories)!r}; keep each guideline split document in exactly one category'
        )

    expected_bundle = (
        *tuple(policy.GUIDELINE_DECISION_PATHS),
        *tuple(policy.GUIDELINE_REFERENCE_PATHS),
        *tuple(policy.GUIDELINE_METADATA_PATHS),
    )
    actual_bundle = tuple(policy.GUIDELINE_BUNDLE_SOURCE_PATHS)
    if actual_bundle != expected_bundle:
        issues.append(
            'guideline_taxonomy.bundle_order must equal decision_paths + reference_paths + '
            f'metadata_paths: expected {list(expected_bundle)!r}, found {list(actual_bundle)!r}'
        )

    issues.extend(
        _collect_guideline_physical_taxonomy_issues(
            visible_guidelines=visible_guidelines,
            policy=policy,
        )
    )
    issues.extend(collect_guideline_route_issues(memberships=memberships, policy=policy))

    line_limits = _guideline_line_limits(policy)
    for rel_path, categories in sorted(memberships.items()):
        text = documents.get(rel_path)
        if text is None:
            continue
        category = categories[0]
        line_limit = line_limits[category]
        actual_lines = _line_count(text)
        if actual_lines <= line_limit:
            continue
        issues.append(
            f'{rel_path}: guideline {category} document has {actual_lines} lines; '
            f'max is {line_limit}. Split reference data, compact prose, or move facts to the '
            'owning SSOT'
        )
    return issues


# ============================================================================
# Private Helpers
# ============================================================================


def _guideline_taxonomy_memberships(policy: RuntimeNamespace) -> dict[str, tuple[str, ...]]:
    memberships: dict[str, list[str]] = {}

    def add(category: str, rel_paths: Sequence[str]) -> None:
        for rel_path in rel_paths:
            memberships.setdefault(rel_path, []).append(category)

    add('index', tuple(policy.GUIDELINE_INDEX_PATHS))
    add('decision', tuple(policy.GUIDELINE_DECISION_PATHS))
    add('metadata', tuple(policy.GUIDELINE_METADATA_PATHS))
    add('reference', tuple(policy.GUIDELINE_REFERENCE_PATHS))
    return {rel_path: tuple(categories) for rel_path, categories in memberships.items()}


def _guideline_split_paths(visible_paths: Sequence[str]) -> tuple[str, ...]:
    return tuple(
        rel_path
        for rel_path in visible_paths
        if rel_path.startswith('rules/guidelines/') and rel_path.endswith('.md')
    )


def _line_count(text: str) -> int:
    return len(text.splitlines())


def _guideline_line_limits(policy: RuntimeNamespace) -> dict[str, int]:
    return {
        'index': int(policy.GUIDELINE_MAX_INDEX_LINES),
        'decision': int(policy.GUIDELINE_MAX_DECISION_LINES),
        'metadata': int(policy.GUIDELINE_MAX_METADATA_LINES),
        'reference': int(policy.GUIDELINE_MAX_REFERENCE_LINES),
    }


def _collect_guideline_physical_taxonomy_issues(
    *,
    visible_guidelines: set[str],
    policy: RuntimeNamespace,
) -> list[str]:
    issues: list[str] = []
    category_prefixes = {
        'decision': (
            tuple(policy.GUIDELINE_DECISION_PATHS),
            'rules/guidelines/decision/',
        ),
        'metadata': (
            tuple(policy.GUIDELINE_METADATA_PATHS),
            'rules/guidelines/metadata/',
        ),
        'reference': (
            tuple(policy.GUIDELINE_REFERENCE_PATHS),
            'rules/guidelines/reference/',
        ),
    }
    for category, (rel_paths, required_prefix) in category_prefixes.items():
        for rel_path in rel_paths:
            if rel_path.startswith(required_prefix):
                continue
            issues.append(
                f'{rel_path}: guideline {category} document must live under '
                f'{required_prefix} to mirror guideline_taxonomy physical categories'
            )

    for rel_path in sorted(visible_guidelines):
        if rel_path.startswith('rules/guidelines/appendices/'):
            issues.append(
                f'{rel_path}: legacy rules/guidelines/appendices/ path is not an active '
                'guideline surface; use rules/guidelines/reference/'
            )
        for segment in rel_path.split('/')[2:]:
            if segment == 'README.md' or '_' not in segment:
                continue
            issues.append(
                f'{rel_path}: active guideline path segment {segment!r} must use kebab-case '
                'instead of underscore-based historical names'
            )
            break
    return issues
