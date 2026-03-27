"""Regression tests for scripts.sync.sync_cli_inventory."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from types import SimpleNamespace

from di_effect_tooling.cli.inventory import CliEntry
from scripts.sync import sync_cli_inventory

# ============================================================================
# Tests
# ============================================================================


def test_render_updated_runbook_preserves_unrelated_content(monkeypatch):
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
            '| Command | Purpose | Source |',
            '| --- | --- | --- |',
            '| `python -m demo` | Demo | `demo.py` |',
        ],
    )
    monkeypatch.setattr(
        sync_cli_inventory,
        'format_markdown',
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
        '| Command | Purpose | Source |\n'
        '| --- | --- | --- |\n'
        '| `python -m demo` | Demo | `demo.py` |\n'
        '<!-- CLI-INVENTORY:END -->\n\n'
        '## Runbook: Environment Setup\n\n\n'
        'Outside block spacing should stay untouched.\n'
    )


def test_render_updated_runbook_preserves_marker_padding(monkeypatch):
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
        lambda **_kwargs: ['| Command | Purpose | Source |', '| --- | --- | --- |'],
    )
    monkeypatch.setattr(
        sync_cli_inventory,
        'format_markdown',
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
        '| Command | Purpose | Source |\n'
        '| --- | --- | --- |\n\n'
        '<!-- CLI-INVENTORY:END -->\n'
    )


def test_run_check_detects_runbook_formatting_drift(tmp_path: Path, monkeypatch):
    runbook = tmp_path / 'docs' / 'ssot' / 'guides' / 'reference' / 'runbook-registry.md'
    runbook.parent.mkdir(parents=True, exist_ok=True)
    runbook.write_text(
        '# Runbook Registry\n\n'
        '<!-- CLI-INVENTORY:START -->\n'
        '| Command | Purpose | Source |\n'
        '| --- | --- | --- |\n'
        '| `python -m demo` | Demo | `demo.py` |\n'
        '<!-- CLI-INVENTORY:END -->\n\n'
        '## Runbook: Environment Setup\n\n\n'
        'Outside block spacing should stay untouched.\n',
        encoding='utf-8',
    )

    monkeypatch.setattr(sync_cli_inventory, 'repo_root', lambda: tmp_path)
    monkeypatch.setattr(sync_cli_inventory, 'resolve_mdformat_config_dir', lambda _root: None)
    monkeypatch.setattr(
        sync_cli_inventory,
        'format_markdown',
        lambda _path, text, *, config_dir=None: text.replace('\n\n\n', '\n\n'),
    )
    monkeypatch.setattr(
        sync_cli_inventory,
        '_build_formatted_table',
        lambda **_kwargs: [
            '| Command | Purpose | Source |',
            '| --- | --- | --- |',
            '| `python -m demo` | Demo | `demo.py` |',
        ],
    )

    code = sync_cli_inventory._run(  # noqa: SLF001
        SimpleNamespace(check=True, cache=False, cache_path=None),
    )

    assert code == 1


def test_resolve_runbook_registry_prefers_current_path(tmp_path: Path):
    current = tmp_path / 'docs' / 'guides' / 'reference' / 'runbook-registry.md'
    current.parent.mkdir(parents=True, exist_ok=True)
    current.write_text('# Runbook\n', encoding='utf-8')

    resolved = sync_cli_inventory._resolve_runbook_registry(tmp_path)  # noqa: SLF001

    assert resolved == current


def test_resolve_runbook_registry_falls_back_to_legacy_path(tmp_path: Path):
    legacy = tmp_path / 'docs' / 'ssot' / 'guides' / 'reference' / 'runbook-registry.md'
    legacy.parent.mkdir(parents=True, exist_ok=True)
    legacy.write_text('# Runbook\n', encoding='utf-8')

    resolved = sync_cli_inventory._resolve_runbook_registry(tmp_path)  # noqa: SLF001

    assert resolved == legacy


def test_build_table_renders_source_paths_as_markdown_links(tmp_path: Path, monkeypatch):
    runbook = tmp_path / 'docs' / 'guides' / 'reference' / 'runbook-registry.md'
    source = tmp_path / 'scripts' / 'checks' / 'demo.py'
    runbook.parent.mkdir(parents=True, exist_ok=True)
    source.parent.mkdir(parents=True, exist_ok=True)
    runbook.write_text('# Runbook\n', encoding='utf-8')
    source.write_text('print("ok")\n', encoding='utf-8')

    monkeypatch.setattr(sync_cli_inventory, 'repo_root', lambda: tmp_path)
    monkeypatch.setattr(
        sync_cli_inventory.cli_inventory,
        'build_cli_inventory',
        lambda _root: [CliEntry('python -m demo', 'Demo', 'scripts/checks/demo.py')],
    )

    lines = sync_cli_inventory._build_table(runbook=runbook)  # noqa: SLF001

    assert lines == [
        '| Command | Purpose | Source |',
        '| --- | --- | --- |',
        '| `python -m demo` | Demo | [`scripts/checks/demo.py`](../../../scripts/checks/demo.py) |',
    ]
