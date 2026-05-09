"""Evidence assumption records.

Responsibility: load and append assumption records under one evidence directory.
Usage: import ``record_assumption`` from workflows that need durable decision traces.
Boundary: assumption JSON only; session lifecycle and location resolution stay elsewhere.
"""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import Optional
from typing import Sequence

from di_effect_stdlib.config.loaders.formats.json.load import load_json_document
from di_effect_stdlib.config.loaders.formats.json.write import write_json_document
from di_effect_stdlib.runtime.time import utc_now
from di_effect_tooling.evidence.location import assumptions_path

# ============================================================================
# Public API
# ============================================================================


def load_assumptions(path: Path) -> list:
    """Load recorded assumptions from disk."""
    if not path.exists():
        return []
    try:
        payload = load_json_document(path)
    except (OSError, UnicodeDecodeError, ValueError):
        return []
    return payload if isinstance(payload, list) else []


def record_assumption(
    evidence_dir: Optional[Path],
    *,
    context: str,
    decision: str,
    alternatives: Optional[Sequence[str]] = None,
    reason: str = '',
    revisit: bool = False,
) -> None:
    """Append an assumption record to the evidence log."""
    path = assumptions_path(evidence_dir)
    if not path:
        return
    assumptions = load_assumptions(path)
    recorded_at = utc_now()
    entry = {
        'id': f'{recorded_at}-auto-{len(assumptions) + 1}',
        'timestamp': recorded_at,
        'context': context,
        'decision': decision,
        'alternatives': list(alternatives or []),
        'reason': reason,
        'revisit': revisit,
    }
    assumptions.append(entry)
    write_json_document(path, assumptions, ensure_parent=True, sort_keys=True)
