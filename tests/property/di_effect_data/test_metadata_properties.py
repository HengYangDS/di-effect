"""Property-based checks for metadata validation semantics."""

# ============================================================================
# Imports
# ============================================================================

import pytest

# ============================================================================
# Test Data
# ============================================================================

pytestmark = pytest.mark.property

# ============================================================================
# Tests
# ============================================================================


def test_event_trigger_requires_source_and_event() -> None:
    import hypothesis.strategies as st
    from hypothesis import HealthCheck
    from hypothesis import given
    from hypothesis import settings

    from di_effect_data.metadata.registry.defaults import DEFAULT_METADATA_REGISTRY
    from di_effect_data.metadata.validation.workflow import validate_metadata

    # A blank value is dropped where metadata enters and counts as missing, so only present values
    # are drawn.
    value_strategy = st.text(min_size=1, max_size=12).filter(str.strip)

    @settings(suppress_health_check=[HealthCheck.too_slow])
    @given(st.booleans(), st.booleans(), value_strategy, value_strategy)
    def _check(has_source: bool, has_event: bool, source: str, event: str) -> None:
        metadata = {"trigger.type": "event"}
        if has_source:
            metadata["trigger.source"] = source
        if has_event:
            metadata["trigger.event"] = event
        issues = validate_metadata(
            metadata,
            registry=DEFAULT_METADATA_REGISTRY,
            strict=True,
            scope="pipeline",
        )
        messages = [issue.message for issue in issues]
        if has_source:
            assert not any("trigger.source is required" in msg for msg in messages)
        else:
            assert any("trigger.source is required" in msg for msg in messages)
        if has_event:
            assert not any("trigger.event is required" in msg for msg in messages)
        else:
            assert any("trigger.event is required" in msg for msg in messages)

    _check()


def test_backfill_event_window_requires_event_trigger() -> None:
    import hypothesis.strategies as st
    from hypothesis import given

    from di_effect_data.metadata.registry.defaults import DEFAULT_METADATA_REGISTRY
    from di_effect_data.metadata.validation.workflow import validate_metadata

    trigger_types = st.sampled_from(["event", "schedule", "manual"])
    # A blank value is dropped where metadata enters, so only a present window is drawn.
    value_strategy = st.text(min_size=1, max_size=12).filter(str.strip)

    @given(trigger_types, value_strategy)
    def _check(trigger_type: str, window: str) -> None:
        metadata = {
            "trigger.type": trigger_type,
            "backfill.event_window": window,
        }
        if trigger_type == "event":
            metadata["trigger.source"] = "dataset"
            metadata["trigger.event"] = "orders"
        issues = validate_metadata(
            metadata,
            registry=DEFAULT_METADATA_REGISTRY,
            strict=True,
            scope="pipeline",
        )
        messages = [issue.message for issue in issues]
        if trigger_type == "event":
            assert not any(
                "backfill.event_window requires trigger.type=event" in msg for msg in messages
            )
        else:
            assert any(
                "backfill.event_window requires trigger.type=event" in msg for msg in messages
            )

    _check()


def test_cache_ttl_positive_invariant() -> None:
    import hypothesis.strategies as st
    from hypothesis import given

    from di_effect_data.metadata.registry.defaults import DEFAULT_METADATA_REGISTRY
    from di_effect_data.metadata.validation.workflow import validate_metadata

    @given(st.integers(min_value=-10, max_value=100))
    def _check(value: int) -> None:
        issues = validate_metadata(
            {"cache.ttl_s": value},
            registry=DEFAULT_METADATA_REGISTRY,
            strict=True,
            scope="step",
        )
        messages = [issue.message for issue in issues]
        if value <= 0:
            assert any("cache.ttl_s must be positive" in msg for msg in messages)
        else:
            assert not any("cache.ttl_s must be positive" in msg for msg in messages)

    _check()


def test_obs_volume_min_max_invariant() -> None:
    from hypothesis import given
    from hypothesis import strategies as st

    from di_effect_data.metadata.registry.defaults import DEFAULT_METADATA_REGISTRY
    from di_effect_data.metadata.validation.workflow import validate_metadata

    @given(st.integers(min_value=-10, max_value=100), st.integers(min_value=-10, max_value=100))
    def _check(min_val: int, max_val: int) -> None:
        issues = validate_metadata(
            {
                "obs.volume.min": min_val,
                "obs.volume.max": max_val,
            },
            registry=DEFAULT_METADATA_REGISTRY,
            strict=True,
            scope="step",
        )
        messages = [issue.message for issue in issues]
        if min_val > max_val:
            assert any("obs.volume.min cannot exceed obs.volume.max" in msg for msg in messages)
        else:
            assert not any("obs.volume.min cannot exceed obs.volume.max" in msg for msg in messages)

    _check()
