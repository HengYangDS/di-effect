"""OpenSpec control-plane audit residual disposition constants.

Responsibility: own stable residual review tokens for audit payload builders.
Usage: import from audit report and integrity helpers.
Boundary: constants only; no report building or rendering behavior.
"""

# ============================================================================
# Module State
# ============================================================================

RESIDUAL_REVIEW_CLASSIFICATION = 'residual_signal'

RESIDUAL_DISPOSITION_ARCHIVE_RETAINED = 'archive_history_retained'
RESIDUAL_DISPOSITION_ADOPTION_EVIDENCE = 'adoption_evidence'
RESIDUAL_DISPOSITION_PROJECTION_REGENERATION = 'projection_regeneration'
RESIDUAL_DISPOSITION_LIFECYCLE_CLOSEOUT = 'lifecycle_closeout'
RESIDUAL_DISPOSITIONS = frozenset(
    {
        RESIDUAL_DISPOSITION_ARCHIVE_RETAINED,
        RESIDUAL_DISPOSITION_ADOPTION_EVIDENCE,
        RESIDUAL_DISPOSITION_PROJECTION_REGENERATION,
        RESIDUAL_DISPOSITION_LIFECYCLE_CLOSEOUT,
    }
)

RESOLUTION_CHANNEL_ROUTING_REVIEW = 'routing_signal_review'
RESOLUTION_CHANNEL_PROJECTION_REGENERATION = 'projection_regeneration'
RESOLUTION_CHANNEL_LIFECYCLE_CLOSEOUT = 'lifecycle_closeout'
RESOLUTION_CHANNELS = frozenset(
    {
        RESOLUTION_CHANNEL_ROUTING_REVIEW,
        RESOLUTION_CHANNEL_PROJECTION_REGENERATION,
        RESOLUTION_CHANNEL_LIFECYCLE_CLOSEOUT,
    }
)

RESIDUAL_DISPOSITION_RESOLUTION_CHANNELS = {
    RESIDUAL_DISPOSITION_ARCHIVE_RETAINED: frozenset({RESOLUTION_CHANNEL_ROUTING_REVIEW}),
    RESIDUAL_DISPOSITION_ADOPTION_EVIDENCE: frozenset({RESOLUTION_CHANNEL_ROUTING_REVIEW}),
    RESIDUAL_DISPOSITION_PROJECTION_REGENERATION: frozenset(
        {RESOLUTION_CHANNEL_PROJECTION_REGENERATION}
    ),
    RESIDUAL_DISPOSITION_LIFECYCLE_CLOSEOUT: frozenset({RESOLUTION_CHANNEL_LIFECYCLE_CLOSEOUT}),
}
