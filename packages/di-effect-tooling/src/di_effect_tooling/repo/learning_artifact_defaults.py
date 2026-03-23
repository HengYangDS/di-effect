"""Shared defaults for learning artifact paths.

Responsibility: Provide canonical learning artifact path constants.
Usage: Import constants instead of hard-coded learning artifact strings.
Boundary: Pure constants; no filesystem, process, or network access.
"""

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'LEARNING_ARTIFACTS_ROOT',
    'LEARNING_INGEST_EVENTS_JSONL',
    'LEARNING_INGEST_REPORT_JSON',
    'LEARNING_SNAPSHOTS_DIR',
]

# ============================================================================
# Types and Constants
# ============================================================================

LEARNING_ARTIFACTS_ROOT = 'var/artifacts/learning'
LEARNING_SNAPSHOTS_DIR = LEARNING_ARTIFACTS_ROOT + '/snapshots'
LEARNING_INGEST_REPORT_JSON = LEARNING_ARTIFACTS_ROOT + '/ingest_report.json'
LEARNING_INGEST_EVENTS_JSONL = LEARNING_ARTIFACTS_ROOT + '/ingest_events.jsonl'
