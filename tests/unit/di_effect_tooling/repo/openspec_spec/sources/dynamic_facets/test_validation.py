"""Tests for dynamic-facet validation helpers."""

# ============================================================================
# Imports
# ============================================================================

import di_effect_tooling.repo.openspec_spec.sources.dynamic_facets.validation as validation_module

# ============================================================================
# Tests
# ============================================================================


def test_validate_dynamic_facet_mapping_rejects_unsupported_remote_execution() -> None:
    issues = validation_module.validate_dynamic_facet_mapping(
        {'execution': ('remote',)},
        axes={'execution': ('host', 'container')},
    )

    assert issues == [
        'unknown dynamic facet value `remote` for axis `execution` (allowed: host, container)'
    ]


def test_validate_dynamic_facet_axes_rejects_surface_execution_overlap() -> None:
    issues = validation_module.validate_dynamic_facet_axes(
        {
            'lifecycle': ('validation',),
            'surface': ('cli', 'docker'),
            'execution': ('host', 'container'),
            'consumer': ('agent',),
            'authority': ('repo-local',),
        }
    )

    assert issues == ['dynamic facet axis `surface` must not use execution token `docker`']
