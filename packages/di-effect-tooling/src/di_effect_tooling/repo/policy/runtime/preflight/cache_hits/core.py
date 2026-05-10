"""Policy preflight cache-hit core mechanics.

Responsibility: resolve env-controlled cache entries, command payloads, and generic cache matches.
Usage: import from concrete preflight probes and focused runtime tests.
Boundary: generic cache mechanics only; concrete policy checks live in the checks module.
"""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from threading import RLock
from typing import Dict
from typing import List
from typing import Mapping
from typing import Optional
from typing import Sequence
from typing import cast

from di_effect_compat.runtime.attrs import frozen
from di_effect_stdlib.constants.bools import STR_TO_BOOL
from di_effect_tooling.repo.policy.runtime.preflight.cache_hits.model import CacheEntriesLoader
from di_effect_tooling.repo.policy.runtime.preflight.cache_hits.model import (
    PreflightCacheBindingSpec,
)
from di_effect_tooling.repo.runtime.changed_scope.repo_state import RepoStateScope

# ============================================================================
# Types and Constants
# ============================================================================

_UNSET = object()
_CACHE_ENTRIES_LOCK = RLock()
_CACHE_ENTRIES_BY_TOKEN: Dict[tuple, Dict[str, object]] = {}

# ============================================================================
# Public API
# ============================================================================


def env_mapping_enabled(env: Mapping[str, str], name: str, *, default: bool = False) -> bool:
    """Return normalized boolean flag from one env mapping."""
    raw = str(env.get(name, '') or '').strip().lower()
    if not raw:
        return default
    return bool(STR_TO_BOOL.get(raw, False))


def resolve_cache_entries_for_env(
    root: Path,
    env: Dict[str, str],
    *,
    env_name: str,
    default_path: Path,
    version: Optional[int],
    load_entries: CacheEntriesLoader,
) -> Dict[str, object]:
    """Load one cache entry mapping using env override semantics."""
    cache_path = _resolve_cache_path_from_env(
        root,
        env,
        env_name=env_name,
        default_path=default_path,
    )
    return _load_cache_entries_for_run(
        cache_path,
        version=version,
        load_entries=load_entries,
    )


def resolve_bound_cache_entries(
    root: Path,
    step_env: Dict[str, str],
    *,
    binding: PreflightCacheBindingSpec,
    load_entries: CacheEntriesLoader,
) -> Dict[str, object]:
    """Load cache entries through one declared preflight cache binding."""
    return resolve_cache_entries_for_env(
        root,
        step_env,
        env_name=binding.cache_path_env_name,
        default_path=binding.default_cache_path,
        version=binding.cache_version,
        load_entries=load_entries,
    )


def step_command(step: dict) -> List[str]:
    """Return normalized string command parts for one policy step."""
    return [str(part) for part in step.get('command', [])]


@frozen
class CommandCacheContext:
    """Resolved command/env cache controls for one policy preflight probe."""

    command: Sequence[str]
    env: Mapping[str, str]
    binding: PreflightCacheBindingSpec

    def enabled(self, *, default: bool = False) -> bool:
        """Return cache enablement from command flags and policy step env."""
        if '--no-cache' in self.command:
            return False
        if '--cache' in self.command:
            return True
        return env_mapping_enabled(self.env, self.binding.cache_env_name, default=default)

    def path(self, root: Path) -> Path:
        """Return cache path from command option, env override, or default path."""
        path_value = self.option_value('--cache-path')
        if path_value is None:
            path_value = str(self.env.get(self.binding.cache_path_env_name, '') or '').strip()
        if path_value:
            path = Path(path_value).expanduser()
            return path.resolve() if path.is_absolute() else (root / path).resolve()
        return (root / self.binding.default_cache_path).resolve()

    def option_value(self, option: str) -> Optional[str]:
        """Return one CLI option value from ``--option value`` or ``--option=value``."""
        prefixed = option + '='
        for index, token in enumerate(self.command):
            value = str(token)
            if value.startswith(prefixed):
                return value[len(prefixed) :]
            if value == option and index + 1 < len(self.command):
                return str(self.command[index + 1])
        return None

    def option_values(self, option: str) -> List[str]:
        """Return all values for a repeatable CLI option."""
        values = []
        prefixed = option + '='
        for index, token in enumerate(self.command):
            value = str(token)
            if value.startswith(prefixed):
                values.append(value[len(prefixed) :])
                continue
            if value == option and index + 1 < len(self.command):
                values.append(str(self.command[index + 1]))
        return values

    def entries(self, root: Path, *, load_entries: CacheEntriesLoader) -> Dict[str, object]:
        """Load cache entries through this command-resolved cache context."""
        return _load_cache_entries_for_run(
            self.path(root),
            version=self.binding.cache_version,
            load_entries=load_entries,
        )

    def entry_matches(
        self,
        root: Path,
        *,
        load_entries: CacheEntriesLoader,
        key: str,
        fingerprint: Optional[str],
        outputs: object = _UNSET,
    ) -> bool:
        """Return whether this command-resolved cache contains the expected entry."""
        if not fingerprint:
            return False
        return cache_entry_matches(
            self.entries(root, load_entries=load_entries),
            key,
            fingerprint,
            outputs=outputs,
        )


