"""Shared hook changed-scope helpers."""

# ============================================================================
# Imports
# ============================================================================

from functools import lru_cache
from pathlib import Path
from typing import Dict
from typing import Mapping
from typing import Optional

from _hook.repo.env import _merge_process_env
from _hook.repo.surfaces.runtime import load_repo_changed_scope_frontloading_module
from _hook.repo.surfaces.runtime import load_repo_control_plane_env_module
from _hook.repo.surfaces.runtime import load_repo_pythonpath_module
from di_effect_compat.runtime.attrs import frozen

# ============================================================================
# Private Helpers
# ============================================================================


@frozen
class _ControlPlaneRuntimeContext:
    """Resolved control-plane helpers for one hook child-env projection."""

    env_module: object
    frontloading_module: object
    governance_manifest_env_name: str


def _build_control_plane_runtime_env(
    *,
    root: Optional[Path] = None,
    governance_manifest_rel_path: Optional[str] = None,
    governance_manifest_env: Optional[str] = None,
    require_governance_facts: bool = False,
) -> Dict[str, str]:
    """Return child env bound to the single governance-facts control plane."""
    context = _control_plane_runtime_context(
        governance_manifest_env=governance_manifest_env,
    )
    governance_manifest_value = _normalize_manifest_value(governance_manifest_rel_path)
    _require_governance_manifest(
        governance_manifest_value,
        require_governance_facts=require_governance_facts,
        env_name=str(context.env_module.GOVERNANCE_FACTS_MANIFEST_ENV),
    )
    env = _repo_python_env(root, base_env=_merge_process_env())
    context.frontloading_module.clear_changed_scope_control_plane_env(env)
    _clear_hook_env_override(
        env,
        env_name=context.governance_manifest_env_name,
        canonical_env_name=str(context.env_module.GOVERNANCE_FACTS_MANIFEST_ENV),
    )
    _bind_governance_manifest_env(
        env,
        root=root,
        governance_manifest_value=governance_manifest_value,
        context=context,
    )
    return env


def _build_runtime_env(
    *,
    manifest_bindings: Optional[Mapping[str, Optional[str]]] = None,
    value_bindings: Optional[Mapping[str, Optional[str]]] = None,
) -> Dict[str, str]:
    """Return child env with normalized runtime-fact bindings."""
    env = _repo_python_env(None, base_env=_merge_process_env())
    for name, raw_value in (manifest_bindings or {}).items():
        _apply_env_binding(env, name=name, value=_normalize_manifest_value(raw_value))
    for name, raw_value in (value_bindings or {}).items():
        _apply_env_binding(env, name=name, value=str(raw_value or '').strip())
    return env


def _repo_python_env(root: Optional[Path], *, base_env: Dict[str, str]) -> Dict[str, str]:
    """Return child env with current-worktree Python import roots applied."""
    pythonpath_module = load_repo_pythonpath_module()
    return dict(
        pythonpath_module.apply_pythonpath(
            env=base_env,
            root=root,
            bind_current_python=False,
        )
    )


def _normalize_manifest_value(value: Optional[str]) -> str:
    """Return one normalized manifest env value."""
    return str(value or '').strip().replace('\\', '/')


def _control_plane_runtime_context(
    *,
    governance_manifest_env: Optional[str],
) -> _ControlPlaneRuntimeContext:
    """Return control-plane helpers for one hook child-env projection."""
    env_module = _load_control_plane_env_module()
    return _ControlPlaneRuntimeContext(
        env_module=env_module,
        frontloading_module=_load_frontloading_module(),
        governance_manifest_env_name=_control_plane_env_name(
            env_module.GOVERNANCE_FACTS_MANIFEST_ENV,
            override=governance_manifest_env,
        ),
    )


@lru_cache(maxsize=1)
def _load_frontloading_module() -> object:
    """Load the canonical repo changed-scope frontloading module once per hook process."""
    return load_repo_changed_scope_frontloading_module()


@lru_cache(maxsize=1)
def _load_control_plane_env_module() -> object:
    """Load the canonical repo control-plane env module once per hook process."""
    return load_repo_control_plane_env_module()


def _control_plane_env_name(default: object, *, override: Optional[str]) -> str:
    """Resolve one control-plane env token from an override or canonical default."""
    token = str(override or '').strip()
    if token:
        return token
    return str(default or '').strip()


def _require_governance_manifest(
    governance_manifest_value: str,
    *,
    require_governance_facts: bool,
    env_name: str,
) -> None:
    """Validate one governance-manifest requirement before env projection."""
    if require_governance_facts and not governance_manifest_value:
        raise RuntimeError(
            'front-loaded governance facts are required for hook semantic env projection; '
            f'provide {env_name}'
        )


def _apply_env_binding(env: Dict[str, str], *, name: str, value: str) -> None:
    """Apply or clear one child-env binding."""
    token = str(name or '').strip()
    if not token:
        return
    env.pop(token, None)
    if value:
        env[token] = value


def _clear_hook_env_override(
    env: Dict[str, str],
    *,
    env_name: str,
    canonical_env_name: str,
) -> None:
    """Clear one hook-only override binding without re-clearing the canonical env name."""
    token = str(env_name or '').strip()
    if not token or token == str(canonical_env_name or '').strip():
        return
    env.pop(token, None)


def _bind_governance_manifest_env(
    env: Dict[str, str],
    *,
    root: Optional[Path],
    governance_manifest_value: str,
    context: _ControlPlaneRuntimeContext,
) -> None:
    """Bind one normalized governance manifest into the child env."""
    if not governance_manifest_value:
        return
    canonical_env_name = str(context.env_module.GOVERNANCE_FACTS_MANIFEST_ENV)
    if context.governance_manifest_env_name == canonical_env_name:
        context.frontloading_module.bind_frontloaded_governance_facts_env(
            env,
            governance_manifest_value,
            root=root,
        )
        return
    _apply_env_binding(
        env,
        name=context.governance_manifest_env_name,
        value=governance_manifest_value,
    )
    _project_activation_control_plane_fields(
        env,
        root=root,
        governance_manifest_value=governance_manifest_value,
        frontloading_module=context.frontloading_module,
        env_module=context.env_module,
    )
    _apply_env_binding(
        env,
        name=str(context.env_module.CHANGED_SCOPE_AUTHORITY_ENV),
        value=str(context.env_module.GOVERNANCE_FACTS_CHANGED_SCOPE_AUTHORITY),
    )


def _project_activation_control_plane_fields(
    env: Dict[str, str],
    *,
    root: Optional[Path],
    governance_manifest_value: str,
    frontloading_module: object,
    env_module: object,
) -> None:
    """Project canonical activation control-plane fields from one governance manifest."""
    if root is None:
        return
    projection_env = dict(env)
    frontloading_module.bind_frontloaded_governance_facts_env(
        projection_env,
        governance_manifest_value,
        root=root,
    )
    _apply_env_binding(
        env,
        name=str(env_module.ACTIVE_SKILL_NAMES_ENV),
        value=str(projection_env.get(str(env_module.ACTIVE_SKILL_NAMES_ENV), '') or '').strip(),
    )
    _apply_env_binding(
        env,
        name=str(env_module.ACTIVE_SKILL_OBLIGATIONS_ENV),
        value=str(
            projection_env.get(str(env_module.ACTIVE_SKILL_OBLIGATIONS_ENV), '') or ''
        ).strip(),
    )
