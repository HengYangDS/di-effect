"""Real-file coverage for OpenSpec authoring surfaces."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

from di_effect_tooling.repo.openspec_spec.sources.dynamic_facets.loading import (
    OPENSPEC_DYNAMIC_FACETS_POLICY_PATH,
)
from di_effect_tooling.repo.openspec_spec.sources.dynamic_facets.loading import (
    load_dynamic_facet_coverage_policy,
)
from tests._factories import repository_root

# ============================================================================
# Test Data
# ============================================================================

AUTHORING_SURFACES = (
    Path('openspec/config.yaml'),
    Path('openspec/changes/README.md'),
    Path('openspec/changes/template.md'),
    Path('openspec/schemas/di-effect-spec-driven/schema.yaml'),
    Path('openspec/schemas/di-effect-spec-driven/templates/proposal.md'),
    Path('openspec/specs/README.md'),
)

# ============================================================================
# Private Helpers
# ============================================================================


def _tracked_text(path: Path) -> str:
    return (repository_root() / path).read_text(encoding='utf-8')


def _coverage_policy_tokens() -> tuple[str, ...]:
    policy = load_dynamic_facet_coverage_policy()
    axes = [*policy.required_axes]
    for axis_group in policy.authority_axis_groups:
        axes.extend(axis_group)
    return tuple(f'facet:{axis}' for axis in dict.fromkeys(axes))


# ============================================================================
# Tests
# ============================================================================


def test_openspec_authoring_surfaces_project_dynamic_facet_coverage_policy() -> None:
    policy_tokens = _coverage_policy_tokens()

    for path in AUTHORING_SURFACES:
        text = _tracked_text(path)

        assert OPENSPEC_DYNAMIC_FACETS_POLICY_PATH in text, path.as_posix()
        for token in policy_tokens:
            assert token in text, path.as_posix()


def test_openspec_authoring_surfaces_do_not_present_active_facets_as_optional() -> None:
    combined = '\n'.join(_tracked_text(path) for path in AUTHORING_SURFACES)

    assert 'Optional `facet:' not in combined
    assert 'Optional proposal metadata' not in combined
    assert 'Omission remains valid' not in combined
    assert 'optional dynamic context' not in combined
    assert 'facet:AXIS=VALUE' not in combined
    assert 'Optional `facet:<axis>' not in combined
    assert 'Use optional dynamic facets' not in combined


def test_openspec_authoring_surfaces_present_authority_coverage_as_group() -> None:
    combined = '\n'.join(_tracked_text(path) for path in AUTHORING_SURFACES)

    assert 'and one authority coverage axis' not in combined
    assert 'and at least one authority coverage axis' in combined
