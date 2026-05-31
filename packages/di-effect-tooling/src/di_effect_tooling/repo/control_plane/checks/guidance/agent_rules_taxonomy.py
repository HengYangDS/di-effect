"""Validate agent rule taxonomy ownership and physical layout.

Responsibility: Keep agent entrypoint, protocol, and directive rule documents aligned with the
guide contract owner.
Usage: Called by the agent guide contract checker after loading visible paths.
Boundary: Agent rule taxonomy only; generic rules-tree contracts live in guide.py.
"""

# ============================================================================
# Imports
# ============================================================================

from collections.abc import Sequence

from di_effect_tooling.repo.runtime.arguments.namespace import RuntimeNamespace

# ============================================================================
# Public API
# ============================================================================


def collect_agent_rules_taxonomy_issues(
    *,
    visible_paths: Sequence[str],
    documents: dict[str, str],
    policy: RuntimeNamespace,
) -> list[str]:
    """Return agent rule taxonomy, layout, and line-budget issues."""
    issues: list[str] = []
    memberships = _agent_rules_taxonomy_memberships(policy)
    visible_agent_rules = set(_agent_rule_paths(visible_paths))
    declared_agent_rules = set(memberships)

    for rel_path in sorted(visible_agent_rules.difference(declared_agent_rules)):
        issues.append(
            f'{rel_path}: agent rule document is not classified by agent_rules_taxonomy; '
            'add it to entrypoint_paths, protocol_paths, or directive_paths'
        )
    for rel_path in sorted(declared_agent_rules.difference(visible_agent_rules)):
        issues.append(f'{rel_path}: agent_rules_taxonomy declares a missing agent rule document')
    for rel_path, categories in sorted(memberships.items()):
        if len(categories) <= 1:
            continue
        issues.append(
            f'{rel_path}: agent rule document has overlapping agent_rules_taxonomy categories '
            f'{list(categories)!r}; keep each agent rule document in exactly one category'
        )

    issues.extend(
        _collect_agent_rules_physical_taxonomy_issues(
            visible_agent_rules=visible_agent_rules,
            policy=policy,
        )
    )

    line_limits = _agent_rules_line_limits(policy)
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
            f'{rel_path}: agent rule {category} document has {actual_lines} lines; '
            f'max is {line_limit}. Split protocol detail, compact prose, or move facts to the '
            'owning SSOT'
        )
    return issues


# ============================================================================
# Private Helpers
# ============================================================================


def _agent_rules_taxonomy_memberships(policy: RuntimeNamespace) -> dict[str, tuple[str, ...]]:
    memberships: dict[str, list[str]] = {}

    def add(category: str, rel_paths: Sequence[str]) -> None:
        for rel_path in rel_paths:
            memberships.setdefault(rel_path, []).append(category)

    add('entrypoint', tuple(policy.AGENT_RULES_ENTRYPOINT_PATHS))
    add('protocol', tuple(policy.AGENT_RULES_PROTOCOL_PATHS))
    add('directive', tuple(policy.AGENT_RULES_DIRECTIVE_PATHS))
    return {rel_path: tuple(categories) for rel_path, categories in memberships.items()}


def _agent_rule_paths(visible_paths: Sequence[str]) -> tuple[str, ...]:
    return tuple(
        rel_path
        for rel_path in visible_paths
        if rel_path.startswith('rules/agents/') and rel_path.endswith('.md')
    )


def _line_count(text: str) -> int:
    return len(text.splitlines())


def _agent_rules_line_limits(policy: RuntimeNamespace) -> dict[str, int]:
    return {
        'entrypoint': int(policy.AGENT_RULES_MAX_ENTRYPOINT_LINES),
        'protocol': int(policy.AGENT_RULES_MAX_PROTOCOL_LINES),
        'directive': int(policy.AGENT_RULES_MAX_DIRECTIVE_LINES),
    }


def _collect_agent_rules_physical_taxonomy_issues(
    *,
    visible_agent_rules: set[str],
    policy: RuntimeNamespace,
) -> list[str]:
    issues: list[str] = []
    category_prefixes = {
        'protocol': (
            tuple(policy.AGENT_RULES_PROTOCOL_PATHS),
            'rules/agents/protocol/',
        ),
        'directive': (
            tuple(policy.AGENT_RULES_DIRECTIVE_PATHS),
            'rules/agents/directives/',
        ),
    }
    for category, (rel_paths, required_prefix) in category_prefixes.items():
        for rel_path in rel_paths:
            if rel_path.startswith(required_prefix):
                continue
            issues.append(
                f'{rel_path}: agent rule {category} document must live under '
                f'{required_prefix} to mirror agent_rules_taxonomy physical categories'
            )

    entrypoints = set(policy.AGENT_RULES_ENTRYPOINT_PATHS)
    support_prefixes = ('rules/agents/protocol/', 'rules/agents/directives/')
    for rel_path in sorted(visible_agent_rules):
        if rel_path in entrypoints or rel_path.startswith(support_prefixes):
            continue
        issues.append(
            f'{rel_path}: support agent rule documents must live under rules/agents/protocol/ '
            'or rules/agents/directives/; keep only declared entrypoints directly under '
            'rules/agents/'
        )
    return issues
