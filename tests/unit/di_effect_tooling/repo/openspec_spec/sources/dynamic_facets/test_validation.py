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


def test_validate_dynamic_facet_axes_rejects_unknown_coverage_axes() -> None:
    issues = validation_module.validate_dynamic_facet_axes(
        {
            'lifecycle': ('validation',),
            'surface': ('cli',),
            'execution': ('host',),
            'consumer': ('agent',),
            'authority': ('repo-local',),
        },
        required_coverage_axes=('lifecycle', 'missing-axis'),
        authority_axis_groups=(('authority', 'support_status'),),
    )

    assert issues == [
        'dynamic facet coverage required axis `missing-axis` is not declared in axes',
        'dynamic facet coverage authority axis group 1 uses unknown axis `support_status`',
    ]


def test_validate_dynamic_facet_coverage_axes_reports_missing_policy_axes() -> None:
    issues = validation_module.validate_dynamic_facet_coverage_axes(
        ('lifecycle',),
        required_coverage_axes=('lifecycle', 'surface'),
        authority_axis_groups=(('authority', 'support_status'),),
    )

    assert issues == [
        'required coverage axis `surface`',
        'one authority coverage axis from: authority, support_status',
    ]
