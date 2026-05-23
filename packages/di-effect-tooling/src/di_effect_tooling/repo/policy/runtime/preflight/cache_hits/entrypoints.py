"""Policy preflight entrypoint cache-hit probes.

Responsibility: resolve canonical Python/command-plane payloads for cache probes.
Usage: import from concrete preflight checks that bind one CLI entrypoint to one cache.
Boundary: entrypoint payload matching only; generic cache matching stays in ``core``.
"""

# ============================================================================
# Imports
# ============================================================================

from collections.abc import Callable
from collections.abc import Sequence
from pathlib import Path

from di_effect_tooling.cli.reporting.output import emit_line
from di_effect_tooling.repo.policy.runtime.preflight.cache_hits.core import _UNSET
from di_effect_tooling.repo.policy.runtime.preflight.cache_hits.core import (
    bound_cache_entry_matches,
)
from di_effect_tooling.repo.policy.runtime.preflight.cache_hits.core import env_mapping_enabled
from di_effect_tooling.repo.policy.runtime.preflight.cache_hits.core import step_command
from di_effect_tooling.repo.policy.runtime.preflight.cache_hits.model import CacheEntriesLoader
from di_effect_tooling.repo.policy.runtime.preflight.cache_hits.model import (
    PythonEntryPointProbeSpec,
)
from di_effect_tooling.repo.runtime.command_plane_registry.execution.commands import (
    build_command_plane_module_command,
)
from di_effect_tooling.repo.runtime.command_plane_registry.resolution.argv import (
    resolve_command_plane_command_spec_from_argv,
)
from di_effect_tooling.repo.runtime.command_plane_registry.resolution.argv import (
    resolve_command_plane_path_and_args_from_argv,
)

# ============================================================================
# Types and Constants
# ============================================================================

_DIAGNOSTIC_TOKEN_LIMIT = 12

# ============================================================================
# Public API
# ============================================================================


def entrypoint_cache_hit(
    root: Path,
    step: dict,
    step_env: dict[str, str],
    *,
    spec: PythonEntryPointProbeSpec,
    load_entries: CacheEntriesLoader,
    key: str,
    fingerprint: Callable[[Path], str | None],
    outputs: object = _UNSET,
    allow_payload: bool = False,
) -> bool:
    """Return whether one entrypoint-bound cache probe hits."""
    payload = resolve_probe_payload(step, step_env, spec=spec)
    if payload is None:
        _emit_payload_diagnostic(step, step_env, spec=spec, key=key, reason='payload_unresolved')
        return False
    if payload and not allow_payload:
        _emit_payload_diagnostic(
            step,
            step_env,
            spec=spec,
            key=key,
            reason='payload_not_allowed',
            payload=payload,
        )
        return False
    return bound_cache_entry_matches(
        root,
        step_env,
        binding=spec.binding,
        load_entries=load_entries,
        key=key,
        fingerprint=fingerprint(root),
        outputs=outputs,
    )


def resolve_probe_payload(
    step: dict,
    step_env: dict[str, str],
    *,
    spec: PythonEntryPointProbeSpec,
) -> list[str] | None:
    """Return canonical entrypoint payload when one declared probe is authoritative."""
    if not env_mapping_enabled(step_env, spec.binding.cache_env_name, default=False):
        return None
    payload = _command_payload_after_python_entrypoint(
        step_command(step),
        module=spec.module,
    )
    if payload is None:
        return None
    if any(token not in payload for token in spec.required_payload_tokens):
        return None
    return payload


# ============================================================================
# Private Helpers
# ============================================================================


def _command_payload_after_python_entrypoint(
    command: Sequence[str],
    *,
    module: str,
) -> list[str] | None:
    normalized = [str(part) for part in command]
    if _command_has_prefix(normalized, ['python', '-m', module]):
        return normalized[3:]
    command_plane_command = build_command_plane_module_command(
        module,
        python_executable='python',
    )
    if command_plane_command is not None and _command_has_prefix(normalized, command_plane_command):
        return normalized[len(command_plane_command) :]
    command_plane_spec = resolve_command_plane_command_spec_from_argv(normalized)
    if command_plane_spec is None or module not in command_plane_spec.bound_modules:
        return None
    _, payload = resolve_command_plane_path_and_args_from_argv(normalized)
    return list(payload)


def _command_has_prefix(command: Sequence[str], prefix: Sequence[str]) -> bool:
    prefix_parts = list(prefix)
    if len(command) < len(prefix_parts):
        return False
    return all(
        _command_part_matches(actual, expected, index=index)
        for index, (actual, expected) in enumerate(zip(command, prefix_parts, strict=False))
    )


def _command_part_matches(actual: str, expected: str, *, index: int) -> bool:
    if index == 0 and expected == 'python':
        return Path(actual).stem.lower().startswith('python')
    return actual == expected


def _emit_payload_diagnostic(
    step: dict,
    step_env: dict[str, str],
    *,
    spec: PythonEntryPointProbeSpec,
    key: str,
    reason: str,
    payload: Sequence[str] | None = None,
) -> None:
    if not env_mapping_enabled(step_env, 'DI_EFFECT_POLICY_CACHE_DIAGNOSTICS', default=False):
        return
    emit_line(
        'Preflight cache payload diagnostic: '
        f'key={key} module={spec.module} reason={reason} '
        f'payload={_bounded_tokens(payload or ())} command={_bounded_tokens(step_command(step))}.'
    )


def _bounded_tokens(tokens: Sequence[str]) -> str:
    if not tokens:
        return 'none'
    normalized = [str(token) for token in tokens]
    rendered = ' '.join(normalized[:_DIAGNOSTIC_TOKEN_LIMIT])
    if len(normalized) > _DIAGNOSTIC_TOKEN_LIMIT:
        rendered = f'{rendered} +{len(normalized) - _DIAGNOSTIC_TOKEN_LIMIT} more'
    return rendered
