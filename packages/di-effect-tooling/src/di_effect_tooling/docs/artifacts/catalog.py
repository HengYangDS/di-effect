"""Documentation catalog generation helpers.

Responsibility: Build the machine-readable docs catalog from registry metadata.
Usage: Import ``generate_catalog`` from doc sync scripts and CI checks.
Boundary: Reads and writes local repo files only; no command execution.
"""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import Any
from typing import Dict
from typing import List
from typing import Optional

from di_effect_stdlib.config.loaders.formats.json.dump import dump_json_document
from di_effect_stdlib.config.loaders.formats.toml import load_optional_toml_mapping
from di_effect_stdlib.config.loaders.formats.toml import load_toml_mapping
from di_effect_tooling.docs.docos.control_plane import iter_registry_documents
from di_effect_tooling.docs.docos.registry.documents import resolve_registry_document_path
from di_effect_tooling.repo.runtime.artifacts.writing.text import write_text_path

# ============================================================================
# Types and Constants
# ============================================================================

_DEFAULT_REGISTRY = Path('docs/_meta/registry.toml')
_DEFAULT_COLLECTIONS = Path('docs/_meta/collections.toml')
_DEFAULT_OUTPUT = Path('docs/_meta/catalog.json')

# ============================================================================
# Public API
# ============================================================================


def build_catalog_payload(
    root: Path,
    *,
    registry_path: Optional[Path] = None,
    collections_path: Optional[Path] = None,
) -> Dict[str, Any]:
    """Build one in-memory ``catalog.json`` payload."""
    reg_file = root / (registry_path or _DEFAULT_REGISTRY)
    col_file = root / (collections_path or _DEFAULT_COLLECTIONS)

    registry = load_toml_mapping(reg_file)
    collections = load_optional_toml_mapping(col_file)

    entries: List[Dict[str, Any]] = []
    for entry in iter_registry_documents(registry):
        path = entry.get('path', '')
        zone = entry.get('zone', entry.get('domain', 'unknown'))
        full = resolve_registry_document_path(root, reg_file, path)
        exists = full.is_file()
        cat_entry: Dict[str, Any] = {
            'path': path,
            'zone': zone,
            'exists': exists,
            'size_bytes': full.stat().st_size if exists else 0,
        }
        # Propagate extended registry fields when present.
        for field in ('knowledge_class', 'authority', 'render', 'portal', 'type'):
            if field in entry:
                cat_entry[field] = entry[field]
        entries.append(cat_entry)

    return {
        'generated': True,
        'entry_count': len(entries),
        'collections': collections.get('collection', []),
        'entries': entries,
    }


def render_catalog(
    root: Path,
    *,
    registry_path: Optional[Path] = None,
    collections_path: Optional[Path] = None,
) -> str:
    """Render ``catalog.json`` as normalized JSON text."""
    catalog = build_catalog_payload(
        root,
        registry_path=registry_path,
        collections_path=collections_path,
    )
    return dump_json_document(catalog, indent=2, ensure_ascii=True) + '\n'


def generate_catalog(
    root: Path,
    *,
    registry_path: Optional[Path] = None,
    collections_path: Optional[Path] = None,
    output_path: Optional[Path] = None,
) -> Path:
    """Build ``catalog.json`` from registry and collection metadata."""
    out_file = root / (output_path or _DEFAULT_OUTPUT)

    write_text_path(
        out_file,
        render_catalog(
            root,
            registry_path=registry_path,
            collections_path=collections_path,
        ),
        encoding='utf-8',
        newline='\n',
    )
    return out_file
