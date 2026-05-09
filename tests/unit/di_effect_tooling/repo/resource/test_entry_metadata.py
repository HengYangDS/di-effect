"""Tests for resource catalog entry metadata helpers."""

# ============================================================================
# Imports
# ============================================================================

import di_effect_tooling.repo.resource.catalog.entry_metadata as module

# ============================================================================
# Tests
# ============================================================================


def test_build_catalog_entry_tags_dedupes_default_tag_sources() -> None:
    tags = module.build_catalog_entry_tags(
        pack_tags=['shared', 'sql', 'shared'],
        resource_type='sql',
        domain=['warehouse', 'shared'],
        dialect='spark',
    )

    assert tags == ['shared', 'sql', 'warehouse', 'spark']


def test_extract_catalog_metadata_overrides_normalizes_resource_keys() -> None:
    overrides, errors = module.extract_catalog_metadata_overrides(
        {
            'resources': {
                '  res://test/warehouse/sql/common/analytics/metric@v1  ': {
                    'owner': 'data-platform'
                }
            }
        }
    )

    assert errors == []
    assert overrides == {
        'res://test/warehouse/sql/common/analytics/metric@v1': {'owner': 'data-platform'}
    }


def test_extract_catalog_metadata_overrides_rejects_non_mapping_payload() -> None:
    overrides, errors = module.extract_catalog_metadata_overrides({'resources': ['bad']})

    assert overrides == {}
    assert errors == ['metadata overrides must be a mapping']


def test_apply_catalog_metadata_override_merges_owner_and_tags() -> None:
    entry = {
        'uri': 'res://test/warehouse/sql/common/analytics/metric@v1',
        'owner': 'retired-team',
        'tags': ['existing', 'deprecated'],
    }

    error = module.apply_catalog_metadata_override(
        entry,
        {
            'owner': '  data-platform  ',
            'tags': [' curated ', ''],
            'add_tags': ['deprecated', 'new'],
            'deprecated': True,
        },
    )

    assert error is None
    assert entry == {
        'uri': 'res://test/warehouse/sql/common/analytics/metric@v1',
        'owner': 'data-platform',
        'tags': ['curated', 'deprecated', 'new'],
    }


def test_apply_catalog_metadata_override_rejects_invalid_add_tags() -> None:
    entry = {'uri': 'res://test/warehouse/sql/common/analytics/metric@v1', 'tags': ['existing']}

    error = module.apply_catalog_metadata_override(
        entry,
        {'add_tags': ['valid', 3]},
    )

    assert error == (
        'override add_tags must be a list of strings for '
        'res://test/warehouse/sql/common/analytics/metric@v1'
    )
    assert entry == {
        'uri': 'res://test/warehouse/sql/common/analytics/metric@v1',
        'tags': ['existing'],
    }
