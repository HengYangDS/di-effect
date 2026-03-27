"""Tests for scripts.checks.check_non_semantic_naming."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

from di_effect_tooling.repo.semantic_naming_policy import SemanticNamingException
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


def test_collect_issues_flags_unregistered_series_prefix_in_markdown_name(tmp_path: Path):
    target = tmp_path / 'docs' / 'operations' / 'blueprint' / 'zz-001-name.md'
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text('# Blueprint\n', encoding='utf-8')

    issues = module._collect_issues(  # noqa: SLF001
        tmp_path,
        targets=('docs/operations/blueprint/zz-001-name.md',),
    )

    assert len(issues) == 1
    assert 'unregistered series prefix "zz"' in issues[0]


def test_collect_issues_accepts_registered_series_prefix_under_registered_root(tmp_path: Path):
    target = tmp_path / 'docs' / 'operations' / 'blueprint' / 'bp-023-semantic-naming.md'
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text('# Blueprint\n', encoding='utf-8')

    issues = module._collect_issues(  # noqa: SLF001
        tmp_path,
        targets=('docs/operations/blueprint/bp-023-semantic-naming.md',),
    )

    assert issues == []


def test_collect_issues_flags_unstable_state_token_in_markdown_name(tmp_path: Path):
    target = tmp_path / 'docs' / 'operations' / 'blueprint' / 'bp-023-current-state.md'
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text('# Blueprint\n', encoding='utf-8')

    issues = module._collect_issues(  # noqa: SLF001
        tmp_path,
        targets=('docs/operations/blueprint/bp-023-current-state.md',),
    )

    assert len(issues) == 1
    assert 'forbidden unstable token "current"' in issues[0]


def test_validate_exception_inventory_flags_missing_exception_path(monkeypatch, tmp_path: Path):
    monkeypatch.setattr(
        module,
        'EXCEPTION_MAP',
        {
            'docs/guides/missing-current-guide.md': SemanticNamingException(
                path='docs/guides/missing-current-guide.md',
                reason='historical debt',
                tokens=('current',),
                patterns=(),
            )
        },
    )

    issues = module._validate_exception_inventory(tmp_path)  # noqa: SLF001

    assert issues == [
        'Semantic naming exception path not found: docs/guides/missing-current-guide.md'
    ]


def test_validate_exception_inventory_flags_stale_exception(monkeypatch, tmp_path: Path):
    target = tmp_path / 'docs' / 'guides' / 'semantic-guide.md'
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text('# Guide\n', encoding='utf-8')
    monkeypatch.setattr(
        module,
        'EXCEPTION_MAP',
        {
            'docs/guides/semantic-guide.md': SemanticNamingException(
                path='docs/guides/semantic-guide.md',
                reason='historical debt',
                tokens=('current',),
                patterns=(),
            )
        },
    )

    issues = module._validate_exception_inventory(tmp_path)  # noqa: SLF001

    assert issues == [
        'Semantic naming exception is stale and no longer needed: docs/guides/semantic-guide.md'
    ]


def test_validate_exception_inventory_flags_missing_pattern_coverage(monkeypatch, tmp_path: Path):
    target = tmp_path / 'docs' / 'guides' / 'current-full-picture-guide.md'
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text('# Guide\n', encoding='utf-8')
    monkeypatch.setattr(
        module,
        'EXCEPTION_MAP',
        {
            'docs/guides/current-full-picture-guide.md': SemanticNamingException(
                path='docs/guides/current-full-picture-guide.md',
                reason='historical debt',
                tokens=('current',),
                patterns=(),
            )
        },
    )

    issues = module._validate_exception_inventory(tmp_path)  # noqa: SLF001

    assert (
        'Semantic naming exception is incomplete for docs/guides/current-full-picture-guide.md'
        in issues[0]
    )
    assert (
        'Semantic naming exception is missing pattern "full-picture" for current name: '
        'docs/guides/current-full-picture-guide.md'
    ) in issues


def test_validate_exception_inventory_accepts_live_exact_exception(monkeypatch, tmp_path: Path):
    target = tmp_path / 'docs' / 'guides' / 'current-full-picture-guide.md'
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text('# Guide\n', encoding='utf-8')
    monkeypatch.setattr(
        module,
        'EXCEPTION_MAP',
        {
            'docs/guides/current-full-picture-guide.md': SemanticNamingException(
                path='docs/guides/current-full-picture-guide.md',
                reason='historical debt',
                tokens=('current',),
                patterns=('full-picture',),
            )
        },
    )

    issues = module._validate_exception_inventory(tmp_path)  # noqa: SLF001

    assert issues == []
