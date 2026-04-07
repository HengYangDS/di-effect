"""Tests for scripts.checks.check_non_semantic_naming."""

# ============================================================================
# Imports
# ============================================================================

from datetime import date
from pathlib import Path

import di_effect_tooling.cli.check_rendering as rendering_module
import di_effect_tooling.cli.check_reporting as reporting_module
from di_effect_tooling.repo.semantic_naming_policy import SemanticNamingException
from scripts.checks import check_non_semantic_naming as module

# ============================================================================
# Tests
# ============================================================================


def _write_active_change(tmp_path: Path, slug: str = 'doc-naming-governance') -> None:
    change_dir = tmp_path / 'openspec' / 'changes' / slug
    change_dir.mkdir(parents=True, exist_ok=True)
    (change_dir / '.openspec.yaml').write_text(
        'schema: di-effect-spec-driven\ncreated: 2026-03-28\n',
        encoding='utf-8',
    )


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


def test_collect_issues_flags_unstable_state_token_in_directory_name(tmp_path: Path):
    target = tmp_path / 'docs' / 'adr' / 'current' / 'adr-001-immutability.md'
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text('# ADR\n', encoding='utf-8')

    issues = module._collect_issues(  # noqa: SLF001
        tmp_path,
        targets=('docs/adr/current/adr-001-immutability.md',),
        allow_exceptions=False,
    )

    assert 'docs/adr/current/: forbidden unstable token "current" in directory name' in issues


def test_collect_issues_accepts_directory_exception(monkeypatch, tmp_path: Path):
    target = tmp_path / 'docs' / 'guides' / 'current' / 'semantic-guide.md'
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text('# Guide\n', encoding='utf-8')
    monkeypatch.setattr(
        module,
        'EXCEPTION_MAP',
        {
            'docs/guides/current': SemanticNamingException(
                path='docs/guides/current',
                owner='architecture-committee',
                reason='historical routing debt',
                expires_on=date(2099, 12, 31),
                change_slug='doc-naming-governance',
                tokens=('current',),
                patterns=(),
            )
        },
    )

    issues = module._collect_issues(  # noqa: SLF001
        tmp_path,
        targets=('docs/guides/current/semantic-guide.md',),
    )

    assert issues == []


def test_validate_exception_inventory_flags_missing_exception_path(monkeypatch, tmp_path: Path):
    _write_active_change(tmp_path)
    monkeypatch.setattr(
        module,
        'EXCEPTION_MAP',
        {
            'docs/guides/missing-current-guide.md': SemanticNamingException(
                path='docs/guides/missing-current-guide.md',
                owner='architecture-committee',
                reason='historical debt',
                expires_on=date(2099, 12, 31),
                change_slug='doc-naming-governance',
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
    _write_active_change(tmp_path)
    target = tmp_path / 'docs' / 'guides' / 'semantic-guide.md'
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text('# Guide\n', encoding='utf-8')
    monkeypatch.setattr(
        module,
        'EXCEPTION_MAP',
        {
            'docs/guides/semantic-guide.md': SemanticNamingException(
                path='docs/guides/semantic-guide.md',
                owner='architecture-committee',
                reason='historical debt',
                expires_on=date(2099, 12, 31),
                change_slug='doc-naming-governance',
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
    _write_active_change(tmp_path)
    target = tmp_path / 'docs' / 'guides' / 'current-full-picture-guide.md'
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text('# Guide\n', encoding='utf-8')
    monkeypatch.setattr(
        module,
        'EXCEPTION_MAP',
        {
            'docs/guides/current-full-picture-guide.md': SemanticNamingException(
                path='docs/guides/current-full-picture-guide.md',
                owner='architecture-committee',
                reason='historical debt',
                expires_on=date(2099, 12, 31),
                change_slug='doc-naming-governance',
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
    _write_active_change(tmp_path)
    target = tmp_path / 'docs' / 'guides' / 'current-full-picture-guide.md'
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text('# Guide\n', encoding='utf-8')
    monkeypatch.setattr(
        module,
        'EXCEPTION_MAP',
        {
            'docs/guides/current-full-picture-guide.md': SemanticNamingException(
                path='docs/guides/current-full-picture-guide.md',
                owner='architecture-committee',
                reason='historical debt',
                expires_on=date(2099, 12, 31),
                change_slug='doc-naming-governance',
                tokens=('current',),
                patterns=('full-picture',),
            )
        },
    )

    issues = module._validate_exception_inventory(tmp_path)  # noqa: SLF001

    assert issues == []


def test_validate_exception_inventory_flags_missing_change_slug_target(monkeypatch, tmp_path: Path):
    target = tmp_path / 'docs' / 'guides' / 'current-guide.md'
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text('# Guide\n', encoding='utf-8')
    monkeypatch.setattr(
        module,
        'EXCEPTION_MAP',
        {
            'docs/guides/current-guide.md': SemanticNamingException(
                path='docs/guides/current-guide.md',
                owner='architecture-committee',
                reason='historical debt',
                expires_on=date(2099, 12, 31),
                change_slug='missing-change',
                tokens=('current',),
                patterns=(),
            )
        },
    )

    issues = module._validate_exception_inventory(tmp_path)  # noqa: SLF001

    assert issues == [
        'Semantic naming exception change slug not found under openspec/changes for docs/guides/current-guide.md: missing-change'
    ]


def test_main_emits_failure_report_for_semantic_naming_violations(monkeypatch, tmp_path: Path):
    reports = []
    issues = [
        'policy exception drift',
        'scripts/planning02-helper.py: forbidden unstable token "planning02" in file name',
    ]
    report_sections = reporting_module._check_failure_sections(issues=issues)  # noqa: SLF001

    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)  # noqa: SLF001
    monkeypatch.setattr(
        module,
        '_validate_exception_inventory',
        lambda _root: ['policy exception drift'],
    )  # noqa: SLF001
    monkeypatch.setattr(
        module,
        '_resolve_targets',
        lambda *_args, **_kwargs: ('scripts/planning02-helper.py',),
    )  # noqa: SLF001
    monkeypatch.setattr(
        module,
        '_collect_issues',
        lambda _root, *, targets, allow_exceptions=True: [  # noqa: ARG005
            'scripts/planning02-helper.py: forbidden unstable token "planning02" in file name'
        ],
    )  # noqa: SLF001
    monkeypatch.setattr(
        reporting_module,
        'emit_report',
        lambda report, **kwargs: reports.append((report, kwargs)),
    )

    exit_code = module.main([])

    assert exit_code == 1
    assert reports == [
        (
            rendering_module.render_check_failure_report(
                'Semantic naming',
                issues=issues,
            ),
            {
                'level': 'error',
                'report_type': 'check_failure',
                'report_title': 'Semantic naming',
                'report_sections': report_sections,
            },
        )
    ]


def test_main_emits_success_when_no_semantic_naming_violations_exist(monkeypatch, tmp_path: Path):
    messages = []

    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)  # noqa: SLF001
    monkeypatch.setattr(module, '_validate_exception_inventory', lambda _root: [])  # noqa: SLF001
    monkeypatch.setattr(module, '_resolve_targets', lambda *_args, **_kwargs: ())  # noqa: SLF001
    monkeypatch.setattr(
        module,
        '_collect_issues',
        lambda _root, *, targets, allow_exceptions=True: [],  # noqa: ARG005
    )  # noqa: SLF001
    monkeypatch.setattr(reporting_module, 'emit_line', messages.append)

    exit_code = module.main([])

    assert exit_code == 0
    assert messages == ['Semantic naming passed.']
