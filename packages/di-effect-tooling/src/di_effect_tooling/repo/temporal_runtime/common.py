"""Temporal runtime command artifact helpers.

Responsibility: write deterministic reports and events for repo-owned Temporal command surfaces.
Usage: import from concrete Temporal runtime CLI modules.
Boundary: local artifact I/O only; Temporal service orchestration remains in concrete command owners.
"""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import Dict

from di_effect_stdlib.config.loaders.formats.json.write import write_json_document
from di_effect_stdlib.config.loaders.formats.jsonl.append import append_jsonl_mapping
from di_effect_stdlib.runtime.time import utc_now_iso
from di_effect_tooling.repo.runtime.paths.root import repo_root

# ============================================================================
# Public API
# ============================================================================


def utc_timestamp() -> str:
    """Return the current UTC timestamp for report payloads."""
    return utc_now_iso()


def repo_path(value: str) -> Path:
    """Resolve one repository-relative path under the active checkout root."""
    path = Path(value)
    return path if path.is_absolute() else repo_root() / path


def normalize_token(value: str, *, default: str) -> str:
    """Normalize one public CLI token with a fallback."""
    normalized = str(value or '').strip().lower()
    return normalized or default


def write_report(path: Path, payload: Dict[str, object]) -> None:
    """Write one deterministic JSON report."""
    write_json_document(
        path,
        payload,
        ensure_ascii=True,
        indent=2,
        sort_keys=True,
        ensure_parent=True,
    )


def append_event(path: Path, payload: Dict[str, object]) -> None:
    """Append one deterministic JSONL event row."""
    append_jsonl_mapping(path, payload, ensure_ascii=True, sort_keys=True, ensure_parent=True)
