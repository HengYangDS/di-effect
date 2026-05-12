"""Changed-scope transport helpers.

Responsibility: resolve changed-scope transport manifests and load normalized path payloads.
Usage: import from git/runtime helpers that consume changed-scope transport bindings.
Boundary: env-bound manifest resolution and payload parsing only; no git fallback or env mutation.
"""

# ============================================================================
# Imports
# ============================================================================

import os
from pathlib import Path
from typing import List
from typing import Mapping
from typing import Optional
from typing import Sequence
from typing import Tuple

import di_effect_tooling.process.control_plane_authority as control_plane_authority
import di_effect_tooling.process.control_plane_env as control_plane_env
from di_effect_stdlib.config.loaders.formats.json.load import load_json_mapping

# ============================================================================
# Types and Constants
# ============================================================================

_GOVERNANCE_FACTS_SCHEMA_VERSION = 1
_VOLATILE_CHAT_HANDOFFS_ROOT = 'var/artifacts/coordination/'
_VOLATILE_CHAT_HANDOFF_MARKER = '_chat_handoff'
_VOLATILE_CHAT_HANDOFF_SUFFIX = '.md'
_VOLATILE_ROOT_MERGE_FILE_PREFIX = '.merge_file_'
_VOLATILE_GITLAB_LOCAL_ROOT = '.gitlab-ci-local/'
_ScopeCache = Tuple[str, Optional[float], Optional[Tuple[str, ...]]]
_GOVERNANCE_FACTS_CACHE = ('', None, None)  # type: _ScopeCache

# ============================================================================
# Public API
# ============================================================================


def load_changed_scope_paths(
    root: Path,
    *,
    env: Optional[Mapping[str, str]] = None,
) -> Optional[Tuple[str, ...]]:
    """Load normalized changed paths from changed-scope transport manifests."""
    env_mapping = os.environ if env is None else env
    governance_scope = _load_governance_facts_changed_scope(root, env=env_mapping)
    if governance_scope is not None:
        return governance_scope
    governance_manifest = resolve_governance_facts_manifest_path(
        root,
        env=env_mapping,
        require_file=False,
    )
    if governance_manifest is not None:
        raise RuntimeError(_bound_governance_manifest_issue(governance_manifest))
    if control_plane_authority.governance_facts_authority_required(env_mapping):
        raise RuntimeError(_governance_facts_authority_issue(root, env_mapping))
    return None


def resolve_governance_facts_manifest_path(
    root: Path,
    *,
    env: Optional[Mapping[str, str]] = None,
    require_file: bool = False,
) -> Optional[Path]:
    """Resolve the optional governance-facts manifest path."""
    return _resolve_manifest_path(
        root,
        env_name=control_plane_env.GOVERNANCE_FACTS_MANIFEST_ENV,
        env=env,
        require_file=require_file,
    )


def is_volatile_chat_handoff_artifact_path(path: str) -> bool:
    """Return whether one normalized path is a volatile host chat handoff artifact."""
    label = str(path or '').strip().replace('\\', '/')
    filename = label.rsplit('/', 1)[-1]
    return (
        label.startswith(_VOLATILE_CHAT_HANDOFFS_ROOT)
        and _VOLATILE_CHAT_HANDOFF_MARKER in filename
        and filename.endswith(_VOLATILE_CHAT_HANDOFF_SUFFIX)
    )


def is_volatile_changed_scope_artifact_path(path: str) -> bool:
    """Return whether one path is host/tool residue outside governed changed scope."""
    label = str(path or '').strip().replace('\\', '/')
    if not label:
        return False
    if is_volatile_chat_handoff_artifact_path(label):
        return True
    if label.startswith(_VOLATILE_GITLAB_LOCAL_ROOT):
        return True
    return '/' not in label and label.startswith(_VOLATILE_ROOT_MERGE_FILE_PREFIX)


# ============================================================================
# Private Helpers
# ============================================================================


def _normalized_env_value(env: Mapping[str, str], env_name: str) -> str:
    return str(env.get(env_name, '') or '').strip()


def _resolve_manifest_path(
    root: Path,
    *,
    env_name: str,
    env: Optional[Mapping[str, str]],
    require_file: bool,
) -> Optional[Path]:
    env_mapping = os.environ if env is None else env
    raw = _normalized_env_value(env_mapping, env_name)
    if not raw:
        return None
    candidate = Path(raw)
    manifest_path = candidate if candidate.is_absolute() else (root / candidate)
    if require_file and not manifest_path.is_file():
        return None
    return manifest_path


def _load_governance_facts_changed_scope(
    root: Path,
    *,
    env: Optional[Mapping[str, str]],
) -> Optional[Tuple[str, ...]]:
    global _GOVERNANCE_FACTS_CACHE  # noqa: PLW0603
    manifest = resolve_governance_facts_manifest_path(root, env=env, require_file=True)
    if manifest is None:
        return None
    try:
        stats = manifest.stat()
    except OSError:
        return None
    cache_path, cache_mtime, cache_items = _GOVERNANCE_FACTS_CACHE
    if (
        cache_items is not None
        and cache_path == str(manifest)
        and cache_mtime is not None
        and float(cache_mtime) == float(stats.st_mtime)
    ):
        return cache_items
    payload = _load_governance_facts_payload(manifest)
    if payload is None:
        return None
    items = _normalize_scope_paths(payload.get('paths') or ())
    _GOVERNANCE_FACTS_CACHE = (str(manifest), float(stats.st_mtime), items)
    return items


def _governance_facts_authority_issue(root: Path, env: Mapping[str, str]) -> str:
    if not _normalized_env_value(env, control_plane_env.CHANGED_SCOPE_AUTHORITY_ENV):
        return 'governance-facts authority is required but no authority binding was provided'
    manifest = resolve_governance_facts_manifest_path(root, env=env, require_file=False)
    if manifest is None:
        return (
            'governance-facts authority is required but '
            f'{control_plane_env.GOVERNANCE_FACTS_MANIFEST_ENV} is not bound'
        )
    if not manifest.is_file():
        return 'governance-facts authority is required but the bound manifest file is missing'
    return 'governance-facts authority is required but the bound manifest payload is invalid'


def _bound_governance_manifest_issue(manifest: Path) -> str:
    if not manifest.is_file():
        return (
            'governance-facts manifest is bound but the manifest file is missing; '
            'governance facts are the only accepted changed-scope transport'
        )
    return (
        'governance-facts manifest is bound but the manifest payload is invalid; '
        'governance facts are the only accepted changed-scope transport'
    )


def _load_governance_facts_payload(manifest: Path) -> Optional[dict]:
    try:
        payload = load_json_mapping(manifest, encoding='utf-8')
    except (OSError, TypeError, ValueError):
        return None
    if not isinstance(payload, dict):
        return None
    if payload.get('schema_version') != _GOVERNANCE_FACTS_SCHEMA_VERSION:
        return None
    return payload


def _normalize_scope_paths(paths: Sequence[object]) -> Tuple[str, ...]:
    ordered: List[str] = []
    seen = set()
    for raw in paths:
        normalized_path = str(raw or '').strip().replace('\\', '/')
        if normalized_path.startswith('./'):
            normalized_path = normalized_path[2:]
        if (
            not normalized_path
            or normalized_path == '.'
            or normalized_path in seen
            or is_volatile_changed_scope_artifact_path(normalized_path)
        ):
            continue
        seen.add(normalized_path)
        ordered.append(normalized_path)
    return tuple(ordered)
