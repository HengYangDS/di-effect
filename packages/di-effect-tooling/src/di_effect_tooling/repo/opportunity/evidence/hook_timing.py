"""Hook timing skill evidence parsing.

Responsibility: parse bounded hook timing observations for skill evidence.
Usage: called by skill opportunity evidence mining.
Boundary: structured JSONL parsing only; no hook execution or filesystem access.
"""

# ============================================================================
# Imports
# ============================================================================

from collections.abc import Mapping
from pathlib import Path
from typing import cast

from di_effect_stdlib.config.loaders.formats.json.parse import parse_json_document

# ============================================================================
# Types and Constants
# ============================================================================

HOOK_TIMING_EVIDENCE_FILES = (
    Path('var/reports/hooks/pre-commit.events.jsonl'),
    Path('var/reports/hooks/pre-push.events.jsonl'),
)
_HOOK_TIMING_EVIDENCE_PATHS = frozenset(path.as_posix() for path in HOOK_TIMING_EVIDENCE_FILES)

# ============================================================================
# Public API
# ============================================================================


def is_hook_timing_evidence_file(rel_source: str) -> bool:
    """Return whether a repo-relative path is an approved hook timing file."""
    return rel_source in _HOOK_TIMING_EVIDENCE_PATHS


def hook_timing_unresolved_budget_overrun_detail(text: str) -> str | None:
    """Return budget detail when no later parseable hook row clears the overrun."""
    if not text:
        return None
    unresolved_budget_overrun_detail = None
    for line in text.splitlines():
        if not line.strip():
            continue
        try:
            payload = parse_json_document(line)
        except ValueError:
            continue
        if not isinstance(payload, Mapping):
            continue
        payload_mapping = cast(Mapping[object, object], payload)
        if payload_mapping.get('budget_exceeded') is True:
            unresolved_budget_overrun_detail = _hook_timing_budget_detail(payload_mapping)
        else:
            unresolved_budget_overrun_detail = None
    return unresolved_budget_overrun_detail


# ============================================================================
# Private Helpers
# ============================================================================


def _hook_timing_budget_detail(payload: Mapping[object, object]) -> str:
    violations = payload.get('budget_violations')
    if not isinstance(violations, list):
        return ''
    violation_texts = [str(item).strip() for item in violations if str(item).strip()]
    if not violation_texts:
        return ''
    return 'budget_violations: {}'.format('; '.join(violation_texts))
