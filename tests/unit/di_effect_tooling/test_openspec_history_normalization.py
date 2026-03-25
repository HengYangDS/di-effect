"""Tests for di_effect_tooling.repo.openspec_history_normalization."""

from di_effect_tooling.repo import openspec_history_normalization as module


def test_normalize_historical_route_maps_known_legacy_via_rule() -> None:
    resolution = module.normalize_historical_route(
        'agentic',
        legacy_via='workflow-skills',
    )

    assert resolution.disposition == module.HISTORICAL_ROUTE_NORMALIZE
    assert resolution.target_capability == 'agent-surface-contracts'


def test_normalize_historical_route_classifies_ambiguous_legacy_bucket() -> None:
    resolution = module.normalize_historical_route('governance')

    assert resolution.disposition == module.HISTORICAL_ROUTE_AMBIGUOUS
    assert resolution.target_capability is None
    assert resolution.candidate_capabilities == (
        'taxonomy-governance',
        'official-surface-reuse',
    )


def test_normalize_historical_facets_rewrites_legacy_axes_and_values() -> None:
    normalized = module.normalize_historical_facets(
        {
            'mode': ('local', 'container'),
            'surface': ('cli', 'docker'),
        }
    )

    assert normalized.mapping == {
        'execution': ('host', 'container'),
        'surface': ('cli',),
    }
    assert normalized.notes
