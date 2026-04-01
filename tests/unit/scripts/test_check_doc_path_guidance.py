"""Tests for scripts.checks.check_doc_path_guidance."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

import di_effect_tooling.cli.check_rendering as rendering_module
import di_effect_tooling.cli.check_reporting as reporting_module
from scripts.checks import check_doc_path_guidance as module

# ============================================================================
# Tests
# ============================================================================


def test_collect_issues_flags_unlinked_existing_repo_path(tmp_path: Path):
    guide = tmp_path / 'README.md'
    target = tmp_path / 'docs' / 'README.md'
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text('# docs\n', encoding='utf-8')
    guide.write_text('- Docs hub: `docs/README.md`\n', encoding='utf-8')

    issues = module._collect_issues(tmp_path, targets=('README.md',))  # noqa: SLF001

    assert len(issues) == 1
    assert 'must be a markdown link' in issues[0]


def test_collect_issues_flags_broken_local_link_target(tmp_path: Path):
    guide = tmp_path / 'examples' / 'README.md'
    guide.parent.mkdir(parents=True, exist_ok=True)
    guide.write_text('- [ADR Index](../docs/ssot/adr/adr-index.md)\n', encoding='utf-8')

    issues = module._collect_issues(tmp_path, targets=('examples/**/*.md',))  # noqa: SLF001

    assert len(issues) == 2
    assert any('broken local link target' in issue for issue in issues)
    assert any('stale legacy path root "docs/ssot"' in issue for issue in issues)


def test_collect_issues_flags_stale_legacy_root_without_context(tmp_path: Path):
    guide = tmp_path / 'docs' / 'README.md'
    guide.parent.mkdir(parents=True, exist_ok=True)
    guide.write_text('- Maintenance: update docs/ssot directly.\n', encoding='utf-8')

    issues = module._collect_issues(tmp_path, targets=('docs/README.md',))  # noqa: SLF001

    assert len(issues) == 1
    assert 'stale legacy path root "docs/ssot"' in issues[0]


def test_collect_issues_allows_historical_legacy_context(tmp_path: Path):
    guide = tmp_path / 'docs' / 'README.md'
    guide.parent.mkdir(parents=True, exist_ok=True)
    guide.write_text(
        '- Historical migration note: docs/ssot was the legacy root.\n', encoding='utf-8'
    )

    issues = module._collect_issues(tmp_path, targets=('docs/README.md',))  # noqa: SLF001

    assert issues == []


def test_collect_issues_allows_legacy_root_in_command_like_inline_code(tmp_path: Path):
    guide = tmp_path / 'docs' / 'README.md'
    guide.parent.mkdir(parents=True, exist_ok=True)
    guide.write_text(
        '| Step | Command |\n'
        '| --- | --- |\n'
        '| BI-01 | `python -m scripts.checks.check_doc_registry docs/ssot` |\n',
        encoding='utf-8',
    )

    issues = module._collect_issues(tmp_path, targets=('docs/README.md',))  # noqa: SLF001

    assert issues == []


def test_collect_issues_flags_legacy_root_in_non_command_inline_code(tmp_path: Path):
    guide = tmp_path / 'docs' / 'README.md'
    guide.parent.mkdir(parents=True, exist_ok=True)
    guide.write_text('- Active root label: `docs/ssot direct edits`.\n', encoding='utf-8')

    issues = module._collect_issues(tmp_path, targets=('docs/README.md',))  # noqa: SLF001

    assert len(issues) == 1
    assert 'stale legacy path root "docs/ssot"' in issues[0]


def test_collect_issues_flags_windows_host_absolute_path(tmp_path: Path):
    guide = tmp_path / 'AGENTS.md'
    guide.write_text(
        '- Skill file: file:///Users/Administrator/AppData/Local/Codex/skills/example/SKILL.md\n',
        encoding='utf-8',
    )

    issues = module._collect_issues(tmp_path, targets=('AGENTS.md',))  # noqa: SLF001

    assert len(issues) == 1
    assert 'host-specific absolute path' in issues[0]


def test_collect_issues_flags_home_directory_absolute_path(tmp_path: Path):
    guide = tmp_path / 'README.md'
    guide.write_text(
        '- Mirror lives at file:///home/alice/projects/di-effect/docs/README.md\n',
        encoding='utf-8',
    )

    issues = module._collect_issues(tmp_path, targets=('README.md',))  # noqa: SLF001

    assert len(issues) == 1
    assert 'host-specific absolute path' in issues[0]


def test_collect_issues_ignores_host_absolute_paths_inside_code_fences(tmp_path: Path):
    guide = tmp_path / 'README.md'
    guide.write_text(
        '```text\n'
        'file:///Users/Administrator/AppData/Local/Codex/skills/example/SKILL.md\n'
        'file:///Users/alice/projects/di-effect/README.md\n'
        '```\n',
        encoding='utf-8',
    )

    issues = module._collect_issues(tmp_path, targets=('README.md',))  # noqa: SLF001

    assert issues == []


def test_collect_issues_does_not_flag_urls_or_repo_protocol_uris(tmp_path: Path):
    guide = tmp_path / 'README.md'
    guide.write_text(
        '\n'.join(
            [
                '- Docs: https://docs.example.com',
                '- Local UI: https://ui.example.com',
                '- Dataset id: ds://market/minute_rt',
                '- Resource URI: res://di-effect/examples/sql/postgres/examples/orders/orders_extract@v1',
            ]
        )
        + '\n',
        encoding='utf-8',
    )

    issues = module._collect_issues(tmp_path, targets=('README.md',))  # noqa: SLF001

    assert issues == []


def test_collect_issues_ignores_linked_paths_and_placeholders(tmp_path: Path):
    guide = tmp_path / 'skills' / 'README.md'
    target = tmp_path / 'AGENTS.md'
    target.write_text('# agents\n', encoding='utf-8')
    guide.parent.mkdir(parents=True, exist_ok=True)
    guide.write_text(
        '\n'.join(
            [
                '- Root entrypoint: [`AGENTS.md`](../AGENTS.md)',
                '- Machine interface: `skills/<skill>/agents/interface.yaml`',
            ]
        )
        + '\n',
        encoding='utf-8',
    )

    issues = module._collect_issues(tmp_path, targets=('skills/README.md',))  # noqa: SLF001

    assert issues == []


def test_collect_issues_ignores_bare_filenames_outside_navigation_context(tmp_path: Path):
    guide = tmp_path / 'docs' / 'guides' / 'design' / 'design-style-guide.md'
    guide.parent.mkdir(parents=True, exist_ok=True)
    guide.write_text(
        '- Allowed exceptions: `README.md`, `adr-template.md`, `REGISTRY.md`.\n',
        encoding='utf-8',
    )

    issues = module._collect_issues(  # noqa: SLF001
        tmp_path,
        targets=('docs/guides/design/design-style-guide.md',),
    )

    assert issues == []


def test_resolve_cli_targets_expands_directories_and_deduplicates(tmp_path: Path):
    doc_root = tmp_path / 'docs'
    first = doc_root / 'guide.md'
    second = doc_root / 'nested' / 'reference.md'
    first.parent.mkdir(parents=True, exist_ok=True)
    second.parent.mkdir(parents=True, exist_ok=True)
    first.write_text('# guide\n', encoding='utf-8')
    second.write_text('# ref\n', encoding='utf-8')

    targets = module._resolve_cli_targets(  # noqa: SLF001
        tmp_path,
        ['docs', 'docs/nested/reference.md', 'missing.md'],
    )

    assert set(targets) == {'docs/guide.md', 'docs/nested/reference.md'}
    assert len(targets) == 2


def test_collect_scoped_issues_preserves_default_target_modes(tmp_path: Path):
    guide = tmp_path / 'docs' / '_generated' / 'quality_tooling_inventory.md'
    target = tmp_path / 'scripts' / 'checks' / 'demo.py'
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text('VALUE = 1\n', encoding='utf-8')
    guide.parent.mkdir(parents=True, exist_ok=True)
    guide.write_text('- Tool entrypoint: `scripts/checks/demo.py`\n', encoding='utf-8')

    issues = module._collect_scoped_issues(  # noqa: SLF001
        tmp_path,
        ['docs/_generated/quality_tooling_inventory.md'],
    )

    assert issues == []


def test_collect_scoped_issues_ignores_paths_outside_default_guidance_scope(tmp_path: Path):
    guide = tmp_path / 'docs' / '_generated' / 'governance_mapping.md'
    target = tmp_path / 'scripts' / 'checks' / 'demo.py'
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text('VALUE = 1\n', encoding='utf-8')
    guide.parent.mkdir(parents=True, exist_ok=True)
    guide.write_text('- Tool entrypoint: `scripts/checks/demo.py`\n', encoding='utf-8')

    issues = module._collect_scoped_issues(  # noqa: SLF001
        tmp_path,
        ['docs/_generated/governance_mapping.md'],
    )

    assert issues == []


def test_main_emits_failure_report_when_guidance_issues_exist(monkeypatch, tmp_path: Path):
    reports = []
    issues = ['README.md:1: host-specific absolute path must be removed']

    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)
    monkeypatch.setattr(module, '_collect_issues', lambda root, *, targets=None: issues)
    monkeypatch.setattr(
        reporting_module,
        'emit_report',
        lambda report, **kwargs: reports.append((report, kwargs)),
    )

    exit_code = module.main([])

    assert exit_code == 1
    assert len(reports) == 1
    report, kwargs = reports[0]
    assert report == rendering_module.render_check_failure_report(
        'Doc path guidance',
        issues=issues,
        hint='use markdown links for repo paths and avoid stale or host-specific path references',
    )
    assert kwargs['level'] == 'error'


def test_main_emits_success_when_guidance_is_clean(monkeypatch, tmp_path: Path):
    messages = []

    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)
    monkeypatch.setattr(module, '_collect_issues', lambda root, *, targets=None: [])
    monkeypatch.setattr(reporting_module, 'emit_line', messages.append)

    exit_code = module.main([])

    assert exit_code == 0
    assert messages == ['Doc path guidance passed.']


def test_main_scopes_to_explicit_cli_targets(monkeypatch, tmp_path: Path):
    messages = []
    guide = tmp_path / 'docs' / 'guide.md'
    guide.parent.mkdir(parents=True, exist_ok=True)
    guide.write_text('# guide\n', encoding='utf-8')
    observed = {}

    def _fake_collect(root, targets):  # noqa: ANN001
        observed['root'] = root
        observed['targets'] = targets
        return []

    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)
    monkeypatch.setattr(module, '_collect_scoped_issues', _fake_collect)
    monkeypatch.setattr(reporting_module, 'emit_line', messages.append)

    exit_code = module.main(['docs'])

    assert exit_code == 0
    assert observed == {'root': tmp_path, 'targets': ['docs/guide.md']}
    assert messages == ['Doc path guidance passed.']
