"""Tests for di_effect_tooling.repo.docs.governance.runbook_registry."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

import di_effect_tooling.repo.docs.governance.runbook_registry as module

# ============================================================================
# Tests
# ============================================================================


def test_resolve_runbook_registry_prefers_current_path(tmp_path: Path) -> None:
    current = tmp_path / 'docs' / 'guides' / 'reference' / 'runbook-registry.md'
    current.parent.mkdir(parents=True, exist_ok=True)
    current.write_text('# Runbook\n', encoding='utf-8')

    resolved = module.resolve_runbook_registry(tmp_path)

    assert resolved == current


def test_load_runbook_cli_inventory_parses_curated_block(tmp_path: Path) -> None:
    runbook = tmp_path / 'docs' / 'guides' / 'reference' / 'runbook-registry.md'
    runbook.parent.mkdir(parents=True, exist_ok=True)
    runbook.write_text(
        '\n'.join(
            [
                '# Runbook Registry',
                '',
                '<!-- CLI-INVENTORY:START -->',
                '| Command | Purpose | Example | Source |',
                '| --- | --- | --- | --- |',
                '| `di-effect test changed` | Demo | `di-effect test changed --working-tree-scope` | [`packages/di-effect-tooling/src/di_effect_tooling/repo/commands/run/demo.py`](../../../packages/di-effect-tooling/src/di_effect_tooling/repo/commands/run/demo.py) |',  # noqa: E501
                '<!-- CLI-INVENTORY:END -->',
                '',
            ]
        ),
        encoding='utf-8',
    )

    rows = module.load_runbook_cli_inventory(runbook)

    assert rows == [
        {
            'command': '`di-effect test changed`',
            'purpose': 'Demo',
            'example': '`di-effect test changed --working-tree-scope`',
            'source': '[`packages/di-effect-tooling/src/di_effect_tooling/repo/commands/run/demo.py`](../../../packages/di-effect-tooling/src/di_effect_tooling/repo/commands/run/demo.py)',
        }
    ]


def test_load_runbook_cli_inventory_backfills_example_for_retired_three_column_tables(
    tmp_path: Path,
) -> None:
    runbook = tmp_path / 'docs' / 'guides' / 'reference' / 'runbook-registry.md'
    runbook.parent.mkdir(parents=True, exist_ok=True)
    runbook.write_text(
        '\n'.join(
            [
                '# Runbook Registry',
                '',
                '<!-- CLI-INVENTORY:START -->',
                '| Command | Purpose | Source |',
                '| --- | --- | --- |',
                '| `python -m demo` | Demo | [`packages/di-effect-tooling/src/di_effect_tooling/repo/commands/run/demo.py`](../../../packages/di-effect-tooling/src/di_effect_tooling/repo/commands/run/demo.py) |',
                '<!-- CLI-INVENTORY:END -->',
                '',
            ]
        ),
        encoding='utf-8',
    )

    rows = module.load_runbook_cli_inventory(runbook)

    assert rows == [
        {
            'command': '`python -m demo`',
            'purpose': 'Demo',
            'example': '`python -m demo`',
            'source': '[`packages/di-effect-tooling/src/di_effect_tooling/repo/commands/run/demo.py`](../../../packages/di-effect-tooling/src/di_effect_tooling/repo/commands/run/demo.py)',
        }
    ]


def test_load_runbook_cli_inventory_preserves_escaped_pipe_literals(tmp_path: Path) -> None:
    runbook = tmp_path / 'docs' / 'guides' / 'reference' / 'runbook-registry.md'
    runbook.parent.mkdir(parents=True, exist_ok=True)
    runbook.write_text(
        '\n'.join(
            [
                '# Runbook Registry',
                '',
                '<!-- CLI-INVENTORY:START -->',
                '| Command | Purpose | Example | Source |',
                '| --- | --- | --- | --- |',
                '| `di-effect demo` | Demo | `di-effect demo --format json \\| jq .items[]` | [`packages/di-effect-tooling/src/di_effect_tooling/repo/commands/run/demo.py`](../../../packages/di-effect-tooling/src/di_effect_tooling/repo/commands/run/demo.py) |',  # noqa: E501
                '<!-- CLI-INVENTORY:END -->',
                '',
            ]
        ),
        encoding='utf-8',
    )

    rows = module.load_runbook_cli_inventory(runbook)

    assert rows[0]['example'] == '`di-effect demo --format json | jq .items[]`'
