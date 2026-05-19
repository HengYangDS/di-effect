"""SVG layout quality scoring for Mermaid renderer selection."""

# ============================================================================
# Imports
# ============================================================================

import re
import shutil
import xml.etree.ElementTree as StdlibElementTree
from collections.abc import Callable
from itertools import pairwise
from pathlib import Path

from di_effect_stdlib.io.text import read_text
from di_effect_tooling.runtime.shape import float_value
from di_effect_tooling.runtime.shape import int_value

# ============================================================================
# Types and Constants
# ============================================================================

try:
    from defusedxml.common import DefusedXmlException as _ImportedDefusedXmlError
    from defusedxml.ElementTree import fromstring as _safe_fromstring
except ModuleNotFoundError:  # pragma: no cover - exercised in minimal tool environments
    _safe_fromstring = None
    _DEFUSED_XML_ERROR = ValueError
else:
    _DEFUSED_XML_ERROR = _ImportedDefusedXmlError
_SafeFromString = Callable[[str], StdlibElementTree.Element] | None
_SAFE_FROMSTRING: _SafeFromString = _safe_fromstring
_XML_PARSE_EXCEPTIONS: tuple[type[BaseException], ...] = (
    _DEFUSED_XML_ERROR,
    StdlibElementTree.ParseError,
    OSError,
    SyntaxError,
    ValueError,
)
_NUMBER_RE = re.compile(r'-?\d+(?:\.\d+)?')
_TRANSLATE_RE = re.compile(r'translate\(\s*([-\d.]+)(?:[,\s]+([-\d.]+))?\s*\)')
_ATTR_RE = re.compile(r'([A-Za-z_:][-A-Za-z0-9_:.]*)\s*=\s*"([^"]*)"')
_SVG_RE = re.compile(r'<svg\b(?P<attrs>[^>]*)>', re.DOTALL)
_GROUP_RE = re.compile(
    r'<g\b(?P<attrs>[^>]*)>(?P<body>.*?)</g>',
    re.DOTALL,
)
_RECT_RE = re.compile(r'<rect\b(?P<attrs>[^>]*)/?>', re.DOTALL)
_PATH_RE = re.compile(r'<path\b(?P<attrs>[^>]*)/?>', re.DOTALL)
_RENDERER_TIE_PREFERENCE = {'elk': 2, 'dagre': 1}
_MIN_ASPECT_RATIO = 0.8
_MAX_ASPECT_RATIO = 6.0
_VIEWBOX_FIELD_COUNT = 4
_MIN_POLYLINE_POINTS = 2
_FLOAT_TOLERANCE = 1e-9

# ============================================================================
# Public API
# ============================================================================


def select_renderer(*, dagre_score: float, elk_score: float) -> tuple[str, bool]:
    """Select renderer by score with deterministic ELK tie preference."""
    if dagre_score > elk_score:
        return 'dagre', False
    if elk_score > dagre_score:
        return 'elk', False
    return 'elk', True


def select_renderer_by_quality(
    *,
    dagre_metrics: dict[str, object],
    elk_metrics: dict[str, object],
) -> tuple[str, bool]:
    """Select renderer using geometry-first quality before score tie-breaks."""
    dagre_key = _renderer_quality_key('dagre', dagre_metrics)
    elk_key = _renderer_quality_key('elk', elk_metrics)
    if dagre_key > elk_key:
        return 'dagre', False
    if elk_key > dagre_key:
        return 'elk', False
    renderer, _ = select_renderer(
        dagre_score=float_value(dagre_metrics.get('score')),
        elk_score=float_value(elk_metrics.get('score')),
    )
    return renderer, True


def score_svg_layout(path: Path) -> dict[str, object]:
    """Score a rendered Mermaid SVG by layout geometry heuristics."""
    raw = read_text(path, encoding='utf-8')
    if _SAFE_FROMSTRING is None:
        return _score_svg_text(raw)
    try:
        root = _SAFE_FROMSTRING(raw)
    except _XML_PARSE_EXCEPTIONS:
        return _empty_metrics()
    return _score_svg_geometry(
        canvas_size=_parse_canvas_size(root),
        rects=_extract_node_rects(root),
        polylines=_extract_edge_polylines(root),
    )


def aspect_ratio_penalty(aspect_ratio: float) -> float:
    """Return aspect-ratio penalty that tolerates standard wide flowcharts."""
    if aspect_ratio < _MIN_ASPECT_RATIO:
        return (_MIN_ASPECT_RATIO - aspect_ratio) * 20.0
    if aspect_ratio > _MAX_ASPECT_RATIO:
        return (aspect_ratio - _MAX_ASPECT_RATIO) * _MAX_ASPECT_RATIO
    return 0.0


