"""Root command-plane governance frontloading helpers.

Responsibility: front-load working-tree governance facts for public command-plane commands that publish
frontloaded changed-scope contracts.
Usage: wrap delegated command execution with ``frontloaded_governance_context(...)``.
Boundary: runtime env binding and operator summary only; delegated command execution stays elsewhere.
"""

# ============================================================================
# Imports
# ============================================================================

import os
from contextlib import contextmanager
from pathlib import Path
from typing import Dict
from typing import Iterator
from typing import Mapping
from typing import MutableMapping
from typing import Optional
from typing import Sequence

from di_effect_tooling.cli.reporting.output import emit_line
from di_effect_tooling.cli.runtime_support.entrypoint import CLIError
from di_effect_tooling.repo.runtime.changed_scope.control_plane_env import (
    ALL_CONTROL_PLANE_TRANSPORT_ENV_NAMES,
)
from di_effect_tooling.repo.runtime.changed_scope.frontloading import (
    clear_changed_scope_control_plane_env,
)
from di_effect_tooling.repo.runtime.changed_scope.frontloading import (
    materialize_changed_scope_governance_facts_and_bind_env,
)
from di_effect_tooling.repo.runtime.changed_scope.governance_facts.manifest import (
    CONTROL_PLANE_ACTIVE_GOVERNANCE_FACTS_MANIFEST,
)
from di_effect_tooling.repo.runtime.command_plane_registry.model.command_spec import (
    CommandPlaneCommandSpec,
)
from di_effect_tooling.repo.runtime.paths.root import resolve_repo_root
from di_effect_tooling.repo.runtime.skill_activation.views.projection import (
    activation_control_plane_present,
)
from di_effect_tooling.repo.runtime.skill_activation.views.reporting import (
    activation_brief_summary_lines,
)
from di_effect_tooling.repo.runtime.skill_activation.views.reporting import activation_summary_lines

# ============================================================================
# Types and Constants
# ============================================================================

_HELP_TOKENS = frozenset({'-h', '--help', 'help'})
_COMPLETION_SUFFIX = '_COMPLETE'
_JSON_STDOUT_TOKENS = frozenset({'--json'})
_EXPLICIT_SCOPE_TOKENS = (
    '--governance-facts-manifest',
    '--working-tree-scope',
    '--base',
    '--head',
)
_VERBOSE_SUMMARY_TOKENS = frozenset({'--verbose-output', '--verbose', '-v'})
_SKILL_ACTIVATION_TOOL_ID = 'control-plane.check.skill-activation'

# ============================================================================
# Public API
# ============================================================================


@contextmanager
def frontloaded_governance_context(
    command_spec: CommandPlaneCommandSpec,
    ctx: object,
) -> Iterator[None]:
    """Temporarily bind automatic frontloaded governance facts for one delegated command."""
    env = os.environ
    snapshot = _capture_control_plane_env(env)
    activation_payload = None  # type: Optional[Dict[str, object]]
    try:
        activation_payload = _maybe_frontload_governance(env, command_spec=command_spec, ctx=ctx)
        if (
            activation_payload is not None
            and activation_control_plane_present(activation_payload)
            and _should_emit_activation_summary(command_spec, ctx)
        ):
            for line in _activation_summary_lines_for_context(activation_payload, ctx):
                emit_line(line)
        yield
    finally:
        if _control_plane_env_changed(env, snapshot):
            _restore_control_plane_env(env, snapshot)


# ============================================================================
# Private Helpers
# ============================================================================


def _maybe_frontload_governance(
    env: MutableMapping[str, str],
    *,
    command_spec: CommandPlaneCommandSpec,
    ctx: object,
) -> Optional[Dict[str, object]]:
    """Return one automatically frontloaded governance payload when the command allows it."""
    if not _should_frontload_governance(command_spec, ctx, env=env):
        return None
    try:
        payload, _manifest_rel = materialize_changed_scope_governance_facts_and_bind_env(
            env,
            root=resolve_repo_root(Path.cwd()),
            output_path=CONTROL_PLANE_ACTIVE_GOVERNANCE_FACTS_MANIFEST,
            working_tree_scope=True,
            include_untracked=True,
        )
    except (OSError, RuntimeError, ValueError) as exc:
        raise CLIError(
            f'Automatic governance frontloading failed for `{command_spec.command}`: {exc}',
            exit_code=2,
            hint=(
                'Declare explicit changed-scope options, or fix the current checkout so root '
                'command-plane governance can materialize authoritative facts.'
            ),
        ) from exc
    return payload


