"""JSON report writing helpers for decision-record read models.

Responsibility: write optional schema-versioned JSON reports for decision commands.
Usage: imported by decision lifecycle report runtimes when ``--report-json`` is supplied.
Boundary: repo-local JSON report output only; report payload construction lives with each command.
"""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import Mapping

from di_effect_tooling.repo.runtime.artifacts.writing.json_mapping import write_json_mapping_output

# ============================================================================
# Public API
# ============================================================================


def write_optional_json_report(
    root: Path,
    output: object,
    payload: Mapping[str, object],
) -> str:
    """Write an optional repo-local JSON report and return its rendered path."""
    value = str(output or '').strip()
    if not value:
        return ''
    path = write_json_mapping_output(
        root,
        value,
        payload,
        indent=2,
        sort_keys=True,
        encoding='utf-8',
    )
    return _format_path(root, path)


# ============================================================================
# Private Helpers
# ============================================================================


def _format_path(root: Path, path: Path) -> str:
    try:
        return path.relative_to(root).as_posix()
    except ValueError:
        return path.as_posix()