def evaluate_renderer_quality(
    compare_output_root: Path,
    *,
    include_names: set[str] | None = None,
) -> dict[str, object]:
    """Evaluate dagre/elk SVG quality and copy selected best artifacts."""
    dagre_dir = compare_output_root / 'dagre'
    elk_dir = compare_output_root / 'elk'
    best_dir = compare_output_root / 'best'
    shutil.rmtree(best_dir, ignore_errors=True)
    best_dir.mkdir(parents=True, exist_ok=True)
    dagre_files = (
        {path.name: path for path in dagre_dir.glob('*.svg')} if dagre_dir.is_dir() else {}
    )
    elk_files = {path.name: path for path in elk_dir.glob('*.svg')} if elk_dir.is_dir() else {}
    names = sorted(set(dagre_files) & set(elk_files))
    if include_names is not None:
        names = [name for name in names if name in include_names]
    files: dict[str, dict[str, object]] = {}
    counts = {'dagre': 0, 'elk': 0}
    dagre_scores: list[float] = []
    elk_scores: list[float] = []
    for name in names:
        dagre_metrics = score_svg_layout(dagre_files[name])
        elk_metrics = score_svg_layout(elk_files[name])
        dagre_scores.append(float_value(dagre_metrics.get('score')))
        elk_scores.append(float_value(elk_metrics.get('score')))
        selected, tie_break = select_renderer_by_quality(
            dagre_metrics=dagre_metrics,
            elk_metrics=elk_metrics,
        )
        counts[selected] += 1
        shutil.copy2(dagre_files[name] if selected == 'dagre' else elk_files[name], best_dir / name)
        files[name] = {
            'selected_renderer': selected,
            'tie_break_applied': tie_break,
            'dagre': dagre_metrics,
            'elk': elk_metrics,
        }
    avg_dagre = sum(dagre_scores) / len(dagre_scores) if dagre_scores else 0.0
    avg_elk = sum(elk_scores) / len(elk_scores) if elk_scores else 0.0
    preferred, _ = select_renderer(dagre_score=avg_dagre, elk_score=avg_elk)
    return {
        'summary': {
            'files_compared': len(names),
            'selected_counts': counts,
            'average_score': {'dagre': round(avg_dagre, 3), 'elk': round(avg_elk, 3)},
            'preferred_renderer': preferred,
            'best_output_dir': str(best_dir),
        },
        'files': files,
    }


# ============================================================================
# Private Helpers
# ============================================================================


def _empty_metrics() -> dict[str, object]:
    return {
        'score': 0.0,
        'nodes': 0,
        'overlaps': 0,
        'crossings': 0,
        'edge_node_hits': 0,
        'coverage': 0.0,
        'aspect_ratio': 0.0,
    }


def _score_svg_text(raw: str) -> dict[str, object]:
    return _score_svg_geometry(
        canvas_size=_parse_canvas_size_attrs(_svg_attrs(raw)),
        rects=_extract_node_rects_from_text(raw),
        polylines=_extract_edge_polylines_from_text(raw),
    )


def _score_svg_geometry(
    *,
    canvas_size: tuple[float, float],
    rects: list[tuple[float, float, float, float]],
    polylines: list[list[tuple[float, float]]],
) -> dict[str, object]:
    canvas_w, canvas_h = canvas_size
    segments = [
        (points[0], points[-1]) for points in polylines if len(points) >= _MIN_POLYLINE_POINTS
    ]
    overlaps = _count_rect_overlaps(rects)
    crossings = _count_segment_crossings(segments)
    edge_node_hits = _count_edge_node_intersections(polylines, rects)
    if canvas_w <= 0.0 or canvas_h <= 0.0:
        canvas_w, canvas_h = 1.0, 1.0
    if rects:
        min_x = min(item[0] for item in rects)
        min_y = min(item[1] for item in rects)
        max_x = max(item[0] + item[2] for item in rects)
        max_y = max(item[1] + item[3] for item in rects)
        bbox_area = max(0.0, max_x - min_x) * max(0.0, max_y - min_y)
    else:
        bbox_area = 0.0
    coverage = bbox_area / max(1.0, canvas_w * canvas_h)
    aspect_ratio = canvas_w / max(canvas_h, 1.0)
    crossing_penalty = float(crossings) / float(max(len(segments), 1)) * 35.0 if segments else 0.0
    score = 100.0
    score -= float(overlaps) * 12.0
    score -= float(edge_node_hits) * 9.0
    score -= crossing_penalty
    score -= min(18.0, abs(coverage - 0.45) * 30.0)
    score -= aspect_ratio_penalty(aspect_ratio)
    score = max(0.0, min(100.0, score))
    return {
        'score': round(score, 3),
        'nodes': len(rects),
        'overlaps': overlaps,
        'crossings': crossings,
        'edge_node_hits': edge_node_hits,
        'coverage': round(coverage, 4),
        'aspect_ratio': round(aspect_ratio, 4),
    }


