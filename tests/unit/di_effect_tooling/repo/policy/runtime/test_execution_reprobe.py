"""Tests for generated-artifact policy reprobe rules."""

# ============================================================================
# Imports
# ============================================================================

import di_effect_tooling.repo.policy.runtime.execution.reprobe as module

# ============================================================================
# Tests
# ============================================================================


def test_quality_tool_inventory_check_builds_sync_then_check_reprobe_steps() -> None:
    reprobe_steps = module._build_reprobe_steps(  # noqa: SLF001
        {
            'command': [
                'python',
                '-m',
                'di_effect_tooling.repo.quality_tool_inventory.cli.generate',
                '--check',
            ],
        }
    )

    assert reprobe_steps is not None
    sync_step, check_step = reprobe_steps
    assert sync_step == {
        'label': 'Reprobe quality tooling inventory sync',
        'command': ['di-effect', 'repo', 'quality-inventory', 'generate'],
    }
    assert check_step == {
        'label': 'Reprobe quality tooling inventory check',
        'command': ['di-effect', 'repo', 'quality-inventory', 'generate', '--check'],
    }
