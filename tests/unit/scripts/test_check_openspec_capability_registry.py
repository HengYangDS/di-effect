"""Tests for scripts.checks.check_openspec_capability_registry."""

# ============================================================================
# Imports
# ============================================================================

from di_effect_tooling.repo.openspec_capability_registry import CapabilityRegistryEntry
from scripts.checks import check_openspec_capability_registry as module

# ============================================================================
# Tests
# ============================================================================


def test_main_passes_when_registry_matches_live_specs(monkeypatch) -> None:
    emitted = []
    monkeypatch.setattr(
        module,
        'read_live_capability_catalog',
        lambda root: {'change-lifecycle': 'change lifecycle'},
    )
    monkeypatch.setattr(
        module,
        'load_openspec_capability_registry',
        lambda: {
            'change-lifecycle': CapabilityRegistryEntry(
                capability='change-lifecycle',
                family='spec-governance',
                owner_object='openspec-change-folders',
                primary_invariant='change lifecycle',
                routing_question='change lifecycle?',
                decision_axes=('lifecycle', 'surface'),
                boundary_capabilities=(),
                aliases=(),
                recommended_facets={'lifecycle': ('authoring',)},
            )
        },
    )
    monkeypatch.setattr(module, 'repo_root', lambda: None)
    monkeypatch.setattr(module, 'emit_line', emitted.append)

    assert module.main() == 0
    assert any('check passed' in line for line in emitted)


def test_main_fails_when_registry_does_not_cover_live_specs(monkeypatch) -> None:
    emitted = []
    monkeypatch.setattr(
        module,
        'read_live_capability_catalog',
        lambda root: {'change-lifecycle': 'change lifecycle'},
    )
    monkeypatch.setattr(module, 'load_openspec_capability_registry', dict)
    monkeypatch.setattr(module, 'repo_root', lambda: None)
    monkeypatch.setattr(module, 'emit_line', emitted.append)

    assert module.main() == 1
    assert any('drift detected' in line for line in emitted)
