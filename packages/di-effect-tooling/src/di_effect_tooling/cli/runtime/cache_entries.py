"""Standard CLI cache-entry payload loading.

Responsibility: Load the shared fingerprint-cache JSON schema and report schema decisions.
Usage: Import from cache facades and policy preflight diagnostics.
Boundary: Cache-entry JSON schema only; CLI option handling and fingerprint computation live elsewhere.
"""

# ============================================================================
# Imports
# ============================================================================

from collections.abc import Mapping
from pathlib import Path

from attrs import frozen

from di_effect_stdlib.config.loaders.formats.json.load import load_json_mapping
from di_effect_tooling.runtime.shape import mapping_or_empty

# ============================================================================
# Public API
# ============================================================================


@frozen
class CacheEntriesLoadResult:
    """Loaded standard cache entries plus the schema decision that produced them."""

    entries: dict[str, object]
    reason: str
    cache_version: object


def load_cache_entries_result(
    path: Path | None, *, expected_version: int | None = None
) -> CacheEntriesLoadResult:
    """Load cache entries and expose the standard cache schema decision."""
    if path is None:
        return CacheEntriesLoadResult({}, 'path_disabled', None)
    try:
        payload = mapping_or_empty(load_json_mapping(path, encoding='utf-8'))
    except OSError:
        return CacheEntriesLoadResult({}, 'file_unavailable', None)
    except (TypeError, ValueError):
        return CacheEntriesLoadResult({}, 'payload_unreadable', None)
    cache_version = payload.get('version')
    if expected_version is not None and payload.get('version') != int(expected_version):
        return CacheEntriesLoadResult({}, 'version_mismatch', cache_version)
    entries = payload.get('entries', {})
    if not isinstance(entries, Mapping):
        return CacheEntriesLoadResult({}, 'entries_not_mapping', cache_version)
    return CacheEntriesLoadResult(mapping_or_empty(entries), 'ok', cache_version)
