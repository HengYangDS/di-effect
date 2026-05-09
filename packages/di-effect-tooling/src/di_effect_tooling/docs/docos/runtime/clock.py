"""DocOS UTC clock helpers."""

# ============================================================================
# Imports
# ============================================================================

from datetime import date

from di_effect_stdlib.runtime.time import utc_now
from di_effect_stdlib.runtime.time import utc_today as stdlib_utc_today

# ============================================================================
# Public API
# ============================================================================


def utc_today() -> date:
    """Return the current UTC calendar date."""
    return stdlib_utc_today()


def utc_today_iso() -> str:
    """Return the current UTC date in ISO-8601 form."""
    return utc_today().isoformat()


def utc_now_timestamp() -> str:
    """Return a stable UTC timestamp for generated reports."""
    return utc_now()
