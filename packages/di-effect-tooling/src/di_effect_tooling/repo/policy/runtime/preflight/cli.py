"""CLI-oriented policy preflight probes.

Responsibility: Short-circuit cached CLI checks before process spawning.
Usage: Imported by the policy preflight dispatcher for CLI step identities.
Boundary: CLI smoke cache probing only; execution and reporting stay in CLI smoke runtime.
"""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import Dict
from typing import List
from typing import Sequence

import di_effect_tooling.cli.metadata.smoke_cache as smoke_cache
from di_effect_tooling.cli.metadata.inventory.build import build_cli_inventory
from di_effect_tooling.cli.metadata.inventory.build import filter_cli_inventory_entries
from di_effect_tooling.cli.runtime_support.parsing.arguments import parse_compact_cli_args
from di_effect_tooling.repo.policy.runtime.preflight.cache_hits.core import CommandCacheContext
from di_effect_tooling.repo.policy.runtime.preflight.cache_hits.core import step_command
from di_effect_tooling.repo.policy.runtime.preflight.cache_hits.model import (
    PreflightCacheBindingSpec,
)

# ============================================================================
# Types and Constants
# ============================================================================

_CLI_SMOKE_PREFIX = ('di-effect', 'repo', 'check', 'cli', 'smoke')
_CLI_SMOKE_FLAG_OPTIONS = {
    '--cache': ('cache', True),
    '--log-json': ('log_json', True),
    '--no-cache': ('cache', False),
    '--no-version': ('check_version', False),
    '--verbose': ('verbose', True),
    '--version': ('check_version', True),
}
_CLI_SMOKE_VALUE_OPTIONS = {
    '--cache-path': 'cache_path',
    '--config': 'config',
    '--config-section': 'config_section',
    '--jobs': 'jobs',
    '--timeout': 'timeout',
}
_CACHE_BINDING = PreflightCacheBindingSpec.from_authority(smoke_cache)

# ============================================================================
# Public API
# ============================================================================


def cli_smoke_preflight_cache_hit(root: Path, step: dict, step_env: Dict[str, str]) -> bool:
    """Return whether CLI smoke can be skipped because every entry is cached."""
    command = step_command(step)
    cache_context = CommandCacheContext(command, step_env, _CACHE_BINDING)
    if not cache_context.enabled():
        return False
    entries = build_cli_inventory(root)
    paths = _command_paths(command)
    if paths:
        entries = filter_cli_inventory_entries(entries, root, paths)
    if not entries:
        return False
    cache_entries = smoke_cache.load_smoke_cache(cache_context.path(root))
    for entry in entries:
        fingerprint = smoke_cache.entry_fingerprint(entry, root)
        if not smoke_cache.cache_hit(
            cache_entries,
            key=smoke_cache.cache_entry_key(entry),
            fingerprint=fingerprint,
        ):
            return False
    return True


# ============================================================================
# Private Helpers
# ============================================================================


def _command_paths(command: Sequence[str]) -> List[Path]:
    payload = _cli_smoke_payload(command)
    if not payload:
        return []
    parsed = parse_compact_cli_args(
        payload,
        flag_options=_CLI_SMOKE_FLAG_OPTIONS,
        value_options=_CLI_SMOKE_VALUE_OPTIONS,
        allow_positionals=True,
    )
    if parsed.error is not None:
        return []
    return [Path(token) for token in parsed.positionals]


def _cli_smoke_payload(command: Sequence[str]) -> List[str]:
    if tuple(command[: len(_CLI_SMOKE_PREFIX)]) != _CLI_SMOKE_PREFIX:
        return []
    return [str(part) for part in command[len(_CLI_SMOKE_PREFIX) :]]
