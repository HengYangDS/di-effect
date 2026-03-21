"""Tests for scripts.checks.check_non_semantic_naming."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

from scripts.checks import check_non_semantic_naming as module

# ============================================================================
# Tests
# ============================================================================


def test_collect_issues_flags_non_semantic_token_in_filename(tmp_path: Path):
    target = tmp_path / 'openspec' / 'changes' / 'active' / '2026-03-19-planning02-archive-note.md'
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text('id: CHG-20260319-planning-archive-note\n', encoding='utf-8')
    issues = module._collect_issues(  # noqa: SLF001
        tmp_path,
        targets=('openspec/changes/active/2026-03-19-planning02-archive-note.md',),
    )
    assert len(issues) == 1
    assert 'file name' in issues[0]
    assert 'planning02' in issues[0].lower()


def test_collect_issues_flags_non_semantic_token_in_change_id(tmp_path: Path):
    target = tmp_path / 'openspec' / 'changes' / 'active' / '2026-03-19-planning-archive-note.md'
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text('id: CHG-20260319-cutover-p5-p6-rollout\n', encoding='utf-8')
    issues = module._collect_issues(  # noqa: SLF001
        tmp_path,
        targets=('openspec/changes/active/2026-03-19-planning-archive-note.md',),
    )
    assert len(issues) == 1
    assert 'change id' in issues[0]
    assert 'p5-p6' in issues[0].lower()


def test_collect_issues_accepts_semantic_file_name_and_change_id(tmp_path: Path):
    target = tmp_path / 'openspec' / 'changes' / 'active' / '2026-03-19-planning-archive-note.md'
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text('id: CHG-20260319-planning-archive-note\n', encoding='utf-8')
    issues = module._collect_issues(  # noqa: SLF001
        tmp_path,
        targets=('openspec/changes/active/2026-03-19-planning-archive-note.md',),
    )
    assert issues == []
