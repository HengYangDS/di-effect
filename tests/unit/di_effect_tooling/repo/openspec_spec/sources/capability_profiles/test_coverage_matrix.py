"""Tests for capability-profile facet coverage matrix evidence."""

# ============================================================================
# Imports
# ============================================================================

import di_effect_tooling.repo.openspec_spec.sources.capability_profiles.coverage_matrix as coverage_matrix_module
from di_effect_tooling.repo.openspec_spec.sources.capability_profiles.loading.model import (
    CapabilityProfile,
)

# ============================================================================
# Tests
# ============================================================================


def test_build_capability_facet_coverage_matrix_exposes_cells_and_gaps() -> None:
    profiles = {
        'change-lifecycle': CapabilityProfile(
            capability='change-lifecycle',
            family='spec-governance',
            owner_object='openspec-change-folders',
            primary_invariant='change lifecycle',
            routing_question='change lifecycle?',
            decision_axes=('lifecycle', 'surface'),
            recommended_facets={
                'lifecycle': ('validation',),
                'surface': ('docs',),
            },
        )
    }

    matrix = coverage_matrix_module.build_capability_facet_coverage_matrix(
        profiles,
        required_coverage_axes=('lifecycle', 'surface'),
        authority_axis_groups=(('authority', 'support_status'),),
    )

    assert len(matrix) == 1
    row = matrix[0]
    assert row.capability == 'change-lifecycle'
    assert row.declared_axes == ('lifecycle', 'surface')
    assert row.missing_required_axes == ()
    assert row.missing_authority_axis_groups == (('authority', 'support_status'),)
    assert row.cells[0].axis == 'lifecycle'
    assert row.cells[0].values == ('validation',)
    assert row.cells[0].required is True
    assert row.cells[0].authority_group_indexes == ()
    assert coverage_matrix_module.count_capability_facet_coverage_gaps(matrix) == 1
    assert coverage_matrix_module.capability_facet_coverage_matrix_issues(matrix) == [
        'capability `change-lifecycle` must declare one authority coverage axis from: '
        'authority, support_status'
    ]


def test_build_capability_facet_coverage_matrix_sorts_capabilities() -> None:
    profiles = {
        'zeta': CapabilityProfile(
            capability='zeta',
            family='spec-governance',
            owner_object='zeta',
            primary_invariant='zeta',
            routing_question='zeta?',
            decision_axes=('lifecycle', 'surface', 'authority'),
            recommended_facets={
                'lifecycle': ('validation',),
                'surface': ('docs',),
                'authority': ('repo-local',),
            },
        ),
        'alpha': CapabilityProfile(
            capability='alpha',
            family='spec-governance',
            owner_object='alpha',
            primary_invariant='alpha',
            routing_question='alpha?',
            decision_axes=('lifecycle', 'surface', 'authority'),
            recommended_facets={
                'lifecycle': ('validation',),
                'surface': ('cli',),
                'authority': ('repo-local',),
            },
        ),
    }

    matrix = coverage_matrix_module.build_capability_facet_coverage_matrix(
        profiles,
        required_coverage_axes=('lifecycle', 'surface'),
        authority_axis_groups=(('authority',),),
    )

    assert tuple(row.capability for row in matrix) == ('alpha', 'zeta')
    assert coverage_matrix_module.capability_facet_coverage_matrix_issues(matrix) == []
