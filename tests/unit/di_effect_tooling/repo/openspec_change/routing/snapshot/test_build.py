"""Tests for OpenSpec routing snapshot build owner."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

import di_effect_tooling.repo.openspec_change.routing.snapshot.build as module
import di_effect_tooling.repo.openspec_change.routing.snapshot.facet_axes as facet_axes_module
import di_effect_tooling.repo.openspec_change.routing.snapshot.facet_pressure as facet_pressure
from di_effect_tooling.repo.openspec_change.routing.entries.model import ChangeRoutingEntry
from di_effect_tooling.repo.openspec_change.routing.rendering.markdown import (
    render_routing_signal_markdown,
)
from di_effect_tooling.repo.openspec_change.routing.snapshot.build import (
    build_routing_signal_snapshot,
)
from tests._factories import write_text_fixture
from tests._namespace import TestNamespace

# ============================================================================
# Private Helpers
# ============================================================================


def _write_live_capability(tmp_path: Path, *, capability: str, purpose: str = 'demo') -> None:
    write_text_fixture(
        tmp_path / 'openspec' / 'specs' / capability / 'spec.md',
        f'# Spec\n\n## Purpose\n\n{purpose}\n\n## Requirements\n\n'
        '### Requirement: Existing\n'
        'The system MUST keep behavior.\n\n'
        '#### Scenario: Existing\n- GIVEN x\n- WHEN y\n- THEN z\n',
    )


def _write_family_catalog(tmp_path: Path, *families: str) -> None:
    descriptions = {
        'spec-governance': (
            'Capabilities that govern OpenSpec lifecycle authority, topology, and validation.'
        ),
    }
    lines = ['[meta]', 'version = 1', '']
    for family in families:
        lines.extend(
            [
                f'[families.{family}]',
                f'description = "{descriptions[family]}"',
                '',
            ]
        )
    write_text_fixture(
        tmp_path / 'openspec' / 'specs' / 'families.toml',
        '\n'.join(lines).rstrip() + '\n',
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
        'lifecycle = ["validation"]\n'
        'surface = ["docs"]\n'
        'consumer = ["human"]\n'
        'authority = ["repo-local"]\n',
    )


def _write_profiled_live_capability(
    tmp_path: Path,
    *,
    capability: str,
    family: str,
    owner_object: str,
    primary_invariant: str,
    routing_question: str,
    purpose: str = 'demo',
) -> None:
    _write_live_capability(tmp_path, capability=capability, purpose=purpose)
    _write_profile(
        tmp_path,
        capability=capability,
        family=family,
        owner_object=owner_object,
        primary_invariant=primary_invariant,
        routing_question=routing_question,
    )


def _write_proposal(path: Path, modified_lines: list[str]) -> None:
    write_text_fixture(
        path,
        '\n'.join(
            [
                '# Proposal: Demo Change',
                '',
                '## Why',
                '',
                'Demo.',
                '',
                '## What Changes',
                '',
                'Demo.',
                '',
                '## Capabilities',
                '',
                '### New Capabilities',
                'None.',
                '',
                '### Modified Capabilities',
                *modified_lines,
                '',
                '## Impact',
                '',
                'Demo.',
                '',
            ]
        ),
    )


def _entry(
    *,
    change_name: str = 'demo-change',
    state: str = 'active',
    section: str = 'Modified Capabilities',
    capability: str = 'openspec-validation',
    normalized_capability: str | None = 'openspec-validation',
    change: str | None = 'demo proof',
    dynamic_facets: dict[str, tuple[str, ...]] | None = None,
    route_resolution: str = 'direct',
    facet_issues: tuple[str, ...] = (),
) -> ChangeRoutingEntry:
    return ChangeRoutingEntry(
        change_name=change_name,
        state=state,
        section=section,
        capability=capability,
        normalized_capability=normalized_capability,
        subject='demo-subject',
        reuse='extend',
        primary_invariant='demo invariant',
        change=change,
        reason=None,
        dynamic_facets=dynamic_facets or {},
        facet_issues=facet_issues,
        proposal_path=f'openspec/changes/{change_name}/proposal.md',
        route_resolution=route_resolution,
    )


def _accumulator(capability: str) -> module._RoutingAccumulator:
    return module._RoutingAccumulator(
        capability=capability,
        family='spec-governance',
        owner_object='repo-openspec-validation-layer',
        primary_invariant='repo-local validation',
        routing_question='validation?',
    )


def _signal(
    *,
    capability: str,
    family: str | None,
    total_count: int,
    active_count: int = 0,
    archived_count: int = 0,
) -> module.RoutingSignal:
    return module.RoutingSignal(
        capability=capability,
        family=family,
        owner_object='owner',
        primary_invariant='invariant',
        routing_question='question?',
        decision_axes=('surface',),
        active_count=active_count,
        archived_count=archived_count,
        total_count=total_count,
        last_seen_change='demo-change',
        last_seen_state='active',
        last_seen_proposal_path='openspec/changes/demo-change/proposal.md',
    )


# ============================================================================
# Tests
# ============================================================================


def test_collect_routing_snapshot_tracks_missing_change_and_unresolved_routes() -> None:
    snapshot, facet_counts = module._collect_routing_snapshot(
        (
            _entry(change=None),
            _entry(
                capability='retired-validation',
                normalized_capability=None,
                route_resolution='unknown',
            ),
            _entry(
                capability='openspec-validation',
                normalized_capability='openspec-validation',
                dynamic_facets={'surface': ('schema',)},
            ),
        ),
        accumulators={'openspec-validation': _accumulator('openspec-validation')},
        facet_registry={'surface': ('docs', 'schema')},
    )

    assert snapshot.entries_without_change == 1
    assert len(snapshot.missing_change_entries) == 1
    assert len(snapshot.unresolved_routes) == 1
    assert snapshot.unresolved_routes[0]['capability'] == 'retired-validation'
    assert snapshot.entries_with_facets == 1
    assert facet_counts['surface']['schema'].count == 1
    assert facet_counts['surface']['schema'].capabilities == {'openspec-validation'}


def test_collect_routing_snapshot_tracks_profile_facet_pressure() -> None:
    snapshot, _facet_counts = module._collect_routing_snapshot(
        (
            _entry(
                dynamic_facets={
                    'surface': ('schema',),
                    'consumer': ('agent',),
                },
            ),
        ),
        accumulators={'openspec-validation': _accumulator('openspec-validation')},
        facet_registry={
            'surface': ('docs', 'schema'),
            'consumer': ('human', 'agent'),
        },
        profiles={
            'openspec-validation': TestNamespace(
                decision_axes=('surface',),
                recommended_facets={'surface': ('docs',)},
            )
        },
    )

    assert facet_pressure._decision_axis_gap_rows(
        snapshot.facet_pressure.facet_decision_axis_gaps
    ) == [
        {
            'capability': 'openspec-validation',
            'axis': 'consumer',
            'entry_count': 1,
            'active_count': 1,
            'archived_count': 0,
            'changes': ['demo-change'],
            'proposal_paths': ['openspec/changes/demo-change/proposal.md'],
        }
    ]
    assert facet_pressure._recommendation_gap_rows(
        snapshot.facet_pressure.facet_recommendation_gaps
    ) == [
        {
            'capability': 'openspec-validation',
            'axis': 'consumer',
            'value': 'agent',
            'entry_count': 1,
            'active_count': 1,
            'archived_count': 0,
            'changes': ['demo-change'],
            'proposal_paths': ['openspec/changes/demo-change/proposal.md'],
        },
        {
            'capability': 'openspec-validation',
            'axis': 'surface',
            'value': 'schema',
            'entry_count': 1,
            'active_count': 1,
            'archived_count': 0,
            'changes': ['demo-change'],
            'proposal_paths': ['openspec/changes/demo-change/proposal.md'],
        },
    ]


def test_profile_repair_candidates_rank_active_and_registry_review() -> None:
    rows = facet_pressure._profile_repair_candidate_rows(
        decision_axis_gaps=[
            {
                'capability': 'change-lifecycle',
                'axis': 'execution',
                'entry_count': 2,
                'active_count': 0,
                'archived_count': 2,
                'changes': ['archived-change'],
                'proposal_paths': ['openspec/changes/archive/archived-change/proposal.md'],
            }
        ],
        recommendation_gaps=[
            {
                'capability': 'openspec-validation',
                'axis': 'surface',
                'value': 'schema',
                'entry_count': 1,
                'active_count': 1,
                'archived_count': 0,
                'changes': ['active-change'],
                'proposal_paths': ['openspec/changes/active-change/proposal.md'],
            }
        ],
        unused_declared_axes=[{'axis': 'support_status', 'allowed_values': ['target-design']}],
    )

    assert rows == [
        {
            'action': 'review_recommended_facet',
            'target': 'capability-profile',
            'priority': 'active',
            'capability': 'openspec-validation',
            'axis': 'surface',
            'value': 'schema',
            'entry_count': 1,
            'active_count': 1,
            'archived_count': 0,
            'changes': ['active-change'],
            'proposal_paths': ['openspec/changes/active-change/proposal.md'],
            'source': 'facet_pressure.recommendation_gaps',
            'reason': 'valid facet value is used outside the capability recommended facets',
        },
        {
            'action': 'review_decision_axis',
            'target': 'capability-profile',
            'priority': 'repeated-history',
            'capability': 'change-lifecycle',
            'axis': 'execution',
            'value': None,
            'entry_count': 2,
            'active_count': 0,
            'archived_count': 2,
            'changes': ['archived-change'],
            'proposal_paths': ['openspec/changes/archive/archived-change/proposal.md'],
            'source': 'facet_pressure.decision_axis_gaps',
            'reason': 'valid facet axis is used outside the capability decision axes',
        },
        {
            'action': 'review_facet_axis_retention',
            'target': 'facet-registry',
            'priority': 'unused-axis',
            'capability': None,
            'axis': 'support_status',
            'value': None,
            'entry_count': 0,
            'active_count': 0,
            'archived_count': 0,
            'allowed_values': ['target-design'],
            'changes': [],
            'proposal_paths': [],
            'source': 'facet_pressure.unused_declared_axes',
            'reason': 'declared dynamic facet axis has no scanned proposal usage',
        },
    ]


def test_facet_pressure_skips_profile_retained_unused_axes() -> None:
    payload = facet_pressure.build_facet_pressure_payload(
        facet_pressure.FacetPressureAccumulator(),
        facet_axes=[
            {
                'axis': 'support_status',
                'allowed_values': ['current-lts', 'target-design'],
                'entry_count': 0,
                'used_values': [],
                'profile_capabilities': ['data-platform'],
                'profile_usage_count': 1,
            },
            {
                'axis': 'orphan_axis',
                'allowed_values': ['demo'],
                'entry_count': 0,
                'used_values': [],
                'profile_capabilities': [],
                'profile_usage_count': 0,
            },
        ],
    )

    assert payload['unused_declared_axes'] == [{'axis': 'orphan_axis', 'allowed_values': ['demo']}]
    assert payload['profile_repair_candidates'] == [
        {
            'action': 'review_facet_axis_retention',
            'target': 'facet-registry',
            'priority': 'unused-axis',
            'capability': None,
            'axis': 'orphan_axis',
            'value': None,
            'entry_count': 0,
            'active_count': 0,
            'archived_count': 0,
            'allowed_values': ['demo'],
            'changes': [],
            'proposal_paths': [],
            'source': 'facet_pressure.unused_declared_axes',
            'reason': 'declared dynamic facet axis has no scanned proposal usage',
        }
    ]


def test_build_family_coverage_and_facet_axes_shape_expected_payloads() -> None:
    family_coverage = module._build_family_coverage(
        (
            _signal(capability='openspec-validation', family='spec-governance', total_count=2),
            _signal(capability='unused-capability', family='spec-governance', total_count=0),
        ),
        families=('spec-governance',),
        family_catalog={'spec-governance': TestNamespace(description='OpenSpec governance.')},
    )
    facet_axes = facet_axes_module.build_facet_axes(
        {'surface': {'schema': TestNamespace(count=2, capabilities={'openspec-validation'})}},
        {'surface': ('docs', 'schema')},
        profiles={
            'openspec-validation': TestNamespace(
                decision_axes=('surface',),
                recommended_facets={'surface': ('docs',)},
            )
        },
    )

    assert family_coverage == [
        {
            'family': 'spec-governance',
            'description': 'OpenSpec governance.',
            'live_capabilities': 2,
            'used_capabilities': 1,
            'total_entries': 2,
        }
    ]
    assert facet_axes == [
        {
            'axis': 'surface',
            'allowed_values': ['docs', 'schema'],
            'entry_count': 2,
            'used_values': [
                {
                    'value': 'schema',
                    'count': 2,
                    'capabilities': ['openspec-validation'],
                }
            ],
            'profile_capabilities': ['openspec-validation'],
            'profile_usage_count': 1,
        }
    ]


def test_build_topology_health_and_summary_capture_usage_counts() -> None:
    signals = (
        _signal(
            capability='openspec-validation',
            family='spec-governance',
            total_count=2,
            active_count=2,
            archived_count=0,
        ),
        _signal(
            capability='unused-capability',
            family='spec-governance',
            total_count=0,
        ),
    )
    snapshot = module._RoutingSnapshotAccumulator(
        unresolved_routes=[{'capability': 'retired-validation'}],
        invalid_facet_entries=[
            {'capability': 'openspec-validation', 'state': 'active'},
            {'capability': 'openspec-validation', 'state': 'archived'},
        ],
        missing_change_entries=[{'capability': 'openspec-validation'}],
        entries_without_change=1,
        entries_with_facets=1,
    )
    topology_health = module._build_topology_health(
        signals,
        invalid_facet_entries=snapshot.invalid_facet_entries,
        unresolved_routes=snapshot.unresolved_routes,
        facet_pressure={
            'decision_axis_gaps': [{'entry_count': 2}],
            'recommendation_gaps': [{'entry_count': 3}],
            'unused_declared_axes': [{'axis': 'support_status'}],
            'profile_repair_candidates': [{'action': 'review_recommended_facet'}],
        },
    )
    summary = module._build_routing_snapshot_summary(
        Path('/repo'),
        signals=signals,
        routing_entries=(object(), object(), object()),
        snapshot=snapshot,
        accumulators={
            'openspec-validation': _accumulator('openspec-validation'),
            'unused-capability': _accumulator('unused-capability'),
        },
        facet_axes=[{'axis': 'surface', 'entry_count': 1}],
        facet_pressure={
            'decision_axis_gaps': [{'entry_count': 2}],
            'recommendation_gaps': [{'entry_count': 3}],
            'unused_declared_axes': [{'axis': 'support_status'}],
            'profile_repair_candidates': [{'action': 'review_recommended_facet'}],
        },
        families=('spec-governance',),
        family_coverage=[{'family': 'spec-governance', 'used_capabilities': 1}],
        live_catalog={'openspec-validation': 'spec.md', 'unused-capability': 'spec.md'},
    )

    assert topology_health == {
        'live_capabilities_without_history': ['unused-capability'],
        'active_only_capabilities': [
            {
                'capability': 'openspec-validation',
                'active_count': 2,
                'archived_count': 0,
            }
        ],
        'resolution_issue_counts': {
            'unknown_routes': 1,
            'invalid_facet_entries': 2,
            'active_invalid_facet_entries': 1,
            'archived_invalid_facet_entries': 1,
        },
        'facet_pressure_counts': {
            'decision_axis_gaps': 1,
            'recommendation_gaps': 1,
            'unused_declared_axes': 1,
            'profile_repair_candidates': 1,
        },
    }
    assert summary == {
        'live_capabilities': 2,
        'active_changes_scanned': 0,
        'archived_changes_scanned': 0,
        'proposal_entries_scanned': 3,
        'entries_without_change': 1,
        'resolved_entries': 2,
        'invalid_facet_entries': 2,
        'active_invalid_facet_entries': 1,
        'archived_invalid_facet_entries': 1,
        'unresolved_routes': 1,
        'used_live_capabilities': 1,
        'unused_live_capabilities': 1,
        'entries_with_facets': 1,
        'facet_axes_declared': 1,
        'facet_axes_used': 1,
        'facet_decision_axis_gap_entries': 2,
        'facet_recommendation_gap_entries': 3,
        'unused_declared_facet_axes': 1,
        'facet_profile_repair_candidates': 1,
        'families_declared': 1,
        'families_used': 1,
    }


def test_build_signal_payload_preserves_signal_fields() -> None:
    payload = module._build_signal_payload(
        _signal(
            capability='openspec-validation',
            family='spec-governance',
            total_count=2,
            active_count=1,
            archived_count=1,
        )
    )

    assert payload == {
        'capability': 'openspec-validation',
        'family': 'spec-governance',
        'owner_object': 'owner',
        'primary_invariant': 'invariant',
        'routing_question': 'question?',
        'decision_axes': ['surface'],
        'active_count': 1,
        'archived_count': 1,
        'total_count': 2,
        'last_seen_change': 'demo-change',
        'last_seen_state': 'active',
        'last_seen_proposal_path': 'openspec/changes/demo-change/proposal.md',
    }


def test_build_routing_snapshot_payload_shapes_final_document() -> None:
    signal = _signal(capability='openspec-validation', family='spec-governance', total_count=1)
    snapshot = module._RoutingSnapshotAccumulator(
        missing_change_entries=[{'capability': 'openspec-validation'}],
        invalid_facet_entries=[{'capability': 'openspec-validation'}],
        unresolved_routes=[{'capability': 'retired-validation'}],
        entries_without_change=1,
        entries_with_facets=1,
    )

    payload = module._build_routing_snapshot_payload(
        signals=(signal,),
        snapshot=snapshot,
        summary={'resolved_entries': 1},
        family_coverage=[{'family': 'spec-governance'}],
        facet_axes=[{'axis': 'surface'}],
        facet_pressure={
            'decision_axis_gaps': [{'capability': 'openspec-validation'}],
            'recommendation_gaps': [],
            'unused_declared_axes': [{'axis': 'support_status'}],
            'profile_repair_candidates': [{'action': 'review_facet_axis_retention'}],
        },
        topology_health={
            'resolution_issue_counts': {'unknown_routes': 1, 'invalid_facet_entries': 1}
        },
        residual_governance={'archive_facet_metadata': {'archived_invalid_facet_entries': 1}},
    )

    assert payload == {
        'summary': {'resolved_entries': 1},
        'signals': [module._build_signal_payload(signal)],
        'history_gaps': {
            'live_capabilities_without_history': [],
            'entries_without_change': [{'capability': 'openspec-validation'}],
        },
        'family_coverage': [{'family': 'spec-governance'}],
        'facet_coverage': {'axes': [{'axis': 'surface'}]},
        'facet_pressure': {
            'decision_axis_gaps': [{'capability': 'openspec-validation'}],
            'recommendation_gaps': [],
            'unused_declared_axes': [{'axis': 'support_status'}],
            'profile_repair_candidates': [{'action': 'review_facet_axis_retention'}],
        },
        'facet_issues': [{'capability': 'openspec-validation'}],
        'topology_health': {
            'resolution_issue_counts': {'unknown_routes': 1, 'invalid_facet_entries': 1}
        },
        'residual_governance': {'archive_facet_metadata': {'archived_invalid_facet_entries': 1}},
        'unresolved_routes': [{'capability': 'retired-validation'}],
    }


def test_build_routing_signal_snapshot_counts_direct_routes(tmp_path: Path) -> None:
    _write_family_catalog(tmp_path, 'spec-governance')
    _write_profiled_live_capability(
        tmp_path,
        capability='openspec-validation',
        family='spec-governance',
        owner_object='repo-openspec-validation-layer',
        primary_invariant='repo-local validation',
        routing_question='validation?',
    )
    _write_proposal(
        tmp_path / 'openspec' / 'changes' / 'demo-active' / 'proposal.md',
        [
            '- `openspec-validation`: subject=proof-runtime; reuse=extend; change=active proof; facet:surface=schema'
        ],
    )
    _write_proposal(
        tmp_path / 'openspec' / 'changes' / 'archive' / '2026-04-20-demo-archived' / 'proposal.md',
        ['- `openspec-validation`: subject=proof-runtime; reuse=extend; change=archived proof'],
    )
    _write_proposal(
        tmp_path / 'openspec' / 'changes' / 'demo-unknown' / 'proposal.md',
        ['- `retired-validation`: subject=proof-runtime; reuse=extend; change=unknown proof'],
    )
    _write_proposal(
        tmp_path / 'openspec' / 'changes' / 'demo-metadata-gap' / 'proposal.md',
        ['- `openspec-validation`: subject=proof-runtime; reuse=extend; facet:surface=schema'],
    )

    snapshot = build_routing_signal_snapshot(tmp_path)

    assert snapshot['summary']['resolved_entries'] == 3
    assert snapshot['summary']['entries_without_change'] == 1
    assert snapshot['summary']['unresolved_routes'] == 1
    assert snapshot['summary']['invalid_facet_entries'] == 0
    assert snapshot['summary']['families_declared'] == 1
    assert snapshot['summary']['families_used'] == 1
    assert snapshot['summary']['entries_with_facets'] == 2
    assert snapshot['summary']['facet_recommendation_gap_entries'] == 2
    assert snapshot['facet_pressure']['recommendation_gaps'] == [
        {
            'capability': 'openspec-validation',
            'axis': 'surface',
            'value': 'schema',
            'entry_count': 2,
            'active_count': 2,
            'archived_count': 0,
            'changes': ['demo-active', 'demo-metadata-gap'],
            'proposal_paths': [
                'openspec/changes/demo-active/proposal.md',
                'openspec/changes/demo-metadata-gap/proposal.md',
            ],
        }
    ]
    profile_repair_candidates = snapshot['facet_pressure']['profile_repair_candidates']
    assert snapshot['summary']['facet_profile_repair_candidates'] == len(profile_repair_candidates)
    assert profile_repair_candidates[0]['action'] == 'review_recommended_facet'
    assert profile_repair_candidates[0]['priority'] == 'active'
    assert snapshot['signals'][0]['capability'] == 'openspec-validation'
    assert snapshot['signals'][0]['active_count'] == 2
    assert snapshot['signals'][0]['archived_count'] == 1
    assert snapshot['signals'][0]['total_count'] == 3
    assert snapshot['unresolved_routes'] == [
        {
            'category': 'unknown',
            'change_name': 'demo-unknown',
            'state': 'active',
            'section': 'Modified Capabilities',
            'capability': 'retired-validation',
            'proposal_path': 'openspec/changes/demo-unknown/proposal.md',
        }
    ]


def test_render_routing_signal_markdown_includes_coverage_and_facets() -> None:
    rendered = render_routing_signal_markdown(
        {
            'summary': {
                'live_capabilities': 1,
                'families_declared': 1,
                'families_used': 1,
                'active_changes_scanned': 1,
                'archived_changes_scanned': 0,
                'proposal_entries_scanned': 1,
                'resolved_entries': 1,
                'invalid_facet_entries': 0,
                'entries_without_change': 0,
                'entries_with_facets': 1,
                'facet_decision_axis_gap_entries': 0,
                'facet_recommendation_gap_entries': 1,
                'unused_declared_facet_axes': 0,
                'facet_profile_repair_candidates': 1,
                'unresolved_routes': 0,
                'unused_live_capabilities': 0,
            },
            'signals': [
                {
                    'capability': 'openspec-validation',
                    'family': 'spec-governance',
                    'owner_object': 'repo-openspec-validation-layer',
                    'primary_invariant': 'repo-local validation',
                    'routing_question': 'validation?',
                    'decision_axes': ['surface'],
                    'active_count': 1,
                    'archived_count': 0,
                    'total_count': 1,
                    'last_seen_change': 'demo-active',
                    'last_seen_state': 'active',
                }
            ],
            'history_gaps': {'entries_without_change': [], 'live_capabilities_without_history': []},
            'family_coverage': [
                {
                    'family': 'spec-governance',
                    'description': 'OpenSpec governance.',
                    'live_capabilities': 1,
                    'used_capabilities': 1,
                    'total_entries': 1,
                }
            ],
            'facet_coverage': {
                'axes': [
                    {
                        'axis': 'surface',
                        'entry_count': 1,
                        'used_values': [
                            {
                                'value': 'schema',
                                'count': 1,
                                'capabilities': ['openspec-validation'],
                            }
                        ],
                    }
                ]
            },
            'facet_pressure': {
                'decision_axis_gaps': [],
                'recommendation_gaps': [
                    {
                        'capability': 'openspec-validation',
                        'axis': 'surface',
                        'value': 'schema',
                        'entry_count': 1,
                        'proposal_paths': ['openspec/changes/demo-active/proposal.md'],
                    }
                ],
                'unused_declared_axes': [],
                'profile_repair_candidates': [
                    {
                        'action': 'review_recommended_facet',
                        'target': 'capability-profile',
                        'priority': 'active',
                        'capability': 'openspec-validation',
                        'axis': 'surface',
                        'value': 'schema',
                        'entry_count': 1,
                        'active_count': 1,
                        'proposal_paths': ['openspec/changes/demo-active/proposal.md'],
                    }
                ],
            },
            'facet_issues': [],
            'topology_health': {
                'live_capabilities_without_history': [],
                'active_only_capabilities': [{'capability': 'openspec-validation'}],
                'resolution_issue_counts': {'unknown_routes': 0, 'invalid_facet_entries': 0},
                'facet_pressure_counts': {
                    'decision_axis_gaps': 0,
                    'recommendation_gaps': 1,
                    'unused_declared_axes': 0,
                    'profile_repair_candidates': 1,
                },
            },
            'residual_governance': {
                'archive_facet_metadata': {
                    'archived_invalid_facet_entries': 0,
                    'active_invalid_facet_entries': 0,
                    'handling': 'preserve-archive-text',
                },
                'live_capability_adoption': {
                    'capabilities_without_history': [],
                    'count': 0,
                    'handling': 'adoption-signal',
                },
                'profile_repair_state': {
                    'profile_repair_candidates': 1,
                    'unresolved_routes': 0,
                    'handling': 'separate-from-residual-governance',
                },
            },
            'unresolved_routes': [],
        }
    )

    assert 'OpenSpec Routing Signals' in rendered
    assert '## Live Coverage' in rendered
    assert '## Family Coverage' in rendered
    assert '## Facet Coverage' in rendered
    assert '## Facet Pressure' in rendered
    assert '## Facet Profile Repair Candidates' in rendered
    assert '## Topology Health' in rendered
    assert '## Residual Governance' in rendered
    assert '## Metadata Gaps' in rendered
    assert '`openspec-validation`' in rendered
