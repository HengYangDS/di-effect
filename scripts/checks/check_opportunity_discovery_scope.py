#!/usr/bin/env python
"""Check opportunity discovery scope coverage across framework surfaces.

Exit codes:
  0: ok
  1: violations found
"""

# ============================================================================
# Imports
# ============================================================================

from typing import Dict
from typing import Iterable
from typing import List
from typing import Optional
from typing import Sequence
from typing import Tuple

from di_effect_tooling.cli.output import emit_line
from scripts.maintenance import discover_refactor_opportunities as discover_refactor
from scripts.maintenance import discover_skill_opportunities as discover_skill

# ============================================================================
# Config
# ============================================================================

REQUIRED_SURFACES: Tuple[str, ...] = (
    'packages/',
    'scripts/',
    'tools/',
    'examples/',
    'tests/',
)

# ============================================================================
# Helpers
# ============================================================================


def _normalize_prefixes(prefixes: Iterable[object]) -> Tuple[str, ...]:
    """Normalize slash prefixes and deduplicate deterministically."""
    normalized = []
    seen = set()
    for raw in prefixes:
        value = str(raw).replace('\\', '/').strip()
        if not value:
            continue
        if value in seen:
            continue
        seen.add(value)
        normalized.append(value)
    return tuple(normalized)


def _extract_skill_rule_prefixes(
    rules: Sequence[Tuple[Sequence[str], str]],
) -> Tuple[str, ...]:
    """Extract flattened prefix set from PATH_DOMAIN_RULES."""
    prefixes: List[str] = []
    for item in rules:
        if not isinstance(item, tuple) or len(item) != 2:
            continue
        rule_prefixes = item[0]
        if not isinstance(rule_prefixes, tuple):
            continue
        for prefix in rule_prefixes:
            prefixes.append(str(prefix))
    return _normalize_prefixes(prefixes)


def _covers_required_surface(*, prefixes: Sequence[str], required: str) -> bool:
    """Return True when required surface is represented by at least one prefix."""
    return any(prefix.startswith(required) or required.startswith(prefix) for prefix in prefixes)


def _collect_issues(
    *,
    refactor_prefixes: Optional[Sequence[str]] = None,
    skill_rule_prefixes: Optional[Sequence[str]] = None,
) -> List[str]:
    """Collect scope-coverage issues for discovery scripts."""
    refactor_scope = _normalize_prefixes(
        refactor_prefixes
        if refactor_prefixes is not None
        else discover_refactor.PYTHON_PROFILE_PREFIXES
    )
    skill_scope = _normalize_prefixes(
        skill_rule_prefixes
        if skill_rule_prefixes is not None
        else _extract_skill_rule_prefixes(discover_skill.PATH_DOMAIN_RULES)
    )
    issues: List[str] = []
    for required in REQUIRED_SURFACES:
        if not _covers_required_surface(prefixes=refactor_scope, required=required):
            issues.append(
                'discover_refactor_opportunities.PYTHON_PROFILE_PREFIXES missing `{0}`'.format(
                    required
                )
            )
        if not _covers_required_surface(prefixes=skill_scope, required=required):
            issues.append(
                'discover_skill_opportunities.PATH_DOMAIN_RULES missing `{0}`'.format(required)
            )
    return issues


def _format_scope_snapshot() -> Dict[str, List[str]]:
    """Return normalized current scope snapshots for diagnostics output."""
    return {
        'refactor_prefixes': list(_normalize_prefixes(discover_refactor.PYTHON_PROFILE_PREFIXES)),
        'skill_rule_prefixes': list(_extract_skill_rule_prefixes(discover_skill.PATH_DOMAIN_RULES)),
    }


# ============================================================================
# Main
# ============================================================================


def main() -> int:
    """CLI entrypoint."""
    issues = _collect_issues()
    if issues:
        emit_line('Opportunity discovery scope check failed:')
        for issue in issues:
            emit_line('- {0}'.format(issue))
        snapshot = _format_scope_snapshot()
        emit_line('Current refactor prefixes: {0}'.format(', '.join(snapshot['refactor_prefixes'])))
        emit_line(
            'Current skill rule prefixes: {0}'.format(', '.join(snapshot['skill_rule_prefixes']))
        )
        return 1
    emit_line('Opportunity discovery scope check passed.')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
