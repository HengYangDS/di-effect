"""Preflight cache fixtures for policy-runtime tests."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import Callable
from typing import Dict
from typing import Mapping
from typing import Optional

from di_effect_tooling.repo.policy.runtime.preflight.cache_hits.model import (
    PreflightCacheBindingSpec,
)
from tests._json import write_json_mapping_file

# ============================================================================
# Private Helpers
# ============================================================================


def write_preflight_cache_hit(
    path: Path,
    *,
    version: int,
    key: str,
    fingerprint: str = 'fresh',
    entry_extra: Optional[Mapping[str, object]] = None,
) -> Path:
    """Write one cache-hit fixture and return its path."""
    entry: Dict[str, object] = {'fingerprint': fingerprint}
    entry.update(entry_extra or {})
    write_json_mapping_file(
        path,
        {'version': version, 'entries': {key: entry}},
        ensure_parent=True,
    )
    return path


def preflight_cache_env(
    path: Path,
    *,
    enabled_env: str,
    path_env: str,
) -> Dict[str, str]:
    """Return environment variables that enable one preflight cache file."""
    return {enabled_env: '1', path_env: str(path)}


def preflight_cache_binding(
    *,
    cache_env_name: str = 'DI_EFFECT_DEMO_CACHE',
    cache_path_env_name: str = 'DI_EFFECT_DEMO_CACHE_PATH',
    default_cache_path: Path = Path('var/cache/demo.json'),
    cache_version: Optional[int] = None,
) -> PreflightCacheBindingSpec:
    """Return one preflight cache binding fixture."""
    return PreflightCacheBindingSpec(
        cache_env_name=cache_env_name,
        cache_path_env_name=cache_path_env_name,
        default_cache_path=default_cache_path,
        cache_version=cache_version,
    )


def fail_if_called(message: str) -> Callable[..., object]:
    """Return a callable that fails the test when an avoided path runs."""
    return lambda *_args, **_kwargs: (_ for _ in ()).throw(AssertionError(message))
