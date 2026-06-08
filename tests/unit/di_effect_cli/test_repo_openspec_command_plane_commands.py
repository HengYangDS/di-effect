"""Tests for repo OpenSpec command-plane bindings."""

# ============================================================================
# Imports
# ============================================================================

from typer.testing import CliRunner

import di_effect_cli.doctor.runtime.app as doctor_app
from tests._cli_output import invoke_with_stable_terminal
from tests._cli_output import unwrapped_plain_output

# ============================================================================
# Test Data
# ============================================================================

runner = CliRunner()

# ============================================================================
# Tests
# ============================================================================


def test_repo_openspec_command_plane_help_surfaces_new_commands() -> None:
    app = doctor_app.build_app()

    cases = {
        ('repo', 'openspec', '--help'): (
            'official',
            'archive-layout',
            'control-plane-audit',
            'profile-repair',
            'routing-signals',
        ),
        ('repo', 'openspec', 'check', 'artifact-paths', '--help'): (
            'repo openspec check artifact-paths',
            '--log-json',
        ),
        ('repo', 'openspec', 'check', 'capability-profiles', '--help'): (
            'repo openspec check capability-profiles',
            '--log-json',
        ),
        ('repo', 'openspec', 'check', 'change-completeness', '--help'): (
            'repo openspec check change-completeness',
            '--log-json',
        ),
        ('repo', 'openspec', 'check', 'live-spec-diff', '--help'): (
            'repo openspec check live-spec-diff',
            '--log-json',
        ),
        ('repo', 'openspec', 'check', 'spec-topology', '--help'): (
            'repo openspec check spec-topology',
            '--log-json',
        ),
        ('repo', 'openspec', 'check', 'spec-deltas', '--help'): (
            'repo openspec check spec-deltas',
            '--log-json',
        ),
        ('repo', 'openspec', 'routing-signals', '--help'): (
            'repo openspec routing-signals',
            '--output-json',
            '--output-markdown',
        ),
        ('repo', 'openspec', 'control-plane-audit', '--help'): (
            'repo openspec control-plane-audit',
            '--output-json',
            '--output-markdown',
        ),
        ('repo', 'openspec', 'profile-repair', 'plan', '--help'): (
            'repo openspec profile-repair plan',
            '--output-json',
            '--output-markdown',
            '--max-markdown-candidates',
        ),
    }

    for argv, expected_tokens in cases.items():
        result = invoke_with_stable_terminal(runner, app, list(argv))
        assert result.exit_code == 0
        output = unwrapped_plain_output(result.output)
        for token in expected_tokens:
            assert token in output
