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

from di_effect_tooling.cli.check_reporting import emit_check_success
from di_effect_tooling.cli.output import emit_report
from di_effect_tooling.cli.presentation import render_report_payload
from di_effect_tooling.cli.presentation import section_payload
from scripts.checks import check_no_shims_or_deprecated as check_no_shims
from scripts.maintenance import audit_process_lifecycle as audit_process
from scripts.maintenance import build_repo_graph_index as graph_index
from scripts.maintenance import refactor_profile_signals
from scripts.maintenance import skill_opportunity_runtime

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
FULL_SCOPE_DEFAULTS: Tuple[Tuple[str, bool], ...] = (
    ('scripts.maintenance.build_repo_graph_index._DEFAULTS.include_tests', True),
    ('scripts.maintenance.audit_process_lifecycle._DEFAULTS.include_tests', True),
    ('scripts.checks.check_no_shims_or_deprecated._DEFAULTS.include_tests', True),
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
        else refactor_profile_signals.PYTHON_PROFILE_PREFIXES
    )
    skill_scope = _normalize_prefixes(
        skill_rule_prefixes
        if skill_rule_prefixes is not None
        else _extract_skill_rule_prefixes(skill_opportunity_runtime.PATH_DOMAIN_RULES)
    )
    issues: List[str] = []
    for required in REQUIRED_SURFACES:
        if not _covers_required_surface(prefixes=refactor_scope, required=required):
            issues.append(
                'refactor_profile_signals.PYTHON_PROFILE_PREFIXES missing `{0}`'.format(
                    required
                )
            )
        if not _covers_required_surface(prefixes=skill_scope, required=required):
            issues.append(
                'skill_opportunity_runtime.PATH_DOMAIN_RULES missing `{0}`'.format(required)
            )
    include_tests_defaults = (
        (
            'scripts.maintenance.build_repo_graph_index._DEFAULTS.include_tests',
            bool(getattr(graph_index._DEFAULTS, 'include_tests', False)),  # noqa: SLF001
        ),
        (
            'scripts.maintenance.audit_process_lifecycle._DEFAULTS.include_tests',
            bool(getattr(audit_process._DEFAULTS, 'include_tests', False)),  # noqa: SLF001
        ),
        (
            'scripts.checks.check_no_shims_or_deprecated._DEFAULTS.include_tests',
            bool(getattr(check_no_shims._DEFAULTS, 'include_tests', False)),  # noqa: SLF001
        ),
    )
    expected_map = dict(FULL_SCOPE_DEFAULTS)
    for key, value in include_tests_defaults:
        expected = bool(expected_map.get(key, True))
        if value is not expected:
            issues.append('{0} must be {1} for full framework scope'.format(key, expected))
    return issues


def _format_scope_snapshot() -> Dict[str, object]:
    """Return normalized current scope snapshots for diagnostics output."""
    return {
        'refactor_prefixes': list(
            _normalize_prefixes(refactor_profile_signals.PYTHON_PROFILE_PREFIXES)
        ),
        'skill_rule_prefixes': list(
            _extract_skill_rule_prefixes(skill_opportunity_runtime.PATH_DOMAIN_RULES)
        ),
        'include_tests_defaults': {
            'build_repo_graph_index': bool(getattr(graph_index._DEFAULTS, 'include_tests', False)),  # noqa: SLF001
            'audit_process_lifecycle': bool(
                getattr(audit_process._DEFAULTS, 'include_tests', False)  # noqa: SLF001
            ),
            'check_no_shims_or_deprecated': bool(
                getattr(check_no_shims._DEFAULTS, 'include_tests', False)  # noqa: SLF001
            ),
        },
    }


def _render_failure_report(issues: Sequence[str], snapshot: Dict[str, object]) -> str:
    """Render one human-facing discovery-scope failure report."""
    return render_report_payload(
        'Opportunity Discovery Scope',
        _failure_report_sections(issues, snapshot),
    )


def _failure_report_sections(issues: Sequence[str], snapshot: Dict[str, object]) -> List[dict]:
    """Return structured opportunity-discovery failure-report sections."""
    sections = [
        section_payload(
            'Summary',
            rows=[
                ('Status', 'failed'),
                ('Issues', len(issues)),
                ('Required surfaces', len(REQUIRED_SURFACES)),
            ],
        ),
        section_payload('Issues', bullets=list(issues)),
    ]
    refactor_prefixes = tuple(str(item) for item in snapshot.get('refactor_prefixes', ()) or ())
    if refactor_prefixes:
        sections.append(section_payload('Refactor Prefixes', bullets=refactor_prefixes))
    skill_rule_prefixes = tuple(str(item) for item in snapshot.get('skill_rule_prefixes', ()) or ())
    if skill_rule_prefixes:
        sections.append(section_payload('Skill Rule Prefixes', bullets=skill_rule_prefixes))
    defaults = snapshot.get('include_tests_defaults')
    if isinstance(defaults, dict):
        rows = []
        for key in sorted(defaults):
            rows.append((str(key), bool(defaults.get(key))))
        sections.append(section_payload('include_tests Defaults', rows=rows))
    return sections


# ============================================================================
# Main
# ============================================================================


def main() -> int:
    """CLI entrypoint."""
    issues = _collect_issues()
    if issues:
        snapshot = _format_scope_snapshot()
        report_sections = _failure_report_sections(issues, snapshot)
        emit_report(
            render_report_payload('Opportunity Discovery Scope', report_sections),
            level='error',
            report_type='opportunity_discovery_scope',
            report_title='Opportunity Discovery Scope',
            report_sections=report_sections,
        )
        return 1
    emit_check_success('Opportunity discovery scope')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
