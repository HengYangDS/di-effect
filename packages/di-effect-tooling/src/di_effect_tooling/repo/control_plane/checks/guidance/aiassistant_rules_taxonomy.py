"""Validate AI Assistant rule projection ownership and wrapper drift.

Responsibility: Keep tracked JetBrains AI Assistant project rules thin, classified host adapters.
Usage: Called by the agent guide contract checker after loading visible paths.
Boundary: ``.aiassistant/rules`` projection files only; canonical repo rules live under ``rules/``.
"""

# ============================================================================
# Imports
# ============================================================================

from collections.abc import Sequence

from di_effect_tooling.repo.runtime.arguments.namespace import RuntimeNamespace

# ============================================================================
# Types and Constants
# ============================================================================

_RETIRED_PYTHON_VERSION = '.'.join(('3', '6'))
_RETIRED_PYTHON_MARKERS = (
    f'python {_RETIRED_PYTHON_VERSION}',
    'py' + ''.join(('3', '6')),
)

# ============================================================================
# Public API
# ============================================================================


def aiassistant_rule_paths(visible_paths: Sequence[str]) -> tuple[str, ...]:
    """Return tracked AI Assistant rule Markdown paths from a visible path set."""
    return tuple(
        rel_path
        for rel_path in visible_paths
        if rel_path.startswith('.aiassistant/rules/') and rel_path.endswith('.md')
    )


def collect_aiassistant_rules_taxonomy_issues(
    *,
    visible_paths: Sequence[str],
    documents: dict[str, str],
    policy: RuntimeNamespace,
) -> list[str]:
    """Return AI Assistant host-rule taxonomy and projection-drift issues."""
    issues: list[str] = []
    memberships = _aiassistant_rules_taxonomy_memberships(policy)
    visible_rules = set(aiassistant_rule_paths(visible_paths))
    declared_rules = set(memberships)

    for rel_path in sorted(visible_rules.difference(declared_rules)):
        issues.append(
            f'{rel_path}: AI Assistant rule document is not classified by '
            'aiassistant_rules_taxonomy; add it to index_paths, baseline_paths, review_paths, '
            'or scoped_paths'
        )
    for rel_path in sorted(declared_rules.difference(visible_rules)):
        issues.append(
            f'{rel_path}: aiassistant_rules_taxonomy declares a missing AI Assistant rule document'
        )
    for rel_path, categories in sorted(memberships.items()):
        if len(categories) <= 1:
            continue
        issues.append(
            f'{rel_path}: AI Assistant rule document has overlapping '
            f'aiassistant_rules_taxonomy categories {list(categories)!r}; keep each host rule '
            'projection in exactly one category'
        )

    line_limits = _aiassistant_rules_line_limits(policy)
    for rel_path, categories in sorted(memberships.items()):
        text = documents.get(rel_path)
        if text is None:
            continue
        issues.extend(_collect_projection_shape_issues(rel_path=rel_path, text=text, policy=policy))
        category = categories[0]
        line_limit = line_limits[category]
        actual_lines = _line_count(text)
        if actual_lines <= line_limit:
            continue
        issues.append(
            f'{rel_path}: AI Assistant rule {category} document has {actual_lines} lines; '
            f'max is {line_limit}. Keep host wrappers thin and move durable truth to the '
            'canonical repo surface'
        )
    return issues


# ============================================================================
# Private Helpers
# ============================================================================


def _aiassistant_rules_taxonomy_memberships(
    policy: RuntimeNamespace,
) -> dict[str, tuple[str, ...]]:
    memberships: dict[str, list[str]] = {}

    def add(category: str, rel_paths: Sequence[str]) -> None:
        for rel_path in rel_paths:
            memberships.setdefault(rel_path, []).append(category)

    add('index', tuple(policy.AIASSISTANT_RULES_INDEX_PATHS))
    add('baseline', tuple(policy.AIASSISTANT_RULES_BASELINE_PATHS))
    add('review', tuple(policy.AIASSISTANT_RULES_REVIEW_PATHS))
    add('scoped', tuple(policy.AIASSISTANT_RULES_SCOPED_PATHS))
    return {rel_path: tuple(categories) for rel_path, categories in memberships.items()}


def _collect_projection_shape_issues(
    *,
    rel_path: str,
    text: str,
    policy: RuntimeNamespace,
) -> list[str]:
    issues: list[str] = []
    if not _has_apply_always_frontmatter(text):
        issues.append(f'{rel_path}: AI Assistant rule frontmatter must declare apply: always')
    normalized_text = _normalize_text(text)
    for marker in tuple(policy.AIASSISTANT_RULES_REQUIRED_MARKERS):
        if _normalize_text(marker) in normalized_text:
            continue
        issues.append(f'{rel_path}: AI Assistant rule projection missing marker {marker!r}')
    for marker in tuple(policy.AIASSISTANT_RULES_FORBIDDEN_MARKERS):
        if _normalize_text(marker) not in normalized_text:
            continue
        issues.append(
            f'{rel_path}: AI Assistant rule projection contains retired marker {marker!r}'
        )
    issues.extend(_collect_canonical_truth_claim_issues(rel_path=rel_path, text=text))
    issues.extend(_collect_retired_python_compatibility_issues(rel_path=rel_path, text=text))
    return issues


def _has_apply_always_frontmatter(text: str) -> bool:
    lines = text.splitlines()
    if not lines or lines[0].strip() != '---':
        return False
    found_apply = False
    for line in lines[1:]:
        stripped = line.strip()
        if stripped == '---':
            return found_apply
        if stripped == 'apply: always':
            found_apply = True
    return False


def _collect_canonical_truth_claim_issues(*, rel_path: str, text: str) -> list[str]:
    issues: list[str] = []
    for line_no, line in enumerate(text.splitlines(), start=1):
        lowered = line.lower()
        if '.aiassistant' not in lowered or 'canonical repo truth' not in lowered:
            continue
        if any(token in lowered for token in ('not ', 'do not', 'not as', 'not shared')):
            continue
        issues.append(
            f'{rel_path}:{line_no} claims `.aiassistant` canonical repo truth; keep host '
            'wrappers as projections'
        )
    return issues


def _collect_retired_python_compatibility_issues(*, rel_path: str, text: str) -> list[str]:
    issues: list[str] = []
    for line_no, line in enumerate(text.splitlines(), start=1):
        lowered = line.lower()
        if not any(marker in lowered for marker in _RETIRED_PYTHON_MARKERS):
            continue
        issues.append(
            f'{rel_path}:{line_no} contains retired Python compatibility guidance; use the active '
            'Python 3.12 floor'
        )
    return issues


def _aiassistant_rules_line_limits(policy: RuntimeNamespace) -> dict[str, int]:
    return {
        'index': int(policy.AIASSISTANT_RULES_MAX_INDEX_LINES),
        'baseline': int(policy.AIASSISTANT_RULES_MAX_BASELINE_LINES),
        'review': int(policy.AIASSISTANT_RULES_MAX_REVIEW_LINES),
        'scoped': int(policy.AIASSISTANT_RULES_MAX_SCOPED_LINES),
    }


def _line_count(text: str) -> int:
    return len(text.splitlines())


def _normalize_text(text: str) -> str:
    return ' '.join(str(text).lower().split())
