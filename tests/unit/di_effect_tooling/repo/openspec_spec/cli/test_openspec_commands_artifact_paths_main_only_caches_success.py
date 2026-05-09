"""Tests for package-owned OpenSpec command-plane CLIs."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import List

import pytest

import di_effect_tooling.cli.reporting.checks.rendering as rendering_module
import di_effect_tooling.cli.reporting.checks.report as reporting_module
import di_effect_tooling.repo.openspec_change.surface.artifact_paths.cache as artifact_paths_cache
import di_effect_tooling.repo.openspec_change.surface.artifact_paths.governed as artifact_paths_governed
import di_effect_tooling.repo.openspec_change.surface.artifact_paths.inspection as artifact_paths_inspection
import di_effect_tooling.repo.openspec_spec.cli.checks.artifact_paths as artifact_paths_module
import di_effect_tooling.repo.openspec_spec.cli.checks.capability_profiles as capability_profiles_module
import di_effect_tooling.repo.openspec_spec.cli.checks.change_completeness as change_completeness_module
import di_effect_tooling.repo.openspec_spec.cli.checks.spec_deltas as spec_deltas_module
from tests._namespace import TestNamespace
from tests.unit.di_effect_tooling.repo.openspec_spec.cli.openspec_command_support import _audit
from tests.unit.di_effect_tooling.repo.openspec_spec.cli.openspec_command_support import (
    _consistency,
)
from tests.unit.di_effect_tooling.repo.openspec_spec.cli.openspec_command_support import (
    _disable_reexec,
)
from tests.unit.di_effect_tooling.repo.openspec_spec.cli.openspec_command_support import _overlap
from tests.unit.di_effect_tooling.repo.openspec_spec.cli.openspec_command_support import (
    _patch_change_completeness_common,
)
from tests.unit.di_effect_tooling.repo.openspec_spec.cli.openspec_command_support import (
    _patch_spec_deltas_common,
)
from tests.unit.di_effect_tooling.support.reporting import capture_emit_lines

# ============================================================================
# Tests
# ============================================================================


def test_artifact_paths_main_only_caches_success(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    calls = []

    monkeypatch.setenv(artifact_paths_module.CACHE_ENV, '1')
    monkeypatch.setattr(artifact_paths_module, 'repo_root', lambda: tmp_path)
    _disable_reexec(monkeypatch, artifact_paths_module)
    monkeypatch.setattr(
        artifact_paths_module,
        'run_fingerprint_issue_check',
        lambda **kwargs: calls.append(kwargs) or (1 if kwargs['collect_issues']() else 0),
    )
    monkeypatch.setattr(artifact_paths_governed, 'collect_governed_paths', lambda _root: [])
    monkeypatch.setattr(
        artifact_paths_inspection, 'collect_issues', lambda _root, _paths: ['issue']
    )

    assert artifact_paths_module.main([]) == 1
    assert len(calls) == 1

    monkeypatch.setattr(artifact_paths_inspection, 'collect_issues', lambda _root, _paths: [])

    assert artifact_paths_module.main([]) == 0
    assert len(calls) == 2
    assert calls[1]['cache_key'] == artifact_paths_cache.CACHE_KEY


def test_capability_profiles_main_emits_failure_report_for_profile_alignment_issues(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    reports = []
    issues = ['openspec/specs/alpha/capability.toml: missing family metadata']
    hint = (
        'update capability.toml files and family metadata so tracked profiles align '
        'with the live capability catalog'
    )
    report_sections = reporting_module._check_failure_sections(  # noqa: SLF001
        rows=[('Profiles', 1), ('Live capabilities', 1)],
        issues=issues,
        hint=hint,
        issue_title='Alignment issues',
    )

    monkeypatch.setattr(capability_profiles_module, 'repo_root', lambda: tmp_path)
    _disable_reexec(monkeypatch, capability_profiles_module)
    monkeypatch.setattr(
        capability_profiles_module,
        '_collect_validation_state',
        lambda _root: (issues, 1, 1),
    )
    monkeypatch.setattr(
        reporting_module,
        'emit_report',
        lambda report, **kwargs: reports.append((report, kwargs)),
    )

    exit_code = capability_profiles_module.main([])

    assert exit_code == 1
    assert reports == [
        (
            rendering_module.render_check_failure_report(
                'OpenSpec capability profiles',
                rows=[('Profiles', 1), ('Live capabilities', 1)],
                issues=issues,
                hint=hint,
                issue_title='Alignment issues',
            ),
            {
                'level': 'error',
                'report_type': 'check_failure',
                'report_title': 'OpenSpec capability profiles',
                'report_sections': report_sections,
            },
        )
    ]


def test_capability_profiles_main_emits_success_when_profiles_match_live_catalog(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    monkeypatch.setattr(capability_profiles_module, 'repo_root', lambda: tmp_path)
    _disable_reexec(monkeypatch, capability_profiles_module)
    monkeypatch.setattr(
        capability_profiles_module, '_collect_validation_state', lambda _root: ([], 2, 2)
    )
    messages = capture_emit_lines(monkeypatch, reporting_module)

    exit_code = capability_profiles_module.main([])

    assert exit_code == 0
    assert messages == [
        'OpenSpec capability profiles passed: all tracked profiles align with the live capability catalog.'
    ]


def test_capability_profiles_main_emits_error_when_catalog_cannot_be_loaded(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    monkeypatch.setattr(capability_profiles_module, 'repo_root', lambda: tmp_path)
    _disable_reexec(monkeypatch, capability_profiles_module)
    monkeypatch.setattr(
        capability_profiles_module,
        '_collect_validation_state',
        lambda _root: (_ for _ in ()).throw(
            ValueError('openspec/specs/alpha/spec.md: missing required ## Purpose section text.')
        ),
    )
    messages = capture_emit_lines(monkeypatch, reporting_module)

    exit_code = capability_profiles_module.main([])

    assert exit_code == 2
    assert messages == [
        'OpenSpec capability profiles error: '
        'openspec/specs/alpha/spec.md: missing required ## Purpose section text.'
    ]


def test_change_completeness_main_returns_zero_when_no_active_change_folders(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    captured: List[str] = []
    _patch_change_completeness_common(monkeypatch, tmp_path, captured, ())

    assert change_completeness_module.main([]) == 0
    assert captured == ['OpenSpec change completeness skipped: no active change folders found.']


def test_change_completeness_main_returns_zero_when_all_audits_are_clean(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    captured: List[str] = []
    _patch_change_completeness_common(monkeypatch, tmp_path, captured, (_audit(), _audit()))

    assert change_completeness_module.main([]) == 0
    assert captured == ['OpenSpec change completeness passed: validated 2 active change folder(s).']


def test_change_completeness_main_fails_when_active_and_archived_slug_overlap_exists(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    captured: List[str] = []
    _patch_change_completeness_common(monkeypatch, tmp_path, captured, (_audit(),))
    monkeypatch.setattr(
        change_completeness_module,
        'read_openspec_workspace_consistency',
        lambda *_a, **_kw: _consistency(
            duplicates=(_overlap(),), active_dirs=('openspec/changes/demo',)
        ),
    )

    assert change_completeness_module.main([]) == 1
    assert len(captured) == 1
    assert (
        'OpenSpec workspace consistency: change slug `demo` exists in both lifecycle locations'
        in captured[0]
    )
    assert '`openspec/changes/demo/` and `openspec/changes/archive/2026-03-30-demo/`' in captured[0]


def test_change_completeness_main_warns_when_post_archive_closeout_is_pending(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    captured: List[str] = []
    _patch_change_completeness_common(monkeypatch, tmp_path, captured, ())
    monkeypatch.setattr(
        change_completeness_module,
        'read_openspec_workspace_consistency',
        lambda *_a, **_kw: _consistency(
            pending=(
                'openspec/changes/archive/2026-03-30-demo/proposal.md',
                'openspec/changes/archive/2026-03-30-demo/tasks.md',
            )
        ),
    )

    assert change_completeness_module.main([]) == 0
    assert len(captured) == 2
    assert 'Status         : warning' in captured[0]
    assert 'Active changes : 0' in captured[0]
    assert (
        'Official `openspec list` is expected to be empty until the closeout commit lands'
        in captured[0]
    )
    assert '`openspec/changes/archive/2026-03-30-demo/proposal.md`' in captured[0]
    assert captured[1] == (
        'OpenSpec change completeness passed: validated 0 active change folder(s) with 1 advisory.'
    )


def test_change_completeness_main_bounds_post_archive_pending_paths(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    captured: List[str] = []
    _patch_change_completeness_common(monkeypatch, tmp_path, captured, ())
    pending = tuple(f'openspec/changes/archive/demo/path-{index}.md' for index in range(23))
    monkeypatch.setattr(
        change_completeness_module,
        'read_openspec_workspace_consistency',
        lambda *_a, **_kw: _consistency(pending=pending),
    )

    assert change_completeness_module.main([]) == 0
    assert 'Pending paths (showing 20 of 23):' in captured[0]
    assert '`openspec/changes/archive/demo/path-0.md`' in captured[0]
    assert '`openspec/changes/archive/demo/path-19.md`' in captured[0]
    assert '`openspec/changes/archive/demo/path-20.md`' not in captured[0]
    assert '+3 more' in captured[0]
    assert '`git status --short openspec/changes`' in captured[0]


def test_change_completeness_main_emits_warning_report_and_passes_when_only_advisories_exist(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    captured: List[str] = []
    _patch_change_completeness_common(
        monkeypatch,
        tmp_path,
        captured,
        (
            _audit(
                warnings=(
                    'openspec/changes/demo: no design.md (advisory - required for cross-boundary changes)',
                ),
            ),
        ),
    )

    assert change_completeness_module.main([]) == 0
    assert len(captured) == 2
    assert 'OpenSpec Change Completeness' in captured[0]
    assert 'Status         : warning' in captured[0]
    assert 'Warnings       : 1' in captured[0]
    assert (
        '- openspec/changes/demo: no design.md (advisory - required for cross-boundary changes)'
        in captured[0]
    )
    assert captured[1] == (
        'OpenSpec change completeness passed: validated 1 active change folder(s) with 1 advisory.'
    )


def test_change_completeness_main_emits_warnings_and_fails_on_errors(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    captured: List[str] = []
    _patch_change_completeness_common(
        monkeypatch,
        tmp_path,
        captured,
        (
            _audit(
                errors=('openspec/changes/demo: missing required proposal.md',),
                warnings=(
                    'openspec/changes/demo: no design.md (advisory - required for cross-boundary changes)',
                ),
            ),
        ),
    )

    assert change_completeness_module.main([]) == 1
    assert len(captured) == 1
    assert 'OpenSpec Change Completeness' in captured[0]
    assert 'Status         : failed' in captured[0]
    assert 'Active changes : 1' in captured[0]
    assert 'Errors         : 1' in captured[0]
    assert 'Warnings       : 1' in captured[0]
    assert '- openspec/changes/demo: missing required proposal.md' in captured[0]
    assert (
        '- openspec/changes/demo: no design.md (advisory - required for cross-boundary changes)'
        in captured[0]
    )
    assert (
        'Each active change folder must contain at least: .openspec.yaml, proposal.md, tasks.md'
        in captured[0]
    )


def test_change_completeness_main_fails_when_active_subject_is_reused_across_changes(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    captured: List[str] = []
    _patch_change_completeness_common(monkeypatch, tmp_path, captured, (_audit(), _audit()))
    monkeypatch.setattr(
        change_completeness_module,
        'routing_workspace_governance_findings_for_entries',
        lambda *_a, **_kw: (
            TestNamespace(
                is_blocking=True,
                text=(
                    'openspec/changes: subject `fast-proof-runtime` appears in multiple active '
                    'changes: `change-a` -> `proof-lane-execution`, '
                    '`change-b` -> `control-plane-coordination`; merge the work or split the '
                    'subject boundary before implementation'
                ),
            ),
        ),
    )

    assert change_completeness_module.main([]) == 1
    assert len(captured) == 1
    assert 'OpenSpec Change Completeness' in captured[0]
    assert (
        '- openspec/changes: subject `fast-proof-runtime` appears in multiple active changes: '
        '`change-a` -> `proof-lane-execution`, `change-b` -> `control-plane-coordination`; '
        'merge the work or split the subject boundary before implementation' in captured[0]
    )


def test_change_completeness_required_artifacts_tuple() -> None:
    assert '.openspec.yaml' in change_completeness_module.REQUIRED_ARTIFACTS
    assert 'proposal.md' in change_completeness_module.REQUIRED_ARTIFACTS
    assert 'tasks.md' in change_completeness_module.REQUIRED_ARTIFACTS


def test_spec_deltas_main_returns_zero_when_no_changed_files(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    captured: List[str] = []
    _patch_spec_deltas_common(monkeypatch, tmp_path, captured, [])

    assert spec_deltas_module.main([]) == 0
    assert captured == ['Spec delta skipped: no changed files.']
