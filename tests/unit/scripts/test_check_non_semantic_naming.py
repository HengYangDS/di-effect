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
    target = tmp_path / 'scripts' / 'planning02-helper.py'
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text('print("demo")\n', encoding='utf-8')
    issues = module._collect_issues(  # noqa: SLF001
        tmp_path,
        targets=('scripts/planning02-helper.py',),
    )
    assert len(issues) == 1
    assert 'file name' in issues[0]
    assert 'planning02' in issues[0].lower()


def test_collect_issues_flags_non_semantic_token_in_change_folder_name(tmp_path: Path):
    target = tmp_path / 'openspec' / 'changes' / 'cutover-p5-p6-rollout' / 'proposal.md'
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text('# Proposal\n', encoding='utf-8')
    issues = module._collect_issues(  # noqa: SLF001
        tmp_path,
        targets=('openspec/changes/cutover-p5-p6-rollout/proposal.md',),
    )
    assert len(issues) == 1
    assert 'change folder name' in issues[0]
    assert 'p5-p6' in issues[0].lower()


def test_collect_issues_accepts_semantic_file_name_and_change_folder_name(tmp_path: Path):
    target = tmp_path / 'openspec' / 'changes' / 'planning-archive-note' / 'proposal.md'
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text('# Proposal\n', encoding='utf-8')
    issues = module._collect_issues(  # noqa: SLF001
        tmp_path,
        targets=('openspec/changes/planning-archive-note/proposal.md',),
    )
    assert issues == []
