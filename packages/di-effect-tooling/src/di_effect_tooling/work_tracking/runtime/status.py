"""Provider-status runtime for work-tracking control-plane checks.

Responsibility: resolve provider readiness, runtime reachability, and MCP profile compatibility.
Usage: call ``run(args)`` from thin wrappers and higher-level cutover workflows.
Boundary: env loading, runtime/policy evaluation, and output rendering only.
"""

# ============================================================================
# Imports
# ============================================================================

import json
import sys
from collections.abc import Callable
from collections.abc import Mapping
from pathlib import Path

from di_effect_tooling.cli.reporting.output import emit_line
from di_effect_tooling.repo.env.paths import TOOLS_ENV_LOCAL_REL
from di_effect_tooling.repo.runtime.arguments.namespace import RuntimeNamespace
from di_effect_tooling.repo.runtime.paths.root import repo_root
from di_effect_tooling.repo.work_tracking.policy import provider_for_mcp_profile
from di_effect_tooling.runtime.shape import string_sequence
from di_effect_tooling.work_tracking.runtime.env import load_work_tracking_env
from di_effect_tooling.work_tracking.runtime.probe import render_work_provider_runtime_probe_summary
from di_effect_tooling.work_tracking.runtime.probe import resolve_work_provider_runtime_probe
from di_effect_tooling.work_tracking.runtime.provider import resolve_control_plane_lock_status

# ============================================================================
# Types and Constants
# ============================================================================

DEFAULTS = RuntimeNamespace(
    provider=None,
    require_ready=False,
    require_runtime=False,
    runtime_timeout=1.0,
    enforce_single_master=True,
    allow_adapter_mode=False,
    mcp_profile=None,
    env_file=TOOLS_ENV_LOCAL_REL,
    no_env_file=False,
    use_mcp_auth_token_fallback=True,
    json_output=False,
)

# ============================================================================
# Definition Support
# ============================================================================

_EmitFn = Callable[[str], None]
_McpProfileCompatibilityResolver = Callable[[str, Path], dict[str, str]]

# ============================================================================
# Public API
# ============================================================================


def build_payload(
    args: RuntimeNamespace,
    *,
    root: Path | None = None,
    environ: Mapping[str, str] | None = None,
    resolve_control_plane_lock_status_helper: Callable[..., dict[str, object]] | None = None,
    resolve_runtime_probe_helper: Callable[..., dict[str, object]] | None = None,
    mcp_profile_compatibility_resolver: _McpProfileCompatibilityResolver | None = None,
) -> dict[str, object]:
    """Build the provider-status payload for one prepared CLI args object."""
    base_root = root or repo_root()
    env_map = _resolve_environ(args, root=base_root, environ=environ)
    lock_status_helper = (
        resolve_control_plane_lock_status_helper or resolve_control_plane_lock_status
    )
    runtime_probe_helper = resolve_runtime_probe_helper or resolve_work_provider_runtime_probe
    payload: dict[str, object] = lock_status_helper(
        getattr(args, 'provider', None),
        allow_adapter_mode=bool(getattr(args, 'allow_adapter_mode', False)),
        enforce_single_master=bool(getattr(args, 'enforce_single_master', True)),
        environ=env_map,
    )
    payload.update(
        runtime_probe_helper(
            getattr(args, 'provider', None),
            environ=env_map,
            timeout_seconds=float(getattr(args, 'runtime_timeout', DEFAULTS.runtime_timeout)),
        )
    )
    mcp_profile = str(getattr(args, 'mcp_profile', '') or '').strip()
    if mcp_profile:
        resolver = mcp_profile_compatibility_resolver or _resolve_mcp_profile_compatibility
        payload.update(resolver(mcp_profile, base_root))
        selected = str(payload.get('profile_work_tracking_provider', 'none'))
        provider_name = str(payload.get('provider', ''))
        if selected not in ('none', provider_name):
            raw_violations = payload.get('violations')
            violations: list[str] = string_sequence(raw_violations)
            violations.append(
                'provider does not match MCP profile work_tracking provider: '
                'profile={} requires={} got={}'.format(
                    payload.get('mcp_profile', mcp_profile),
                    selected,
                    provider_name,
                )
            )
            payload['violations'] = violations
            payload['allowed_in_current_mode'] = False
            payload['control_plane_locked'] = False
    return payload


