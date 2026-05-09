"""Tests for di_effect_tooling.repo.policy.checks.cli.governance.language.work_tracking_convergence."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

import pytest

import di_effect_tooling.repo.policy.checks.cli.governance.language.work_tracking_convergence as module
from tests._toml import write_toml_text_file

# ============================================================================
# Tests
# ============================================================================


def test_collect_issues_reports_forbidden_path(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    monkeypatch.setattr(module, 'TARGET_PATHS', ())
    forbidden_rel = module.FORBIDDEN_PATHS[0]
    forbidden_path = tmp_path / forbidden_rel
    forbidden_path.parent.mkdir(parents=True, exist_ok=True)
    forbidden_path.write_text('# retired\n', encoding='utf-8')

    issues = module._collect_issues(tmp_path)

    assert issues == [f'forbidden_path_present:{forbidden_rel}']


def test_collect_issues_reports_forbidden_tokens_in_active_targets(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    forbidden_profile = 'agentic-team-' + 'gitlab'
    monkeypatch.setattr(module, 'FORBIDDEN_PATHS', ())
    monkeypatch.setattr(module, 'TARGET_PATHS', ('docs/operations/agentic-workspace.md',))
    target = tmp_path / 'docs' / 'operations' / 'agentic-workspace.md'
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(f'profile={forbidden_profile}\n', encoding='utf-8')

    issues = module._collect_issues(tmp_path)

    assert issues == [
        f'docs/operations/agentic-workspace.md:1: forbidden token "{forbidden_profile}" '
        '(use canonical MCP profile agentic-team)'
    ]


def test_collect_issues_scans_control_plane_config(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    monkeypatch.setattr(module, 'FORBIDDEN_PATHS', ())
    monkeypatch.setattr(module, 'TARGET_PATHS', ('.config/tooling/control_plane',))
    target = tmp_path / '.config' / 'tooling' / 'control_plane' / 'profiles' / 'demo.toml'
    target.parent.mkdir(parents=True, exist_ok=True)
    write_toml_text_file(target, 'mode=state_mirror\n')

    issues = module._collect_issues(tmp_path)

    assert issues == [
        '.config/tooling/control_plane/profiles/demo.toml:1: forbidden token "state_mirror" '
        '(use canonical single-master reconcile/projection terminology)'
    ]


def test_collect_issues_reports_split_authority_tokens(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    monkeypatch.setattr(module, 'FORBIDDEN_PATHS', ())
    monkeypatch.setattr(module, 'TARGET_PATHS', ('docs',))
    target = tmp_path / 'docs' / 'guide.md'
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text('phase=dual_track_reconcile\nprojection=state_mirror\n', encoding='utf-8')

    issues = module._collect_issues(tmp_path)

    assert issues == [
        'docs/guide.md:1: forbidden token "dual_track" '
        '(use canonical single-master reconcile/projection terminology)',
        'docs/guide.md:2: forbidden token "state_mirror" '
        '(use canonical single-master reconcile/projection terminology)',
    ]


def test_collect_issues_skips_archived_and_generated_paths(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    monkeypatch.setattr(module, 'FORBIDDEN_PATHS', ())
    monkeypatch.setattr(module, 'TARGET_PATHS', ('docs', 'openspec/specs'))
    archived = tmp_path / 'docs' / 'planning' / 'archive' / 'history.md'
    archived.parent.mkdir(parents=True, exist_ok=True)
    archived.write_text('YouTrack\n', encoding='utf-8')
    generated = tmp_path / 'docs' / '_generated' / 'summary.md'
    generated.parent.mkdir(parents=True, exist_ok=True)
    generated.write_text('dual-track\n', encoding='utf-8')
    active = tmp_path / 'openspec' / 'specs' / 'active.md'
    active.parent.mkdir(parents=True, exist_ok=True)
    active.write_text('YouTrack\n', encoding='utf-8')

    issues = module._collect_issues(tmp_path)

    assert issues == [
        'openspec/specs/active.md:1: forbidden token "youtrack" '
        '(remove historical second-authority residue from active canonical surfaces)'
    ]


def test_collect_issues_reports_nonprimary_provider_registry(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    monkeypatch.setattr(module, 'FORBIDDEN_PATHS', ())
    monkeypatch.setattr(module, 'TARGET_PATHS', ('.config/tooling/repo/work_tracking.toml',))
    target = tmp_path / '.config' / 'tooling' / 'repo' / 'work_tracking.toml'
    target.parent.mkdir(parents=True, exist_ok=True)
    write_toml_text_file(target, 'retired = ["owner-registry-token"]\n')

    issues = module._collect_issues(tmp_path)

    assert issues == [
        '.config/tooling/repo/work_tracking.toml:1: forbidden token "retired = [" '
        '(declare allowed providers only; do not keep historical-provider registries)'
    ]
