"""Skill-discovery quality-signal helpers.

Responsibility: Read repo-local test summary and coverage inputs for skill discovery quality signals.
Usage: Call from local-first discovery flows to build gate and coverage signal payloads.
Boundary: Repo-local report parsing only; no ranking, scheduling, or adapter side effects.
"""

# ============================================================================
# Imports
# ============================================================================

import json
from pathlib import Path
from typing import Dict
from typing import List
from typing import Optional
from typing import Tuple
from xml.etree import ElementTree as ET

from di_effect_tooling.workflow.telemetry import parse_float

# ============================================================================
# Exports
# ============================================================================

__all__ = ['collect_quality_signals', 'extract_coverage_hotspots']

# ============================================================================
# Public API
# ============================================================================


def collect_quality_signals(
    *,
    tests_summary_path: Path,
    coverage_xml_path: Path,
    target_coverage: float,
    coverage_signal_floor: float,
) -> Dict[str, object]:
    """Collect gate and coverage signals from test reports.

    Args:
        tests_summary_path (Path): Test summary path.
        coverage_xml_path (Path): Coverage XML path.
        target_coverage (float): Coverage target ratio.
        coverage_signal_floor (float): Minimum ratio before reporting coverage hotspots.

    Returns:
        Dict[str, object]: Quality signal payload.
    """
    status = 'missing'
    gate_failures = 0
    failed_tests = 0
    if tests_summary_path.exists():
        summary = _load_json(tests_summary_path)
        status = str(summary.get('status') or 'unknown')
        exit_code_raw = summary.get('exit_code')
        exit_code = int(exit_code_raw) if isinstance(exit_code_raw, (int, float, str)) else 0
        outcomes = summary.get('outcomes')
        if isinstance(outcomes, dict):
            failed_tests = int(outcomes.get('failed') or 0) + int(outcomes.get('error') or 0)
        if exit_code != 0 or failed_tests > 0:
            gate_failures = 1
    coverage_ratio = None
    coverage_gap = 0.0
    hotspots: List[Dict[str, object]] = []
    if coverage_xml_path.exists():
        coverage_ratio, hotspots = extract_coverage_hotspots(coverage_xml_path)
        if (
            coverage_ratio is not None
            and coverage_ratio >= coverage_signal_floor
            and coverage_ratio < target_coverage
        ):
            coverage_gap = round(target_coverage - coverage_ratio, 6)
        elif coverage_ratio is not None and coverage_ratio < coverage_signal_floor:
            hotspots = []
    return {
        'status': status,
        'gate_failures': gate_failures,
        'failed_tests': failed_tests,
        'coverage_ratio': coverage_ratio,
        'target_coverage': target_coverage,
        'coverage_signal_floor': coverage_signal_floor,
        'coverage_gap': coverage_gap,
        'hotspots': hotspots,
    }


def extract_coverage_hotspots(path: Path) -> Tuple[Optional[float], List[Dict[str, object]]]:
    """Extract total coverage and top missed-line hotspots from coverage XML.

    Args:
        path (Path): Coverage XML path.

    Returns:
        Tuple[Optional[float], List[Dict[str, object]]]: Coverage ratio and hotspots.
    """
    try:
        root = ET.fromstring(path.read_text(encoding='utf-8'))  # noqa: S314
    except ET.ParseError:
        return None, []
    ratio = parse_float(root.attrib.get('line-rate'))
    misses_by_file: Dict[str, int] = {}
    for class_node in root.findall('.//class'):
        filename = str(class_node.attrib.get('filename') or '').strip()
        if not filename:
            continue
        missed = 0
        for line_node in class_node.findall('./lines/line'):
            if int(line_node.attrib.get('hits') or 0) == 0:
                missed += 1
        if missed > 0:
            misses_by_file[filename] = misses_by_file.get(filename, 0) + missed
    hotspots = [
        {'file': file_path, 'missed_lines': missed}
        for file_path, missed in sorted(
            misses_by_file.items(),
            key=lambda item: (-item[1], item[0]),
        )[:8]
    ]
    return ratio, hotspots


# ============================================================================
# Private Helpers
# ============================================================================


def _load_json(path: Path) -> Dict[str, object]:
    """Load one JSON file, returning an empty mapping on parse errors.

    Args:
        path (Path): JSON file path.

    Returns:
        Dict[str, object]: Loaded payload.
    """
    try:
        payload = json.loads(path.read_text(encoding='utf-8'))
    except ValueError:
        return {}
    if isinstance(payload, dict):
        return payload
    return {}
