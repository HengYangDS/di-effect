"""Artifact IO loading and path helpers.

Responsibility: load repo artifacts and normalize publication/output paths.
Usage: import from runtime flows that need artifact reads or relative publication fields.
Boundary: artifact reads and path normalization only; no artifact writes or publication side effects.
"""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import Dict
from typing import List
from typing import Optional
from typing import Union

from di_effect_stdlib.config.loaders.formats.json.load import load_optional_json_mapping
from di_effect_tooling.repo.paths.resolution import resolve_repo_path
from di_effect_tooling.repo.paths.strings import relative_posix_path
from di_effect_tooling.runtime.shape import mapping_or_empty
from di_effect_tooling.runtime.shape import mapping_sequence

# ============================================================================
# Public API
# ============================================================================


def load_artifact_mapping(
    path: Path,
    *,
    encoding: str = 'utf-8',
    errors: Optional[str] = None,
) -> Dict[str, object]:
    """Load one JSON artifact mapping with empty-dict fallback."""
    try:
        return mapping_or_empty(load_optional_json_mapping(path, encoding=encoding, errors=errors))
    except (OSError, TypeError, UnicodeDecodeError, ValueError):
        return {}


def load_artifact_rows(
    path: Path,
    *,
    key: str = 'opportunities',
    encoding: str = 'utf-8',
    errors: Optional[str] = None,
) -> List[Dict[str, object]]:
    """Load typed mapping rows from one JSON artifact payload."""
    payload = load_artifact_mapping(path, encoding=encoding, errors=errors)
    rows = payload.get(key)
    if not isinstance(rows, list):
        return []
    return mapping_sequence(rows)


def build_publication_path_fields(
    root: Path,
    *,
    latest_path: Path,
    archive_path: Path,
    latest_key: str = 'latest_path',
    archive_key: str = 'archive_path',
) -> Dict[str, str]:
    """Build relative latest/archive path fields for one published artifact."""
    return {
        str(latest_key): relative_posix_path(root, latest_path),
        str(archive_key): relative_posix_path(root, archive_path),
    }


def resolve_artifact_output_path(root: Path, output_path: Union[str, Path]) -> Path:
    """Resolve one repo-local artifact output path."""
    return resolve_repo_path(root, str(output_path))
