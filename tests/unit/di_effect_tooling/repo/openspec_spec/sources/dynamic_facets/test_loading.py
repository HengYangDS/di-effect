"""Tests for dynamic-facet loading owner."""

# ============================================================================
# Imports
# ============================================================================

import di_effect_tooling.repo.openspec_spec.sources.dynamic_facets.loading as loading_module

# ============================================================================
# Tests
# ============================================================================


def test_repo_dynamic_facet_registry_uses_execution_axis() -> None:
    loading_module._load_axis_catalog.cache_clear()  # noqa: SLF001
    loading_module._load_coverage_policy.cache_clear()  # noqa: SLF001

    catalog = loading_module.load_dynamic_facet_catalog()
    axes = loading_module.load_dynamic_facet_axes()
    coverage_policy = loading_module.load_dynamic_facet_coverage_policy()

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
