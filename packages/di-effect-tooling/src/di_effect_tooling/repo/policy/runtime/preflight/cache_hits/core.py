"""Policy preflight cache-hit core mechanics.

Responsibility: resolve env-controlled cache entries, command payloads, and generic cache matches.
Usage: import from concrete preflight probes and focused runtime tests.
Boundary: generic cache mechanics only; concrete policy checks live in the checks module.
"""

# ============================================================================
# Imports
# ============================================================================

from collections.abc import Mapping
from collections.abc import Sequence
from pathlib import Path
from threading import RLock
from typing import cast

from attrs import frozen

from di_effect_stdlib.constants.bools import STR_TO_BOOL
from di_effect_tooling.cli.reporting.output import emit_line
from di_effect_tooling.cli.runtime.cache import load_cache_entries
from di_effect_tooling.cli.runtime.cache_entries import load_cache_entries_result
from di_effect_tooling.cli.runtime.caching.paths import resolve_cache_base_root
from di_effect_tooling.cli.runtime.caching.paths import resolve_cache_path_value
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
_CACHE_ENTRIES_BY_TOKEN: dict[tuple, dict[str, object]] = {}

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
    env: dict[str, str],
    *,
    env_name: str,
    default_path: Path,
    version: int | None,
    load_entries: CacheEntriesLoader,
) -> dict[str, object]:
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
    step_env: dict[str, str],
    *,
    binding: PreflightCacheBindingSpec,
    load_entries: CacheEntriesLoader,
) -> dict[str, object]:
    """Load cache entries through one declared preflight cache binding."""
    return resolve_cache_entries_for_env(
        root,
        step_env,
        env_name=binding.cache_path_env_name,
        default_path=binding.default_cache_path,
        version=binding.cache_version,
        load_entries=load_entries,
    )


def resolve_bound_cache_path(
    root: Path,
    step_env: dict[str, str],
    *,
    binding: PreflightCacheBindingSpec,
) -> Path:
    """Resolve the cache path for one declared preflight cache binding."""
    return _resolve_cache_path_from_env(
        root,
        step_env,
        env_name=binding.cache_path_env_name,
        default_path=binding.default_cache_path,
    )


def step_command(step: dict) -> list[str]:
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
        resolved_path = resolve_cache_path_value(root=root, value=path_value)
        if resolved_path is not None:
            return resolved_path
        return (root / self.binding.default_cache_path).resolve()

    def option_value(self, option: str) -> str | None:
        """Return one CLI option value from ``--option value`` or ``--option=value``."""
        prefixed = option + '='
        for index, token in enumerate(self.command):
            value = str(token)
            if value.startswith(prefixed):
                return value[len(prefixed) :]
            if value == option and index + 1 < len(self.command):
                return str(self.command[index + 1])
        return None

    def option_values(self, option: str) -> list[str]:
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

    def entries(self, root: Path, *, load_entries: CacheEntriesLoader) -> dict[str, object]:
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
        fingerprint: str | None,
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
    return _cache_entry_match_result(
        entries,
        key=key,
        fingerprint=fingerprint,
        outputs=outputs,
    ).hit


def repo_state_entry_matches(
    root: Path,
    entries: Mapping[str, object],
    *,
    key: str,
    scope: RepoStateScope,
    current_state: Mapping[str, str] | None,
    outputs: object = _UNSET,
) -> bool:
    """Return whether one cached entry matches a declared repo-state scope."""
    if current_state is None:
        return False
    cached = entries.get(key, {})
    if not isinstance(cached, Mapping):
        return False
    cached_mapping = cast('dict[str, object]', cached)
    if not scope.hit(root, cached_mapping.get('repo_state'), current_state):
        return False
    if outputs is _UNSET:
        return True
    return cached_mapping.get('outputs') == outputs


def bound_cache_entry_matches(
    root: Path,
    step_env: dict[str, str],
    *,
    binding: PreflightCacheBindingSpec,
    load_entries: CacheEntriesLoader,
    key: str,
    fingerprint: str | None,
    outputs: object = _UNSET,
) -> bool:
    """Return whether one cache binding contains the expected entry."""
    cache_path = resolve_bound_cache_path(root, step_env, binding=binding)
    cache_entries = _load_cache_entries_for_run(
        cache_path,
        version=binding.cache_version,
        load_entries=load_entries,
    )
    result = _cache_entry_match_result(
        cache_entries,
        key,
        fingerprint,
        outputs=outputs,
    )
    _emit_cache_match_diagnostic(
        root,
        step_env,
        path=cache_path,
        version=binding.cache_version,
        load_entries=load_entries,
        entries=cache_entries,
        key=key,
        fingerprint=fingerprint,
        result=result,
    )
    return result.hit


