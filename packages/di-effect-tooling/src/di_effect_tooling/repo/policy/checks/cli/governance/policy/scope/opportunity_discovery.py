"""Check opportunity discovery scope coverage across framework surfaces.

Exit codes:
  0: ok
  1: violations found
"""

# ruff: noqa: I001

# ============================================================================
# Imports
# ============================================================================

from inspect import signature
from pathlib import Path
from collections.abc import Iterable
from collections.abc import Mapping
from collections.abc import Sequence
from di_effect_stdlib.config.loaders.formats.toml import load_toml_mapping
from di_effect_tooling.cli.reporting.checks.report import emit_structured_check_outcome
from di_effect_tooling.cli.reporting.presentation import section_payload
import di_effect_tooling.repo.policy.checks.cli.governance.policy.boundaries.residue as residue_boundary_check
from di_effect_tooling.repo.autonomy.runtime.lifecycle_audit import (
    DEFAULT_INCLUDE_TESTS as AUDIT_PROCESS_LIFECYCLE_DEFAULT_INCLUDE_TESTS,
)
from di_effect_tooling.repo.runtime.paths.root import repo_root
from di_effect_tooling.runtime.shape import mapping_or_empty
from di_effect_tooling.runtime.shape import string_sequence

# ============================================================================
# Types and Constants
# ============================================================================

REQUIRED_SURFACES: tuple[str, ...] = (
    'packages/',
    'tools/',
    'examples/',
    'tests/',
)
_SKILL_ACTIVATION_CONTRACTS = (
    Path('.config') / 'tooling' / 'repo' / 'skill_activation_contracts.toml'
)
FULL_SCOPE_DEFAULTS: tuple[tuple[str, bool], ...] = (
    (
        'di_effect_tooling.repo.autonomy.runtime.lifecycle_audit.DEFAULT_INCLUDE_TESTS',
        True,
    ),
    (
        'di_effect_tooling.repo.policy.checks.cli.governance.policy.boundaries.residue.run_command.include_tests',
        True,
    ),
)

# ============================================================================
# Private Helpers
# ============================================================================


def _normalize_prefixes(prefixes: Iterable[object]) -> tuple[str, ...]:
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


def _prefix_from_glob(value: object) -> str:
    token = str(value or '').replace('\\', '/').strip()
    if not token:
        return ''
    wildcard_index = len(token)
    for marker in ('*', '[', '?'):
        index = token.find(marker)
        if index >= 0:
            wildcard_index = min(wildcard_index, index)
    token = token[:wildcard_index].rstrip('/')
    if '/' in token:
        token = token[: token.rfind('/') + 1].rstrip('/')
    stripped = token.strip('/')
    if not stripped:
        return ''
    return stripped + '/'


def _load_skill_activation_contract(root: Path) -> Mapping[str, object]:
    return load_toml_mapping(root / _SKILL_ACTIVATION_CONTRACTS, encoding='utf-8')


def _coverage_required_prefixes(payload: Mapping[str, object]) -> tuple[str, ...]:
    coverage = mapping_or_empty(payload.get('coverage'))
    if not coverage:
        return ()
    roots = coverage.get('required_roots')
    if not isinstance(roots, list):
        return ()
    return _normalize_prefixes(str(item).strip().strip('/') + '/' for item in roots)


def _skill_path_prefixes(payload: Mapping[str, object]) -> tuple[str, ...]:
    rows = payload.get('skill')
    if not isinstance(rows, list):
        return ()
    prefixes: list[str] = []
    for row in rows:
        if not isinstance(row, Mapping):
            continue
        row_mapping = mapping_or_empty(row)
        path_globs = row_mapping.get('path_globs')
        if not isinstance(path_globs, list):
            continue
        for path_glob in path_globs:
            prefix = _prefix_from_glob(path_glob)
            if prefix:
                prefixes.append(prefix)
    return _normalize_prefixes(prefixes)


def _covers_required_surface(*, prefixes: Sequence[str], required: str) -> bool:
    return any(prefix.startswith(required) or required.startswith(prefix) for prefix in prefixes)


def _residue_boundary_include_tests_default() -> bool:
    callback = getattr(residue_boundary_check, 'run_command', residue_boundary_check.run)
    parameter = signature(callback).parameters.get('include_tests')
    if parameter is None:
        return False
    option = parameter.default
    return bool(getattr(option, 'default', option))


def _collect_issues(
    *,
    coverage_prefixes: Sequence[str] | None = None,
    skill_path_prefixes: Sequence[str] | None = None,
    root: Path | None = None,
) -> list[str]:
    payload = None
    if coverage_prefixes is None or skill_path_prefixes is None:
        payload = _load_skill_activation_contract(root or repo_root())
    payload_mapping = mapping_or_empty(payload)
    coverage_scope = _normalize_prefixes(
        coverage_prefixes
        if coverage_prefixes is not None
        else _coverage_required_prefixes(payload_mapping)
    )
    skill_scope = _normalize_prefixes(
        skill_path_prefixes
        if skill_path_prefixes is not None
        else _skill_path_prefixes(payload_mapping)
    )
    issues: list[str] = []
    for required in REQUIRED_SURFACES:
        if not _covers_required_surface(prefixes=coverage_scope, required=required):
            issues.append(f'skill_activation.coverage.required_roots missing `{required}`')
        if not _covers_required_surface(prefixes=skill_scope, required=required):
            issues.append(f'skill_activation.path_globs missing `{required}`')
    include_tests_defaults = (
        (
            'di_effect_tooling.repo.autonomy.runtime.lifecycle_audit.DEFAULT_INCLUDE_TESTS',
            bool(AUDIT_PROCESS_LIFECYCLE_DEFAULT_INCLUDE_TESTS),
        ),
        (
            'di_effect_tooling.repo.policy.checks.cli.governance.policy.boundaries.residue.run_command.include_tests',
            _residue_boundary_include_tests_default(),
        ),
    )
    expected_map = dict(FULL_SCOPE_DEFAULTS)
    for key, value in include_tests_defaults:
        expected = bool(expected_map.get(key, True))
        if value is not expected:
            issues.append(f'{key} must be {expected} for full framework scope')
    return issues


def _format_scope_snapshot(root: Path | None = None) -> dict[str, object]:
    payload = _load_skill_activation_contract(root or repo_root())
    return {
        'coverage_prefixes': list(_coverage_required_prefixes(payload)),
        'skill_path_prefixes': list(_skill_path_prefixes(payload)),
        'include_tests_defaults': {
            'audit_process_lifecycle': bool(AUDIT_PROCESS_LIFECYCLE_DEFAULT_INCLUDE_TESTS),
            'check_residue_boundary': _residue_boundary_include_tests_default(),
        },
    }


def _failure_report_sections(issues: Sequence[str], snapshot: dict[str, object]) -> list[dict]:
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
    coverage_prefixes = tuple(string_sequence(snapshot.get('coverage_prefixes')))
    if coverage_prefixes:
        sections.append(section_payload('Coverage Prefixes', bullets=coverage_prefixes))
    skill_path_prefixes = tuple(string_sequence(snapshot.get('skill_path_prefixes')))
    if skill_path_prefixes:
        sections.append(section_payload('Skill Path Prefixes', bullets=skill_path_prefixes))
    defaults = mapping_or_empty(snapshot.get('include_tests_defaults'))
    if defaults:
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
    return emit_structured_check_outcome(
        'Opportunity discovery scope',
        failed=bool(issues),
        sections=(_failure_report_sections(issues, _format_scope_snapshot()) if issues else ()),
        report_type='opportunity_discovery_scope',
        failure_title='Opportunity Discovery Scope',
    )
