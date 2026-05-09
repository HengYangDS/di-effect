"""Tracked package build manifest helpers.

Responsibility: write the canonical build manifest for one package build invocation.
Usage: import from package build control workflows and focused manifest tests.
Boundary: manifest payload rendering and artifact writing only; package execution lives elsewhere.
"""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import Dict
from typing import List

from di_effect_stdlib.io.paths import format_path
from di_effect_tooling.repo.artifact_defaults import PACKAGE_BUILD_MANIFEST_JSON
from di_effect_tooling.repo.runtime.artifacts.writing.json_mapping import (
    write_json_mapping_artifact,
)

# ============================================================================
# Types and Constants
# ============================================================================

_BUILD_MANIFEST_FILENAME = Path(PACKAGE_BUILD_MANIFEST_JSON).name

# ============================================================================
# Public API
# ============================================================================


def write_build_manifest(
    *,
    root: Path,
    output_root: Path,
    entries: List[Dict[str, object]],
) -> Path:
    """Write a deterministic package build manifest."""
    payload = {
        'artifact_root': format_path(output_root, root),
        'packages': entries,
    }
    write_json_mapping_artifact(
        output_root,
        _BUILD_MANIFEST_FILENAME,
        payload,
        sort_keys=True,
        newline='\n',
    )
    return output_root / _BUILD_MANIFEST_FILENAME
