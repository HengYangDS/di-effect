"""Documentation catalog generation helpers.

Responsibility: Build the machine-readable docs catalog from registry metadata.
Usage: Import ``generate_catalog`` from doc sync scripts and CI checks.
Boundary: Reads and writes local repo files only; no command execution.
"""

# ============================================================================
# Imports
# ============================================================================

import json
from pathlib import Path
from typing import Any
from typing import Dict
from typing import List
from typing import Optional

from di_effect_compat.toml import tomllib
from di_effect_stdlib.io.text import write_text

# ============================================================================
# Exports
# ============================================================================

__all__ = ['generate_catalog']

# ============================================================================
# Types and Constants
# ============================================================================

_DEFAULT_REGISTRY = Path('docs/_meta/registry.toml')
_DEFAULT_COLLECTIONS = Path('docs/_meta/collections.toml')
_DEFAULT_OUTPUT = Path('docs/_meta/catalog.json')

# ============================================================================
# Public API
# ============================================================================


def generate_catalog(
    root: Path,
    *,
    registry_path: Optional[Path] = None,
    collections_path: Optional[Path] = None,
    output_path: Optional[Path] = None,
) -> Path:
    """Build ``catalog.json`` from registry and collection metadata.

    Args:
        root (Path): Repository root path.
        registry_path (Optional[Path]): Optional registry path override.
        collections_path (Optional[Path]): Optional collections path override.
        output_path (Optional[Path]): Optional output path override.

    Returns:
        Path: Generated catalog file path.
    """
    reg_file = root / (registry_path or _DEFAULT_REGISTRY)
    col_file = root / (collections_path or _DEFAULT_COLLECTIONS)
    out_file = root / (output_path or _DEFAULT_OUTPUT)

    registry = _load_toml(reg_file)
    collections = _load_toml(col_file) if col_file.is_file() else {}

    docs_root = reg_file.parent.parent
    entries: List[Dict[str, Any]] = []
    raw_docs = registry.get('documents')
    if not isinstance(raw_docs, list):
        raw_docs = registry.get('entries', [])
    if not isinstance(raw_docs, list):
        raw_docs = []
    for entry in raw_docs:
        if not isinstance(entry, dict):
            continue
        path = entry.get('path', '')
        zone = entry.get('zone', entry.get('domain', 'unknown'))
        full = docs_root / path
        if not full.is_file():
            full = root / path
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

    catalog = {
        'generated': True,
        'entry_count': len(entries),
        'collections': collections.get('collection', []),
        'entries': entries,
    }

    out_file.parent.mkdir(parents=True, exist_ok=True)
    write_text(
        out_file,
        json.dumps(catalog, indent=2, ensure_ascii=False) + '\n',
        encoding='utf-8',
        newline='\n',
    )
    return out_file


# ============================================================================
# Private Helpers
# ============================================================================


def _load_toml(path: Path) -> Dict[str, Any]:
    """Load one TOML file into a normalized mapping.

    Args:
        path (Path): TOML file path.

    Returns:
        Dict[str, Any]: Parsed top-level table with string keys.
    """
    payload = tomllib.loads(path.read_text('utf-8'))
    if not isinstance(payload, dict):
        raise TypeError('TOML documents must parse to a top-level table.')
    return {str(key): value for key, value in payload.items()}
