"""Private pre-push planning command helpers."""

# ============================================================================
# Imports
# ============================================================================

from collections.abc import Sequence

from _hook.repo.surfaces.command_plane import _build_public_tool_command
from attrs import frozen

# ============================================================================
# Private Helpers
# ============================================================================


@frozen
class _PrePushSemanticCommands:
    """Host and Docker command pairs for pre-push semantic steps."""

    skill_activation_host: Sequence[str]
    skill_activation_docker: Sequence[str]
    policy_host: Sequence[str]
    policy_docker: Sequence[str]
    policy_full_host: Sequence[str]
    policy_full_docker: Sequence[str]
    changed_tests_host: Sequence[str]
    changed_tests_docker: Sequence[str]


@frozen
class _GovernedCommandPair:
    """Host and Docker command pair with governance-manifest binding applied."""

    host: Sequence[str]
    docker: Sequence[str]


def _append_governance_manifest(
    command: Sequence[str],
    *,
    governance_manifest_rel_path: str,
) -> list[str]:
    """Return one command extended with governance-manifest arguments."""
    return [
        *command,
        '--governance-facts-manifest',
        governance_manifest_rel_path,
    ]


def _governed_public_tool_commands(
    *,
    tool_id: str,
    args: Sequence[str],
    governance_manifest_rel_path: str,
) -> _GovernedCommandPair:
    """Return one public command bound to the shared governance manifest."""
    command = _append_governance_manifest(
        _build_public_tool_command(tool_id, *args),
        governance_manifest_rel_path=governance_manifest_rel_path,
    )
    return _GovernedCommandPair(host=command, docker=list(command))


def _pre_push_semantic_commands(
    *,
    governance_manifest_rel_path: str,
) -> _PrePushSemanticCommands:
    """Return command pairs for semantic pre-push steps."""
    skill_activation_commands = _governed_public_tool_commands(
        tool_id='control-plane.check.skill-activation',
        args=(),
        governance_manifest_rel_path=governance_manifest_rel_path,
    )
    policy_commands = _governed_public_tool_commands(
        tool_id='policy.run',
        args=('--mode', 'local', '--profile', 'fast-cached', '--changed-only'),
        governance_manifest_rel_path=governance_manifest_rel_path,
    )
    policy_full_commands = _governed_public_tool_commands(
        tool_id='policy.run',
        args=('--mode', 'full', '--profile', 'full-cached'),
        governance_manifest_rel_path=governance_manifest_rel_path,
    )
    changed_test_commands = _governed_public_tool_commands(
        tool_id='test.changed',
        args=('--fast', '--fallback', 'none'),
        governance_manifest_rel_path=governance_manifest_rel_path,
    )
    return _PrePushSemanticCommands(
        skill_activation_host=skill_activation_commands.host,
        skill_activation_docker=skill_activation_commands.docker,
        policy_host=policy_commands.host,
        policy_docker=policy_commands.docker,
        policy_full_host=policy_full_commands.host,
        policy_full_docker=policy_full_commands.docker,
        changed_tests_host=changed_test_commands.host,
        changed_tests_docker=changed_test_commands.docker,
    )
