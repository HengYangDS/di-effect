"""Resource catalog artifact helpers.

Responsibility: render registry/lock payloads and summarize tracked pack-source metadata.
Usage: import from resource catalog sync code and focused artifact tests.
Boundary: payload shaping only; pack discovery and validation live elsewhere.
"""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

from di_effect_stdlib.config.loaders.formats.json.dump import dump_json_document
from di_effect_stdlib.config.loaders.formats.json.load import load_optional_json_mapping
from di_effect_stdlib.io.paths import format_path
from di_effect_tooling.repo.resource.catalog.generation.packs import PackSpec

# ============================================================================
# Public API
# ============================================================================


def render_catalog_payload(payload: dict) -> str:
    """Render one payload as pretty JSON."""
    return dump_json_document(payload, indent=2, sort_keys=True) + '\n'


def load_generated_at(path: Path) -> str | None:
    """Load the generated_at timestamp from one JSON file."""
    try:
        data = load_optional_json_mapping(path, encoding='utf-8')
    except (OSError, TypeError, UnicodeDecodeError, ValueError):
        return None
    value = data.get('generated_at')
    return str(value) if value else None


def build_resource_registry_payload(
    entries: list[dict],
    *,
    generated_at: str,
    schema_version: int,
) -> dict:
    """Build the registry payload."""
    return {
        'schema_version': schema_version,
        'generated_at': generated_at,
        'resources': sorted(entries, key=lambda item: item['uri']),
    }


def build_resource_lock_payload(
    entries: list[dict],
    pack_versions: dict[str, str],
    *,
    release: str,
    generated_at: str,
    schema_version: int,
) -> dict:
    """Build the lock payload."""
    resources = {
        entry['uri']: entry['cid'] for entry in sorted(entries, key=lambda item: item['uri'])
    }
    return {
        'schema_version': schema_version,
        'release': release,
        'generated_at': generated_at,
        'packs': dict(sorted(pack_versions.items())),
        'resources': resources,
    }


def build_pack_sources_payload(
    packs_root: Path,
    packs: list[PackSpec],
    root: Path,
) -> dict[str, object]:
    """Build the sources payload for the lock file."""
    payload: dict[str, object] = {
        'packs_root': format_path(packs_root, root),
    }
    entries: list[dict[str, object]] = []
    for pack in packs:
        entry: dict[str, object] = {
            'pack': pack.name,
            'root': format_path(pack.root_path, root),
            'manifest': format_path(pack.manifest_path, root),
            'version': pack.version,
            'org': pack.org,
        }
        if pack.owners:
            entry['owners'] = list(pack.owners)
        if pack.tags:
            entry['tags'] = list(pack.tags)
        entries.append(entry)
    payload['packs'] = sorted(entries, key=lambda item: item['pack'])
    return payload
