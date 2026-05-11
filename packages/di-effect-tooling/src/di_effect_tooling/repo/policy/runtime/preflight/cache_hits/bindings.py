"""Callable preflight cache-hit bindings.

Responsibility: bind cache-hit probe specs to callable runtime preflight checks.
Usage: instantiate from concrete preflight cache-hit declaration modules.
Boundary: callable adapters only; cache resolution mechanics live in sibling modules.
"""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import Callable
from typing import Dict
from typing import Optional
from typing import Sequence
from typing import cast

from di_effect_compat.runtime.attrs import frozen
from di_effect_tooling.cli.runtime_support.cache import load_cache_entries
from di_effect_tooling.repo.policy.runtime.preflight.cache_hits.core import (
    bound_cache_entry_matches,
)
from di_effect_tooling.repo.policy.runtime.preflight.cache_hits.entrypoints import (
    entrypoint_cache_hit,
)
from di_effect_tooling.repo.policy.runtime.preflight.cache_hits.entrypoints import (
    resolve_probe_payload,
)
from di_effect_tooling.repo.policy.runtime.preflight.cache_hits.model import (
    PythonEntryPointProbeSpec,
)

# ============================================================================
# Public API
# ============================================================================


@frozen
class EntrypointCacheHitCheck:
    """Callable preflight check for full-scope entrypoint cache hits."""

    spec: PythonEntryPointProbeSpec
    key: str
    fingerprint_owner: object
    fingerprint_attr: str
    allow_payload: bool = False

    def __call__(self, root: Path, step: dict, step_env: Dict[str, str]) -> bool:
        """Return whether this entrypoint cache can skip before spawn."""
        return entrypoint_cache_hit(
            root,
            step,
            step_env,
            spec=self.spec,
            load_entries=load_cache_entries,
            key=self.key,
            fingerprint=self._fingerprint(),
            allow_payload=self.allow_payload,
        )

    def _fingerprint(self) -> Callable[[Path], Optional[str]]:
        return cast(
            Callable[[Path], Optional[str]],
            getattr(self.fingerprint_owner, self.fingerprint_attr),
        )


@frozen
class PathEntrypointCacheHitCheck:
    """Callable preflight check for path-scoped entrypoint cache hits."""

    spec: PythonEntryPointProbeSpec
    key: str
    fingerprint_owner: object
    fingerprint_attr: str

    def __call__(self, root: Path, step: dict, step_env: Dict[str, str]) -> bool:
        """Return whether this path-scoped entrypoint cache can skip before spawn."""
        payload = resolve_probe_payload(step, step_env, spec=self.spec)
        if payload is None or any(str(token).startswith('-') for token in payload):
            return False
        paths = [str(token) for token in payload if str(token).strip()]
        return bound_cache_entry_matches(
            root,
            step_env,
            binding=self.spec.binding,
            load_entries=load_cache_entries,
            key=self.key,
            fingerprint=self._fingerprint()(root, paths),
        )

    def _fingerprint(self) -> Callable[[Path, Optional[Sequence[str]]], Optional[str]]:
        return cast(
            Callable[[Path, Optional[Sequence[str]]], Optional[str]],
            getattr(self.fingerprint_owner, self.fingerprint_attr),
        )
