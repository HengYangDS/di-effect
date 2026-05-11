"""Report-oriented policy preflight probes.

Responsibility: Short-circuit cached report generation before process spawning.
Usage: Imported by the policy runtime step registry for report-producing step identities.
Boundary: Report cache probing only; concrete report construction stays in report owners.
"""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import Dict
from typing import Sequence

import di_effect_tooling.repo.compliance.reporting.format_migration_cache as format_migration_cache
from di_effect_tooling.cli.runtime_support.cache import load_cache_entries

from .cache_hits.core import CommandCacheContext
from .cache_hits.core import cache_entry_matches
from .cache_hits.core import repo_state_entry_matches
from .cache_hits.core import step_command
from .cache_hits.model import PreflightCacheBindingSpec

# ============================================================================
# Types and Constants
# ============================================================================

_FORMAT_MIGRATION_CACHE_BINDING = PreflightCacheBindingSpec.from_authority(format_migration_cache)

# ============================================================================
# Public API
# ============================================================================


def format_migration_report_preflight_cache_hit(
    root: Path,
    step: dict,
    step_env: Dict[str, str],
) -> bool:
    """Return whether format-migration report generation can be skipped from cache."""
    command = step_command(step)
    cache_context = CommandCacheContext(command, step_env, _FORMAT_MIGRATION_CACHE_BINDING)
    if not cache_context.enabled() or not _format_migration_payload_supported(command):
        return False
    cache_entries = cache_context.entries(root, load_entries=load_cache_entries)
    outputs = format_migration_cache.compute_output_fingerprints(root)
    if outputs is None:
        return False
    repo_state = format_migration_cache.compute_repo_state(root, env=step_env)
    if repo_state_entry_matches(
        root,
        cache_entries,
        key=format_migration_cache.CACHE_KEY,
        scope=format_migration_cache.repo_state_scope(root),
        current_state=repo_state,
        outputs=outputs,
    ):
        return True
    fingerprint = format_migration_cache.compute_fingerprint(root)
    if not fingerprint:
        return False
    return cache_entry_matches(
        cache_entries,
        format_migration_cache.CACHE_KEY,
        fingerprint,
        outputs=outputs,
    )


# ============================================================================
# Private Helpers
# ============================================================================


def _format_migration_payload_supported(command: Sequence[str]) -> bool:
    unsupported_options = {
        '--check',
        '--owner',
        '--output',
        '--output-md',
        '--path',
    }
    for index, token in enumerate(command):
        value = str(token)
        if value in unsupported_options:
            return False
        if any(value.startswith(option + '=') for option in unsupported_options):
            return False
        if index > 0 and str(command[index - 1]) in unsupported_options:
            return False
    return True
