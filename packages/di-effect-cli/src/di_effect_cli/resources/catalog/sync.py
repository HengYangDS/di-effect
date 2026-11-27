"""Resource catalog write-or-check.

Responsibility: write generated catalog files, or check that the tracked files match them.
Usage: call from resource catalog generation after the registry and lock texts are rendered.
Boundary: file comparison, writing and reporting only; payload generation lives elsewhere.
"""

# ============================================================================
# Imports
# ============================================================================

import sys
from collections.abc import Sequence
from pathlib import Path

from attrs import frozen

from di_effect_stdlib.io.text import read_text_optional
from di_effect_stdlib.io.text import write_text

# ============================================================================
# Types and Constants
# ============================================================================

REFRESH_HINT = "Run di-effect resources lock to refresh registry and lock."


@frozen(slots=True)
class CatalogArtifact:
    """One generated catalog file with the label used in reports."""

    label: str
    path: Path
    text: str


# ============================================================================
# Public API
# ============================================================================


def sync_catalog_artifacts(artifacts: Sequence[CatalogArtifact], *, check: bool) -> int:
    """Check the tracked catalog files, or write them, and return the exit code."""
    if not check:
        for artifact in artifacts:
            target = artifact.path.resolve()
            write_text(target, artifact.text, encoding="utf-8", newline="\n", ensure_parent=True)
            sys.stdout.write(f"Wrote {artifact.label}: {target}\n")
        return 0
    stale = [
        artifact
        for artifact in artifacts
        if read_text_optional(artifact.path, encoding="utf-8") != artifact.text
    ]
    for artifact in stale:
        sys.stdout.write(f"Resource {artifact.label} out of date: {artifact.path}\n")
    sys.stdout.write(f"{REFRESH_HINT}\n" if stale else "Resource registry check passed.\n")
    return int(bool(stale))
