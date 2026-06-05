"""Tests for the control-plane CLI command surface."""

# ============================================================================
# Imports
# ============================================================================

from di_effect_cli.control_plane.__main__ import build_app

# ============================================================================
# Tests
# ============================================================================


def test_control_plane_root_commands_do_not_expose_project_surface() -> None:
    app = build_app()

    command_names = {command.name for command in app.registered_commands}

    assert 'status' in command_names
    assert 'project' not in command_names
