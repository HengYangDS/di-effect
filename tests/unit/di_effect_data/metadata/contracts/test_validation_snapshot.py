"""Contract snapshots for metadata validation."""

# ============================================================================
# Tests
# ============================================================================


def test_metadata_validation_contract(snapshot: object) -> None:
    from di_effect_data.metadata.registry.defaults import DEFAULT_METADATA_REGISTRY
    from di_effect_data.metadata.validation.workflow import validate_metadata

    metadata = {
        'trigger.type': 'event',
        'backfill.event_window': 'PT6H',
        'backfill.window': '2024-01-01/2024-01-02',
        'backfill.max_runs': 0,
        'lifecycle.retention_days': 0,
    }
    issues = validate_metadata(
        metadata,
        registry=DEFAULT_METADATA_REGISTRY,
        strict=True,
        scope='pipeline',
    )
    snapshot(issues, name='pipeline_metadata_contract')
