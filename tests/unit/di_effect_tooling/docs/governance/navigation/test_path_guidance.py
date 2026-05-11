"""Tests for doc path-guidance runtime."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

import di_effect_tooling.docs.governance.navigation.path_guidance as module
from di_effect_tooling.repo.policy.contracts.root_guidance import ROOT_GUIDANCE_DOC_TARGETS
from tests._toml import write_toml_text_file

# ============================================================================
# Tests
# ============================================================================


def test_collect_path_guidance_issues_flags_unlinked_existing_repo_path(tmp_path: Path) -> None:
    guide = tmp_path / 'README.md'
    target = tmp_path / 'docs' / 'README.md'
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text('# docs\n', encoding='utf-8')
    guide.write_text('- Docs hub: `docs/README.md`\n', encoding='utf-8')

    issues = module._collect_path_guidance_issues(tmp_path, targets=('README.md',))

    assert len(issues) == 1
    assert 'must be a markdown link' in issues[0]


def test_collect_path_guidance_issues_flags_unlinked_existing_githooks_path(tmp_path: Path) -> None:
    guide = tmp_path / 'README.md'
    target = tmp_path / '.githooks' / 'pre-commit'
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text('#!/usr/bin/env python\n', encoding='utf-8')
    guide.write_text('- Commit gate entrypoint: `.githooks/pre-commit`\n', encoding='utf-8')

    issues = module._collect_path_guidance_issues(tmp_path, targets=('README.md',))

    assert len(issues) == 1
    assert '.githooks/pre-commit' in issues[0]
    assert 'must be a markdown link' in issues[0]


def test_collect_path_guidance_issues_flags_broken_local_link_target(tmp_path: Path) -> None:
    guide = tmp_path / 'examples' / 'README.md'
    guide.parent.mkdir(parents=True, exist_ok=True)
    guide.write_text('- [ADR Index](../docs/ssot/adr/adr-index.md)\n', encoding='utf-8')

    issues = module._collect_path_guidance_issues(tmp_path, targets=('examples/**/*.md',))

    assert len(issues) == 2
    assert any('broken local link target' in issue for issue in issues)
    assert any('stale noncanonical path root "docs/ssot"' in issue for issue in issues)


def test_collect_path_guidance_issues_flags_stale_noncanonical_root_without_context(
    tmp_path: Path,
) -> None:
    guide = tmp_path / 'docs' / 'README.md'
    guide.parent.mkdir(parents=True, exist_ok=True)
    guide.write_text('- Maintenance: update docs/ssot directly.\n', encoding='utf-8')

    issues = module._collect_path_guidance_issues(tmp_path, targets=('docs/README.md',))

    assert len(issues) == 1
    assert 'stale noncanonical path root "docs/ssot"' in issues[0]


def test_collect_path_guidance_issues_allows_historical_former_root_context(tmp_path: Path) -> None:
    guide = tmp_path / 'docs' / 'README.md'
    guide.parent.mkdir(parents=True, exist_ok=True)
    guide.write_text(
        '- Historical migration note: docs/ssot was the former root.\n',
        encoding='utf-8',
    )

    issues = module._collect_path_guidance_issues(tmp_path, targets=('docs/README.md',))

    assert issues == []


def test_collect_path_guidance_issues_allows_stale_root_in_command_like_inline_code(
    tmp_path: Path,
) -> None:
    guide = tmp_path / 'docs' / 'README.md'
    guide.parent.mkdir(parents=True, exist_ok=True)
    guide.write_text(
        '| Step | Command |\n'
        '| --- | --- |\n'
        '| BI-01 | `di-effect docs check governance registry-validation docs/ssot` |\n',
        encoding='utf-8',
    )

    issues = module._collect_path_guidance_issues(tmp_path, targets=('docs/README.md',))

    assert issues == []


def test_collect_path_guidance_issues_flags_stale_root_in_non_command_inline_code(
    tmp_path: Path,
) -> None:
    guide = tmp_path / 'docs' / 'README.md'
    guide.parent.mkdir(parents=True, exist_ok=True)
    guide.write_text('- Active root label: `docs/ssot direct edits`.\n', encoding='utf-8')

    issues = module._collect_path_guidance_issues(tmp_path, targets=('docs/README.md',))

    assert len(issues) == 1
    assert 'stale noncanonical path root "docs/ssot"' in issues[0]


def test_collect_path_guidance_issues_flags_windows_host_absolute_path(tmp_path: Path) -> None:
    guide = tmp_path / 'AGENTS.md'
    guide.write_text(
        '- Skill file: file:///Users/Administrator/AppData/Local/Codex/skills/example/SKILL.md\n',
        encoding='utf-8',
    )

    issues = module._collect_path_guidance_issues(tmp_path, targets=('AGENTS.md',))

    assert len(issues) == 1
    assert 'host-specific absolute path' in issues[0]


def test_collect_path_guidance_issues_flags_home_directory_absolute_path(tmp_path: Path) -> None:
    guide = tmp_path / 'README.md'
    guide.write_text(
        '- Mirror lives at file:///home/alice/projects/di-effect/docs/README.md\n',
        encoding='utf-8',
    )

    issues = module._collect_path_guidance_issues(tmp_path, targets=('README.md',))

    assert len(issues) == 1
    assert 'host-specific absolute path' in issues[0]


def test_collect_path_guidance_issues_scans_githooks_readme_by_default(tmp_path: Path) -> None:
    guide = tmp_path / '.githooks' / 'README.md'
    guide.parent.mkdir(parents=True, exist_ok=True)
    guide.write_text(
        '- Mirror lives at file:///Users/alice/projects/di-effect/.githooks/README.md\n',
        encoding='utf-8',
    )

    issues = module._collect_path_guidance_issues(tmp_path)

    assert len(issues) == 1
    assert issues[0].startswith('.githooks/README.md:1:')
    assert 'host-specific absolute path' in issues[0]


def test_collect_path_guidance_issues_scans_root_entrypoint_readmes_by_default(
    tmp_path: Path,
) -> None:
    rel_paths = ('packages/README.md', 'system/README.md', 'tests/README.md')
    for rel_path in rel_paths:
        guide = tmp_path / rel_path
        guide.parent.mkdir(parents=True, exist_ok=True)
        guide.write_text(
            f'- Mirror lives at file:///Users/alice/projects/di-effect/{rel_path}\n',
            encoding='utf-8',
        )

    issues = module._collect_path_guidance_issues(tmp_path)

    assert len(issues) == len(rel_paths)
    assert {issue.split(':', maxsplit=2)[0] for issue in issues} == set(rel_paths)
    assert all('host-specific absolute path' in issue for issue in issues)


def test_default_target_sets_include_all_shared_root_guidance_targets() -> None:
    targets = set(ROOT_GUIDANCE_DOC_TARGETS)

    assert targets <= set(module.LINK_TARGETS)
    assert targets <= set(module.STALE_PATH_TARGETS)
    assert targets <= set(module.HOST_PATH_TARGETS)


def test_collect_path_guidance_issues_ignores_host_absolute_paths_inside_code_fences(
    tmp_path: Path,
) -> None:
    guide = tmp_path / 'README.md'
    guide.write_text(
        '```text\n'
        'file:///Users/Administrator/AppData/Local/Codex/skills/example/SKILL.md\n'
        'file:///Users/alice/projects/di-effect/README.md\n'
        '```\n',
        encoding='utf-8',
    )

    issues = module._collect_path_guidance_issues(tmp_path, targets=('README.md',))

    assert issues == []


def test_collect_path_guidance_issues_does_not_flag_urls_or_repo_protocol_uris(
    tmp_path: Path,
) -> None:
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

    issues = module._collect_path_guidance_issues(tmp_path, targets=('README.md',))

    assert issues == []


def test_collect_path_guidance_issues_ignores_linked_paths_and_placeholders(tmp_path: Path) -> None:
    guide = tmp_path / 'skills' / 'README.md'
    target = tmp_path / 'AGENTS.md'
    reference_target = tmp_path / '.config' / 'tooling' / 'repo' / 'semantic_naming.toml'
    target.write_text('# agents\n', encoding='utf-8')
    reference_target.parent.mkdir(parents=True, exist_ok=True)
    write_toml_text_file(reference_target, '[meta]\n')
    guide.parent.mkdir(parents=True, exist_ok=True)
    guide.write_text(
        '\n'.join(
            [
                '- Root entrypoint: [`AGENTS.md`](../AGENTS.md)',
                '- Naming policy: [`.config/tooling/repo/semantic_naming.toml`][ref-1]',
                '- Machine interface: `skills/<skill>/agents/interface.yaml`',
                '',
                '[ref-1]: ../.config/tooling/repo/semantic_naming.toml',
            ]
        )
        + '\n',
        encoding='utf-8',
    )

    issues = module._collect_path_guidance_issues(tmp_path, targets=('skills/README.md',))

    assert issues == []


def test_collect_path_guidance_issues_ignores_bare_filenames_outside_navigation_context(
    tmp_path: Path,
) -> None:
    guide = tmp_path / 'docs' / 'guides' / 'design' / 'design-style-guide.md'
    guide.parent.mkdir(parents=True, exist_ok=True)
    guide.write_text(
        '- Allowed exceptions: `README.md`, `adr-template.md`, `REGISTRY.md`.\n',
        encoding='utf-8',
    )

    issues = module._collect_path_guidance_issues(
        tmp_path,
        targets=('docs/guides/design/design-style-guide.md',),
    )

    assert issues == []


def test_resolve_cli_targets_expands_directories_and_deduplicates(tmp_path: Path) -> None:
    doc_root = tmp_path / 'docs'
    first = doc_root / 'guide.md'
    second = doc_root / 'nested' / 'reference.md'
    first.parent.mkdir(parents=True, exist_ok=True)
    second.parent.mkdir(parents=True, exist_ok=True)
    first.write_text('# guide\n', encoding='utf-8')
    second.write_text('# ref\n', encoding='utf-8')

    targets = module._resolve_cli_targets(
        tmp_path,
        ['docs', 'docs/nested/reference.md', 'missing.md'],
    )

    assert set(targets) == {'docs/guide.md', 'docs/nested/reference.md'}
    assert len(targets) == 2
