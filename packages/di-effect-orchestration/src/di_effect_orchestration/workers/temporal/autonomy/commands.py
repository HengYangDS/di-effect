"""Canonical command builders for Temporal-managed autonomy lanes.

Responsibility: build deterministic command rows for delivery, discovery, and learning lanes.
Usage: imported by Temporal schedule builders and stateful workflow orchestration.
Boundary: command planning only; no Temporal client calls or CLI entrypoints.
"""

# ============================================================================
# Imports
# ============================================================================

import sys

from di_effect_orchestration.workers.temporal.scheduling.triggers import build_invocation_context

# ============================================================================
# Types and Constants
# ============================================================================

VALID_SINGLE_AGENT_EXECUTOR_MODES = frozenset({'full', 'scheduled'})
_DI_EFFECT_EXECUTABLE = 'di-effect'
_SINGLE_AGENT_COMMAND = ('repo', 'autonomy', 'single-agent')
_LEARNING_TUNE_COMMAND = ('repo', 'opportunity', 'learning-tune')
_LEARNING_INGEST_COMMAND = ('repo', 'autonomy', 'learning-ingest')
_LEARNING_MEMORY_COMMAND = ('repo', 'autonomy', 'memory')

# ============================================================================
# Definition Bindings
# ============================================================================

_LEARNING_TUNE_PROFILE_DEFAULT = 'unattended'

# ============================================================================
# Public API
# ============================================================================


def build_single_agent_cycle_command(  # noqa: PLR0913 - stable command-builder surface
    *,
    cycle_stage: str,
    profile: str,
    verify_mode: str,
    executor_mode: str,
    invocation_trigger: str,
    invocation_reason: str,
    python_executable: str = sys.executable,
    cycle_dry_run: bool = False,
    disable_opportunity_discovery: bool = False,
    disable_scout_role: bool = False,
    disable_curator_role: bool = False,
) -> list[str]:
    """Build the delivery-lane single-agent cycle command."""
    resolved_executor_mode = resolve_single_agent_executor_mode(executor_mode)
    invocation_context = build_invocation_context(
        invocation_trigger=invocation_trigger,
        invocation_reason=invocation_reason,
    )
    command = _build_single_agent_command(
        '--stage',
        str(cycle_stage).strip().lower(),
        '--profile',
        str(profile).strip().lower(),
        '--verify-mode',
        str(verify_mode).strip().lower(),
        '--executor-mode',
        resolved_executor_mode,
        '--invocation-trigger',
        invocation_context['invocation_trigger'],
        '--invocation-reason',
        invocation_context['invocation_reason'],
        '--continue-on-failure',
        python_executable=python_executable,
    )
    if bool(disable_opportunity_discovery):
        command.append('--disable-opportunity-discovery')
    if bool(disable_scout_role):
        command.append('--disable-scout-role')
    if bool(disable_curator_role):
        command.append('--disable-curator-role')
    if bool(cycle_dry_run):
        command.append('--dry-run')
    return command


def build_opportunity_discovery_command(
    *,
    profile: str,
    invocation_trigger: str,
    invocation_reason: str,
    python_executable: str = sys.executable,
    cycle_dry_run: bool = False,
) -> list[str]:
    """Build the discovery-lane scout-only command."""
    invocation_context = build_invocation_context(
        invocation_trigger=invocation_trigger,
        invocation_reason=invocation_reason,
    )
    command = _build_single_agent_command(
        '--stage',
        'scout',
        '--profile',
        str(profile).strip().lower(),
        '--verify-mode',
        'fast',
        '--executor-mode',
        'full',
        '--invocation-trigger',
        invocation_context['invocation_trigger'],
        '--invocation-reason',
        invocation_context['invocation_reason'],
        '--continue-on-failure',
        '--enable-opportunity-discovery',
        python_executable=python_executable,
    )
    if bool(cycle_dry_run):
        command.append('--dry-run')
    return command


def build_learning_tune_command(
    *,
    invocation_trigger: str,
    invocation_reason: str,
    profile: str = _LEARNING_TUNE_PROFILE_DEFAULT,
    fail_fast: bool = False,
) -> list[str]:
    """Build the learning-tune bundle command."""
    normalized_profile = str(profile).strip().lower() or _LEARNING_TUNE_PROFILE_DEFAULT
    command = _build_command_plane_command(
        *_LEARNING_TUNE_COMMAND,
        '--profile',
        normalized_profile,
        python_executable=sys.executable,
    )
    normalized_invocation_trigger = str(invocation_trigger or '').strip().lower()
    if normalized_invocation_trigger:
        command.extend(['--invocation-trigger', normalized_invocation_trigger])
    normalized_invocation_reason = str(invocation_reason or '').strip().lower()
    if normalized_invocation_reason:
        command.extend(['--invocation-reason', normalized_invocation_reason])
    command.append('--fail-fast' if bool(fail_fast) else '--keep-going')
    return command


def build_learning_ingest_command(
    *,
    invocation_trigger: str,
    invocation_reason: str,
    python_executable: str = sys.executable,
) -> list[str]:
    """Build the learning-ingest command."""
    invocation_context = build_invocation_context(
        invocation_trigger=invocation_trigger,
        invocation_reason=invocation_reason,
    )
    return _build_command_plane_command(
        *_LEARNING_INGEST_COMMAND,
        '--invocation-trigger',
        invocation_context['invocation_trigger'],
        '--invocation-reason',
        invocation_context['invocation_reason'],
        python_executable=str(python_executable).strip() or sys.executable,
    )


def build_learning_memory_maintenance_command(
    *,
    invocation_trigger: str,
    invocation_reason: str,
    python_executable: str = sys.executable,
) -> list[str]:
    """Build the learning-memory-maintenance command."""
    invocation_context = build_invocation_context(
        invocation_trigger=invocation_trigger,
        invocation_reason=invocation_reason,
    )
    return _build_command_plane_command(
        *_LEARNING_MEMORY_COMMAND,
        '--invocation-trigger',
        invocation_context['invocation_trigger'],
        '--invocation-reason',
        invocation_context['invocation_reason'],
        python_executable=str(python_executable).strip() or sys.executable,
    )


def resolve_single_agent_executor_mode(raw: str) -> str:
    """Resolve and validate the single-agent executor mode token."""
    normalized = str(raw or '').strip().lower()
    if normalized in VALID_SINGLE_AGENT_EXECUTOR_MODES:
        return normalized
    raise ValueError('single-agent executor mode must be full or scheduled')


# ============================================================================
# Private Helpers
# ============================================================================


def _build_single_agent_command(*args: str, python_executable: str) -> list[str]:
    """Build the converged single-agent root-command invocation."""
    return _build_command_plane_command(
        *_SINGLE_AGENT_COMMAND,
        *args,
        python_executable=str(python_executable).strip() or sys.executable,
    )


def _build_command_plane_command(*args: str, python_executable: str) -> list[str]:
    """Build one public root CLI invocation without importing repo-tooling helpers."""
    _ = python_executable
    return [_DI_EFFECT_EXECUTABLE, *list(args)]
