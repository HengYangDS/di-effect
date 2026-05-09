"""DocOS catalog payload helpers."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import Dict
from typing import List

from di_effect_stdlib.config.loaders.formats.json.load import load_json_mapping
from di_effect_tooling.runtime.shape import mapping_sequence

# ============================================================================
# Public API
# ============================================================================


def load_catalog_entries(path: Path) -> List[Dict[str, object]]:
    """Load catalog entries from a DocOS catalog JSON file."""
    payload = load_json_mapping(path, encoding='utf-8')
    return [dict(item) for item in mapping_sequence(payload.get('entries'))]
