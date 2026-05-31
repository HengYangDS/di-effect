"""Tests for command-plane registry binding convergence."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

import pytest

from di_effect_tooling.repo.policy.checks.surfaces.governance.directives.command_registry import (
    collect_command_registry_authority_issues,
)
from di_effect_tooling.repo.runtime.command_plane_registry.manifest import (
    CLI_COMMAND_PLANE_REGISTRY_OWNER_REL_PATH,
)
from di_effect_tooling.repo.runtime.command_plane_registry.manifest import (
    validate_command_plane_command_specs,
)
from di_effect_tooling.repo.runtime.command_plane_registry.model.command_spec import (
    CommandPlaneCommandSpec,
)
from di_effect_tooling.repo.runtime.command_plane_registry.model.constants import (
    COMMAND_PLANE_PUBLIC_ENTRYPOINT,
)

# ============================================================================
# Tests
# ============================================================================


def test_command_plane_registry_json_rejects_cli_check_callable_overrides() -> None:
    """Registry JSON must not preserve check declarations through CLI_CHECK overrides."""
    issues = collect_command_registry_authority_issues(
        Path.cwd(),
        Path('rules/agents/directives/active.md'),
        {
            'directive_id': 'repo.command_plane_convergence',
            'end_state': {
                'public_entrypoint': COMMAND_PLANE_PUBLIC_ENTRYPOINT,
                'command_registry_path': CLI_COMMAND_PLANE_REGISTRY_OWNER_REL_PATH.as_posix(),
            },
        },
    )

    assert issues == []


def test_command_plane_registry_specs_reject_cli_check_callable_bindings() -> None:
    """Spec validation also blocks legacy CLI_CHECK bindings after defaults are applied."""
    spec = CommandPlaneCommandSpec(
        path=('repo', 'check', 'demo'),
        module='di_effect_tooling.repo.policy.checks.cli.demo',
        help='Demo check.',
        callable_attr='CLI_CHECK',
        tool_id='repo.check.demo',
    )

    with pytest.raises(ValueError, match='canonical module main callables: repo.check.demo'):
        validate_command_plane_command_specs((spec,))
