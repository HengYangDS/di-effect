"""Tests for capability-profile loading owner."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

import pytest

import di_effect_tooling.repo.openspec_spec.sources.capability_profiles.loading.discovery as discovery_module
import di_effect_tooling.repo.openspec_spec.sources.capability_profiles.loading.families as families_module
import di_effect_tooling.repo.openspec_spec.sources.capability_profiles.loading.normalization as normalization_module
import di_effect_tooling.repo.openspec_spec.sources.capability_profiles.loading.profiles as profiles_module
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


def _write_profile(
    tmp_path: Path,
    *,
    capability: str,
    family: str,
    owner_object: str,
    primary_invariant: str,
    routing_question: str,
) -> None:
    write_text_fixture(
        tmp_path / 'openspec' / 'specs' / capability / 'capability.toml',
        f'family = "{family}"\n'
        f'owner_object = "{owner_object}"\n'
        f'primary_invariant = "{primary_invariant}"\n'
        f'routing_question = "{routing_question}"\n'
        'decision_axes = ["lifecycle", "surface", "consumer", "authority"]\n\n'
        '[recommended_facets]\n'
        'lifecycle = ["authoring"]\n'
        'surface = ["docs"]\n'
        'consumer = ["human"]\n'
        'authority = ["repo-local"]\n',
    )


# ============================================================================
# Tests
# ============================================================================


def test_live_capability_dirs_only_returns_dirs_with_spec(tmp_path: Path) -> None:
    _write_live_capability(tmp_path, 'change-lifecycle')
    write_text_fixture(tmp_path / 'openspec' / 'specs' / 'notes' / 'README.md', '# Notes\n')

    directories = discovery_module.live_capability_dirs(tmp_path)

    assert directories == (tmp_path / 'openspec' / 'specs' / 'change-lifecycle',)
    assert discovery_module.capability_profile_path(directories[0]) == (
        tmp_path / 'openspec' / 'specs' / 'change-lifecycle' / 'capability.toml'
    )


def test_load_capability_family_catalog_reads_descriptions(tmp_path: Path) -> None:
    _write_family_catalog(tmp_path)

    catalog = families_module.load_capability_family_catalog(tmp_path)

    assert sorted(catalog) == ['proof', 'spec-governance']
    assert (
        catalog['spec-governance'].description
        == 'Capabilities that govern OpenSpec lifecycle authority.'
    )


def test_load_openspec_capability_profiles_reads_live_profile_payload(tmp_path: Path) -> None:
    _write_live_capability(tmp_path, 'change-lifecycle')
    _write_profile(
        tmp_path,
        capability='change-lifecycle',
        family='spec-governance',
        owner_object='openspec-change-folders',
        primary_invariant='change lifecycle',
        routing_question='when is a change required?',
    )

    profiles = profiles_module.load_openspec_capability_profiles(tmp_path)

    assert sorted(profiles) == ['change-lifecycle']
    assert profiles['change-lifecycle'].profile_path == (
        'openspec/specs/change-lifecycle/capability.toml'
    )
    assert profiles['change-lifecycle'].decision_axes == (
        'lifecycle',
        'surface',
        'consumer',
        'authority',
    )
    assert profiles['change-lifecycle'].recommended_facets == {
        'lifecycle': ('authoring',),
        'surface': ('docs',),
        'consumer': ('human',),
        'authority': ('repo-local',),
    }


def test_load_capability_families_falls_back_to_profile_families_when_catalog_missing(
    tmp_path: Path,
) -> None:
    _write_live_capability(tmp_path, 'change-lifecycle')
    _write_profile(
        tmp_path,
        capability='change-lifecycle',
        family='spec-governance',
        owner_object='openspec-change-folders',
        primary_invariant='change lifecycle',
        routing_question='when is a change required?',
    )

    assert families_module.load_capability_families(tmp_path) == ('spec-governance',)


def test_string_tuple_trims_and_dedupes_values() -> None:
    assert normalization_module.string_tuple(
        [' docs ', '', 'docs', 'skills '],
        label='capability `demo` decision_axes',
    ) == ('docs', 'skills')


def test_facet_mapping_normalizes_axis_names() -> None:
    assert normalization_module.facet_mapping(
        {' Surface ': ['docs', 'docs'], 'Authority': ['repo-local', 'repo-local']},
        label='capability `demo` recommended_facets',
    ) == {
        'surface': ('docs',),
        'authority': ('repo-local',),
    }


def test_required_string_rejects_blank_values() -> None:
    with pytest.raises(ValueError, match='must not be blank'):
        normalization_module.required_string('   ', label='capability `demo` family')
