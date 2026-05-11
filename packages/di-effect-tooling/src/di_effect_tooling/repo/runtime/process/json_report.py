"""Shared persisted JSON report kernels.

Responsibility: persist one JSON payload and return a normalized runtime result.
Usage: import from runtime modules that need one stable payload/status/output contract.
Boundary: JSON payload persistence only; domain-specific status and summary semantics stay in callers.
"""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import Dict
from typing import Mapping

from di_effect_compat.runtime.attrs import frozen
from di_effect_tooling.repo.runtime.artifacts.writing.json_document import (
    write_json_document_output,
)

# ============================================================================
# Public API
# ============================================================================


@frozen
class PersistedJsonReport:
    """Normalized outcome for one persisted JSON payload."""

    payload: Dict[str, object]
    status: str
    exit_code: int
    output_path: Path


def write_json_report(
    *,
    root: Path,
    output_json: str,
    payload: Mapping[str, object],
    status: str,
    exit_code: int,
    sort_keys: bool = False,
) -> PersistedJsonReport:
    """Persist one JSON payload and return its normalized runtime result."""
    output_path = write_json_document_output(
        root,
        output_json,
        dict(payload),
        indent=2,
        ensure_ascii=True,
        sort_keys=bool(sort_keys),
        encoding='utf-8',
    )
    return PersistedJsonReport(
        payload=dict(payload),
        status=str(status or ''),
        exit_code=int(exit_code),
        output_path=output_path,
    )
