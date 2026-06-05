"""Real-file coverage for OpenSpec authoring surfaces."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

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


# ============================================================================
# Tests
# ============================================================================


def test_openspec_authoring_surfaces_project_dynamic_facet_coverage_policy() -> None:
    for path in AUTHORING_SURFACES:
        text = _tracked_text(path)

        assert 'openspec_dynamic_facets.toml' in text, path.as_posix()
        assert 'facet:lifecycle' in text, path.as_posix()
        assert 'facet:surface' in text, path.as_posix()
        assert any(
            facet in text
            for facet in ('facet:authority', 'facet:support_status', 'facet:backend_boundary')
        ), path.as_posix()


def test_openspec_authoring_surfaces_do_not_present_active_facets_as_optional() -> None:
    combined = '\n'.join(_tracked_text(path) for path in AUTHORING_SURFACES)

    assert 'Optional `facet:' not in combined
    assert 'Optional proposal metadata' not in combined
    assert 'Omission remains valid' not in combined
    assert 'optional dynamic context' not in combined
    assert 'facet:AXIS=VALUE' not in combined
    assert 'Optional `facet:<axis>' not in combined
    assert 'Use optional dynamic facets' not in combined
