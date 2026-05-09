"""Tests for env command-plane registry metadata."""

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


def test_env_command_group_projects_from_command_plane_registry() -> None:
    assert build_command_plane_group_text('env') == 'di-effect env'


def test_env_public_command_surfaces_resolve_from_command_plane_metadata() -> None:
    expected = {
        'env.apply': (('env', 'apply'), 'di-effect env apply'),
        'env.doctor': (('env', 'doctor'), 'di-effect env doctor'),
        'env.python': (('env', 'python'), 'di-effect env python --ensure'),
        'env.install': (('env', 'install'), 'di-effect env install --group dev'),
    }

    for tool_id, (path, example) in expected.items():
        spec = resolve_command_plane_command_spec_for_tool(tool_id)
        assert spec is not None
        assert spec.path == path
        assert spec.safe_example == example


def test_env_command_text_projects_registered_public_commands() -> None:
    assert build_command_plane_tool_text('env.apply') == 'di-effect env apply'
    assert build_command_plane_tool_text('env.python', '--ensure') == (
        'di-effect env python --ensure'
    )
