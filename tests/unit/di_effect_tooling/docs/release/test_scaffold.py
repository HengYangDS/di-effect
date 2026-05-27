"""Tests for release notes scaffolding."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

import pytest
from typer.testing import CliRunner

import di_effect_tooling.docs.release.scaffold as module
import di_effect_tooling.repo.package.release_history as release_history_module
from tests._cli_output import invoke_with_stable_terminal
from tests._cli_output import unwrapped_plain_output
from tests._factories import capture_write_text_path
from tests._namespace import TestNamespace
from tests._tooling_reporting_support import capture_emit_lines

# ============================================================================
# Private Helpers
# ============================================================================


def _write_repo(tmp_path: Path) -> None:
    """Materialize the minimum repo surfaces needed for release notes scaffolding."""
    release_root = tmp_path / 'docs' / 'operations' / 'release'
    release_root.mkdir(parents=True, exist_ok=True)
    changelog = tmp_path / release_history_module.PACKAGE_RELEASE_HISTORY_CHANGELOG_PATH
    changelog.parent.mkdir(parents=True, exist_ok=True)
    changelog.write_text(
        '\n'.join(
            [
                '## [Unreleased]',
                f'### {release_history_module.PACKAGE_RELEASE_HISTORY_SUMMARY_HEADING}',
                '- [di-effect-core](packages/di-effect-core/README.md)',
                '',
                '## [0.3.1] - 2026-04-18',
                f'### {release_history_module.PACKAGE_RELEASE_HISTORY_SUMMARY_HEADING}',
                '- [di-effect-core](packages/di-effect-core/README.md): runtime reset',
                '- [di-effect-data](packages/di-effect-data/README.md): data runtime tightening',
            ]
        )
        + '\n',
        encoding='utf-8',
    )
    for package_name in ('di-effect-core', 'di-effect-data'):
        readme = tmp_path / 'packages' / package_name / 'README.md'
        readme.parent.mkdir(parents=True, exist_ok=True)
        readme.write_text(f'# {package_name}\n', encoding='utf-8')
    hub_readme = release_root / 'README.md'
    hub_readme.write_text(
        '\n'.join(
            [
                '# Release Hub',
                '',
                '- **Status**: Active',
                '- **Last Updated**: 2026-04-17',
                '',
                *release_history_module.render_release_history_hub_current_example_lines('0.3.0'),
                '',
            ]
        ),
        encoding='utf-8',
    )


# ============================================================================
# Tests
# ============================================================================


def test_run_scaffolds_release_notes_from_changelog_order(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    _write_repo(tmp_path)
    calls = []

    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)
    monkeypatch.setattr(
        module,
        '_refresh_docos_outputs',
        lambda root, *, rel_path: calls.append((root, rel_path)),
    )

    code = module._run(  # noqa: SLF001
        TestNamespace(
            version='0.3.1',
            release_date='2026-04-18',
            last_updated='2026-04-18',
            status='Draft',
            merge_commit='abc123',
            dry_run=False,
            force=False,
            refresh_docos=True,
        )
    )

    notes = tmp_path / 'docs' / 'operations' / 'release' / 'release-notes-v0.3.1.md'
    content = notes.read_text(encoding='utf-8')
    hub_readme = (tmp_path / 'docs' / 'operations' / 'release' / 'README.md').read_text(
        encoding='utf-8'
    )

    assert code == 0
    assert notes.is_file()
    assert (
        '| [`di-effect-core`](../../../packages/di-effect-core/README.md) | TBD | TBD |' in content
    )
    assert (
        '| [`di-effect-data`](../../../packages/di-effect-data/README.md) | TBD | TBD |' in content
    )
    assert (
        'package-scoped context without scattering release history back into package roots.'
        in content
    )
    assert content.index('di-effect-core') < content.index('di-effect-data')
    assert '[release-notes-v0.3.1.md](release-notes-v0.3.1.md)' in hub_readme
    assert '- **Last Updated**: 2026-04-18' in hub_readme
    assert calls == [(tmp_path, Path('docs/operations/release/release-notes-v0.3.1.md'))]


def test_run_dry_run_does_not_write_or_refresh(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    _write_repo(tmp_path)

    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)
    messages = capture_emit_lines(monkeypatch, module)

    code = module._run(  # noqa: SLF001
        TestNamespace(
            version='v0.3.1',
            release_date='2026-04-18',
            last_updated='2026-04-18',
            status='Draft',
            merge_commit='TBD',
            dry_run=True,
            force=False,
            refresh_docos=True,
        )
    )

    notes = tmp_path / 'docs' / 'operations' / 'release' / 'release-notes-v0.3.1.md'

    assert code == 0
    assert not notes.exists()
    assert messages[0] == 'DRY RUN: docs/operations/release/release-notes-v0.3.1.md'
    assert f'## {release_history_module.PACKAGE_RELEASE_HISTORY_SUMMARY_HEADING}' in messages[1]
    assert (
        messages[2]
        == f'Would update: {release_history_module.PACKAGE_RELEASE_HISTORY_HUB_PATH} -> release-notes-v0.3.1.md'
    )


def test_run_fails_when_release_section_is_missing(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    _write_repo(tmp_path)
    changelog = tmp_path / release_history_module.PACKAGE_RELEASE_HISTORY_CHANGELOG_PATH
    changelog.write_text('## [Unreleased]\n', encoding='utf-8')

    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)
    messages = capture_emit_lines(monkeypatch, module)

    code = module._run(  # noqa: SLF001
        TestNamespace(
            version='0.3.1',
            release_date='2026-04-18',
            last_updated='2026-04-18',
            status='Draft',
            merge_commit='TBD',
            dry_run=False,
            force=False,
            refresh_docos=False,
        )
    )

    assert code == 2
    assert messages == [
        f'changelog release section is missing for version 0.3.1: {release_history_module.PACKAGE_RELEASE_HISTORY_CHANGELOG_PATH}'
    ]


def test_run_refuses_to_overwrite_without_force(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    _write_repo(tmp_path)
    notes = tmp_path / 'docs' / 'operations' / 'release' / 'release-notes-v0.3.1.md'
    notes.parent.mkdir(parents=True, exist_ok=True)
    notes.write_text('existing\n', encoding='utf-8')

    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)
    messages = capture_emit_lines(monkeypatch, module)

    code = module._run(  # noqa: SLF001
        TestNamespace(
            version='0.3.1',
            release_date='2026-04-18',
            last_updated='2026-04-18',
            status='Draft',
            merge_commit='TBD',
            dry_run=False,
            force=False,
            refresh_docos=False,
        )
    )

    assert code == 1
    assert messages == ['File already exists: docs/operations/release/release-notes-v0.3.1.md']


def test_normalize_date_defaults_to_local_today(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(module, '_today', lambda: '2026-04-18')

    result = module._normalize_date(None)  # noqa: SLF001

    assert result == '2026-04-18'


def test_refresh_docos_outputs_updates_registry_catalog_and_toctree(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    _write_repo(tmp_path)
    calls = {}
    notes = tmp_path / 'docs' / 'operations' / 'release' / 'release-notes-v0.3.1.md'
    notes.write_text('# Release Notes - di-effect v0.3.1\n', encoding='utf-8')
    guide = tmp_path / 'docs' / 'guides' / 'guide.md'
    guide.parent.mkdir(parents=True, exist_ok=True)
    guide.write_text('# Guide\n', encoding='utf-8')

    def _fake_materialize(root: object, **kwargs: object) -> object:  # noqa: ANN001
        calls['registry_root'] = root
        calls['registry_kwargs'] = dict(kwargs)
        return {'cached': False}

    def _fake_catalog(root: object) -> object:  # noqa: ANN001
        calls['catalog_root'] = root
        return root / 'docs' / '_meta' / 'catalog.json'

    monkeypatch.setattr(module, 'materialize_registry', _fake_materialize)
    monkeypatch.setattr(module, 'generate_catalog', _fake_catalog)

    module._refresh_docos_outputs(  # noqa: SLF001
        tmp_path,
        rel_path=Path('docs/operations/release/release-notes-v0.3.1.md'),
    )

    toctree = (tmp_path / 'docs' / '_generated' / 'all_docs.rst').read_text(encoding='utf-8')

    assert calls == {
        'registry_root': tmp_path,
        'registry_kwargs': {
            'source': 'filesystem',
            'prune': True,
            'paths': [Path('docs/operations/release/release-notes-v0.3.1.md')],
        },
        'catalog_root': tmp_path,
    }
    assert '../guides/guide' in toctree
    assert '../operations/release/CHANGELOG' not in toctree
    assert '../operations/release/release-notes-v0.3.1' in toctree


def test_generate_docs_toctree_uses_shared_text_helper(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    docs_root = tmp_path / 'docs'
    (docs_root / 'index.rst').parent.mkdir(parents=True, exist_ok=True)
    (docs_root / 'index.rst').write_text('root\n', encoding='utf-8')
    guide_path = docs_root / 'guides' / 'guide.md'
    guide_path.parent.mkdir(parents=True, exist_ok=True)
    guide_path.write_text('# Guide\n', encoding='utf-8')
    captured = {}

    monkeypatch.setattr(module, 'write_text_path', capture_write_text_path(captured))

    module._generate_docs_toctree(tmp_path)  # noqa: SLF001

    assert captured == {
        'path': docs_root / '_generated' / 'all_docs.rst',
        'content': 'All Docs\n========\n\n.. toctree::\n   :maxdepth: 1\n\n   ../guides/guide\n',
        'kwargs': {'encoding': 'utf-8', 'newline': '\n'},
    }


def test_render_updated_release_hub_readme_rejects_missing_current_example(
    tmp_path: Path,
) -> None:
    _write_repo(tmp_path)
    hub_readme = tmp_path / 'docs' / 'operations' / 'release' / 'README.md'
    hub_readme.write_text('# Release Hub\n', encoding='utf-8')

    try:
        module._render_updated_release_hub_readme(  # noqa: SLF001
            tmp_path,
            version='0.3.1',
            last_updated='2026-04-18',
        )
    except ValueError as exc:
        assert str(exc) == (
            'release hub README current example link missing or malformed: '
            'docs/operations/release/README.md'
        )
    else:  # pragma: no cover
        raise AssertionError('expected ValueError')


def test_cli_passes_arguments_to_runner(monkeypatch: pytest.MonkeyPatch) -> None:
    captured = {}

    def _fake_run(args: object) -> int:  # noqa: ANN001
        captured['version'] = args.version
        captured['refresh_docos'] = args.refresh_docos
        return 0

    monkeypatch.setattr(module, '_run', _fake_run)
    monkeypatch.setattr(
        module, 'prepare_cli_args', lambda _ctx, **kwargs: TestNamespace(**kwargs), raising=False
    )

    result = CliRunner().invoke(module.app, ['0.3.1', '--no-refresh-docos'])

    assert result.exit_code == 0, result.output
    assert captured == {
        'version': '0.3.1',
        'refresh_docos': False,
    }


def test_cli_help_marks_scaffold_as_lower_level() -> None:
    result = invoke_with_stable_terminal(CliRunner(), module.app, ['--help'])

    assert result.exit_code == 0, result.output
    output = unwrapped_plain_output(result.output).lower()
    assert 'lower-level release-notes scaffold command' in output
    assert 'prefer `prepare`' in output
    assert 'normal release flow' in output
