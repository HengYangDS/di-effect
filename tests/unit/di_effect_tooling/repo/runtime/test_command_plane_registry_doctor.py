"""Tests for doctor command-plane registry metadata."""

# ============================================================================
# Imports
# ============================================================================

from di_effect_tooling.repo.runtime.command_plane_registry.execution.commands import (
    build_command_plane_group_text,
)
from di_effect_tooling.repo.runtime.command_plane_registry.execution.commands import (
    build_command_plane_tool_text,
)
from di_effect_tooling.repo.runtime.command_plane_registry.resolution.lookup import (
    resolve_command_plane_command_spec_for_tool,
)

# ============================================================================
# Tests
# ============================================================================


def test_doctor_command_group_projects_from_command_plane_registry() -> None:
    assert build_command_plane_group_text('doctor') == 'di-effect doctor'


def test_doctor_public_command_surfaces_resolve_from_command_plane_metadata() -> None:
    expected = {
        'doctor.graph': (('doctor', 'graph'), 'di-effect doctor graph --json'),
        'doctor.plan': (('doctor', 'plan'), 'di-effect doctor plan --check'),
        'doctor.plugins': (('doctor', 'plugins'), 'di-effect doctor plugins --check'),
        'doctor.config': (
            ('doctor', 'config'),
            'di-effect doctor config --surface policy.run --check',
        ),
        'doctor.format': (('doctor', 'format'), 'di-effect doctor format --path README.md'),
    }

    for tool_id, (path, example) in expected.items():
        spec = resolve_command_plane_command_spec_for_tool(tool_id)
        assert spec is not None
        assert spec.path == path
        assert spec.safe_example == example
        assert spec.load_module == 'di_effect_cli.doctor.runtime.app'
        assert spec.app_attr == 'doctor_app'


def test_doctor_command_text_projects_registered_public_commands() -> None:
    assert build_command_plane_tool_text('doctor.plugins') == 'di-effect doctor plugins'
    assert build_command_plane_tool_text('doctor.format', '--path', 'README.md') == (
        'di-effect doctor format --path README.md'
    )