def emit_payload(
    args: RuntimeNamespace,
    payload: Mapping[str, object],
    *,
    emit: _EmitFn = emit_line,
) -> None:
    """Render one provider-status payload for human or JSON output."""
    if bool(getattr(args, 'json_output', False)):
        emit(json.dumps(dict(payload), indent=2, sort_keys=True, ensure_ascii=True))
        return
    emit(_render_provider_summary(payload))
    emit('allowed_providers={}'.format(','.join(string_sequence(payload.get('allowed_providers')))))
    emit(
        'single_master_provider={} control_plane_locked={}'.format(
            payload.get('single_master_provider'),
            payload.get('control_plane_locked'),
        )
    )
    emit(f'runtime={render_work_provider_runtime_probe_summary(dict(payload))}')
    violations = payload.get('violations')
    if isinstance(violations, list) and violations:
        emit('violations={}'.format('; '.join(str(item) for item in violations)))


def evaluate_payload_exit_code(
    args: RuntimeNamespace,
    payload: Mapping[str, object],
) -> int:
    """Return the CLI exit code implied by one provider-status payload."""
    if bool(getattr(args, 'require_ready', False)) and not bool(payload.get('ready')):
        emit_line('Work provider is not ready.', file=sys.stderr)
        return 1
    if bool(getattr(args, 'require_runtime', False)) and not bool(
        payload.get('runtime_ready', True)
    ):
        emit_line('Work provider runtime is not reachable.', file=sys.stderr)
        return 1
    violations = payload.get('violations')
    if isinstance(violations, list) and violations:
        emit_line('Control-plane lock validation failed.', file=sys.stderr)
        return 1
    return 0


def run(
    args: RuntimeNamespace,
    *,
    root: Path | None = None,
    emit: _EmitFn = emit_line,
    mcp_profile_compatibility_resolver: _McpProfileCompatibilityResolver | None = None,
) -> int:
    """Execute provider-status evaluation and render one payload."""
    payload = build_payload(
        args,
        root=root,
        mcp_profile_compatibility_resolver=mcp_profile_compatibility_resolver,
    )
    emit_payload(args, payload, emit=emit)
    return evaluate_payload_exit_code(args, payload)


# ============================================================================
# Private Helpers
# ============================================================================


def _resolve_environ(
    args: RuntimeNamespace,
    *,
    root: Path,
    environ: Mapping[str, str] | None,
) -> dict[str, str]:
    if environ is not None:
        return dict(environ)
    env_map, _ = load_work_tracking_env(
        root=root,
        env_file=str(getattr(args, 'env_file', TOOLS_ENV_LOCAL_REL) or TOOLS_ENV_LOCAL_REL),
        no_env_file=bool(getattr(args, 'no_env_file', False)),
        use_mcp_auth_token_fallback=bool(getattr(args, 'use_mcp_auth_token_fallback', True)),
    )
    return env_map


def _render_provider_summary(payload: Mapping[str, object]) -> str:
    missing = payload.get('missing_env')
    if isinstance(missing, list) and missing:
        return 'provider={} ready=no missing_env={}'.format(
            payload.get('provider', ''),
            ','.join(str(item) for item in missing),
        )
    return 'provider={} ready=yes'.format(payload.get('provider', ''))


def _resolve_mcp_profile_compatibility(profile: str, root: Path) -> dict[str, str]:
    del root
    canonical = str(profile or '').strip()
    selected = provider_for_mcp_profile(canonical) or 'none'
    return {
        'mcp_profile': canonical,
        'profile_work_tracking_provider': selected,
    }
