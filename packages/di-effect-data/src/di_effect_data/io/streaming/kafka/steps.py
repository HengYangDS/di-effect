"""Kafka streaming DSL helpers.

Responsibility: Build Kafka-backed extract steps for micro-batch streaming pipelines.
Usage: Import from pipeline assembly surfaces and focused tests.
Boundary: Step-spec construction only; runtime reads and registration live elsewhere.
"""

# ============================================================================
# Imports
# ============================================================================

from collections.abc import Mapping
from collections.abc import Sequence
from typing import Dict
from typing import Optional

from di_effect_data.io.connectors.semantics import CONNECTOR_KAFKA
from di_effect_data.io.connectors.semantics import SOURCE_PARAMS_KEY
from di_effect_data.io.connectors.semantics import SOURCE_TYPE_KEY
from di_effect_data.io.connectors.semantics import SOURCE_URI_KEY
from di_effect_data.pipeline.dsl.steps import extract_step
from di_effect_data.pipeline.spec.core import StepSpec

# ============================================================================
# Types and Constants
# ============================================================================

_Metadata = Mapping[str, object]

# ============================================================================
# Public API
# ============================================================================


def kafka_source_step(
    *,
    name: str,
    topics: Sequence[str],
    bootstrap_servers: str,
    outputs: Optional[Sequence[str]] = None,
    group_id: Optional[str] = None,
    max_messages: int = 1000,
    timeout_s: float = 1.0,
    value_format: str = 'auto',
    metadata: Optional[_Metadata] = None,
) -> StepSpec:
    """Build a Kafka source step spec."""
    source = {
        SOURCE_TYPE_KEY: CONNECTOR_KAFKA,
        SOURCE_URI_KEY: bootstrap_servers,
    }
    params: Dict[str, object] = {
        'bootstrap_servers': bootstrap_servers,
        'topics': list(topics),
        'max_messages': max_messages,
        'timeout_s': timeout_s,
        'value.format': value_format,
    }
    if group_id is not None:
        params['group_id'] = group_id
    merged: Dict[str, object] = {SOURCE_PARAMS_KEY: params}
    if metadata:
        merged.update(metadata)
    return extract_step(
        name=name,
        source=source,
        outputs=outputs,
        metadata=merged,
    )
