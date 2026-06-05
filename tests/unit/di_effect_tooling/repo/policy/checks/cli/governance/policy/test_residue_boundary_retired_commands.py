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


def test_collect_issues_flags_retired_env_bootstrap_commands() -> None:
    module_command = 'python -m '
    tooling_package = 'di_effect_' + 'tooling'
    cli_package = 'di_effect_' + 'cli'
    bootstrap_module = 'repo_path_' + 'bootstrap'
    line_map = {
        'justfile': [
            (8, f'{module_command}{bootstrap_module} env'),
            (9, 'di-effect env apply'),
        ],
        'docs/guides/reference/runbook-registry.md': [
            (18, f'{module_command}{tooling_package}.repo.host_env python --ensure'),
            (19, f'{module_command}{cli_package}.doctor policy run'),
        ],
        'packages/demo.py': [
            (12, f'{module_command}{tooling_package}.repo.requirements.control'),
            (13, f'{module_command}demo'),
        ],
    }

    issues = check_residue_boundary._collect_issues(line_map)  # noqa: SLF001

    assert issues == [
        'docs/guides/reference/runbook-registry.md:18 contains retired env bootstrap command marker',
        'justfile:8 contains retired env bootstrap command marker',
        'packages/demo.py:12 contains retired env bootstrap command marker',
    ]