def _parse_canvas_size(root: StdlibElementTree.Element) -> tuple[float, float]:
    return _parse_canvas_size_attrs(root.attrib)


def _parse_canvas_size_attrs(attrs: dict[str, str]) -> tuple[float, float]:
    values = [_to_float(item) for item in attrs.get('viewBox', '').split()]
    if len(values) == _VIEWBOX_FIELD_COUNT and values[2] and values[3]:
        return max(1.0, values[2]), max(1.0, values[3])
    return max(1.0, _to_float(attrs.get('width', '0'))), max(
        1.0, _to_float(attrs.get('height', '0'))
    )


def _extract_node_rects(root: StdlibElementTree.Element) -> list[tuple[float, float, float, float]]:
    rects: list[tuple[float, float, float, float]] = []
    for group in root.iter():
        if not str(group.tag).endswith('g') or 'node' not in group.attrib.get('class', '').split():
            continue
        tx, ty = _parse_translate(group.attrib.get('transform', ''))
        rect = next((item for item in group if str(item.tag).endswith('rect')), None)
        if rect is None:
            continue
        x = tx + _to_float(rect.attrib.get('x', '0'))
        y = ty + _to_float(rect.attrib.get('y', '0'))
        w = _to_float(rect.attrib.get('width', '0'))
        h = _to_float(rect.attrib.get('height', '0'))
        if w > 0 and h > 0:
            rects.append((x, y, w, h))
    return rects


def _extract_edge_polylines(root: StdlibElementTree.Element) -> list[list[tuple[float, float]]]:
    polylines: list[list[tuple[float, float]]] = []
    for path in _iter_edge_path_elements(root):
        points = _path_to_points(path.attrib.get('d', ''))
        if len(points) >= _MIN_POLYLINE_POINTS:
            polylines.append(points)
    return polylines


def _svg_attrs(raw: str) -> dict[str, str]:
    match = _SVG_RE.search(raw)
    return {} if match is None else _attrs_from_text(match.group('attrs'))


def _extract_node_rects_from_text(raw: str) -> list[tuple[float, float, float, float]]:
    rects: list[tuple[float, float, float, float]] = []
    for group in _GROUP_RE.finditer(raw):
        group_attrs = _attrs_from_text(group.group('attrs'))
        if 'node' not in group_attrs.get('class', '').split():
            continue
        rect_match = _RECT_RE.search(group.group('body'))
        if rect_match is None:
            continue
        tx, ty = _parse_translate(group_attrs.get('transform', ''))
        rect_attrs = _attrs_from_text(rect_match.group('attrs'))
        x = tx + _to_float(rect_attrs.get('x', '0'))
        y = ty + _to_float(rect_attrs.get('y', '0'))
        w = _to_float(rect_attrs.get('width', '0'))
        h = _to_float(rect_attrs.get('height', '0'))
        if w > 0 and h > 0:
            rects.append((x, y, w, h))
    return rects


def _extract_edge_polylines_from_text(raw: str) -> list[list[tuple[float, float]]]:
    polylines: list[list[tuple[float, float]]] = []
    for match in _PATH_RE.finditer(raw):
        attrs = _attrs_from_text(match.group('attrs'))
        classes = attrs.get('class', '')
        if (
            classes
            and 'flowchart-link' not in classes.split()
            and attrs.get('data-edge') != 'true'
            and attrs.get('data-et') != 'edge'
        ):
            continue
        points = _path_to_points(attrs.get('d', ''))
        if len(points) >= _MIN_POLYLINE_POINTS:
            polylines.append(points)
    return polylines


def _attrs_from_text(raw: str) -> dict[str, str]:
    return {match.group(1): match.group(2) for match in _ATTR_RE.finditer(raw)}


def _iter_edge_path_elements(
    root: StdlibElementTree.Element,
) -> list[StdlibElementTree.Element]:
    elements: list[StdlibElementTree.Element] = []
    for path in root.iter():
        if not str(path.tag).endswith('path'):
            continue
        classes = path.attrib.get('class', '')
        if (
            classes
            and 'flowchart-link' not in classes.split()
            and path.attrib.get('data-edge') != 'true'
            and path.attrib.get('data-et') != 'edge'
        ):
            continue
        elements.append(path)
    return elements


def _path_to_points(d_attr: str) -> list[tuple[float, float]]:
    values = [_to_float(item) for item in _NUMBER_RE.findall(d_attr)]
    points: list[tuple[float, float]] = []
    for index in range(0, len(values) - 1, 2):
        point = (values[index], values[index + 1])
        if points and points[-1] == point:
            continue
        points.append(point)
    return points


