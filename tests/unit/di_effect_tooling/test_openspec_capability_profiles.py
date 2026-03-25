"""Tests for di_effect_tooling.repo.openspec_capability_profiles."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import Tuple

from di_effect_tooling.repo import openspec_capability_profiles as module

# ============================================================================
# Helpers
# ============================================================================


def _write(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding='utf-8')


def _write_live_capability(tmp_path: Path, capability: str) -> None:
    _write(
        tmp_path / 'openspec' / 'specs' / capability / 'spec.md',
        '# Spec\n\n## Purpose\n\n{0} purpose\n\n## Requirements\n\n'
        '### Requirement: Existing\nThe system MUST keep behavior.\n\n'
        '#### Scenario: Existing\n- GIVEN x\n- WHEN y\n- THEN z\n'.format(capability),
    )


def _write_family_catalog(tmp_path: Path) -> None:
    _write(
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
    aliases: Tuple[str, ...] = (),
) -> None:
    alias_lines = ', '.join(f'"{alias}"' for alias in aliases)
    _write(
        tmp_path / 'openspec' / 'specs' / capability / 'capability.toml',
        'family = "{0}"\n'
        'owner_object = "{1}"\n'
        'primary_invariant = "{2}"\n'
        'routing_question = "{3}"\n'
        'decision_axes = ["lifecycle", "surface", "consumer", "authority"]\n'
        'aliases = [{4}]\n\n'
        '[recommended_facets]\n'
        'lifecycle = ["authoring"]\n'
        'surface = ["docs"]\n'
        'consumer = ["human"]\n'
        'authority = ["repo-local"]\n'.format(
            family,
            owner_object,
            primary_invariant,
            routing_question,
            alias_lines,
        ),
    )


# ============================================================================
# Tests
# ============================================================================


def test_capability_alias_map_flattens_aliases() -> None:
    profiles = {
        'openspec-validation': module.CapabilityProfile(
            capability='openspec-validation',
            family='spec-governance',
            owner_object='repo-openspec-validation-layer',
            primary_invariant='repo-local validation',
            routing_question='validation?',
            decision_axes=('surface', 'authority'),
            aliases=('legacy-validation',),
            recommended_facets={'surface': ('docs',)},
        )
    }

    assert module.capability_alias_map(profiles) == {'legacy-validation': 'openspec-validation'}


def test_load_capability_family_catalog_reads_descriptions(tmp_path: Path) -> None:
    _write_family_catalog(tmp_path)

    catalog = module.load_capability_family_catalog(tmp_path)

    assert sorted(catalog) == ['proof', 'spec-governance']
    assert (
        catalog['spec-governance'].description
        == 'Capabilities that govern OpenSpec lifecycle authority.'
    )


def test_validate_capability_profiles_reports_missing_local_profile(tmp_path: Path) -> None:
    _write_live_capability(tmp_path, 'change-lifecycle')
    _write_family_catalog(tmp_path)

    issues = module.validate_capability_profiles(root=tmp_path)

    assert 'live capability `change-lifecycle` is missing sibling `capability.toml`' in issues


def test_validate_capability_profiles_reports_family_and_tuple_issues() -> None:
    profiles = {
        'change-lifecycle': module.CapabilityProfile(
            capability='change-lifecycle',
            family='spec-governance',
            owner_object='openspec-change-folders',
            primary_invariant='change lifecycle',
            routing_question='change lifecycle?',
            decision_axes=('lifecycle',),
            aliases=(),
            recommended_facets={'surface': ('docs',)},
        ),
        'openspec-validation': module.CapabilityProfile(
            capability='openspec-validation',
            family='unknown-family',
            owner_object='openspec-change-folders',
            primary_invariant='change lifecycle',
            routing_question='change lifecycle?',
            decision_axes=('unknown-axis',),
            aliases=('change-lifecycle',),
            recommended_facets={'surface': ('unknown',)},
        ),
    }
    family_catalog = {
        'spec-governance': module.CapabilityFamily(
            family='spec-governance',
            description='Capabilities that govern OpenSpec lifecycle authority.',
        ),
        'proof': module.CapabilityFamily(
            family='proof',
            description='Capabilities that govern proof lanes.',
        ),
    }

    issues = module.validate_capability_profiles(
        profiles,
        family_catalog=family_catalog,
        live_capabilities=('change-lifecycle', 'openspec-validation'),
        facet_axes={'surface': ('docs', 'schema')},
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
        'capability `openspec-validation` declares alias `change-lifecycle` that matches a live capability'
        in issues
    )
    assert (
        'capability `openspec-validation` uses unknown recommended facet value `unknown` for axis `surface`'
        in issues
    )
