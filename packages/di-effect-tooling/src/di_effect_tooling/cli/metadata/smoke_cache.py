"""CLI smoke cache and fingerprint helpers.

Responsibility: Resolve cache state and fingerprint CLI smoke inputs.
Usage: Import from CLI smoke control/execution modules and policy preflight probes.
Boundary: Cache metadata only; command execution and report rendering live elsewhere.
"""

# ============================================================================
# Imports
# ============================================================================

import sys
import time
from pathlib import Path
from typing import Dict
from typing import Iterable
from typing import Optional
from typing import Tuple

import di_effect_tooling.cli.runtime_support.cache as workflow_cache
from di_effect_core.runtime.fingerprints.content import fingerprint_tokens
from di_effect_core.runtime.fingerprints.filesystem import path_stat_token
from di_effect_tooling.cli.metadata.inventory.entry import CliEntry
from di_effect_tooling.repo.layout.packages import CLI_PACKAGE
from di_effect_tooling.repo.paths.packages import package_module_path
from di_effect_tooling.repo.runtime.command_plane_registry.manifest import (
    iter_cli_command_plane_registry_payload_paths,
)

# ============================================================================
# Types and Constants
# ============================================================================

CACHE_ENV = 'DI_EFFECT_CLI_SMOKE_CACHE'
CACHE_PATH_ENV = 'DI_EFFECT_CLI_SMOKE_CACHE_PATH'
CACHE_VERSION = 3
DEFAULT_CACHE_PATH = Path('var/cache/cli_smoke.json')
ENV_FINGERPRINT_SOURCES = (
    '.config/requirements/requirements-dev.lock',
    '.config/requirements/requirements-dev.txt',
    'pyproject.toml',
)
_ENV_FINGERPRINT = None  # type: Optional[str]

# ============================================================================
# Public API
# ============================================================================


def resolve_smoke_cache_enabled(value: Optional[bool]) -> bool:
    """Resolve CLI smoke cache enablement."""
    return workflow_cache.resolve_cache_enabled(value=value, env_name=CACHE_ENV, default=False)


def resolve_smoke_cache_path(root: Path, value: Optional[str]) -> Path:
    """Resolve the CLI smoke cache file path."""
    return workflow_cache.resolve_cache_path(
        root=root,
        value=value,
        env_name=CACHE_PATH_ENV,
        default_path=DEFAULT_CACHE_PATH,
    )


def load_smoke_cache(path: Optional[Path]) -> Dict[str, object]:
    """Load CLI smoke cache entries."""
    return workflow_cache.load_cache_entries(path, expected_version=CACHE_VERSION)


def cache_entry_key(entry: CliEntry) -> str:
    """Return the cache key for one CLI smoke entry."""
    return entry.command


def cache_hit(entries: Optional[dict], *, key: str, fingerprint: Optional[str]) -> bool:
    """Return whether one CLI smoke cache entry is fresh."""
    return workflow_cache.cache_entry_matches_fingerprint(entries or {}, key, fingerprint)


def entry_fingerprint(entry: CliEntry, root: Path) -> Optional[str]:
    """Compute a fingerprint for one CLI entry and runtime environment."""
    source_path = _entry_source_path(entry, root)
    if source_path is None or not source_path.is_file():
        return None
    source_token = path_stat_token(source_path)
    if source_token is None:
        return None
    env_fingerprint = _environment_fingerprint(root)
    return fingerprint_tokens((source_token, env_fingerprint))


def update_smoke_cache(
    *,
    cache_path: Optional[Path],
    cache_entries: Optional[dict],
    timings: Iterable[dict],
) -> None:
    """Persist successful CLI smoke fingerprints."""
    if cache_path is None or cache_entries is None:
        return
    now = int(time.time())
    updated = False
    for entry in timings:
        if entry.get('cached') or not entry.get('ok'):
            continue
        cache_key = entry.get('cache_key')
        fingerprint = entry.get('fingerprint')
        if not cache_key or not fingerprint:
            continue
        cache_entries[cache_key] = {'fingerprint': fingerprint, 'timestamp': now}
        updated = True
    if updated:
        workflow_cache.save_cache_entries(
            path=cache_path, entries=cache_entries, version=CACHE_VERSION
        )


# ============================================================================
# Private Helpers
# ============================================================================


def _environment_fingerprint(root: Path) -> str:
    global _ENV_FINGERPRINT  # noqa: PLW0603
    if _ENV_FINGERPRINT is not None:
        return _ENV_FINGERPRINT
    tokens = [sys.version, sys.executable]
    tokens.extend(_existing_path_tokens(root, ENV_FINGERPRINT_SOURCES))
    tokens.extend(_path_tokens(root, iter_cli_command_plane_registry_payload_paths()))
    _ENV_FINGERPRINT = fingerprint_tokens(tokens) or ''
    return _ENV_FINGERPRINT


def _path_tokens(root: Path, paths: Iterable[Path]) -> Tuple[str, ...]:
    tokens = []
    for path in paths:
        token = path_stat_token(path, label=_path_label(root, path))
        if token is not None:
            tokens.append(token)
    return tuple(tokens)


def _path_label(root: Path, path: Path) -> str:
    try:
        return path.resolve().relative_to(root.resolve()).as_posix()
    except (OSError, ValueError):
        return path.as_posix()


def _existing_path_tokens(root: Path, paths: Iterable[str]) -> Tuple[str, ...]:
    tokens = []
    for rel in paths:
        token = path_stat_token(root / rel, label=rel)
        if token is not None:
            tokens.append(token)
    return tuple(tokens)


def _entry_source_path(entry: CliEntry, root: Path) -> Optional[Path]:
    if entry.source == 'di_effect_cli.doctor':
        package_path = package_module_path(CLI_PACKAGE, root)
        return package_path / 'doctor' / '__main__.py'
    if not entry.source.endswith('.py'):
        return None
    return root / entry.source
