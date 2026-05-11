"""Changed-scope control-token env-binding helpers.

Responsibility: bind and clear scalar changed-scope coordination env names in mutable env mappings.
Usage: import from runtime or policy scope code that writes changed-scope control tokens.
Boundary: scalar token binding only; manifest bindings live in sibling modules.
"""

# ============================================================================
# Imports
# ============================================================================

import json
from pathlib import Path
from typing import Mapping
from typing import MutableMapping
from typing import Optional
from typing import Sequence
from typing import Union

import di_effect_tooling.process.control_plane_env as control_plane_env

# ============================================================================
# Public API
# ============================================================================


def bind_active_skill_names_env(
    env: MutableMapping[str, str],
    skill_names: Optional[Union[str, Sequence[str]]],
) -> None:
    """Project one active-skill-name binding into an env mapping."""
    _bind_env_value(
        env,
        env_name=control_plane_env.ACTIVE_SKILL_NAMES_ENV,
        value=_normalize_skill_names(skill_names),
    )


def bind_active_skill_obligations_env(
    env: MutableMapping[str, str],
    obligations: Optional[Union[str, Mapping[str, object]]],
) -> None:
    """Project one active-skill-obligation binding into an env mapping."""
    _bind_env_value(
        env,
        env_name=control_plane_env.ACTIVE_SKILL_OBLIGATIONS_ENV,
        value=_normalize_skill_obligations(obligations),
    )


def bind_changed_scope_authority_env(
    env: MutableMapping[str, str],
    authority: Optional[str],
) -> None:
    """Project one changed-scope authority token into an env mapping."""
    _bind_env_value(
        env,
        env_name=control_plane_env.CHANGED_SCOPE_AUTHORITY_ENV,
        value='' if authority is None else authority,
    )


def clear_active_skill_names_env(env: MutableMapping[str, str]) -> Optional[str]:
    """Clear the active-skill-name binding and return the previous value."""
    return _clear_env_value(env, control_plane_env.ACTIVE_SKILL_NAMES_ENV)


def clear_active_skill_obligations_env(env: MutableMapping[str, str]) -> Optional[str]:
    """Clear the active-skill-obligation binding and return the previous value."""
    return _clear_env_value(env, control_plane_env.ACTIVE_SKILL_OBLIGATIONS_ENV)


def clear_changed_scope_authority_env(env: MutableMapping[str, str]) -> Optional[str]:
    """Clear the changed-scope authority binding and return the previous value."""
    return _clear_env_value(env, control_plane_env.CHANGED_SCOPE_AUTHORITY_ENV)


# ============================================================================
# Private Helpers
# ============================================================================


def _bind_env_path(
    env: MutableMapping[str, str],
    *,
    env_name: str,
    value: Optional[Union[str, Path]],
) -> None:
    _bind_env_value(env, env_name=env_name, value='' if value is None else str(value))


def _bind_env_value(
    env: MutableMapping[str, str],
    *,
    env_name: str,
    value: str,
) -> None:
    token = str(value or '').strip()
    env.pop(env_name, None)
    if token:
        env[env_name] = token


def _clear_env_value(env: MutableMapping[str, str], env_name: str) -> Optional[str]:
    return env.pop(env_name, None)


def _normalize_skill_names(skill_names: Optional[Union[str, Sequence[str]]]) -> str:
    if isinstance(skill_names, str):
        return skill_names
    if skill_names is None:
        return ''
    return ','.join(str(item or '').strip() for item in skill_names if str(item or '').strip())


def _normalize_skill_obligations(obligations: Optional[Union[str, Mapping[str, object]]]) -> str:
    if obligations is None:
        return ''
    normalized = control_plane_env.active_skill_obligations(
        env={control_plane_env.ACTIVE_SKILL_OBLIGATIONS_ENV: obligations}
    )
    if not normalized:
        return ''
    return json.dumps(normalized, ensure_ascii=True, separators=(',', ':'))
