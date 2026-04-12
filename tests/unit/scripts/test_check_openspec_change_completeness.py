"""Tests for scripts.checks.check_openspec_change_completeness."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from types import SimpleNamespace
from typing import List

import di_effect_tooling.cli.check_reporting as reporting_module
from scripts.checks.check_openspec_change_completeness import REQUIRED_ARTIFACTS
from scripts.checks.check_openspec_change_completeness import main

# ============================================================================
# Helpers
# ============================================================================


def _patch_common(monkeypatch, tmp_path: Path, captured: List[str], audits) -> None:
    def _capture(message, **kwargs):
        captured.append(message)

    monkeypatch.setattr(
        'scripts.checks.check_openspec_change_completeness.repo_root',
        lambda: tmp_path,
    )
    monkeypatch.setattr(
        'scripts.checks.check_openspec_change_completeness.emit_report',
        _capture,
    )
    monkeypatch.setattr(reporting_module, 'emit_line', _capture)
    monkeypatch.setattr(
        'scripts.checks.check_openspec_change_completeness.read_active_change_aggregates',
        lambda *_a, **_kw: audits,
    )
    monkeypatch.setattr(
        'scripts.checks.check_openspec_change_completeness.read_openspec_workspace_consistency',
        lambda *_a, **_kw: _consistency(),
    )
    monkeypatch.setattr(
        'scripts.checks.check_openspec_change_completeness.routing_workspace_governance_findings_for_entries',
        lambda *_a, **_kw: (),
    )


def _audit(errors=(), warnings=(), routing_entries=()):
    return SimpleNamespace(
        errors=tuple(errors),
        warnings=tuple(warnings),
        routing_entries=tuple(routing_entries),
    )


def _overlap(
    slug='demo',
    active_path='openspec/changes/demo/',
    archived_path='openspec/changes/archive/2026-03-30-demo/',
):
    return SimpleNamespace(
        slug=slug,
        active_path=active_path,
        archived_path=archived_path,
    )


def _consistency(*, duplicates=(), pending=(), active_dirs=()):
    duplicates = tuple(duplicates)
    pending = tuple(pending)
    active_dirs = tuple(active_dirs)
    return SimpleNamespace(
        duplicate_lifecycle_slugs=duplicates,
        pending_lifecycle_paths=pending,
        active_change_dirs=active_dirs,
        has_active_changes=bool(active_dirs),
        has_duplicate_lifecycle_slugs=bool(duplicates),
        has_pending_lifecycle_mutations=bool(pending),
        is_post_archive_closeout_pending=(not active_dirs and bool(pending)),
    )


# ============================================================================
# Tests
# ============================================================================


def test_main_returns_zero_when_no_active_change_folders(monkeypatch, tmp_path: Path) -> None:
    captured: List[str] = []
    _patch_common(monkeypatch, tmp_path, captured, ())

    assert main() == 0
    assert captured == ['OpenSpec change completeness skipped: no active change folders found.']


def test_main_returns_zero_when_all_audits_are_clean(monkeypatch, tmp_path: Path) -> None:
    captured: List[str] = []
    _patch_common(monkeypatch, tmp_path, captured, (_audit(), _audit()))

    assert main() == 0
    assert captured == ['OpenSpec change completeness passed: validated 2 active change folder(s).']


def test_main_fails_when_active_and_archived_slug_overlap_exists(
    monkeypatch, tmp_path: Path
) -> None:
    captured: List[str] = []
    _patch_common(monkeypatch, tmp_path, captured, (_audit(),))
    monkeypatch.setattr(
        'scripts.checks.check_openspec_change_completeness.read_openspec_workspace_consistency',
        lambda *_a, **_kw: _consistency(
            duplicates=(_overlap(),), active_dirs=('openspec/changes/demo',)
        ),
    )

    assert main() == 1
    assert len(captured) == 1
    assert (
        'OpenSpec workspace consistency: change slug `demo` exists in both lifecycle locations'
        in captured[0]
    )
    assert '`openspec/changes/demo/` and `openspec/changes/archive/2026-03-30-demo/`' in captured[0]


def test_main_warns_when_post_archive_closeout_is_pending(monkeypatch, tmp_path: Path) -> None:
    captured: List[str] = []
    _patch_common(monkeypatch, tmp_path, captured, ())
    monkeypatch.setattr(
        'scripts.checks.check_openspec_change_completeness.read_openspec_workspace_consistency',
        lambda *_a, **_kw: _consistency(
            pending=(
                'openspec/changes/archive/2026-03-30-demo/proposal.md',
                'openspec/changes/archive/2026-03-30-demo/tasks.md',
            )
        ),
    )

    assert main() == 0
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


def test_main_emits_warning_report_and_passes_when_only_advisories_exist(
    monkeypatch, tmp_path: Path
) -> None:
    captured: List[str] = []
    _patch_common(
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

    assert main() == 0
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


def test_main_emits_warnings_and_fails_on_errors(monkeypatch, tmp_path: Path) -> None:
    captured: List[str] = []
    _patch_common(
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

    assert main() == 1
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


def test_main_fails_when_active_subject_is_reused_across_changes(monkeypatch, tmp_path: Path) -> None:
    captured: List[str] = []
    _patch_common(monkeypatch, tmp_path, captured, (_audit(), _audit()))
    monkeypatch.setattr(
        'scripts.checks.check_openspec_change_completeness.routing_workspace_governance_findings_for_entries',
        lambda *_a, **_kw: (
            SimpleNamespace(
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

    assert main() == 1
    assert len(captured) == 1
    assert 'OpenSpec Change Completeness' in captured[0]
    assert (
        '- openspec/changes: subject `fast-proof-runtime` appears in multiple active changes: '
        '`change-a` -> `proof-lane-execution`, `change-b` -> `control-plane-coordination`; '
        'merge the work or split the subject boundary before implementation'
        in captured[0]
    )


def test_required_artifacts_tuple() -> None:
    assert '.openspec.yaml' in REQUIRED_ARTIFACTS
    assert 'proposal.md' in REQUIRED_ARTIFACTS
    assert 'tasks.md' in REQUIRED_ARTIFACTS
