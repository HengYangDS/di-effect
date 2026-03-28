"""Tests for scripts.checks.check_spec_deltas."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import List
from typing import Tuple

import di_effect_tooling.cli.check_reporting as reporting_module
from di_effect_tooling.repo.openspec_change_aggregate import OpenSpecChangeAggregate
from di_effect_tooling.repo.openspec_change_contract import OpenSpecChangeContract
from di_effect_tooling.repo.openspec_change_findings import OPENSPEC_CHANGE_FINDING_ERROR
from di_effect_tooling.repo.openspec_change_findings import OPENSPEC_CHANGE_FINDING_TASKS
from di_effect_tooling.repo.openspec_change_findings import OpenSpecChangeFinding
from di_effect_tooling.repo.openspec_change_routing import ChangeRoutingEntry
from di_effect_tooling.repo.openspec_change_routing_surface import OpenSpecChangeRoutingSurface
from di_effect_tooling.repo.openspec_change_surface import ChangedRepoSurface
from di_effect_tooling.repo.openspec_change_surface_aggregate import OpenSpecChangeSurfaceAggregate
from di_effect_tooling.repo.openspec_changed_change_aggregate import OpenSpecChangedChangeAggregate
from di_effect_tooling.repo.openspec_changed_routing_surface_aggregate import (
    OpenSpecChangedRoutingSurfaceAggregate,
)
from di_effect_tooling.repo.openspec_changed_spec_aggregate import OpenSpecChangedSpecAggregate
from di_effect_tooling.repo.openspec_changed_surface_aggregate import (
    OpenSpecChangedSurfaceAggregate,
)
from di_effect_tooling.repo.openspec_proposal_contract import ProposalCapabilityContract
from di_effect_tooling.repo.openspec_proposal_contract import empty_proposal_capability_sections
from di_effect_tooling.repo.openspec_proposal_metadata import MODIFIED_CAPABILITIES_SECTION
from di_effect_tooling.repo.openspec_proposal_metadata import NEW_CAPABILITIES_SECTION
from di_effect_tooling.repo.openspec_routing_findings import OpenSpecRoutingFinding
from di_effect_tooling.repo.openspec_spec_findings import OPENSPEC_SPEC_FINDING_ERROR
from di_effect_tooling.repo.openspec_spec_findings import OPENSPEC_SPEC_FINDING_LAYOUT
from di_effect_tooling.repo.openspec_spec_findings import OpenSpecSpecFinding
from di_effect_tooling.repo.openspec_spec_path_audit import OpenSpecSpecPathAudit
from di_effect_tooling.repo.openspec_tasks_status import OpenSpecTasksStatus
from scripts.checks import check_spec_deltas as module

# ============================================================================
# Helpers
# ============================================================================


def _aggregate(
    *,
    normalized_paths: Tuple[str, ...] = (),
    spec_touched: bool,
    code_touched: bool,
    issues: Tuple[str, ...] = (),
) -> OpenSpecChangedSurfaceAggregate:
    return _surface_aggregate(
        normalized_paths=normalized_paths,
        spec_touched=spec_touched,
        code_touched=code_touched,
        changed_spec_aggregate=OpenSpecChangedSpecAggregate(
            spec_path_audits=tuple(
                OpenSpecSpecPathAudit(
                    relative_path=issue.split(': ', 1)[0] if ': ' in issue else 'compat/path.md',
                    findings=(
                        OpenSpecSpecFinding(
                            relative_path=(
                                issue.split(': ', 1)[0] if ': ' in issue else 'compat/path.md'
                            ),
                            severity=OPENSPEC_SPEC_FINDING_ERROR,
                            category=OPENSPEC_SPEC_FINDING_LAYOUT,
                            code='compat_issue_{0}'.format(index),
                            message=issue.split(': ', 1)[1] if ': ' in issue else issue,
                        ),
                    ),
                )
                for index, issue in enumerate(issues)
            )
        ),
    )


def _patch_common(monkeypatch, tmp_path: Path, captured: List[str], changed_files) -> None:
    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)
    monkeypatch.setattr(module, 'git_changed_files', lambda *_a, **_kw: changed_files)
    monkeypatch.setattr(module, 'emit_line', captured.append)
    monkeypatch.setattr(reporting_module, 'emit_line', captured.append)


def _surface_aggregate(
    *,
    normalized_paths: Tuple[str, ...],
    spec_touched: bool,
    code_touched: bool,
    changed_change_aggregate=None,
    routing_surface_aggregate=None,
    changed_spec_aggregate=None,
) -> OpenSpecChangedSurfaceAggregate:
    if changed_change_aggregate is None:
        changed_change_aggregate = OpenSpecChangedChangeAggregate()
    if routing_surface_aggregate is None:
        routing_surface_aggregate = OpenSpecChangedRoutingSurfaceAggregate()
    if changed_spec_aggregate is None:
        changed_spec_aggregate = OpenSpecChangedSpecAggregate()
    return OpenSpecChangedSurfaceAggregate(
        surface=ChangedRepoSurface(
            normalized_paths=normalized_paths,
            spec_touched=spec_touched,
            code_touched=code_touched,
            active_change_dirs=(),
        ),
        changed_change_aggregate=changed_change_aggregate,
        routing_surface_aggregate=routing_surface_aggregate,
        changed_spec_aggregate=changed_spec_aggregate,
    )


def _routing_surface_aggregate(
    *,
    entries: Tuple[ChangeRoutingEntry, ...] = (),
    governance_findings: Tuple[OpenSpecRoutingFinding, ...] = (),
    findings: Tuple[OpenSpecRoutingFinding, ...] = (),
) -> OpenSpecChangedRoutingSurfaceAggregate:
    return OpenSpecChangedRoutingSurfaceAggregate(
        routing_surfaces=(
            OpenSpecChangeRoutingSurface(
                entries=entries,
                governance_findings=governance_findings,
                findings=findings,
            ),
        )
        if entries or governance_findings or findings
        else ()
    )


def _changed_change_aggregate(
    *,
    relative_folder: str,
    findings: Tuple[OpenSpecChangeFinding, ...],
) -> OpenSpecChangedChangeAggregate:
    folder = Path(*relative_folder.split('/'))
    contract = OpenSpecChangeContract(
        folder=folder,
        proposal_contract=ProposalCapabilityContract(
            exists=True,
            sections=empty_proposal_capability_sections(),
            section_capabilities={
                NEW_CAPABILITIES_SECTION: (),
                MODIFIED_CAPABILITIES_SECTION: (),
            },
        ),
        tasks_status=OpenSpecTasksStatus(exists=True),
        existing_artifacts={
            '.openspec.yaml': True,
            'proposal.md': True,
            'tasks.md': True,
        },
    )
    return OpenSpecChangedChangeAggregate(
        change_aggregates=(
            OpenSpecChangeAggregate(
                surface_aggregate=OpenSpecChangeSurfaceAggregate(
                    contract=contract,
                    findings=findings,
                ),
            ),
        )
    )


# ============================================================================
# Tests
# ============================================================================


def test_main_returns_zero_when_no_changed_files(monkeypatch, tmp_path: Path) -> None:
    captured: List[str] = []
    _patch_common(monkeypatch, tmp_path, captured, [])

    assert module.main() == 0
    assert captured == ['Spec delta skipped: no changed files.']


def test_main_returns_zero_when_no_code_changes(monkeypatch, tmp_path: Path) -> None:
    captured: List[str] = []
    _patch_common(monkeypatch, tmp_path, captured, ['openspec/specs/change-lifecycle/spec.md'])
    monkeypatch.setattr(
        module,
        'read_openspec_changed_surface_aggregate',
        lambda *_a, **_kw: _aggregate(
            normalized_paths=('openspec/specs/change-lifecycle/spec.md',),
            spec_touched=True,
            code_touched=False,
        ),
    )

    assert module.main() == 0
    assert captured == ['Spec delta skipped: no code changes.']


def test_main_passes_when_spec_delta_audit_has_no_issues(monkeypatch, tmp_path: Path) -> None:
    captured: List[str] = []
    _patch_common(monkeypatch, tmp_path, captured, ['packages/demo.py'])
    monkeypatch.setattr(
        module,
        'read_openspec_changed_surface_aggregate',
        lambda *_a, **_kw: _aggregate(
            normalized_paths=('packages/demo.py', 'openspec/changes/add-feature/proposal.md'),
            spec_touched=True,
            code_touched=True,
        ),
    )

    assert module.main() == 0
    assert captured == ['Spec delta detected.']


def test_main_fails_when_spec_delta_audit_reports_issues(monkeypatch, tmp_path: Path) -> None:
    captured: List[str] = []
    _patch_common(monkeypatch, tmp_path, captured, ['packages/demo.py'])
    monkeypatch.setattr(
        module,
        'read_openspec_changed_surface_aggregate',
        lambda *_a, **_kw: _aggregate(
            normalized_paths=('packages/demo.py', 'openspec/changes/add-feature/proposal.md'),
            spec_touched=True,
            code_touched=True,
            issues=(
                'openspec/changes/add-feature: missing required proposal.md',
                'openspec/specs/change-lifecycle/spec.md: missing required ## Purpose section.',
            ),
        ),
    )

    assert module.main() == 1
    assert captured == [
        'OpenSpec validation failed.',
        '- openspec/changes/add-feature: missing required proposal.md',
        '- openspec/specs/change-lifecycle/spec.md: missing required ## Purpose section.',
    ]


def test_main_fails_when_spec_delta_audit_reports_change_issues(
    monkeypatch, tmp_path: Path
) -> None:
    captured: List[str] = []
    _patch_common(monkeypatch, tmp_path, captured, ['packages/demo.py'])
    monkeypatch.setattr(
        module,
        'read_openspec_changed_surface_aggregate',
        lambda *_a, **_kw: _surface_aggregate(
            normalized_paths=('packages/demo.py', 'openspec/changes/add-feature/tasks.md'),
            spec_touched=True,
            code_touched=True,
            changed_change_aggregate=_changed_change_aggregate(
                relative_folder='openspec/changes/add-feature',
                findings=(
                    OpenSpecChangeFinding(
                        relative_folder='openspec/changes/add-feature',
                        severity=OPENSPEC_CHANGE_FINDING_ERROR,
                        category=OPENSPEC_CHANGE_FINDING_TASKS,
                        code='archive_completed_change',
                        message='archive the change with `openspec archive add-feature`',
                    ),
                ),
            ),
        ),
    )

    assert module.main() == 1
    assert captured == [
        'OpenSpec validation failed.',
        '- openspec/changes/add-feature: archive the change with `openspec archive add-feature`',
    ]


def test_main_emits_supplemental_routing_diagnostics_on_failure(
    monkeypatch, tmp_path: Path
) -> None:
    captured: List[str] = []
    _patch_common(monkeypatch, tmp_path, captured, ['packages/demo.py'])
    monkeypatch.setattr(
        module,
        'read_openspec_changed_surface_aggregate',
        lambda *_a, **_kw: _surface_aggregate(
            normalized_paths=(
                'packages/demo.py',
                'openspec/changes/alias-change/specs/legacy-validation/spec.md',
            ),
            spec_touched=True,
            code_touched=True,
            changed_change_aggregate=_changed_change_aggregate(
                relative_folder='openspec/changes/alias-change',
                findings=(
                    OpenSpecChangeFinding(
                        relative_folder='openspec/changes/alias-change',
                        severity=OPENSPEC_CHANGE_FINDING_ERROR,
                        category='proposal',
                        code='modified_capability_uses_alias',
                        message=(
                            'proposal modifies live capability `openspec-validation` through alias '
                            '`legacy-validation`; route active changes directly by live capability name'
                        ),
                    ),
                ),
            ),
            routing_surface_aggregate=_routing_surface_aggregate(
                entries=(
                    ChangeRoutingEntry(
                        change_name='alias-change',
                        state='active',
                        section='Modified Capabilities',
                        capability='legacy-validation',
                        normalized_capability='openspec-validation',
                        primary_invariant='demo proof behavior',
                        change='demo requirement update',
                        reason=None,
                        via=None,
                        dynamic_facets={},
                        facet_issues=(),
                        proposal_path='openspec/changes/alias-change/proposal.md',
                        route_resolution='alias',
                        route_resolution_reason=None,
                        route_resolution_candidates=(),
                        historical_facet_normalized=False,
                        legacy_via_normalized=False,
                        alias_normalized=True,
                        historical_rule_normalized=False,
                    ),
                ),
                governance_findings=(
                    OpenSpecRoutingFinding(
                        proposal_path='openspec/changes/alias-change/proposal.md',
                        change_name='alias-change',
                        state='active',
                        capability='legacy-validation',
                        normalized_capability='openspec-validation',
                        severity='error',
                        category='governance',
                        code='modified_capability_uses_alias',
                        message=(
                            'proposal modifies live capability `openspec-validation` through alias '
                            '`legacy-validation`; route active changes directly by live capability name'
                        ),
                    ),
                ),
                findings=(
                    OpenSpecRoutingFinding(
                        proposal_path='openspec/changes/alias-change/proposal.md',
                        change_name='alias-change',
                        state='active',
                        capability='legacy-validation',
                        normalized_capability='openspec-validation',
                        severity='warning',
                        category='normalization',
                        code='alias_normalized',
                        message=(
                            'capability `legacy-validation` normalizes to live capability '
                            '`openspec-validation` through declared alias'
                        ),
                    ),
                ),
            ),
        ),
    )

    assert module.main() == 1
    assert captured == [
        'OpenSpec validation failed.',
        (
            '- openspec/changes/alias-change: proposal modifies live capability '
            '`openspec-validation` through alias `legacy-validation`; route active changes '
            'directly by live capability name'
        ),
        'Supplemental OpenSpec routing governance diagnostics (non-gating):',
        (
            '- openspec/changes/alias-change/proposal.md: proposal modifies live capability '
            '`openspec-validation` through alias `legacy-validation`; route active changes '
            'directly by live capability name'
        ),
        'Supplemental OpenSpec routing diagnostics (non-gating):',
        (
            '- openspec/changes/alias-change/proposal.md: capability `legacy-validation` '
            'normalizes to live capability `openspec-validation` through declared alias'
        ),
    ]


def test_main_requires_spec_delta_for_code_changes(monkeypatch, tmp_path: Path) -> None:
    captured: List[str] = []
    _patch_common(monkeypatch, tmp_path, captured, ['packages/demo.py'])
    monkeypatch.setattr(
        module,
        'read_openspec_changed_surface_aggregate',
        lambda *_a, **_kw: _aggregate(
            normalized_paths=('packages/demo.py',),
            spec_touched=False,
            code_touched=True,
        ),
    )

    assert module.main() == 1
    assert captured == [
        'Spec delta required for code changes.',
        (
            'Create a change folder under openspec/changes/<slug>/ with proposal.md, tasks.md, '
            'and a delta spec under specs/<capability>/spec.md, or update a live capability spec at '
            'openspec/specs/<capability>/spec.md.'
        ),
    ]
