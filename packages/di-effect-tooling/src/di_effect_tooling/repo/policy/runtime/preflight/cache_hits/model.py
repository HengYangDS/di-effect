"""Policy preflight cache-hit probe model.

Responsibility: define cache binding and Python entrypoint probe specs.
Usage: import from preflight cache core, concrete probes, and focused tests.
Boundary: immutable model shape only; cache loading and probe execution live in siblings.
"""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import Callable
from typing import Dict
from typing import Optional
from typing import Sequence
from typing import Tuple

from di_effect_compat.runtime.attrs import frozen

# ============================================================================
# Types and Constants
# ============================================================================

CacheEntriesLoader = Callable[..., Dict[str, object]]

# ============================================================================
# Public API
# ============================================================================


@frozen
class PreflightCacheBindingSpec:
    """Declarative cache-authority binding for one policy preflight probe."""

    cache_env_name: str
    cache_path_env_name: str
    default_cache_path: Path
    cache_version: Optional[int] = None

    @classmethod
    def from_authority(
        cls,
        authority: object,
        *,
        cache_env_attr: str = 'CACHE_ENV',
        cache_path_env_attr: str = 'CACHE_PATH_ENV',
        default_cache_path_attr: str = 'DEFAULT_CACHE_PATH',
        cache_version_attr: Optional[str] = 'CACHE_VERSION',
    ) -> 'PreflightCacheBindingSpec':
        """Build a binding from one cache authority object."""
        version = None if cache_version_attr is None else getattr(authority, cache_version_attr)
        return cls(
            cache_env_name=str(getattr(authority, cache_env_attr)),
            cache_path_env_name=str(getattr(authority, cache_path_env_attr)),
            default_cache_path=Path(getattr(authority, default_cache_path_attr)),
            cache_version=None if version is None else int(version),
        )


@frozen
class PythonEntryPointProbeSpec:
    """Declarative canonical Python entrypoint contract for one preflight probe."""

    binding: PreflightCacheBindingSpec
    module: str
    required_payload_tokens: Tuple[str, ...] = ()

    @classmethod
    def from_authority(
        cls,
        authority: object,
        *,
        module: str,
        required_payload_tokens: Sequence[str] = (),
        cache_env_attr: str = 'CACHE_ENV',
        cache_path_env_attr: str = 'CACHE_PATH_ENV',
        default_cache_path_attr: str = 'DEFAULT_CACHE_PATH',
        cache_version_attr: Optional[str] = 'CACHE_VERSION',
    ) -> 'PythonEntryPointProbeSpec':
        """Build a Python-entrypoint probe from one cache authority object."""
        return cls(
            binding=PreflightCacheBindingSpec.from_authority(
                authority,
                cache_env_attr=cache_env_attr,
                cache_path_env_attr=cache_path_env_attr,
                default_cache_path_attr=default_cache_path_attr,
                cache_version_attr=cache_version_attr,
            ),
            module=module,
            required_payload_tokens=tuple(required_payload_tokens),
        )
