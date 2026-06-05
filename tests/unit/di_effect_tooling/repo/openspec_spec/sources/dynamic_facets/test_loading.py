"""Tests for dynamic-facet loading owner."""

# ============================================================================
# Imports
# ============================================================================

import pytest

import di_effect_tooling.repo.openspec_spec.sources.dynamic_facets.loading as loading_module
from di_effect_tooling.repo.openspec_spec.sources.dynamic_facets.metadata import (
    DynamicFacetPolicyMetadata,
)

# ============================================================================
# Tests
# ============================================================================


def _clear_dynamic_facet_policy_caches() -> None:
    loading_module._load_policy_metadata.cache_clear()  # noqa: SLF001
    loading_module._load_axis_catalog.cache_clear()  # noqa: SLF001
    loading_module._load_coverage_policy.cache_clear()  # noqa: SLF001


def _valid_policy_payload() -> dict[str, object]:
    return {
        'meta': {
            'version': 1,
            'status': 'active',
            'updated': '2026-03-25',
        },
        'coverage': {
            'required_axes': ['lifecycle', 'surface'],
            'authority_axis_groups': [['authority']],
        },
        'axes': {
            'lifecycle': {
                'description': 'Lifecycle.',
                'values': ['validation'],
            },
            'surface': {
                'description': 'Surface.',
                'values': ['docs'],
            },
            'execution': {
                'description': 'Execution.',
                'values': ['host'],
            },
            'consumer': {
                'description': 'Consumer.',
                'values': ['agent'],
            },
            'authority': {
                'description': 'Authority.',
                'values': ['repo-local'],
            },
        },
    }


def test_repo_dynamic_facet_registry_uses_execution_axis() -> None:
    _clear_dynamic_facet_policy_caches()

    metadata = loading_module.load_dynamic_facet_policy_metadata()
    catalog = loading_module.load_dynamic_facet_catalog()
    axes = loading_module.load_dynamic_facet_axes()
    coverage_policy = loading_module.load_dynamic_facet_coverage_policy()

    assert metadata == DynamicFacetPolicyMetadata(
        version=1,
        status='active',
        updated='2026-03-25',
    )
    assert catalog['execution'].axis == 'execution'
    assert catalog['execution'].description
    assert axes['execution'] == ('host', 'container')
    assert 'docker' not in axes['surface']
    assert axes['authority'] == ('official', 'repo-local', 'derived')
    assert axes['support_status'] == ('current-lts', 'target-design', 'deferred-post-lts')
    assert axes['backend_boundary'] == (
        'repo-owned-ir',
        'adapter-projection',
        'external-runtime',
    )
    assert coverage_policy.required_axes == ('lifecycle', 'surface')
    assert coverage_policy.authority_axis_groups == (
        ('authority', 'support_status', 'backend_boundary'),
    )


def test_dynamic_facet_coverage_policy_docstrings_stay_surface_neutral() -> None:
    module_doc = loading_module.__doc__ or ''
    policy_doc = loading_module.DynamicFacetCoveragePolicy.__doc__ or ''
    loader_doc = loading_module.load_dynamic_facet_coverage_policy.__doc__ or ''

    assert 'proposal-contract validation' in module_doc
    assert 'capability-profile coverage policy' not in loader_doc
    assert 'capability-local facet profiles' not in policy_doc


def test_dynamic_facet_policy_requires_metadata(monkeypatch: pytest.MonkeyPatch) -> None:
    _clear_dynamic_facet_policy_caches()
    payload = _valid_policy_payload()
    del payload['meta']
    monkeypatch.setattr(
        loading_module,
        'load_toml_policy_strict',
        lambda **_kwargs: payload,
    )

    try:
        with pytest.raises(
            TypeError,
            match=r'dynamic facet policy must define a \[meta\] table',
        ):
            loading_module.load_dynamic_facet_policy_metadata()
    finally:
        _clear_dynamic_facet_policy_caches()


def test_dynamic_facet_policy_rejects_compact_updated_date(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    _clear_dynamic_facet_policy_caches()
    payload = _valid_policy_payload()
    meta = payload['meta']
    assert isinstance(meta, dict)
    meta['updated'] = '20260325'
    monkeypatch.setattr(
        loading_module,
        'load_toml_policy_strict',
        lambda **_kwargs: payload,
    )

    try:
        with pytest.raises(
            ValueError,
            match='dynamic facet policy meta.updated must use YYYY-MM-DD format',
        ):
            loading_module.load_dynamic_facet_policy_metadata()
    finally:
        _clear_dynamic_facet_policy_caches()
