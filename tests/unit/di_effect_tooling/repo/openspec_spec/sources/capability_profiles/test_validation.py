"""Tests for capability-profile validation owner."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

import di_effect_tooling.repo.openspec_spec.sources.capability_profiles.validation as validation_module
from di_effect_tooling.repo.openspec_spec.sources.capability_profiles.loading.model import (
    CapabilityFamily,
)
from di_effect_tooling.repo.openspec_spec.sources.capability_profiles.loading.model import (
    CapabilityProfile,
)
from tests._factories import write_text_fixture

# ============================================================================
# Private Helpers
# ============================================================================


def _write_live_capability(tmp_path: Path, capability: str) -> None:
    write_text_fixture(
        tmp_path / 'openspec' / 'specs' / capability / 'spec.md',
        f'# Spec\n\n## Purpose\n\n{capability} purpose\n\n## Requirements\n\n'
        '### Requirement: Existing\nThe system MUST keep behavior.\n\n'
        '#### Scenario: Existing\n- GIVEN x\n- WHEN y\n- THEN z\n',
    )


def _write_family_catalog(tmp_path: Path) -> None:
    write_text_fixture(
        tmp_path / 'openspec' / 'specs' / 'families.toml',
        '[meta]\nversion = 1\n\n'
        '[families.spec-governance]\n'
        'description = "Capabilities that govern OpenSpec lifecycle authority."\n\n'
        '[families.proof]\n'
        'description = "Capabilities that govern proof lanes."\n',
    )


# ============================================================================
# Tests
# ============================================================================


def test_validate_capability_profiles_reports_missing_local_profile(tmp_path: Path) -> None:
    _write_live_capability(tmp_path, 'change-lifecycle')
    _write_family_catalog(tmp_path)

    issues = validation_module.validate_capability_profiles(root=tmp_path)

    assert 'live capability `change-lifecycle` is missing sibling `capability.toml`' in issues


def test_validate_capability_profiles_reports_family_and_tuple_issues() -> None:
    profiles = {
        'change-lifecycle': CapabilityProfile(
            capability='change-lifecycle',
            family='spec-governance',
            owner_object='openspec-change-folders',
            primary_invariant='change lifecycle',
            routing_question='change lifecycle?',
            decision_axes=('lifecycle',),
            recommended_facets={'surface': ('docs',)},
        ),
        'openspec-validation': CapabilityProfile(
            capability='openspec-validation',
            family='unknown-family',
            owner_object='openspec-change-folders',
            primary_invariant='change lifecycle',
            routing_question='change lifecycle?',
            decision_axes=('unknown-axis',),
            recommended_facets={'surface': ('unknown',)},
        ),
    }
    family_catalog = {
        'spec-governance': CapabilityFamily(
            family='spec-governance',
            description='Capabilities that govern OpenSpec lifecycle authority.',
        ),
        'proof': CapabilityFamily(
            family='proof',
            description='Capabilities that govern proof lanes.',
        ),
    }

    issues = validation_module.validate_capability_profiles(
        profiles,
        family_catalog=family_catalog,
        live_capabilities=('change-lifecycle', 'openspec-validation'),
        facet_axes={'surface': ('docs', 'schema')},
        required_coverage_axes=(),
        authority_axis_groups=(),
    )

    assert 'capability family `proof` is declared but unused' in issues
    assert 'capability `openspec-validation` uses unknown family `unknown-family`' in issues
    assert (
        'capabilities `change-lifecycle` and `openspec-validation` share owner tuple '
        '`spec-governance / openspec-change-folders / change lifecycle`' not in issues
    )
    assert (
        'capabilities `change-lifecycle` and `openspec-validation` share the same routing_question'
        in issues
    )
    assert 'capability `openspec-validation` uses unknown decision axis `unknown-axis`' in issues
    assert (
        'capability `openspec-validation` uses unknown recommended facet value `unknown` for axis `surface`'
        in issues
    )


def test_validate_capability_profiles_reports_missing_required_coverage_axis() -> None:
    profiles = {
        'change-lifecycle': CapabilityProfile(
            capability='change-lifecycle',
            family='spec-governance',
            owner_object='openspec-change-folders',
            primary_invariant='change lifecycle',
            routing_question='change lifecycle?',
            decision_axes=('lifecycle', 'authority'),
            recommended_facets={
                'lifecycle': ('validation',),
                'authority': ('repo-local',),
            },
        ),
    }
    family_catalog = {
        'spec-governance': CapabilityFamily(
            family='spec-governance',
            description='Capabilities that govern OpenSpec lifecycle authority.',
        ),
    }

    issues = validation_module.validate_capability_profiles(
        profiles,
        family_catalog=family_catalog,
        live_capabilities=('change-lifecycle',),
        facet_axes={
            'lifecycle': ('validation',),
            'surface': ('docs',),
            'authority': ('repo-local',),
        },
        required_coverage_axes=('lifecycle', 'surface'),
        authority_axis_groups=(('authority',),),
    )

    assert issues == ['capability `change-lifecycle` must declare required coverage axis `surface`']


def test_validate_capability_profiles_reports_decision_axis_without_recommendations() -> None:
    profiles = {
        'change-lifecycle': CapabilityProfile(
            capability='change-lifecycle',
            family='spec-governance',
            owner_object='openspec-change-folders',
            primary_invariant='change lifecycle',
            routing_question='change lifecycle?',
            decision_axes=('lifecycle', 'surface', 'authority'),
            recommended_facets={
                'lifecycle': ('validation',),
                'authority': ('repo-local',),
            },
        ),
    }
    family_catalog = {
        'spec-governance': CapabilityFamily(
            family='spec-governance',
            description='Capabilities that govern OpenSpec lifecycle authority.',
        ),
    }

    issues = validation_module.validate_capability_profiles(
        profiles,
        family_catalog=family_catalog,
        live_capabilities=('change-lifecycle',),
        facet_axes={
            'lifecycle': ('validation',),
            'surface': ('docs',),
            'authority': ('repo-local',),
        },
        required_coverage_axes=('lifecycle', 'surface'),
        authority_axis_groups=(('authority',),),
    )

    assert issues == [
        'capability `change-lifecycle` decision axis `surface` is missing recommended facet values'
    ]


def test_validate_capability_profiles_reports_missing_authority_coverage_group() -> None:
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
        ),
    }
    family_catalog = {
        'spec-governance': CapabilityFamily(
            family='spec-governance',
            description='Capabilities that govern OpenSpec lifecycle authority.',
        ),
    }

    issues = validation_module.validate_capability_profiles(
        profiles,
        family_catalog=family_catalog,
        live_capabilities=('change-lifecycle',),
        facet_axes={
            'lifecycle': ('validation',),
            'surface': ('docs',),
            'authority': ('repo-local',),
            'support_status': ('current-lts',),
        },
        required_coverage_axes=('lifecycle', 'surface'),
        authority_axis_groups=(('authority', 'support_status'),),
    )

    assert issues == [
        'capability `change-lifecycle` must declare one authority coverage axis from: '
        'authority, support_status'
    ]
