"""OpenSpec control-plane audit status constants.

Responsibility: own stable row coverage status tokens for audit payload builders.
Usage: import from audit report and integrity helpers.
Boundary: constants only; no report building or rendering behavior.
"""

# ============================================================================
# Module State
# ============================================================================

COVERAGE_COVERED = 'covered'
COVERAGE_GAP = 'gap'
COVERAGE_REVIEW = 'review'
COVERAGE_STATUSES = frozenset({COVERAGE_COVERED, COVERAGE_GAP, COVERAGE_REVIEW})
