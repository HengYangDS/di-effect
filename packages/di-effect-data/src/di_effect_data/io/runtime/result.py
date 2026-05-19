"""IO runtime result models.

Responsibility: Represent results and dataset state produced by IO-backed pipeline execution.
Usage: Import from IO execution and runner modules.
Boundary: Data model only; no execution behavior.
"""

# ============================================================================
# Imports
# ============================================================================

from collections.abc import Mapping

from di_effect_foundation.runtime.attrs import frozen

# ============================================================================
# Public API
# ============================================================================


@frozen
class PipelineIOResult:
    """Result container for IO-backed pipeline runs."""

    results: Mapping[str, object]
    datasets: Mapping[str, object]
