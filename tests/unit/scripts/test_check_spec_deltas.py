"""Tests for scripts.checks.check_spec_deltas."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import List
from typing import Tuple

from di_effect_tooling.repo.openspec_change_findings import OPENSPEC_CHANGE_FINDING_ERROR
from di_effect_tooling.repo.openspec_change_findings import OPENSPEC_CHANGE_FINDING_TASKS
from di_effect_tooling.repo.openspec_change_findings import OpenSpecChangeFinding
from di_effect_tooling.repo.openspec_change_surface import ChangedRepoSurface
from di_effect_tooling.repo.openspec_spec_delta_audit import OpenSpecSpecDeltaAudit
from di_effect_tooling.repo.openspec_spec_findings import OPENSPEC_SPEC_FINDING_ERROR
from di_effect_tooling.repo.openspec_spec_findings import OPENSPEC_SPEC_FINDING_LAYOUT
from di_effect_tooling.repo.openspec_spec_findings import OpenSpecSpecFinding
from scripts.checks import check_spec_deltas as module

# ============================================================================
# Helpers
# ============================================================================


def _audit(
    *,
    normalized_paths: Tuple[str, ...] = (),
    spec_touched: bool,
    code_touched: bool,
    issues: Tuple[str, ...] = (),
) -> OpenSpecSpecDeltaAudit:
    return OpenSpecSpecDeltaAudit(
        surface=ChangedRepoSurface(
            normalized_paths=normalized_paths,
            spec_touched=spec_touched,
            code_touched=code_touched,
            active_change_dirs=(),
        ),
        content_findings=tuple(
            OpenSpecSpecFinding(
                relative_path=issue.split(': ', 1)[0] if ': ' in issue else 'compat/path.md',
                severity=OPENSPEC_SPEC_FINDING_ERROR,
                category=OPENSPEC_SPEC_FINDING_LAYOUT,
                code='compat_issue_{0}'.format(index),
                message=issue.split(': ', 1)[1] if ': ' in issue else issue,
            )
            for index, issue in enumerate(issues)
        ),
    )


def _patch_common(monkeypatch, tmp_path: Path, captured: List[str], changed_files) -> None:
    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)
    monkeypatch.setattr(module, 'git_changed_files', lambda *_a, **_kw: changed_files)
    monkeypatch.setattr(module, 'emit_line', captured.append)


# ============================================================================
# Tests
# ============================================================================


def test_main_returns_zero_when_no_changed_files(monkeypatch, tmp_path: Path) -> None:
    captured: List[str] = []
    _patch_common(monkeypatch, tmp_path, captured, [])

    assert module.main() == 0
    assert captured == ['No changed files detected.']


def test_main_returns_zero_when_no_code_changes(monkeypatch, tmp_path: Path) -> None:
    captured: List[str] = []
    _patch_common(monkeypatch, tmp_path, captured, ['openspec/specs/change-lifecycle/spec.md'])
    monkeypatch.setattr(
        module,
        'audit_openspec_spec_delta',
        lambda *_a, **_kw: _audit(
            normalized_paths=('openspec/specs/change-lifecycle/spec.md',),
            spec_touched=True,
            code_touched=False,
        ),
    )

    assert module.main() == 0
    assert captured == ['No code changes detected.']


def test_main_passes_when_spec_delta_audit_has_no_issues(monkeypatch, tmp_path: Path) -> None:
    captured: List[str] = []
    _patch_common(monkeypatch, tmp_path, captured, ['packages/demo.py'])
    monkeypatch.setattr(
        module,
        'audit_openspec_spec_delta',
        lambda *_a, **_kw: _audit(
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
        'audit_openspec_spec_delta',
        lambda *_a, **_kw: _audit(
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
        'audit_openspec_spec_delta',
        lambda *_a, **_kw: OpenSpecSpecDeltaAudit(
            surface=ChangedRepoSurface(
                normalized_paths=('packages/demo.py', 'openspec/changes/add-feature/tasks.md'),
                spec_touched=True,
                code_touched=True,
                active_change_dirs=(),
            ),
            change_findings=(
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

    assert module.main() == 1
    assert captured == [
        'OpenSpec validation failed.',
        '- openspec/changes/add-feature: archive the change with `openspec archive add-feature`',
    ]


def test_main_requires_spec_delta_for_code_changes(monkeypatch, tmp_path: Path) -> None:
    captured: List[str] = []
    _patch_common(monkeypatch, tmp_path, captured, ['packages/demo.py'])
    monkeypatch.setattr(
        module,
        'audit_openspec_spec_delta',
        lambda *_a, **_kw: _audit(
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
