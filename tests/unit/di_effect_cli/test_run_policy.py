"""Tests for run_policy CLI listing."""

# ============================================================================
# Imports
# ============================================================================

import json

from scripts.run import run_policy as run_policy_module

# ============================================================================
# Tests
# ============================================================================


def test_run_policy_list_json():
    from typer.testing import CliRunner

    result = CliRunner().invoke(run_policy_module.app, ['--list', '--json'])
    assert result.exit_code == 0
    payload = json.loads(result.output)
    assert payload['steps']
    labels = {step['label'] for step in payload['steps']}
    assert 'Check ADR code links' in labels
