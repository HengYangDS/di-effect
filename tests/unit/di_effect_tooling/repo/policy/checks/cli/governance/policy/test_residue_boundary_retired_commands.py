"""Tests for retired command markers in residue-boundary."""

# ============================================================================
# Imports
# ============================================================================

import di_effect_tooling.repo.policy.checks.cli.governance.policy.boundaries.residue as check_residue_boundary

# ============================================================================
# Tests
# ============================================================================


def test_collect_issues_flags_retired_python_module_commands() -> None:
    module_command = 'python -m '
    tooling_package = 'di_effect_' + 'tooling'
    cli_package = 'di_effect_' + 'cli'
    compat_segment = 'com' + 'pat'
    line_map = {
        'tests/unit/di_effect_tooling/test_cli_inventory.py': [
            (
                598,
                f"assert '{module_command}{tooling_package}.repo.commands.checks."
                f"{compat_segment}.imports' not in commands",
            ),
            (599, f"command = '{module_command}{tooling_package}.repo.commands.checks.demo'"),
        ],
        'packages/demo.py': [
            (12, f"command = '{module_command}{cli_package}.doctor control-plane'"),
            (13, f"command = '{module_command}demo'"),
        ],
    }

    issues = check_residue_boundary._collect_issues(line_map)  # noqa: SLF001

    assert issues == [
        'packages/demo.py:12 contains retired python module command marker',
        (
            'tests/unit/di_effect_tooling/test_cli_inventory.py:598 contains retired python '
            'module command marker'
        ),
    ]
