"""Tests for CLI presentation helpers."""

# ============================================================================
# Imports
# ============================================================================

import di_effect_tooling.cli.reporting.presentation as presentation

# ============================================================================
# Tests
# ============================================================================


def test_render_rows_aligns_labels_and_humanizes_values() -> None:
    text = presentation.render_rows(
        [
            ('Path', 'docs/guides/reference/quick-reference.md'),
            ('Exists', True),
        ]
    )
    assert '  Path   : docs/guides/reference/quick-reference.md' in text
    assert '  Exists : yes' in text


def test_render_bullets_preserves_multiline_items() -> None:
    text = presentation.render_bullets(['first line\nsecond line'])
    assert text == '  - first line\n    second line'


def test_render_report_composes_sections() -> None:
    report = presentation.render_report(
        'Demo Report',
        [
            presentation.render_section('Summary', rows=[('Message', 'ok')]),
            presentation.render_section('Next Steps', bullets=['Ship it.']),
        ],
    )
    assert report.startswith('Demo Report\n===========')
    assert 'Summary' in report
    assert 'Message : ok' in report
    assert 'Next Steps' in report
    assert '- Ship it.' in report
