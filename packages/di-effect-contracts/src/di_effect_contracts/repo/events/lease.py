"""Control-plane lease event contracts.

Responsibility: Centralize canonical lease event vocabulary and accepted historical spellings.
Usage: Import from CLI, tooling, and scripts that emit or interpret lease lifecycle events.
Boundary: Pure token normalization and classification; no IO or state mutation.
"""

# ============================================================================
# Types and Constants
# ============================================================================

LEASE_ACQUIRE_EVENT_TYPE = 'lease.acquire'
LEASE_RELEASE_EVENT_TYPE = 'lease.release'
_HISTORICAL_LEASE_ACQUIRE_EVENT_TYPE = 'claim'
_HISTORICAL_LEASE_RELEASE_EVENT_TYPE = 'release'
LEASE_ACQUIRE_EVENT_TYPES = (
    LEASE_ACQUIRE_EVENT_TYPE,
    _HISTORICAL_LEASE_ACQUIRE_EVENT_TYPE,
)
LEASE_RELEASE_EVENT_TYPES = (
    LEASE_RELEASE_EVENT_TYPE,
    _HISTORICAL_LEASE_RELEASE_EVENT_TYPE,
)
LEASE_EVENT_TYPES = LEASE_ACQUIRE_EVENT_TYPES + LEASE_RELEASE_EVENT_TYPES
_LEASE_EVENT_TYPE_ALIASES = {
    LEASE_ACQUIRE_EVENT_TYPE: LEASE_ACQUIRE_EVENT_TYPE,
    LEASE_RELEASE_EVENT_TYPE: LEASE_RELEASE_EVENT_TYPE,
    _HISTORICAL_LEASE_ACQUIRE_EVENT_TYPE: LEASE_ACQUIRE_EVENT_TYPE,
    _HISTORICAL_LEASE_RELEASE_EVENT_TYPE: LEASE_RELEASE_EVENT_TYPE,
}

# ============================================================================
# Public API
# ============================================================================


def normalize_lease_event_type(event_type: str) -> str:
    """Return the canonical lease event token for one raw event type."""
    token = str(event_type or '').strip()
    return _LEASE_EVENT_TYPE_ALIASES.get(token, token)


def is_lease_acquire_event_type(event_type: str) -> bool:
    """Return whether one event token denotes lease acquisition."""
    return normalize_lease_event_type(event_type) == LEASE_ACQUIRE_EVENT_TYPE


def is_lease_release_event_type(event_type: str) -> bool:
    """Return whether one event token denotes lease release."""
    return normalize_lease_event_type(event_type) == LEASE_RELEASE_EVENT_TYPE


def is_lease_event_type(event_type: str) -> bool:
    """Return whether one event token denotes any lease lifecycle event."""
    token = normalize_lease_event_type(event_type)
    return token in (LEASE_ACQUIRE_EVENT_TYPE, LEASE_RELEASE_EVENT_TYPE)
