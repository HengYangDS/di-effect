"""Data API contract helpers.

Responsibility: Build data API contracts from pipeline metadata and steps.
Usage: Use to derive API metadata for dataset outputs.
Boundary: Does not publish APIs or validate runtime SLAs.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import Dict
from typing import Mapping
from typing import Optional
from typing import Sequence

from di_effect_compat.attrs import frozen
from di_effect_core.normalize.strings import normalize_non_empty_str
from di_effect_data.pipeline.spec.core import PipelineSpec
from di_effect_data.pipeline.spec.core import StepSpec

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'DataApiContract',
    'build_data_api_contract',
    'data_api_contract_from_spec',
]

# ============================================================================
# Public API
# ============================================================================


@frozen
class DataApiContract:
    """Contract describing a data API surface.

    Attributes:
        name (str): Stored name.
        schema_name (str): Stored schema name.
        classification (Optional[str]): Stored classification.
        ownership_team (Optional[str]): Stored ownership team.
        ownership_contact (Optional[str]): Stored ownership contact.
        sla_max_duration_s (Optional[int]): Stored sla max duration s.
        freshness_sla_s (Optional[int]): Stored freshness sla s.
    """

    name: str
    schema_name: str
    classification: Optional[str] = None
    ownership_team: Optional[str] = None
    ownership_contact: Optional[str] = None
    sla_max_duration_s: Optional[int] = None
    freshness_sla_s: Optional[int] = None

    def to_dict(self) -> Dict[str, object]:
        """Convert the contract to a serializable dictionary.

        Returns:
            Dict[str, object]: Dictionary payload for the contract.
        """
        payload: Dict[str, object] = {
            'name': self.name,
            'schema_name': self.schema_name,
        }
        _maybe_set(payload, 'classification', self.classification)
        _maybe_set(payload, 'ownership_team', self.ownership_team)
        _maybe_set(payload, 'ownership_contact', self.ownership_contact)
        if self.sla_max_duration_s is not None:
            payload['sla_max_duration_s'] = self.sla_max_duration_s
        if self.freshness_sla_s is not None:
            payload['freshness_sla_s'] = self.freshness_sla_s
        return payload


def build_data_api_contract(metadata: Mapping[str, object]) -> DataApiContract:
    """Build a Data API contract from pipeline metadata.

    Args:
        metadata (Mapping[str, object]): Metadata mapping.

    Returns:
        DataApiContract: Computed result.

    Raises:
        TypeError: Raised when the operation fails.
    """
    if not isinstance(metadata, Mapping):
        raise TypeError('metadata must be a mapping')

    name = _required_str(metadata, 'catalog.name')
    schema_name = _required_str(metadata, 'schema.name')
    return DataApiContract(
        name=name,
        schema_name=schema_name,
        classification=_optional_str(metadata, 'governance.classification'),
        ownership_team=_optional_str(metadata, 'ownership.team'),
        ownership_contact=_optional_str(metadata, 'ownership.contact'),
        sla_max_duration_s=_optional_int(metadata, 'sla.max_duration_s'),
        freshness_sla_s=_optional_int(metadata, 'obs.freshness_sla_s'),
    )


def data_api_contract_from_spec(spec: PipelineSpec) -> DataApiContract:
    """Build a Data API contract from a PipelineSpec.

    Args:
        spec (PipelineSpec): Input spec.

    Returns:
        DataApiContract: Computed result.

    Raises:
        TypeError: Raised when the operation fails.
        ValueError: Raised when the operation fails.
    """
    if not isinstance(spec, PipelineSpec):
        raise TypeError('spec must be a PipelineSpec')
    metadata = spec.metadata
    if not isinstance(metadata, Mapping):
        raise TypeError('metadata must be a mapping')

    name = _required_str(metadata, 'catalog.name')
    schema_name = _optional_str(metadata, 'schema.name')
    if schema_name is None:
        schema_name = _schema_name_from_steps(metadata, spec.steps)
    if schema_name is None:
        raise ValueError(
            'schema.name is required; set schema.name on the output step metadata for dataset.id'
        )
    return DataApiContract(
        name=name,
        schema_name=schema_name,
        classification=_optional_str(metadata, 'governance.classification'),
        ownership_team=_optional_str(metadata, 'ownership.team'),
        ownership_contact=_optional_str(metadata, 'ownership.contact'),
        sla_max_duration_s=_optional_int(metadata, 'sla.max_duration_s'),
        freshness_sla_s=_optional_int(metadata, 'obs.freshness_sla_s'),
    )


# ============================================================================
# Private Helpers
# ============================================================================


def _schema_name_from_steps(
    metadata: Mapping[str, object],
    steps: Sequence[StepSpec],
) -> Optional[str]:
    """Return schema name from steps.

    Args:
        metadata (Mapping[str, object]): Metadata mapping.
        steps (Sequence[StepSpec]): Input steps.

    Returns:
        Optional[str]: Computed result.
    """
    dataset_id = _optional_str(metadata, 'dataset.id')
    if dataset_id:
        schema_name = _schema_name_for_dataset(dataset_id, steps)
        if schema_name:
            return schema_name
    return _unique_schema_name_from_steps(steps)


def _schema_name_for_dataset(dataset_id: str, steps: Sequence[StepSpec]) -> Optional[str]:
    """Return schema name for dataset.

    Args:
        dataset_id (str): Input dataset id.
        steps (Sequence[StepSpec]): Input steps.

    Returns:
        Optional[str]: Computed result.
    """
    for step in steps:
        if dataset_id not in step.outputs:
            continue
        if not step.metadata:
            continue
        value = step.metadata.get('schema.name')
        if value is None:
            continue
        return normalize_non_empty_str(value, field='schema.name')
    return None


def _unique_schema_name_from_steps(steps: Sequence[StepSpec]) -> Optional[str]:
    """Return unique schema name from steps.

    Args:
        steps (Sequence[StepSpec]): Input steps.

    Returns:
        Optional[str]: Computed result.
    """
    candidates = []
    for step in steps:
        if not step.metadata:
            continue
        value = step.metadata.get('schema.name')
        if value is None:
            continue
        candidates.append(normalize_non_empty_str(value, field='schema.name'))
    unique = sorted(set(candidates))
    if len(unique) == 1:
        return unique[0]
    return None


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


def _optional_int(metadata: Mapping[str, object], key: str) -> Optional[int]:
    """Return optional int.

    Args:
        metadata (Mapping[str, object]): Metadata mapping.
        key (str): Lookup key.

    Returns:
        Optional[int]: Computed result.

    Raises:
        TypeError: Raised when the operation fails.
    """
    value = metadata.get(key)
    if value is None:
        return None
    if not isinstance(value, int) or isinstance(value, bool):
        raise TypeError(f'{key} must be an integer')
    return value


def _maybe_set(payload: Dict[str, object], key: str, value: Optional[object]) -> None:
    """Return maybe set.

    Args:
        payload (Dict[str, object]): Input payload.
        key (str): Lookup key.
        value (Optional[object]): Input value.
    """
    if value is not None:
        payload[key] = value
