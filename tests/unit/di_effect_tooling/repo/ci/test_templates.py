"""Tests for the package-owned CI template sync CLI."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

import pytest

import di_effect_tooling.repo.ci.cli.templates as sync_ci_templates
from tests._namespace import TestNamespace

# ============================================================================
# Tests
# ============================================================================


def test_parse_targets_deduplicates_and_normalizes() -> None:
    parsed = sync_ci_templates._parse_targets(' github ,gitlab,github ')  # noqa: SLF001
    assert parsed == ['github', 'gitlab']


def test_parse_targets_rejects_unknown_target() -> None:
    with pytest.raises(SystemExit):
        sync_ci_templates._parse_targets('github,unknown')  # noqa: SLF001


def test_sync_target_check_skips_missing_optional_target(tmp_path: Path) -> None:
    source_rel, _ = sync_ci_templates.TARGETS['github']
    source_path = tmp_path / source_rel
    source_path.parent.mkdir(parents=True, exist_ok=True)
    source_path.write_text('name: ci\n', encoding='utf-8')

    code = sync_ci_templates._sync_target(  # noqa: SLF001
        tmp_path,
        'github',
        check=True,
        force=False,
        require_present=False,
    )
    assert code == 0


def test_sync_target_check_requires_present_when_requested(tmp_path: Path) -> None:
    source_rel, _ = sync_ci_templates.TARGETS['github']
    source_path = tmp_path / source_rel
    source_path.parent.mkdir(parents=True, exist_ok=True)
    source_path.write_text('name: ci\n', encoding='utf-8')

    code = sync_ci_templates._sync_target(  # noqa: SLF001
        tmp_path,
        'github',
        check=True,
        force=False,
        require_present=True,
    )
    assert code == 1


def test_sync_target_writes_missing_target(tmp_path: Path) -> None:
    source_rel, target_rel = sync_ci_templates.TARGETS['gitlab']
    source_path = tmp_path / source_rel
    source_path.parent.mkdir(parents=True, exist_ok=True)
    source_path.write_text('stages:\n  - test\n', encoding='utf-8')

    code = sync_ci_templates._sync_target(  # noqa: SLF001
        tmp_path,
        'gitlab',
        check=False,
        force=False,
        require_present=False,
    )
    assert code == 0
    assert (tmp_path / target_rel).read_text(encoding='utf-8') == 'stages:\n  - test\n'


def test_sync_target_detects_drift_in_check_mode(tmp_path: Path) -> None:
    source_rel, target_rel = sync_ci_templates.TARGETS['github']
    source_path = tmp_path / source_rel
    target_path = tmp_path / target_rel
    source_path.parent.mkdir(parents=True, exist_ok=True)
    target_path.parent.mkdir(parents=True, exist_ok=True)
    source_path.write_text('name: ci\n', encoding='utf-8')
    target_path.write_text('name: other\n', encoding='utf-8')

    code = sync_ci_templates._sync_target(  # noqa: SLF001
        tmp_path,
        'github',
        check=True,
        force=False,
        require_present=True,
    )
    assert code == 1


def test_run_aggregates_exit_codes(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    github_source_rel, _ = sync_ci_templates.TARGETS['github']
    gitlab_source_rel, _ = sync_ci_templates.TARGETS['gitlab']
    (tmp_path / github_source_rel).parent.mkdir(parents=True, exist_ok=True)
    (tmp_path / gitlab_source_rel).parent.mkdir(parents=True, exist_ok=True)
    (tmp_path / github_source_rel).write_text('name: ci\n', encoding='utf-8')
    (tmp_path / gitlab_source_rel).write_text('stages:\n  - test\n', encoding='utf-8')

    monkeypatch.setattr(sync_ci_templates, 'repo_root', lambda: tmp_path)
    args = TestNamespace(
        target='github,gitlab',
        check=True,
        force=False,
        require_present=True,
    )
    assert sync_ci_templates._run(args) == 1  # noqa: SLF001
