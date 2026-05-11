"""Changed-scope resolution helpers.

Responsibility: resolve repo-runtime changed-scope manifest presence and active-skill manifest paths.
Usage: import from repo runtime consumers that need control-plane manifest detection or active-skill path resolution.
Boundary: repo-runtime detection only; changed-file/governance-fact manifest owners live in process/runtime owner modules.
"""

# ============================================================================
# Imports
# ============================================================================

import os
from pathlib import Path
from typing import Mapping
from typing import Optional
from typing import Sequence
from typing import Tuple

import di_effect_tooling.process.control_plane_authority as control_plane_authority
import di_effect_tooling.process.control_plane_env as control_plane_env
import di_effect_tooling.repo.runtime.changed_scope.control_plane_env as control_plane_env_groups
from di_effect_tooling.process.changed_scope import (
    load_changed_scope_paths as load_process_changed_scope_paths,
)
from di_effect_tooling.process.changed_scope import (
    resolve_governance_facts_manifest_path as resolve_process_governance_facts_manifest_path,
)

# ============================================================================
# Public API
# ============================================================================


def control_plane_manifest_requested(
    *,
    env: Optional[Mapping[str, str]] = None,
    names: Sequence[str] = control_plane_env_groups.CONTROL_PLANE_MANIFEST_ENV_NAMES,
) -> bool:
    """Return whether any tracked control-plane manifest binding is present."""
    env_mapping = os.environ if env is None else env
    return any(_normalized_env_value(env_mapping, name) for name in names)


def resolve_active_skill_manifest_path(
    root: Path,
    *,
    env: Optional[Mapping[str, str]] = None,
    require_file: bool = False,
) -> Optional[Path]:
    """Resolve the optional active-skill manifest path."""
    return _resolve_manifest_value_path(
        root,
        raw=control_plane_env.active_skill_manifest_value(env=env),
        require_file=require_file,
    )


def load_changed_scope_paths(
    root: Path,
    *,
    env: Optional[Mapping[str, str]] = None,
) -> Optional[Tuple[str, ...]]:
    """Load normalized changed-scope paths through the repo-runtime owner boundary."""
    return load_process_changed_scope_paths(root, env=env)


def load_frontloaded_changed_scope_paths(
    root: Path,
    *,
    env: Optional[Mapping[str, str]] = None,
) -> Tuple[str, ...]:
    """Load one changed scope only when governance-facts authority is already bound."""
    env_mapping = os.environ if env is None else env
    if not control_plane_authority.governance_facts_authority_required(env_mapping):
        raise RuntimeError(_frontloaded_governance_facts_issue())
    scope = load_process_changed_scope_paths(root, env=env_mapping)
    if scope is None:
        raise RuntimeError(_frontloaded_governance_facts_issue())
    return scope


def resolve_governance_facts_manifest_path(
    root: Path,
    *,
    env: Optional[Mapping[str, str]] = None,
    require_file: bool = False,
) -> Optional[Path]:
    """Resolve the optional governance-facts manifest path through the repo-runtime boundary."""
    return resolve_process_governance_facts_manifest_path(
        root,
        env=env,
        require_file=require_file,
    )


# ============================================================================
# Private Helpers
# ============================================================================


def _normalized_env_value(env: Mapping[str, str], env_name: str) -> str:
    return str(env.get(env_name, '') or '').strip()


def _frontloaded_governance_facts_issue() -> str:
    return f'front-loaded governance facts are required; bind {control_plane_env.GOVERNANCE_FACTS_MANIFEST_ENV} and {control_plane_env.CHANGED_SCOPE_AUTHORITY_ENV}={control_plane_env.GOVERNANCE_FACTS_CHANGED_SCOPE_AUTHORITY} before execution'


def _resolve_manifest_value_path(
    root: Path,
    *,
    raw: str,
    require_file: bool,
) -> Optional[Path]:
    if not raw:
        return None
    candidate = Path(raw)
    manifest_path = candidate if candidate.is_absolute() else (root / candidate)
    if require_file and not manifest_path.is_file():
        return None
    return manifest_path
