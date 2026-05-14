"""ADR/DEC decision-record family contract accessors.

Responsibility: expose root-aware projections from the tracked decision-family registry.
Usage: imported by ADR/DEC metadata, artifact, code-link, and integrity checks.
Boundary: accessor functions only; concrete family values live in ``docs/_meta/decision_families.toml``.
"""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import Optional
from typing import Tuple

from di_effect_tooling.docs.quality.decisions.record_family.model import DecisionRecordFamilySpec
from di_effect_tooling.docs.quality.decisions.record_family.model import DecisionRecordMetadataSpec
from di_effect_tooling.docs.quality.decisions.record_family.registry import decision_record_families

# ============================================================================
# Public API
# ============================================================================


def decision_record_family_specs(
    root: Optional[Path] = None,
) -> Tuple[DecisionRecordFamilySpec, ...]:
    """Return decision-record family specs from the tracked registry."""
    return decision_record_families(root)


def decision_record_metadata_specs(
    root: Optional[Path] = None,
) -> Tuple[DecisionRecordMetadataSpec, ...]:
    """Return decision-record metadata specs from the tracked registry."""
    return tuple(family.metadata for family in decision_record_family_specs(root))


def decision_record_metadata_spec_for_prefix(
    prefix: str,
    root: Optional[Path] = None,
) -> Optional[DecisionRecordMetadataSpec]:
    """Return the registered decision-record metadata spec for ``prefix``."""
    normalized = str(prefix or '').strip().upper()
    for spec in decision_record_metadata_specs(root):
        if spec.prefix == normalized:
            return spec
    return None


def require_decision_record_metadata_spec(
    prefix: str,
    root: Optional[Path] = None,
) -> DecisionRecordMetadataSpec:
    """Return the registered metadata spec for ``prefix`` or fail closed."""
    spec = decision_record_metadata_spec_for_prefix(prefix, root)
    if spec is None:
        normalized = str(prefix or '').strip().upper() or '<empty>'
        raise RuntimeError(f'{normalized} decision-family registry row is missing')
    return spec
