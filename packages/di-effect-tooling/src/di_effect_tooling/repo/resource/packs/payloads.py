"""Resource-pack payload helpers.

Responsibility: load and persist tracked manifest and metadata payload files.
Usage: import from pack mutation and catalog sync helpers.
Boundary: payload IO only; callers own validation and workflow decisions.
"""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import Optional
from typing import Tuple

from di_effect_stdlib.config.loaders.formats.json.load import load_json_mapping
from di_effect_stdlib.config.loaders.formats.json.write import write_json_document
from di_effect_stdlib.config.loaders.formats.toml import load_toml_mapping
from di_effect_stdlib.config.loaders.formats.toml import write_toml_mapping

# ============================================================================
# Types and Constants
# ============================================================================

MANIFEST_TOML = 'manifest.toml'
MANIFEST_JSON = 'manifest.json'
METADATA_TOML = 'metadata.toml'
METADATA_JSON = 'metadata.json'
METADATA_SCHEMA_VERSION = 1

# ============================================================================
# Public API
# ============================================================================


def load_manifest_payload(pack_dir: Path) -> Tuple[dict, Optional[Path]]:
    """Load manifest payload from one pack directory."""
    toml_path = pack_dir / MANIFEST_TOML
    if toml_path.exists():
        return load_toml_mapping(toml_path), toml_path
    json_path = pack_dir / MANIFEST_JSON
    if json_path.exists():
        return load_json_mapping(json_path), json_path
    return {}, None


def load_metadata_payload(path: Path, *, schema_default: bool = False) -> dict:
    """Load metadata payload from one explicit path."""
    if not path.exists():
        if schema_default:
            return {'schema_version': METADATA_SCHEMA_VERSION, 'resources': {}}
        return {}
    if path.suffix == '.json':
        return load_json_mapping(path)
    return load_toml_mapping(path)


def load_pack_metadata_payload(pack_dir: Path) -> dict:
    """Load metadata overrides from one pack directory when present."""
    toml_path = pack_dir / METADATA_TOML
    if toml_path.exists():
        return load_toml_mapping(toml_path)
    json_path = pack_dir / METADATA_JSON
    if json_path.exists():
        return load_json_mapping(json_path)
    return {}


def write_resource_payload(path: Path, payload: dict) -> None:
    """Write manifest, metadata, or pack-source payloads as JSON or TOML."""
    path.parent.mkdir(parents=True, exist_ok=True)
    if path.suffix == '.json':
        write_json_document(path, payload, indent=2, sort_keys=True)
        return
    write_toml_mapping(path, payload)
