"""Metadata value normalization.

Responsibility: Normalize metadata values once, where a mapping enters a spec, a validation or a
merge's defaults.
Usage: Use as the converter of spec metadata and on a caller's mapping before it is read.
Boundary: Top-level values only; no registry lookup and no validation.
"""

# ============================================================================
# Imports
# ============================================================================

from collections.abc import Mapping

from di_effect_core.runtime.maps.backend import MapBackend
from di_effect_core.runtime.maps.backend import map_backend

# ============================================================================
# Public API
# ============================================================================


def normalize_metadata(
    values: Mapping[str, object] | MapBackend | None = None,
) -> MapBackend:
    """Return the metadata with each string value stripped and each blank string value dropped.

    A blank value carries nothing, so a required key whose value is blank is missing. Normalizing a
    normalized mapping returns an equal mapping.
    """
    normalized: dict[str, object] = {}
    for key, value in (values or {}).items():
        if isinstance(value, str):
            text = value.strip()
            if not text:
                continue
            normalized[key] = text
        else:
            normalized[key] = value
    return map_backend(normalized)
