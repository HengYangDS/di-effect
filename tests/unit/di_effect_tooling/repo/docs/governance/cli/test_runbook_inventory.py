"""Regression tests for the package-owned runbook inventory sync CLI."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

import pytest

import di_effect_tooling.repo.docs.governance.cli.runbook_inventory as sync_cli_inventory
from di_effect_tooling.cli.metadata.inventory.entry import CliEntry
from tests._namespace import TestNamespace

# ============================================================================
# Tests
# ============================================================================


def test_render_updated_runbook_preserves_unrelated_content(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    runbook = Path('docs/guides/reference/runbook-registry.md')
    content = (
        '# Runbook Registry\n\n'
        '<!-- CLI-INVENTORY:START -->\n'
        '| Old | Purpose | Source |\n'
        '<!-- CLI-INVENTORY:END -->\n\n'
        '## Runbook: Environment Setup\n\n\n'
        'Outside block spacing should stay untouched.\n'
    )
    monkeypatch.setattr(
        sync_cli_inventory,
        '_build_formatted_table',
        lambda **_kwargs: [
            '| Command | Purpose | Example | Source |',
            '| --- | --- | --- | --- |',
            '| `python -m demo` | Demo | `python -m demo --safe` | `demo.py` |',
        ],
    )
    monkeypatch.setattr(
        sync_cli_inventory,
        'format_strict_markdown',
        lambda _path, text, *, config_dir=None: text,
    )
    updated = sync_cli_inventory._render_updated_runbook(  # noqa: SLF001
        content=content,
        runbook=runbook,
        config_dir=None,
    )
    assert updated == (
        '# Runbook Registry\n\n'
        '<!-- CLI-INVENTORY:START -->\n'
        '| Command | Purpose | Example | Source |\n'
        '| --- | --- | --- | --- |\n'
        '| `python -m demo` | Demo | `python -m demo --safe` | `demo.py` |\n'
        '<!-- CLI-INVENTORY:END -->\n\n'
        '## Runbook: Environment Setup\n\n\n'
        'Outside block spacing should stay untouched.\n'
    )


def test_render_updated_runbook_preserves_marker_padding(monkeypatch: pytest.MonkeyPatch) -> None:
    runbook = Path('docs/guides/reference/runbook-registry.md')
    content = (
        '# Runbook Registry\n\n'
        '<!-- CLI-INVENTORY:START -->\n\n'
        '| Old | Purpose | Source |\n\n'
        '<!-- CLI-INVENTORY:END -->\n'
    )
    monkeypatch.setattr(
        sync_cli_inventory,
        '_build_formatted_table',
        lambda **_kwargs: [
            '| Command | Purpose | Example | Source |',
            '| --- | --- | --- | --- |',
        ],
    )
    monkeypatch.setattr(
        sync_cli_inventory,
        'format_strict_markdown',
        lambda _path, text, *, config_dir=None: text,
    )
    updated = sync_cli_inventory._render_updated_runbook(  # noqa: SLF001
        content=content,
        runbook=runbook,
        config_dir=None,
    )
    assert updated == (
        '# Runbook Registry\n\n'
        '<!-- CLI-INVENTORY:START -->\n\n'
        '| Command | Purpose | Example | Source |\n'
        '| --- | --- | --- | --- |\n\n'
        '<!-- CLI-INVENTORY:END -->\n'
    )


def test_run_check_ignores_outside_block_formatting_drift(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    runbook = tmp_path / 'docs' / 'guides' / 'reference' / 'runbook-registry.md'
    runbook.parent.mkdir(parents=True, exist_ok=True)
    runbook.write_text(
        '# Runbook Registry\n\n'
        '<!-- CLI-INVENTORY:START -->\n'
        '| Command | Purpose | Example | Source |\n'
        '| --- | --- | --- | --- |\n'
        '| `python -m demo` | Demo | `python -m demo --safe` | `demo.py` |\n'
        '<!-- CLI-INVENTORY:END -->\n\n'
        '## Runbook: Environment Setup\n\n\n'
        'Outside block spacing should stay untouched.\n',
        encoding='utf-8',
    )

    monkeypatch.setattr(sync_cli_inventory, 'repo_root', lambda: tmp_path)
    monkeypatch.setattr(sync_cli_inventory, 'resolve_mdformat_config_dir', lambda _root: None)
    monkeypatch.setattr(
        sync_cli_inventory,
        'format_strict_markdown',
        lambda _path, text, *, config_dir=None: text.replace('\n\n\n', '\n\n'),
    )
    monkeypatch.setattr(
        sync_cli_inventory,
        '_build_formatted_table',
        lambda **_kwargs: [
            '| Command | Purpose | Example | Source |',
            '| --- | --- | --- | --- |',
            '| `python -m demo` | Demo | `python -m demo --safe` | `demo.py` |',
        ],
    )

    code = sync_cli_inventory._run(  # noqa: SLF001
        TestNamespace(check=True, cache=False, cache_path=None),
    )

    assert code == 0


def test_compute_fingerprint_tracks_command_plane_registry_payloads(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    runbook = tmp_path / 'docs' / 'guides' / 'reference' / 'runbook-registry.md'
    runbook.parent.mkdir(parents=True, exist_ok=True)
    runbook.write_text('# Runbook Registry\n', encoding='utf-8')
    manifest = tmp_path / 'catalog.json'
    extension = tmp_path / 'extensions' / 'workspace_recovery.json'
    extension.parent.mkdir(parents=True)
    manifest.write_text('{}\n', encoding='utf-8')
    extension.write_text('{}\n', encoding='utf-8')
    captured_paths = []
    append_path_content_tokens = sync_cli_inventory.append_path_content_tokens

    def _capture_path_content_tokens(
        tokens: object,
        paths: object,
        *,
        root: object = None,
        label: object = None,
    ) -> object:
        paths = tuple(paths)
        captured_paths.extend(paths)
        return append_path_content_tokens(tokens, paths, root=root, label=label)

    monkeypatch.setattr(sync_cli_inventory, '_source_token', lambda _root: 'source')
    monkeypatch.setattr(
        sync_cli_inventory,
        'iter_cli_command_plane_registry_payload_paths',
        lambda: (manifest, extension),
    )
    monkeypatch.setattr(
        sync_cli_inventory.inventory_docstrings,
        'collect_cli_docstring_fingerprints',
        lambda _root: (),
    )
    monkeypatch.setattr(
        sync_cli_inventory,
        'append_path_content_tokens',
        _capture_path_content_tokens,
    )

    fingerprint = sync_cli_inventory._compute_fingerprint(  # noqa: SLF001
        tmp_path,
        runbook,
        None,
    )

    assert fingerprint
    assert manifest in captured_paths
    assert extension in captured_paths


def test_build_table_keeps_source_cell_plain_when_target_is_missing(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    runbook = tmp_path / 'docs' / 'guides' / 'reference' / 'runbook-registry.md'
    runbook.parent.mkdir(parents=True, exist_ok=True)
    runbook.write_text('# Runbook\n', encoding='utf-8')

    monkeypatch.setattr(sync_cli_inventory, 'repo_root', lambda: tmp_path)
    monkeypatch.setattr(
        sync_cli_inventory.inventory_build,
        'build_cli_inventory',
        lambda _root: [
            CliEntry(
                'python -m demo',
                'Demo',
                'packages/di-effect-tooling/src/di_effect_tooling/repo/commands/checks/demo.py',
            )
        ],
    )

    lines = sync_cli_inventory._build_table(runbook=runbook)  # noqa: SLF001

    assert lines == [
        '| Command | Purpose | Example | Source |',
        '| --- | --- | --- | --- |',
        '| `python -m demo` | Demo | `python -m demo` | `packages/di-effect-tooling/src/di_effect_tooling/repo/commands/checks/demo.py` |',
    ]


def test_build_formatted_table_falls_back_when_mdformat_runtime_is_unavailable(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    runbook = tmp_path / 'docs' / 'guides' / 'reference' / 'runbook-registry.md'
    runbook.parent.mkdir(parents=True, exist_ok=True)
    runbook.write_text('# Runbook\n', encoding='utf-8')

    monkeypatch.setattr(
        sync_cli_inventory,
        '_build_table',
        lambda **_kwargs: [
            '| Command | Purpose | Example | Source |',
            '| --- | --- | --- | --- |',
            '| `di-effect demo` | Demo | `di-effect demo` | `demo.py` |',
        ],
    )
    monkeypatch.setattr(
        sync_cli_inventory,
        'format_strict_markdown',
        lambda _path, _text, *, config_dir=None: (_ for _ in ()).throw(
            RuntimeError('mdformat runtime is unavailable in the current interpreter')
        ),
    )

    lines = sync_cli_inventory._build_formatted_table(  # noqa: SLF001
        path=runbook,
        config_dir=None,
    )

    assert lines == [
        '| Command | Purpose | Example | Source |',
        '| --- | --- | --- | --- |',
        '| `di-effect demo` | Demo | `di-effect demo` | `demo.py` |',
    ]


def test_render_updated_runbook_does_not_require_whole_doc_mdformat(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    runbook = Path('docs/guides/reference/runbook-registry.md')
    content = (
        '# Runbook Registry\n\n'
        '<!-- CLI-INVENTORY:START -->\n'
        '| Old | Purpose | Source |\n'
        '<!-- CLI-INVENTORY:END -->\n'
    )
    monkeypatch.setattr(
        sync_cli_inventory,
        '_build_formatted_table',
        lambda **_kwargs: [
            '| Command | Purpose | Example | Source |',
            '| --- | --- | --- | --- |',
        ],
    )
    monkeypatch.setattr(
        sync_cli_inventory,
        'format_strict_markdown',
        lambda _path, _text, *, config_dir=None: (_ for _ in ()).throw(
            RuntimeError('mdformat runtime is unavailable in the current interpreter')
        ),
    )

    updated = sync_cli_inventory._render_updated_runbook(  # noqa: SLF001
        content=content,
        runbook=runbook,
        config_dir=runbook.parent,
    )

    assert updated == (
        '# Runbook Registry\n\n'
        '<!-- CLI-INVENTORY:START -->\n'
        '| Command | Purpose | Example | Source |\n'
        '| --- | --- | --- | --- |\n'
        '<!-- CLI-INVENTORY:END -->\n'
    )