def _should_frontload_governance(
    command_spec: CommandPlaneCommandSpec,
    ctx: object,
    *,
    env: Mapping[str, str],
) -> bool:
    """Return whether one delegated command should auto-frontload working-tree governance facts."""
    guidance = getattr(command_spec, 'changed_scope_guidance', None)
    if guidance is None or not guidance.allow_frontloaded_scope:
        return False
    if _completion_requested(env):
        return False
    args = _context_args(ctx)
    if any(token in _HELP_TOKENS for token in args):
        return False
    if command_spec.tool_id == _SKILL_ACTIVATION_TOOL_ID and args:
        return False
    return not _explicit_scope_selected(args)


def _should_emit_activation_summary(command_spec: CommandPlaneCommandSpec, ctx: object) -> bool:
    """Return whether automatic frontloading should emit summary lines for one command."""
    return str(
        command_spec.tool_id or ''
    ).strip() != _SKILL_ACTIVATION_TOOL_ID and not _json_stdout_requested(_context_args(ctx))


def _activation_summary_lines_for_context(
    activation_payload: Mapping[str, object],
    ctx: object,
) -> Sequence[str]:
    if _verbose_summary_requested(_context_args(ctx)):
        return activation_summary_lines(
            activation_payload,
            activation_source='frontloaded_scope',
        )
    return activation_brief_summary_lines(
        activation_payload,
        activation_source='frontloaded_scope',
        detail_hint=(
            'full payload is available in '
            f'{CONTROL_PLANE_ACTIVE_GOVERNANCE_FACTS_MANIFEST.as_posix()}'
        ),
    )


def _context_args(ctx: object) -> Sequence[str]:
    """Return normalized passthrough args for one command-plane invocation."""
    return tuple(
        str(token or '').strip()
        for token in list(getattr(ctx, 'args', ()) or ())
        if str(token or '').strip()
    )


def _verbose_summary_requested(args: Sequence[str]) -> bool:
    return any(token in _VERBOSE_SUMMARY_TOKENS for token in args)


def _explicit_scope_selected(args: Sequence[str]) -> bool:
    """Return whether one argv slice already declares an explicit changed-scope source."""
    for token in args:
        normalized = str(token or '').strip()
        if not normalized:
            continue
        if normalized in _EXPLICIT_SCOPE_TOKENS:
            return True
        if any(normalized.startswith(f'{option}=') for option in _EXPLICIT_SCOPE_TOKENS):
            return True
    return False


def _json_stdout_requested(args: Sequence[str]) -> bool:
    """Return whether one argv slice requests machine-readable JSON on stdout."""
    for token in args:
        normalized = str(token or '').strip()
        if not normalized:
            continue
        if normalized in _JSON_STDOUT_TOKENS:
            return True
        if any(normalized.startswith(f'{option}=') for option in _JSON_STDOUT_TOKENS):
            return True
    return False


def _completion_requested(env: Mapping[str, str]) -> bool:
    """Return whether shell completion is active for this invocation."""
    return any(
        str(name or '').strip().endswith(_COMPLETION_SUFFIX) and str(value or '').strip()
        for name, value in env.items()
    )


def _capture_control_plane_env(env: Mapping[str, str]) -> Dict[str, Optional[str]]:
    """Capture the current control-plane transport bindings for later restoration."""
    return {name: env.get(name) for name in ALL_CONTROL_PLANE_TRANSPORT_ENV_NAMES}


def _control_plane_env_changed(
    env: Mapping[str, str],
    snapshot: Mapping[str, Optional[str]],
) -> bool:
    """Return whether control-plane bindings changed relative to one snapshot."""
    return any(env.get(name) != value for name, value in snapshot.items())


def _restore_control_plane_env(
    env: MutableMapping[str, str],
    snapshot: Mapping[str, Optional[str]],
) -> None:
    """Restore the captured control-plane transport bindings."""
    clear_changed_scope_control_plane_env(env)
    for name, value in snapshot.items():
        if value is not None:
            env[name] = value
