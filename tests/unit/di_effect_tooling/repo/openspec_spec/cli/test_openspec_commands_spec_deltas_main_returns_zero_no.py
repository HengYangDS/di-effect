"""Tests for package-owned OpenSpec command-plane CLIs."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import List

import pytest

import di_effect_tooling.repo.openspec_spec.cli.checks.spec_deltas as spec_deltas_module
from di_effect_tooling.repo.openspec_change.model.findings import OPENSPEC_CHANGE_FINDING_ERROR
from di_effect_tooling.repo.openspec_change.model.findings import OPENSPEC_CHANGE_FINDING_TASKS
from di_effect_tooling.repo.openspec_change.model.findings import OpenSpecChangeFinding
from di_effect_tooling.repo.openspec_change.routing.entries.model import ChangeRoutingEntry
from di_effect_tooling.repo.openspec_change.routing.findings.model import OpenSpecRoutingFinding
from tests._githooks import PRE_COMMIT_ENTRYPOINT_TEXT
from tests.unit.di_effect_tooling.repo.openspec_spec.cli.openspec_command_support import _aggregate
from tests.unit.di_effect_tooling.repo.openspec_spec.cli.openspec_command_support import (
    _changed_change_aggregate,
)
from tests.unit.di_effect_tooling.repo.openspec_spec.cli.openspec_command_support import (
    _disable_reexec,
)
from tests.unit.di_effect_tooling.repo.openspec_spec.cli.openspec_command_support import (
    _patch_spec_deltas_common,
)
from tests.unit.di_effect_tooling.repo.openspec_spec.cli.openspec_command_support import (
    _routing_surface_aggregate,
)
from tests.unit.di_effect_tooling.repo.openspec_spec.cli.openspec_command_support import (
    _surface_aggregate,
)

# ============================================================================
# Tests
# ============================================================================


def test_spec_deltas_main_returns_zero_when_no_code_changes(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    captured: List[str] = []
    _patch_spec_deltas_common(
        monkeypatch, tmp_path, captured, ['openspec/specs/change-lifecycle/spec.md']
    )
    monkeypatch.setattr(
        spec_deltas_module,
        'read_openspec_changed_surface_aggregate',
        lambda *_a, **_kw: _aggregate(
            normalized_paths=('openspec/specs/change-lifecycle/spec.md',),
            spec_touched=True,
            code_touched=False,
        ),
    )

    assert spec_deltas_module.main([]) == 0
    assert captured == ['Spec delta skipped: no code changes.']


def test_spec_deltas_main_passes_when_spec_delta_audit_has_no_issues(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    captured: List[str] = []
    _patch_spec_deltas_common(monkeypatch, tmp_path, captured, ['packages/demo.py'])
    monkeypatch.setattr(
        spec_deltas_module,
        'read_openspec_changed_surface_aggregate',
        lambda *_a, **_kw: _aggregate(
            normalized_paths=('packages/demo.py', 'openspec/changes/add-feature/proposal.md'),
            spec_touched=True,
            code_touched=True,
        ),
    )

    assert spec_deltas_module.main([]) == 0
    assert captured == ['Spec delta passed: spec changes cover code changes.']


def test_spec_deltas_main_fails_when_spec_delta_audit_reports_issues(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    captured: List[str] = []
    reports = []
    _patch_spec_deltas_common(monkeypatch, tmp_path, captured, ['packages/demo.py'])
    surface_aggregate = _aggregate(
        normalized_paths=('packages/demo.py', 'openspec/changes/add-feature/proposal.md'),
        spec_touched=True,
        code_touched=True,
        issues=(
            'openspec/changes/add-feature: missing required proposal.md',
            'openspec/specs/change-lifecycle/spec.md: missing required ## Purpose section.',
        ),
    )
    monkeypatch.setattr(
        spec_deltas_module,
        'read_openspec_changed_surface_aggregate',
        lambda *_a, **_kw: surface_aggregate,
    )
    monkeypatch.setattr(
        spec_deltas_module, 'emit_report', lambda report, **kwargs: reports.append((report, kwargs))
    )

    assert spec_deltas_module.main([]) == 1
    assert reports == [
        (
            spec_deltas_module._render_validation_failure_report(  # noqa: SLF001
                surface_aggregate,
                spec_deltas_module._gate_issues(surface_aggregate),  # noqa: SLF001
            ),
            {'level': 'error'},
        )
    ]


def test_spec_deltas_main_fails_when_spec_delta_audit_reports_change_issues(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    captured: List[str] = []
    reports = []
    _patch_spec_deltas_common(monkeypatch, tmp_path, captured, ['packages/demo.py'])
    surface_aggregate = _surface_aggregate(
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
    )
    monkeypatch.setattr(
        spec_deltas_module,
        'read_openspec_changed_surface_aggregate',
        lambda *_a, **_kw: surface_aggregate,
    )
    monkeypatch.setattr(
        spec_deltas_module, 'emit_report', lambda report, **kwargs: reports.append((report, kwargs))
    )

    assert spec_deltas_module.main([]) == 1
    assert reports == [
        (
            spec_deltas_module._render_validation_failure_report(  # noqa: SLF001
                surface_aggregate,
                spec_deltas_module._gate_issues(surface_aggregate),  # noqa: SLF001
            ),
            {'level': 'error'},
        )
    ]


def test_spec_deltas_main_emits_supplemental_routing_diagnostics_on_failure(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    captured: List[str] = []
    reports = []
    _patch_spec_deltas_common(monkeypatch, tmp_path, captured, ['packages/demo.py'])
    surface_aggregate = _surface_aggregate(
        normalized_paths=(
            'packages/demo.py',
            'openspec/changes/alias-change/specs/retired-validation/spec.md',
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
                    code='unknown_capability_marked_modified',
                    message='proposal marks unknown capability `retired-validation` as modified',
                ),
            ),
        ),
        routing_surface_aggregate=_routing_surface_aggregate(
            entries=(
                ChangeRoutingEntry(
                    change_name='alias-change',
                    state='active',
                    section='Modified Capabilities',
                    capability='retired-validation',
                    normalized_capability=None,
                    subject='proof-runtime',
                    reuse='extend',
                    primary_invariant='demo proof behavior',
                    change='demo requirement update',
                    reason=None,
                    dynamic_facets={},
                    facet_issues=(),
                    proposal_path='openspec/changes/alias-change/proposal.md',
                    route_resolution='unknown',
                ),
            ),
            governance_findings=(
                OpenSpecRoutingFinding(
                    proposal_path='openspec/changes/alias-change/proposal.md',
                    change_name='alias-change',
                    state='active',
                    capability='retired-validation',
                    normalized_capability='',
                    severity='error',
                    category='governance',
                    code='unknown_capability_marked_modified',
                    message='proposal marks unknown capability `retired-validation` as modified',
                ),
            ),
            findings=(
                OpenSpecRoutingFinding(
                    proposal_path='openspec/changes/alias-change/proposal.md',
                    change_name='alias-change',
                    state='active',
                    capability='retired-validation',
                    normalized_capability='',
                    severity='error',
                    category='resolution',
                    code='unknown_route',
                    message='capability `retired-validation` does not resolve to a live capability',
                ),
            ),
        ),
    )
    monkeypatch.setattr(
        spec_deltas_module,
        'read_openspec_changed_surface_aggregate',
        lambda *_a, **_kw: surface_aggregate,
    )
    monkeypatch.setattr(
        spec_deltas_module, 'emit_report', lambda report, **kwargs: reports.append((report, kwargs))
    )

    assert spec_deltas_module.main([]) == 1
    assert reports == [
        (
            spec_deltas_module._render_validation_failure_report(  # noqa: SLF001
                surface_aggregate,
                spec_deltas_module._gate_issues(surface_aggregate),  # noqa: SLF001
            ),
            {'level': 'error'},
        )
    ]


def test_spec_deltas_main_requires_spec_delta_for_code_changes(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    captured: List[str] = []
    reports = []
    _patch_spec_deltas_common(monkeypatch, tmp_path, captured, ['packages/demo.py'])
    surface_aggregate = _aggregate(
        normalized_paths=('packages/demo.py',),
        spec_touched=False,
        code_touched=True,
    )
    monkeypatch.setattr(
        spec_deltas_module,
        'read_openspec_changed_surface_aggregate',
        lambda *_a, **_kw: surface_aggregate,
    )
    monkeypatch.setattr(
        spec_deltas_module, 'emit_report', lambda report, **kwargs: reports.append((report, kwargs))
    )

    assert spec_deltas_module.main([]) == 1
    assert reports == [
        (
            spec_deltas_module._render_missing_delta_report(surface_aggregate),  # noqa: SLF001
            {'level': 'error'},
        )
    ]


def test_spec_deltas_main_requires_spec_delta_for_githook_code_changes(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    reports = []

    monkeypatch.setattr(spec_deltas_module, 'repo_root', lambda: tmp_path)
    _disable_reexec(monkeypatch, spec_deltas_module)
    monkeypatch.setattr(
        spec_deltas_module, 'git_changed_files', lambda *_a, **_kw: [PRE_COMMIT_ENTRYPOINT_TEXT]
    )
    monkeypatch.setattr(
        spec_deltas_module, 'emit_report', lambda report, **kwargs: reports.append((report, kwargs))
    )

    assert spec_deltas_module.main([]) == 1
    assert reports == [
        (
            spec_deltas_module._render_missing_delta_report(  # noqa: SLF001
                spec_deltas_module.read_openspec_changed_surface_aggregate(  # noqa: SLF001
                    tmp_path,
                    [PRE_COMMIT_ENTRYPOINT_TEXT],
                )
            ),
            {'level': 'error'},
        )
    ]
