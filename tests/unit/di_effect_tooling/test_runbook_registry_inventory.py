"""Tests for di_effect_tooling.repo.runbook_registry_inventory."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

from di_effect_tooling.repo import runbook_registry_inventory as module

# ============================================================================
# Tests
# ============================================================================


def test_resolve_runbook_registry_prefers_current_path(tmp_path: Path):
    current = tmp_path / 'docs' / 'guides' / 'reference' / 'runbook-registry.md'
    current.parent.mkdir(parents=True, exist_ok=True)
    current.write_text('# Runbook\n', encoding='utf-8')

    resolved = module.resolve_runbook_registry(tmp_path)

    assert resolved == current


def test_load_runbook_cli_inventory_parses_curated_block(tmp_path: Path):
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
                '| `python -m demo` | Demo | [`scripts/run/demo.py`](../../../scripts/run/demo.py) |',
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
            'source': '[`scripts/run/demo.py`](../../../scripts/run/demo.py)',
        }
    ]
