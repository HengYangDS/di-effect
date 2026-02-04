"""Data API contract helpers."""

from typing import Dict
from typing import Mapping
from typing import Optional

from di_effect_compat.patches import frozen
from di_effect_core.normalize import normalize_non_empty_str
from di_effect_data.pipeline import PipelineSpec

__all__ = [
    'DataApiContract',
    'build_data_api_contract',
    'data_api_contract_from_spec',
]


@frozen
class DataApiContract:
    """Contract describing a data API surface."""

    name: str
    schema_name: str
    classification: Optional[str] = None
    ownership_team: Optional[str] = None
    ownership_contact: Optional[str] = None
    sla_max_duration_s: Optional[int] = None
    freshness_sla_s: Optional[int] = None

    def to_dict(self) -> Dict[str, object]:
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
    """Build a Data API contract from pipeline metadata."""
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
    """Build a Data API contract from a PipelineSpec."""
    if not isinstance(spec, PipelineSpec):
        raise TypeError('spec must be a PipelineSpec')
    return build_data_api_contract(spec.metadata)


def _required_str(metadata: Mapping[str, object], key: str) -> str:
    value = metadata.get(key)
    if value is None:
        raise ValueError(f'{key} is required')
    return normalize_non_empty_str(value, field=key)


def _optional_str(metadata: Mapping[str, object], key: str) -> Optional[str]:
    value = metadata.get(key)
    if value is None:
        return None
    return normalize_non_empty_str(value, field=key)


def _optional_int(metadata: Mapping[str, object], key: str) -> Optional[int]:
    value = metadata.get(key)
    if value is None:
        return None
    if not isinstance(value, int) or isinstance(value, bool):
        raise TypeError(f'{key} must be an integer')
    return value


def _maybe_set(payload: Dict[str, object], key: str, value: Optional[object]) -> None:
    if value is not None:
        payload[key] = value