def cache_entry_matches(
    entries: Mapping[str, object],
    key: str,
    fingerprint: str,
    *,
    outputs: object = _UNSET,
) -> bool:
    """Return whether one cached mapping matches the expected fingerprint and outputs."""
    cached = entries.get(key, {})
    if not isinstance(cached, dict):
        return False
    cached_mapping = cast(Dict[str, object], cached)
    if cached_mapping.get('fingerprint') != fingerprint:
        return False
    if outputs is _UNSET:
        return True
    return cached_mapping.get('outputs') == outputs


def repo_state_entry_matches(
    root: Path,
    entries: Mapping[str, object],
    *,
    key: str,
    scope: RepoStateScope,
    current_state: Optional[Mapping[str, str]],
    outputs: object = _UNSET,
) -> bool:
    """Return whether one cached entry matches a declared repo-state scope."""
    if current_state is None:
        return False
    cached = entries.get(key, {})
    if not isinstance(cached, Mapping):
        return False
    cached_mapping = cast(Dict[str, object], cached)
    if not scope.hit(root, cached_mapping.get('repo_state'), current_state):
        return False
    if outputs is _UNSET:
        return True
    return cached_mapping.get('outputs') == outputs


def bound_cache_entry_matches(
    root: Path,
    step_env: Dict[str, str],
    *,
    binding: PreflightCacheBindingSpec,
    load_entries: CacheEntriesLoader,
    key: str,
    fingerprint: Optional[str],
    outputs: object = _UNSET,
) -> bool:
    """Return whether one cache binding contains the expected entry."""
    if not fingerprint:
        return False
    return cache_entry_matches(
        resolve_bound_cache_entries(
            root,
            step_env,
            binding=binding,
            load_entries=load_entries,
        ),
        key,
        fingerprint,
        outputs=outputs,
    )


# ============================================================================
# Private Helpers
# ============================================================================


def _load_cache_entries_for_run(
    path: Path,
    *,
    version: Optional[int],
    load_entries: CacheEntriesLoader,
) -> Dict[str, object]:
    token = _cache_entries_token(path, version=version, load_entries=load_entries)
    with _CACHE_ENTRIES_LOCK:
        cached = _CACHE_ENTRIES_BY_TOKEN.get(token)
        if cached is not None:
            return dict(cached)
    if version is None:
        entries = load_entries(path)
    else:
        entries = load_entries(path, expected_version=version)
    resolved = dict(entries)
    with _CACHE_ENTRIES_LOCK:
        _CACHE_ENTRIES_BY_TOKEN[token] = resolved
    return dict(resolved)


def _cache_entries_token(
    path: Path,
    *,
    version: Optional[int],
    load_entries: CacheEntriesLoader,
) -> tuple:
    try:
        stat = path.stat()
        file_state = (
            int(getattr(stat, 'st_ino', 0) or 0),
            int(stat.st_mtime_ns),
            int(getattr(stat, 'st_ctime_ns', 0) or 0),
            int(stat.st_size),
        )
    except OSError:
        file_state = None
    return (id(load_entries), path.resolve().as_posix(), version, file_state)


def _resolve_cache_path_from_env(
    root: Path,
    env: Dict[str, str],
    *,
    env_name: str,
    default_path: Path,
) -> Path:
    raw = str(env.get(env_name, '') or '').strip()
    if raw:
        return Path(raw).expanduser().resolve()
    return (root / default_path).resolve()
