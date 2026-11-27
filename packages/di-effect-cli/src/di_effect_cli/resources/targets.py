"""Resource scan target scoping.

Responsibility: merge direct scan paths with the entries of an optional targets file.
Usage: call from resource checks that accept ``--targets-file``.
Boundary: reads one newline-delimited file; target scanning stays with the caller.
"""

# ============================================================================
# Imports
# ============================================================================

from collections.abc import Iterable
from pathlib import Path

from di_effect_cli.resources.roots import resolve_under_root

# ============================================================================
# Public API
# ============================================================================


def merge_target_paths(
    root: Path,
    paths: Iterable[Path] | None,
    targets_file: Path | None,
) -> list[Path]:
    """Return direct paths followed by the existing targets-file entries, each once."""
    merged: list[Path] = []
    seen: set[str] = set()
    candidates = [Path(path) for path in paths or ()]
    if targets_file is not None:
        candidates.extend(
            Path(token)
            for token in _read_targets_file(resolve_under_root(root, targets_file))
            if (root / token).exists()
        )
    for candidate in candidates:
        token = candidate.as_posix()
        if token not in seen:
            seen.add(token)
            merged.append(candidate)
    return merged


# ============================================================================
# Private Helpers
# ============================================================================


def _read_targets_file(path: Path) -> list[str]:
    """Return the non-blank lines of one targets file, or none when it is absent."""
    try:
        text = path.read_text(encoding="utf-8", errors="ignore")
    except FileNotFoundError:
        return []
    return [line.strip() for line in text.splitlines() if line.strip()]