def _parse_translate(transform: str) -> tuple[float, float]:
    match = _TRANSLATE_RE.search(transform)
    return (
        (0.0, 0.0) if not match else (_to_float(match.group(1)), _to_float(match.group(2) or '0'))
    )


def _to_float(raw: str) -> float:
    numbers = _NUMBER_RE.findall(str(raw or ''))
    if not numbers:
        return 0.0
    try:
        return float(numbers[0])
    except ValueError:
        return 0.0


def _count_rect_overlaps(rects: list[tuple[float, float, float, float]]) -> int:
    overlaps = 0
    for idx, (ax0, ay0, aw, ah) in enumerate(rects):
        ax1, ay1 = ax0 + aw, ay0 + ah
        for bx0, by0, bw, bh in rects[idx + 1 :]:
            bx1, by1 = bx0 + bw, by0 + bh
            if min(ax1, bx1) > max(ax0, bx0) and min(ay1, by1) > max(ay0, by0):
                overlaps += 1
    return overlaps


def _count_segment_crossings(
    segments: list[tuple[tuple[float, float], tuple[float, float]]],
) -> int:
    return sum(
        1
        for idx, seg_a in enumerate(segments)
        for seg_b in segments[idx + 1 :]
        if _segments_intersect(seg_a, seg_b)
    )


def _count_edge_node_intersections(
    polylines: list[list[tuple[float, float]]], rects: list[tuple[float, float, float, float]]
) -> int:
    hits = 0
    for points in polylines:
        if len(points) < _MIN_POLYLINE_POINTS:
            continue
        source_idx = _nearest_rect_index(points[0], rects)
        target_idx = _nearest_rect_index(points[-1], rects)
        for rect_index, rect in enumerate(rects):
            if rect_index in (source_idx, target_idx):
                continue
            if _point_in_rect(points[0], rect) or _point_in_rect(points[-1], rect):
                continue
            if _polyline_intersects_rect(points, rect):
                hits += 1
    return hits


def _point_in_rect(point: tuple[float, float], rect: tuple[float, float, float, float]) -> bool:
    x, y = point
    rx, ry, rw, rh = rect
    return rx <= x <= rx + rw and ry <= y <= ry + rh


def _nearest_rect_index(
    point: tuple[float, float], rects: list[tuple[float, float, float, float]]
) -> int | None:
    best_index: int | None = None
    best_distance = 0.0
    for index, (rx, ry, rw, rh) in enumerate(rects):
        distance = (point[0] - (rx + rw / 2.0)) ** 2 + (point[1] - (ry + rh / 2.0)) ** 2
        if best_index is None or distance < best_distance:
            best_index = index
            best_distance = distance
    return best_index


def _segment_intersects_rect(
    segment: tuple[tuple[float, float], tuple[float, float]],
    rect: tuple[float, float, float, float],
) -> bool:
    rx, ry, rw, rh = rect
    corners = [(rx, ry), (rx + rw, ry), (rx + rw, ry + rh), (rx, ry + rh)]
    edges = [
        (corners[0], corners[1]),
        (corners[1], corners[2]),
        (corners[2], corners[3]),
        (corners[3], corners[0]),
    ]
    return any(_segments_intersect(segment, edge) for edge in edges)


def _polyline_intersects_rect(
    points: list[tuple[float, float]], rect: tuple[float, float, float, float]
) -> bool:
    for start, end in pairwise(points):
        if _point_in_rect(start, rect) and _point_in_rect(end, rect):
            continue
        if _segment_intersects_rect((start, end), rect):
            return True
    return False


def _segments_intersect(
    seg_a: tuple[tuple[float, float], tuple[float, float]],
    seg_b: tuple[tuple[float, float], tuple[float, float]],
) -> bool:
    p1, p2 = seg_a
    q1, q2 = seg_b
    if p1 in (q1, q2) or p2 in (q1, q2):
        return False
    o1 = _orientation(p1, p2, q1)
    o2 = _orientation(p1, p2, q2)
    o3 = _orientation(q1, q2, p1)
    o4 = _orientation(q1, q2, p2)
    return o1 != o2 and o3 != o4


def _orientation(a: tuple[float, float], b: tuple[float, float], c: tuple[float, float]) -> int:
    value = (b[1] - a[1]) * (c[0] - b[0]) - (b[0] - a[0]) * (c[1] - b[1])
    if abs(value) < _FLOAT_TOLERANCE:
        return 0
    return 1 if value > 0 else -1


def _renderer_quality_key(renderer: str, metrics: dict[str, object]) -> tuple[float, ...]:
    return (
        -float(int_value(metrics.get('overlaps'), default=0)),
        -float(int_value(metrics.get('edge_node_hits'), default=0)),
        -float(int_value(metrics.get('crossings'), default=0)),
        float_value(metrics.get('score')),
        float(_RENDERER_TIE_PREFERENCE.get(renderer, 0)),
    )
