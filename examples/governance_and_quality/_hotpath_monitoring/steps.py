"""Pipeline steps for the hot path health example."""

# ============================================================================
# Imports
# ============================================================================

from di_effect_data.pipeline.steps import step

from examples.governance_and_quality._hotpath_monitoring.constants import DS_MINUTE_BASE
from examples.governance_and_quality._hotpath_monitoring.constants import DS_MINUTE_PATCH
from examples.governance_and_quality._hotpath_monitoring.constants import DS_MINUTE_RT
from examples.governance_and_quality._hotpath_monitoring.constants import DS_TICK_ODS
from examples.governance_and_quality._hotpath_monitoring.constants import SCHEMA_MINUTE_BASE
from examples.governance_and_quality._hotpath_monitoring.constants import SCHEMA_MINUTE_RT
from examples.governance_and_quality._hotpath_monitoring.constants import SCHEMA_VERSION

# ============================================================================
# Public API
# ============================================================================


@step(
    name='ingest_tick_events',
    outputs=(DS_TICK_ODS,),
)
def ingest_tick_events() -> None:
    """Ingest tick events into the ODS dataset."""
    return None


@step(
    name='minute_base_v0',
    inputs=(DS_TICK_ODS,),
    outputs=(DS_MINUTE_BASE,),
    metadata={
        'schema.name': SCHEMA_MINUTE_BASE,
        'schema.version': SCHEMA_VERSION,
    },
)
def minute_base_v0() -> None:
    """Build the base minute bars dataset."""
    return None


@step(
    name='minute_patch',
    inputs=(DS_MINUTE_BASE,),
    outputs=(DS_MINUTE_PATCH,),
)
def minute_patch() -> None:
    """Apply late patches to minute bars."""
    return None


@step(
    name='publish_minute_rt',
    inputs=(DS_MINUTE_BASE, DS_MINUTE_PATCH),
    outputs=(DS_MINUTE_RT,),
    metadata={
        'schema.name': SCHEMA_MINUTE_RT,
        'schema.version': SCHEMA_VERSION,
    },
)
def publish_minute_rt() -> None:
    """Publish the real-time minute dataset."""
    return None
