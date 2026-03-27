"""BI metadata contract helpers.

Responsibility: Build BI contract metadata from pipeline specs.
Usage: Use to extract BI contract data for governance outputs.
Boundary: Does not emit contracts or persist metadata.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import Dict
from typing import Mapping
from typing import Optional
from typing import Tuple

from di_effect_compat.attrs import frozen
from di_effect_core.normalize.sequence import normalize_str_sequence
from di_effect_core.normalize.strings import normalize_non_empty_str
from di_effect_data.pipeline.spec.core import PipelineSpec

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'BiContract',
    'bi_contract_from_spec',
    'build_bi_contract',
]

# ============================================================================
# Public API
# ============================================================================


@frozen
class BiContract:
    """BI semantic contract extracted from pipeline metadata.

    Attributes:
        model (str): Stored model.
        metrics (Tuple[str, ...]): Stored metrics.
        workspace (Optional[str]): Stored workspace.
        catalog_name (Optional[str]): Stored catalog name.
        catalog_owner (Optional[str]): Stored catalog owner.
        catalog_tier (Optional[str]): Stored catalog tier.
        schema_name (Optional[str]): Stored schema name.
        schema_version (Optional[str]): Stored schema version.
        governance_classification (Optional[str]): Stored governance classification.
        governance_redact_keys (Tuple[str, ...]): Stored governance redact keys.
        ownership_team (Optional[str]): Stored ownership team.
        ownership_contact (Optional[str]): Stored ownership contact.
        quality_profile (Optional[str]): Stored quality profile.
        lineage_emit (Optional[bool]): Stored lineage emit.
    """

    model: str
    metrics: Tuple[str, ...]
    workspace: Optional[str] = None
    catalog_name: Optional[str] = None
    catalog_owner: Optional[str] = None
    catalog_tier: Optional[str] = None
    schema_name: Optional[str] = None
    schema_version: Optional[str] = None
    governance_classification: Optional[str] = None
    governance_redact_keys: Tuple[str, ...] = ()
    ownership_team: Optional[str] = None
    ownership_contact: Optional[str] = None
    quality_profile: Optional[str] = None
    lineage_emit: Optional[bool] = None

    def to_dict(self) -> Dict[str, object]:
        """Convert the contract to a serializable dictionary.

        Returns:
            Dict[str, object]: Dictionary payload for the contract.
        """
        payload: Dict[str, object] = {
            'model': self.model,
            'metrics': list(self.metrics),
        }
        _maybe_set(payload, 'workspace', self.workspace)
        _maybe_set(payload, 'catalog_name', self.catalog_name)
        _maybe_set(payload, 'catalog_owner', self.catalog_owner)
        _maybe_set(payload, 'catalog_tier', self.catalog_tier)
        _maybe_set(payload, 'schema_name', self.schema_name)
        _maybe_set(payload, 'schema_version', self.schema_version)
        _maybe_set(payload, 'governance_classification', self.governance_classification)
        if self.governance_redact_keys:
            payload['governance_redact_keys'] = list(self.governance_redact_keys)
        _maybe_set(payload, 'ownership_team', self.ownership_team)
        _maybe_set(payload, 'ownership_contact', self.ownership_contact)
        _maybe_set(payload, 'quality_profile', self.quality_profile)
        if self.lineage_emit is not None:
            payload['lineage_emit'] = self.lineage_emit
        return payload


def build_bi_contract(metadata: Mapping[str, object]) -> BiContract:
    """Build a BI contract from pipeline metadata.

    Args:
        metadata (Mapping[str, object]): Metadata mapping.

    Returns:
        BiContract: Computed result.

    Raises:
        TypeError: Raised when the operation fails.
    """
    if not isinstance(metadata, Mapping):
        raise TypeError('metadata must be a mapping')

    model = _required_str(metadata, 'bi.model')
    metrics = _optional_str_sequence(metadata.get('bi.metrics'), field='bi.metrics')
    workspace = _optional_str(metadata, 'bi.workspace')

    return BiContract(
        model=model,
        metrics=metrics,
        workspace=workspace,
        catalog_name=_optional_str(metadata, 'catalog.name'),
        catalog_owner=_optional_str(metadata, 'catalog.owner'),
        catalog_tier=_optional_str(metadata, 'catalog.tier'),
        schema_name=_optional_str(metadata, 'schema.name'),
        schema_version=_optional_str(metadata, 'schema.version'),
        governance_classification=_optional_str(metadata, 'governance.classification'),
        governance_redact_keys=_optional_str_sequence(
            metadata.get('governance.redact_keys'), field='governance.redact_keys'
        ),
        ownership_team=_optional_str(metadata, 'ownership.team'),
        ownership_contact=_optional_str(metadata, 'ownership.contact'),
        quality_profile=_optional_str(metadata, 'quality.profile'),
        lineage_emit=_optional_bool(metadata, 'lineage.emit'),
    )


def bi_contract_from_spec(spec: PipelineSpec) -> BiContract:
    """Build a BI contract from a PipelineSpec.

    Args:
        spec (PipelineSpec): Input spec.

    Returns:
        BiContract: Computed result.

    Raises:
        TypeError: Raised when the operation fails.
    """
    if not isinstance(spec, PipelineSpec):
        raise TypeError('spec must be a PipelineSpec')
    return build_bi_contract(spec.metadata.to_dict())


# ============================================================================
# Private Helpers
# ============================================================================


def _required_str(metadata: Mapping[str, object], key: str) -> str:
    """Return required str.

    Args:
        metadata (Mapping[str, object]): Metadata mapping.
        key (str): Lookup key.

    Returns:
        str: Computed result.

    Raises:
        ValueError: Raised when the operation fails.
    """
    value = metadata.get(key)
    if value is None:
        raise ValueError(f'{key} is required')
    return normalize_non_empty_str(value, field=key)


def _optional_str(metadata: Mapping[str, object], key: str) -> Optional[str]:
    """Return optional str.

    Args:
        metadata (Mapping[str, object]): Metadata mapping.
        key (str): Lookup key.

    Returns:
        Optional[str]: Computed result.
    """
    value = metadata.get(key)
    if value is None:
        return None
    return normalize_non_empty_str(value, field=key)


def _optional_bool(metadata: Mapping[str, object], key: str) -> Optional[bool]:
    """Return optional bool.

    Args:
        metadata (Mapping[str, object]): Metadata mapping.
        key (str): Lookup key.

    Returns:
        Optional[bool]: Computed result.

    Raises:
        TypeError: Raised when the operation fails.
    """
    value = metadata.get(key)
    if value is None:
        return None
    if not isinstance(value, bool):
        raise TypeError(f'{key} must be a boolean')
    return value


def _optional_str_sequence(value: object, *, field: str) -> Tuple[str, ...]:
    """Return optional str sequence.

    Args:
        value (object): Input value.
        field (str): Input field.

    Returns:
        Tuple[str, ...]: Computed result.

    Raises:
        TypeError: Raised when the operation fails.
    """
    if value is None:
        return ()
    if not isinstance(value, (list, tuple)):
        raise TypeError(f'{field} must be a list of strings')
    return normalize_str_sequence(value, field=field)


def _maybe_set(payload: Dict[str, object], key: str, value: Optional[object]) -> None:
    """Return maybe set.

    Args:
        payload (Dict[str, object]): Input payload.
        key (str): Lookup key.
        value (Optional[object]): Input value.
    """
    if value is not None:
        payload[key] = value
