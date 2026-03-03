"""Tests for scripts.maintenance.normalize_mermaid_spacing."""

# ============================================================================
# Imports
# ============================================================================

from scripts.maintenance import normalize_mermaid_spacing

# ============================================================================
# Tests
# ============================================================================


def test_normalize_init_line_upgrades_compact_spacing():
    line = (
        '%%{init: {"flowchart":{"nodeSpacing":24,"rankSpacing":28,"padding":4},"theme":"base"}}%%'
    )
    updated, changed = normalize_mermaid_spacing._normalize_init_line(  # noqa: SLF001
        line,
        baseline={'nodeSpacing': 36.0, 'rankSpacing': 44.0, 'padding': 8.0},
    )
    assert changed is True
    assert '"nodeSpacing": 36' in updated
    assert '"rankSpacing": 44' in updated
    assert '"padding": 8' in updated


def test_normalize_init_line_keeps_large_spacing():
    line = '%%{init: {"flowchart":{"nodeSpacing":50,"rankSpacing":60,"padding":10}}}%%'
    updated, changed = normalize_mermaid_spacing._normalize_init_line(  # noqa: SLF001
        line,
        baseline={'nodeSpacing': 36.0, 'rankSpacing': 44.0, 'padding': 8.0},
    )
    assert changed is False
    assert updated == line


def test_normalize_lines_only_updates_inside_mermaid_blocks():
    lines = [
        '%%{init: {"flowchart":{"nodeSpacing":24,"rankSpacing":28,"padding":4}}}%%',
        '```mermaid',
        '%%{init: {"flowchart":{"nodeSpacing":24,"rankSpacing":28,"padding":4}}}%%',
        'flowchart LR',
        'A --> B',
        '```',
    ]
    normalized, changed, updated_blocks = normalize_mermaid_spacing._normalize_lines(  # noqa: SLF001
        lines,
        baseline={'nodeSpacing': 36.0, 'rankSpacing': 44.0, 'padding': 8.0},
    )
    assert changed is True
    assert updated_blocks == 1
    assert normalized[0] == lines[0]
    assert '"nodeSpacing": 36' in normalized[2]