# ============================================================================
# Private Helpers
# ============================================================================


def _load_cache_entries_for_run(
    path: Path,
    *,
    version: int | None,
    load_entries: CacheEntriesLoader,
) -> dict[str, object]:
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
    version: int | None,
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


@frozen
class _CacheEntryMatchResult:
    hit: bool
    reason: str
    key_present: bool
    cached_fingerprint: str
    output_status: str


def _cache_entry_match_result(
    entries: Mapping[str, object],
    key: str,
    fingerprint: str | None,
    *,
    outputs: object = _UNSET,
) -> _CacheEntryMatchResult:
    if not fingerprint:
        return _CacheEntryMatchResult(
            hit=False,
            reason='expected_fingerprint_missing',
            key_present=False,
            cached_fingerprint='none',
            output_status='unchecked',
        )
    key_present = key in entries
    if not key_present:
        return _CacheEntryMatchResult(
            hit=False,
            reason='key_missing',
            key_present=False,
            cached_fingerprint='none',
            output_status='unchecked',
        )
    cached = entries[key]
    if not isinstance(cached, dict):
        return _CacheEntryMatchResult(
            hit=False,
            reason='entry_not_mapping',
            key_present=True,
            cached_fingerprint='none',
            output_status='unchecked',
        )
    cached_mapping = cast('dict[str, object]', cached)
    cached_fingerprint = str(cached_mapping.get('fingerprint') or 'none')
    if cached_fingerprint != fingerprint:
        return _CacheEntryMatchResult(
            hit=False,
            reason='fingerprint_mismatch',
            key_present=True,
            cached_fingerprint=cached_fingerprint,
            output_status='unchecked',
        )
    if outputs is _UNSET:
        return _CacheEntryMatchResult(
            hit=True,
            reason='match',
            key_present=True,
            cached_fingerprint=cached_fingerprint,
            output_status='unchecked',
        )
    if cached_mapping.get('outputs') == outputs:
        return _CacheEntryMatchResult(
            hit=True,
            reason='match',
            key_present=True,
            cached_fingerprint=cached_fingerprint,
            output_status='match',
        )
    return _CacheEntryMatchResult(
        hit=False,
        reason='outputs_mismatch',
        key_present=True,
        cached_fingerprint=cached_fingerprint,
        output_status='mismatch',
    )


def _emit_cache_match_diagnostic(
    root: Path,
    step_env: dict[str, str],
    *,
    path: Path,
    version: int | None,
    load_entries: CacheEntriesLoader,
    entries: Mapping[str, object],
    key: str,
    fingerprint: str | None,
    result: _CacheEntryMatchResult,
) -> None:
    if not env_mapping_enabled(step_env, 'DI_EFFECT_POLICY_CACHE_DIAGNOSTICS', default=False):
        return
    load_reason, cache_version = _cache_load_diagnostic(
        path,
        version=version,
        load_entries=load_entries,
    )
    emit_line(
        'Preflight cache match diagnostic: '
        f'key={key} path={_display_cache_path(root, path)} entries={len(entries)} '
        f'load_reason={load_reason} cache_version={cache_version} '
        f'expected_version={version if version is not None else "unchecked"} '
        f'key_present={_yes_no(result.key_present)} '
        f'cached_fingerprint={result.cached_fingerprint} '
        f'expected_fingerprint={fingerprint or "none"} '
        f'outputs={result.output_status} hit={_yes_no(result.hit)} '
        f'reason={result.reason}.'
    )


def _display_cache_path(root: Path, path: Path) -> str:
    resolved_root = root.resolve()
    resolved_path = path.resolve()
    try:
        return resolved_path.relative_to(resolved_root).as_posix()
    except ValueError:
        cache_base_root = resolve_cache_base_root(root)
    if cache_base_root != resolved_root:
        try:
            return resolved_path.relative_to(cache_base_root).as_posix()
        except ValueError:
            return resolved_path.as_posix()
    return resolved_path.as_posix()


def _yes_no(value: bool) -> str:
    return 'yes' if value else 'no'


def _cache_load_diagnostic(
    path: Path,
    *,
    version: int | None,
    load_entries: CacheEntriesLoader,
) -> tuple[str, str]:
    if load_entries is not load_cache_entries:
        return 'custom_loader', 'unchecked'
    result = load_cache_entries_result(path, expected_version=version)
    return result.reason, str(result.cache_version if result.cache_version is not None else 'none')


def _resolve_cache_path_from_env(
    root: Path,
    env: dict[str, str],
    *,
    env_name: str,
    default_path: Path,
) -> Path:
    raw = str(env.get(env_name, '') or '').strip()
    resolved_path = resolve_cache_path_value(root=root, value=raw)
    if resolved_path is not None:
        return resolved_path
    return (root / default_path).resolve()
