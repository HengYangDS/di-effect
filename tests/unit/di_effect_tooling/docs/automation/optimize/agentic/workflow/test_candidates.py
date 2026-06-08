"""Tests for workflow candidate scoring helpers."""

# ============================================================================
# Imports
# ============================================================================

import di_effect_tooling.docs.automation.optimize.agentic.workflow.candidates as module

# ============================================================================
# Tests
# ============================================================================


def test_score_mermaid_text_counts_back_edges_and_hubs() -> None:
    text = 'graph LR\nA@{ shape: rectangle, label: "A node" }\nB@{ shape: rectangle, label: "B node" }\nC@{ shape: rectangle, label: "This is a very long label beyond threshold" }\nA --> B\nB --> C\nC --> A\nA --> C\nA --> C\nA --> C\nA --> C\nA --> C\nA --> C'
    metrics = module.score_mermaid_text(text)

    assert metrics['nodes'] == 3
    assert metrics['edges'] == 9
    assert metrics['back_edges'] >= 1
    assert metrics['long_labels'] == 1
    assert metrics['hubs'] >= 1


def test_select_candidate_prefers_dot_on_equal_score() -> None:
    selected, tie_break_applied = module.select_candidate(
        {
            'likec4-wasm': {'score': 75.0},
            'likec4-dot': {'score': 75.0},
        },
    )

    assert selected == 'likec4-dot'
    assert tie_break_applied is True
