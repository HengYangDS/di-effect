"""Tests for workflow renderer-quality and SVG layout helpers."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

import di_effect_tooling.docs.automation.optimize.agentic.workflow._layout as _layout

# ============================================================================
# Tests
# ============================================================================


def test_select_renderer_prefers_elk_on_equal_score() -> None:
    selected, tie_break_applied = _layout.select_renderer(
        dagre_score=72.0,
        elk_score=72.0,
    )

    assert selected == 'elk'
    assert tie_break_applied is True


def test_select_renderer_by_quality_prefers_fewer_edge_node_hits() -> None:
    selected, tie_break_applied = _layout.select_renderer_by_quality(
        dagre_metrics={
            'score': 80.0,
            'overlaps': 0,
            'crossings': 0,
            'edge_node_hits': 1,
        },
        elk_metrics={
            'score': 79.0,
            'overlaps': 0,
            'crossings': 3,
            'edge_node_hits': 0,
        },
    )

    assert selected == 'elk'
    assert tie_break_applied is False


def test_score_svg_layout_penalizes_overlaps_and_crossings(tmp_path: Path) -> None:
    good_svg = tmp_path / 'good.svg'
    bad_svg = tmp_path / 'bad.svg'
    good_svg.write_text(
        '\n'.join(
            [
                '<svg viewBox="0 0 400 220" xmlns="http://www.w3.org/2000/svg">',
                '  <g class="node default" transform="translate(80,70)"><rect x="-30" y="-15" width="60" height="30"/></g>',
                '  <g class="node default" transform="translate(300,70)"><rect x="-30" y="-15" width="60" height="30"/></g>',
                '  <path d="M 80 70 L 300 70"/>',
                '</svg>',
            ]
        )
        + '\n',
        encoding='utf-8',
    )
    bad_svg.write_text(
        '\n'.join(
            [
                '<svg viewBox="0 0 400 220" xmlns="http://www.w3.org/2000/svg">',
                '  <g class="node default" transform="translate(100,100)"><rect x="-50" y="-20" width="120" height="60"/></g>',
                '  <g class="node default" transform="translate(120,110)"><rect x="-50" y="-20" width="120" height="60"/></g>',
                '  <path d="M 20 20 L 380 200"/>',
                '  <path d="M 20 200 L 380 20"/>',
                '</svg>',
            ]
        )
        + '\n',
        encoding='utf-8',
    )

    good = _layout.score_svg_layout(good_svg)
    bad = _layout.score_svg_layout(bad_svg)

    assert good['score'] > bad['score']
    assert bad['overlaps'] >= 1
    assert bad['crossings'] >= 1


def test_score_svg_layout_penalizes_edge_node_intersections(tmp_path: Path) -> None:
    clean_svg = tmp_path / 'clean.svg'
    blocked_svg = tmp_path / 'blocked.svg'
    clean_svg.write_text(
        '\n'.join(
            [
                '<svg viewBox="0 0 520 220" xmlns="http://www.w3.org/2000/svg">',
                '  <g class="node default" transform="translate(80,110)"><rect x="-40" y="-20" width="80" height="40"/></g>',
                '  <g class="node default" transform="translate(260,110)"><rect x="-40" y="-20" width="80" height="40"/></g>',
                '  <g class="node default" transform="translate(440,110)"><rect x="-40" y="-20" width="80" height="40"/></g>',
                '  <path class="flowchart-link" d="M 80 60 L 440 60"/>',
                '</svg>',
            ]
        )
        + '\n',
        encoding='utf-8',
    )
    blocked_svg.write_text(
        '\n'.join(
            [
                '<svg viewBox="0 0 520 220" xmlns="http://www.w3.org/2000/svg">',
                '  <g class="node default" transform="translate(80,110)"><rect x="-40" y="-20" width="80" height="40"/></g>',
                '  <g class="node default" transform="translate(260,110)"><rect x="-40" y="-20" width="80" height="40"/></g>',
                '  <g class="node default" transform="translate(440,110)"><rect x="-40" y="-20" width="80" height="40"/></g>',
                '  <path class="flowchart-link" d="M 80 110 L 440 110"/>',
                '</svg>',
            ]
        )
        + '\n',
        encoding='utf-8',
    )

    clean = _layout.score_svg_layout(clean_svg)
    blocked = _layout.score_svg_layout(blocked_svg)

    assert clean['edge_node_hits'] == 0
    assert blocked['edge_node_hits'] >= 1
    assert clean['score'] > blocked['score']


def test_score_svg_layout_uses_polyline_for_edge_node_hits(tmp_path: Path) -> None:
    curved_svg = tmp_path / 'curved.svg'
    curved_svg.write_text(
        '\n'.join(
            [
                '<svg viewBox="0 0 420 220" xmlns="http://www.w3.org/2000/svg">',
                '  <g class="node default" transform="translate(80,110)"><rect x="-40" y="-20" width="80" height="40"/></g>',
                '  <g class="node default" transform="translate(210,110)"><rect x="-40" y="-20" width="80" height="40"/></g>',
                '  <g class="node default" transform="translate(340,110)"><rect x="-40" y="-20" width="80" height="40"/></g>',
                '  <path class="flowchart-link" d="M 80 110 C 210 20 210 20 340 110"/>',
                '</svg>',
            ]
        )
        + '\n',
        encoding='utf-8',
    )

    metrics = _layout.score_svg_layout(curved_svg)

    assert metrics['edge_node_hits'] == 0


def test_aspect_ratio_penalty_only_applies_to_extremes() -> None:
    assert _layout.aspect_ratio_penalty(1.4) == 0.0
    assert _layout.aspect_ratio_penalty(0.6) > 0.0
    assert _layout.aspect_ratio_penalty(7.2) > 0.0


def test_evaluate_renderer_quality_filters_out_of_scope_artifacts(tmp_path: Path) -> None:
    compare_output_root = tmp_path / 'var/artifacts/docs/mermaid/layout-compare'
    dagre_dir = compare_output_root / 'dagre'
    elk_dir = compare_output_root / 'elk'
    dagre_dir.mkdir(parents=True, exist_ok=True)
    elk_dir.mkdir(parents=True, exist_ok=True)

    shared_keep = 'keep_01_111111111111.svg'
    shared_drop = 'drop_01_222222222222.svg'
    svg_text = (
        '<svg viewBox="0 0 300 120" xmlns="http://www.w3.org/2000/svg">'
        '<g class="node default" transform="translate(70,60)"><rect x="-30" y="-15" width="60" height="30"/></g>'
        '<g class="node default" transform="translate(230,60)"><rect x="-30" y="-15" width="60" height="30"/></g>'
        '<path d="M 70 60 L 230 60"/>'
        '</svg>\n'
    )
    for name in (shared_keep, shared_drop):
        (dagre_dir / name).write_text(svg_text, encoding='utf-8')
        (elk_dir / name).write_text(svg_text, encoding='utf-8')

    quality = _layout.evaluate_renderer_quality(
        compare_output_root,
        include_names={shared_keep},
    )

    assert quality['summary']['files_compared'] == 1
    assert list(quality['files']) == [shared_keep]
    assert (compare_output_root / 'best' / shared_keep).exists()
    assert not (compare_output_root / 'best' / shared_drop).exists()
