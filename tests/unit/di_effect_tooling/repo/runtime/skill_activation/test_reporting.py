"""Tests for skill-activation reporting helpers."""

# ============================================================================
# Imports
# ============================================================================

import di_effect_tooling.repo.runtime.skill_activation.views.reporting as module

# ============================================================================
# Tests
# ============================================================================


def test_activation_summary_lines_emit_stable_skill_obligation_output() -> None:
    payload = {
        'skills': [
            {
                'name': 'di-effect-knowledge-surface-governance',
                'pre_reads': ['docs/README.md'],
                'during_rules': ['keep docs aligned'],
                'post_checks': ['di-effect policy run --mode fast --working-tree-scope'],
                'broadcast_targets': ['knowledge'],
                'closure_artifacts': ['doc diff'],
            }
        ],
        'unmatched_paths': [],
    }

    lines = module.activation_summary_lines(payload, activation_source='resolved_paths')

    assert lines == [
        'Skill activation: resolved_paths',
        'Active skills: di-effect-knowledge-surface-governance',
        'Unmatched activation paths: 0',
        'Skill pre-reads: docs/README.md',
        'Skill in-flight rules: keep docs aligned',
        'Skill post-checks: di-effect policy run --mode fast --working-tree-scope',
        'Skill broadcast targets: knowledge',
        'Skill closure artifacts: doc diff',
    ]


def test_activation_summary_lines_fall_back_to_none_for_empty_payload() -> None:
    assert module.activation_summary_lines({}, activation_source='') == [
        'Skill activation: resolved_paths',
        'Active skills: none',
        'Unmatched activation paths: 0',
        'Skill pre-reads: none',
        'Skill in-flight rules: none',
        'Skill post-checks: none',
        'Skill broadcast targets: none',
        'Skill closure artifacts: none',
    ]


def test_activation_brief_summary_lines_emit_bounded_counts() -> None:
    payload = {
        'summary': {
            'path_count': 14,
            'matched_path_count': 13,
            'unmatched_path_count': 1,
            'skill_count': 10,
        },
        'skills': [
            {'name': 'skill-a', 'pre_reads': ['a'], 'during_rules': ['a'], 'post_checks': ['a']},
            {'name': 'skill-b', 'pre_reads': ['b'], 'broadcast_targets': ['b']},
            {'name': 'skill-c', 'closure_artifacts': ['c']},
        ],
        'unmatched_paths': ['unknown.txt'],
    }

    lines = module.activation_brief_summary_lines(
        payload,
        activation_source='frontloaded_scope',
        detail_hint='inspect manifest',
        max_skill_names=2,
    )

    assert lines == [
        'Skill activation: frontloaded_scope',
        'Skill activation scope: paths=14, matched=13, unmatched=1',
        'Active skills (10): skill-a, skill-b, ... (+1 more)',
        'Skill obligations: pre_reads=2, in_flight_rules=1, post_checks=1, broadcast_targets=1, closure_artifacts=1',
        'Skill activation details: inspect manifest',
    ]
