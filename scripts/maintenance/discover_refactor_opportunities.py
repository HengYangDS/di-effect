"""Discover and rank refactor opportunities from repo telemetry and code structure."""

# ============================================================================
# Imports
# ============================================================================

import hashlib
import json
from datetime import datetime
from datetime import timedelta
from datetime import timezone
from pathlib import Path
from types import SimpleNamespace
from typing import Dict
from typing import Iterable
from typing import List
from typing import Optional
from xml.etree import ElementTree as ET

from di_effect_stdlib.io.path_scan import iter_repo_paths_by_suffix
from di_effect_stdlib.io.text import read_text
from di_effect_stdlib.io.text import write_text
from di_effect_tooling.cli.config import CONFIG_OPTION
from di_effect_tooling.cli.config import CONFIG_SECTION_OPTION
from di_effect_tooling.cli.config import LOG_JSON_OPTION
from di_effect_tooling.cli.config import apply_cli_options
from di_effect_tooling.cli.output import emit_line
from di_effect_tooling.cli.runtime import run_app
from di_effect_tooling.cli.runtime import typer
from di_effect_tooling.repo.bootstrap import bootstrap_script
from di_effect_tooling.repo.root import repo_root

# ============================================================================
# Config
# ============================================================================

SCRIPT_ROOT = bootstrap_script(Path(__file__))

WINDOW_DAYS_DEFAULT = 14
TOP_DEFAULT = 20
TARGET_COVERAGE_DEFAULT = 0.75

OUTPUT_JSON_DEFAULT = 'var/artifacts/refactor/opportunities.json'
OUTPUT_MARKDOWN_DEFAULT = 'var/artifacts/refactor/opportunities.md'
EVENTS_PATH_DEFAULT = 'var/tools/agents/events.log'
QUALITY_TRENDS_PATH_DEFAULT = 'var/reports/quality/quality-trends.jsonl'
COVERAGE_XML_PATH_DEFAULT = 'var/reports/tests/coverage.xml'
CROSS_PLATFORM_REPORT_PATH_DEFAULT = 'var/reports/compliance/cross-platform-compat.json'

SOFT_LOC_BY_PREFIX = {
    'packages/': 500,
    'scripts/': 800,
    'tests/': 800,
    'examples/': 800,
    'tools/': 800,
}
HARD_LOC_BY_PREFIX = {
    'packages/': 750,
    'scripts/': 1200,
    'tests/': 1200,
    'examples/': 1200,
    'tools/': 1200,
}

DOMAIN_RULES = [
    (('packages/',), 'core-architecture'),
    (('scripts/', 'tests/'), 'quality-gates'),
    (('docs/', 'rules/'), 'docs-governance'),
    (('tools/mcp/',), 'mcp-profile'),
    (('skills/',), 'skills-platform'),
    (('examples/',), 'feature-delivery'),
]

# ============================================================================
# CLI
# ============================================================================

app = typer.Typer(help='Discover and rank refactor opportunities.', add_completion=False)


@app.command()
def run(  # noqa: PLR0913
    ctx: typer.Context,
    output_json: str = typer.Option(
        OUTPUT_JSON_DEFAULT,
        '--output-json',
        help='Output path for machine-readable report.',
    ),
    output_markdown: str = typer.Option(
        OUTPUT_MARKDOWN_DEFAULT,
        '--output-markdown',
        help='Output path for markdown report.',
    ),
    events_path: str = typer.Option(
        EVENTS_PATH_DEFAULT,
        '--events-path',
        help='DECP-2 event log path (JSONL).',
    ),
    quality_trends_path: str = typer.Option(
        QUALITY_TRENDS_PATH_DEFAULT,
        '--quality-trends-path',
        help='Quality trends JSONL path.',
    ),
    coverage_xml_path: str = typer.Option(
        COVERAGE_XML_PATH_DEFAULT,
        '--coverage-xml-path',
        help='Coverage XML path.',
    ),
    cross_platform_report_path: str = typer.Option(
        CROSS_PLATFORM_REPORT_PATH_DEFAULT,
        '--cross-platform-report-path',
        help='Cross-platform compatibility report JSON path.',
    ),
    previous_report_path: Optional[str] = typer.Option(
        None,
        '--previous-report-path',
        help='Optional previous report path override for trend detection.',
    ),
    window_days: int = typer.Option(
        WINDOW_DAYS_DEFAULT,
        '--window-days',
        help='Telemetry window in days.',
    ),
    top: int = typer.Option(
        TOP_DEFAULT,
        '--top',
        help='Maximum number of opportunities to keep.',
    ),
    target_coverage: float = typer.Option(
        TARGET_COVERAGE_DEFAULT,
        '--target-coverage',
        help='Coverage threshold as ratio (0-1).',
    ),
    config_path: Optional[str] = CONFIG_OPTION,
    config_section: Optional[str] = CONFIG_SECTION_OPTION,
    log_json: bool = LOG_JSON_OPTION,
) -> int:
    """Run refactor opportunity discovery."""
    args = SimpleNamespace(
        output_json=output_json,
        output_markdown=output_markdown,
        events_path=events_path,
        quality_trends_path=quality_trends_path,
        coverage_xml_path=coverage_xml_path,
        cross_platform_report_path=cross_platform_report_path,
        previous_report_path=previous_report_path,
        window_days=window_days,
        top=top,
        target_coverage=target_coverage,
    )
    apply_cli_options(
        ctx,
        args,
        config_path=config_path,
        config_section=config_section,
        log_json=log_json,
        script_path=Path(__file__),
    )
    if args.window_days < 1:
        raise typer.BadParameter('window-days must be >= 1')
    if args.top < 1:
        raise typer.BadParameter('top must be >= 1')
    if args.target_coverage <= 0.0 or args.target_coverage > 1.0:
        raise typer.BadParameter('target-coverage must be between 0 and 1')

    root = repo_root()
    output_json_path = root / args.output_json
    output_markdown_path = root / args.output_markdown
    previous = root / args.previous_report_path if args.previous_report_path else output_json_path
    payload = _build_report(
        root=root,
        events_path=root / args.events_path,
        quality_trends_path=root / args.quality_trends_path,
        coverage_xml_path=root / args.coverage_xml_path,
        cross_platform_report_path=root / args.cross_platform_report_path,
        previous_report_path=previous,
        window_days=args.window_days,
        top=args.top,
        target_coverage=args.target_coverage,
    )
    _write_reports(
        payload, output_json_path=output_json_path, output_markdown_path=output_markdown_path
    )
    emit_line(
        'Refactor opportunities: {0} item(s), output={1}'.format(
            len(payload.get('opportunities', [])),
            output_json_path,
        )
    )
    return 0


# ============================================================================
# Helpers
# ============================================================================


def _build_report(  # noqa: PLR0913
    *,
    root: Path,
    events_path: Path,
    quality_trends_path: Path,
    coverage_xml_path: Path,
    cross_platform_report_path: Path,
    previous_report_path: Path,
    window_days: int,
    top: int,
    target_coverage: float,
) -> Dict[str, object]:
    """Build report payload."""
    cutoff = datetime.now(timezone.utc) - timedelta(days=window_days)
    catalog: Dict[str, Dict[str, object]] = {}

    size_signals = _collect_module_size_signals(root)
    churn_signals = _collect_churn_signals(events_path, cutoff=cutoff)
    coverage_signals = _collect_coverage_signals(coverage_xml_path, target=target_coverage)
    quality_signal = _collect_quality_signal(quality_trends_path, cutoff=cutoff)
    cross_platform_signals = _collect_cross_platform_signals(cross_platform_report_path)

    _merge_signals(catalog, size_signals)
    _merge_signals(catalog, churn_signals)
    _merge_signals(catalog, coverage_signals)
    if quality_signal is not None:
        _merge_signals(catalog, [quality_signal])
    _merge_signals(catalog, cross_platform_signals)

    opportunities = _finalize_opportunities(catalog)
    previous = _load_json(previous_report_path)
    _apply_trends(opportunities, previous)
    opportunities = opportunities[:top]
    metrics = _build_metrics(opportunities, catalog)
    return {
        'generated_at': _utc_now(),
        'window_days': window_days,
        'inputs': {
            'root': str(root),
            'events_path': str(events_path),
            'quality_trends_path': str(quality_trends_path),
            'coverage_xml_path': str(coverage_xml_path),
            'cross_platform_report_path': str(cross_platform_report_path),
        },
        'metrics': metrics,
        'opportunities': opportunities,
    }


def _collect_module_size_signals(root: Path) -> List[Dict[str, object]]:
    """Collect module size based refactor signals."""
    signals: List[Dict[str, object]] = []
    for path in iter_repo_paths_by_suffix(root, suffixes=('.py',)):
        rel = path.as_posix()
        if rel.startswith('var/'):
            continue
        soft = _threshold_for_path(rel, SOFT_LOC_BY_PREFIX)
        hard = _threshold_for_path(rel, HARD_LOC_BY_PREFIX)
        if soft is None or hard is None:
            continue
        loc = _count_lines(root / rel)
        if loc <= soft:
            continue
        score = min(45, 8 + int((loc - soft) / 20))
        destructive = loc > hard
        signals.append(
            {
                'key': rel,
                'path': rel,
                'domain': _classify_domain(rel),
                'signal': 'module_size',
                'score': score,
                'destructive_candidate': destructive,
                'details': {'loc': loc, 'soft_limit': soft, 'hard_limit': hard},
                'action': ('split-module-destructive-candidate' if destructive else 'split-module'),
            }
        )
    return signals


def _collect_churn_signals(events_path: Path, *, cutoff: datetime) -> List[Dict[str, object]]:
    """Collect file churn signals from DECP-2 events."""
    rows = _load_jsonl(events_path)
    counts: Dict[str, int] = {}
    for row in rows:
        when = _parse_ts(str(row.get('ts') or ''))
        if when is None or when < cutoff:
            continue
        for path in _iter_event_files(row):
            counts[path] = counts.get(path, 0) + 1
    signals: List[Dict[str, object]] = []
    for path, hits in counts.items():
        if hits < 4:
            continue
        score = min(35, 6 + (hits - 3) * 3)
        signals.append(
            {
                'key': path,
                'path': path,
                'domain': _classify_domain(path),
                'signal': 'event_churn',
                'score': score,
                'destructive_candidate': hits >= 10,
                'details': {'hits': hits},
                'action': 'stabilize-boundary',
            }
        )
    return signals


def _collect_coverage_signals(coverage_xml_path: Path, *, target: float) -> List[Dict[str, object]]:
    """Collect low-coverage hotspots from coverage.xml."""
    if not coverage_xml_path.exists():
        return []
    try:
        tree = ET.parse(str(coverage_xml_path))
    except ET.ParseError:
        return []
    root = tree.getroot()
    signals: List[Dict[str, object]] = []
    for node in root.findall('.//class'):
        filename = str(node.attrib.get('filename') or '').replace('\\', '/')
        if not filename or filename.startswith('var/'):
            continue
        rate = _safe_float(node.attrib.get('line-rate'), default=1.0)
        if rate >= target:
            continue
        lines_valid = _safe_int(node.attrib.get('lines-valid'), default=0)
        if lines_valid < 20:
            continue
        gap = max(0.0, target - rate)
        score = min(30, max(6, int(gap * 100 * 0.6)))
        signals.append(
            {
                'key': filename,
                'path': filename,
                'domain': _classify_domain(filename),
                'signal': 'coverage_hotspot',
                'score': score,
                'destructive_candidate': False,
                'details': {'line_rate': round(rate, 4), 'lines_valid': lines_valid},
                'action': 'increase-testability',
            }
        )
    return signals


def _collect_quality_signal(
    quality_trends_path: Path, *, cutoff: datetime
) -> Optional[Dict[str, object]]:
    """Collect aggregate quality gate failure signal."""
    rows = _load_jsonl(quality_trends_path)
    failures = 0
    check_failures: Dict[str, int] = {}
    for row in rows:
        when = _parse_ts(str(row.get('timestamp') or row.get('generated_at') or ''))
        if when is None or when < cutoff:
            continue
        checks = row.get('checks')
        if not isinstance(checks, dict):
            continue
        for name, payload in checks.items():
            if not isinstance(payload, dict):
                continue
            if bool(payload.get('ok', True)):
                continue
            failures += 1
            key = str(name)
            check_failures[key] = check_failures.get(key, 0) + 1
    if failures < 2:
        return None
    top_checks = sorted(check_failures.items(), key=lambda item: (-item[1], item[0]))[:5]
    score = min(30, 5 + failures * 2)
    return {
        'key': '__domain__/quality-gates',
        'path': None,
        'domain': 'quality-gates',
        'signal': 'quality_gate_failures',
        'score': score,
        'destructive_candidate': False,
        'details': {
            'window_failures': failures,
            'top_failed_checks': [{'name': name, 'count': count} for name, count in top_checks],
        },
        'action': 'quality-hardening-refactor',
    }


def _collect_cross_platform_signals(report_path: Path) -> List[Dict[str, object]]:
    """Collect cross-platform regression signals from checker report."""
    payload = _load_json(report_path)
    if bool(payload.get('ok', True)):
        return []
    issues = payload.get('issues')
    if not isinstance(issues, list):
        return []

    issues_by_path: Dict[str, List[str]] = {}
    unscoped: List[str] = []
    for entry in issues:
        if not isinstance(entry, str):
            continue
        issue = entry.strip()
        if not issue:
            continue
        path = _extract_issue_path(issue)
        if path is None:
            unscoped.append(issue)
            continue
        bucket = issues_by_path.setdefault(path, [])
        bucket.append(issue)

    signals: List[Dict[str, object]] = []
    for path in sorted(issues_by_path):
        path_issues = issues_by_path[path]
        count = len(path_issues)
        signals.append(
            {
                'key': path,
                'path': path,
                'domain': _classify_domain(path),
                'signal': 'cross_platform_regression',
                'score': min(24, 6 + count * 3),
                'destructive_candidate': False,
                'details': {'issue_count': count, 'sample': path_issues[:3]},
                'action': 'cross-platform-hardening',
            }
        )

    if unscoped:
        count = len(unscoped)
        signals.append(
            {
                'key': '__domain__/quality-gates/cross-platform',
                'path': None,
                'domain': 'quality-gates',
                'signal': 'cross_platform_regression',
                'score': min(20, 5 + count * 2),
                'destructive_candidate': False,
                'details': {'issue_count': count, 'sample': unscoped[:3]},
                'action': 'cross-platform-hardening',
            }
        )
    return signals


def _merge_signals(
    catalog: Dict[str, Dict[str, object]], signals: Iterable[Dict[str, object]]
) -> None:
    """Merge normalized signal rows into an opportunity catalog."""
    for signal in signals:
        key = str(signal.get('key') or '')
        if not key:
            continue
        bucket = catalog.get(key)
        if bucket is None:
            bucket = {
                'key': key,
                'path': signal.get('path'),
                'domain': signal.get('domain') or 'feature-delivery',
                'score': 0,
                'signals': [],
                'details': {},
                'destructive_candidate': False,
                'actions': [],
            }
            catalog[key] = bucket
        bucket['score'] = int(bucket.get('score') or 0) + int(signal.get('score') or 0)
        signal_name = str(signal.get('signal') or 'unknown')
        signals_list = bucket['signals']
        if isinstance(signals_list, list) and signal_name not in signals_list:
            signals_list.append(signal_name)
        details = bucket['details']
        if isinstance(details, dict):
            details[signal_name] = signal.get('details', {})
        if bool(signal.get('destructive_candidate', False)):
            bucket['destructive_candidate'] = True
        action = str(signal.get('action') or '')
        actions = bucket['actions']
        if isinstance(actions, list) and action and action not in actions:
            actions.append(action)


def _finalize_opportunities(catalog: Dict[str, Dict[str, object]]) -> List[Dict[str, object]]:
    """Finalize opportunities sorted by descending score."""
    rows: List[Dict[str, object]] = []
    for bucket in catalog.values():
        score = int(bucket.get('score') or 0)
        if score < 8:
            continue
        path = bucket.get('path')
        domain = str(bucket.get('domain') or 'feature-delivery')
        destructive = bool(bucket.get('destructive_candidate', False))
        actions = bucket.get('actions') if isinstance(bucket.get('actions'), list) else []
        primary_action = str(actions[0]) if actions else 'refactor'
        risk_budget = 'high' if destructive else ('medium' if score >= 25 else 'low')
        priority = _priority_from_score(score=score, destructive=destructive)
        summary = _build_summary(
            path=path, domain=domain, score=score, primary_action=primary_action
        )
        files = [str(path)] if isinstance(path, str) and path else []
        opp_id = hashlib.sha1(str(bucket.get('key')).encode('utf-8')).hexdigest()[:12]
        rows.append(
            {
                'id': opp_id,
                'key': bucket.get('key'),
                'path': path,
                'domain': domain,
                'score': score,
                'priority': priority,
                'signals': list(bucket.get('signals') or []),
                'details': bucket.get('details') or {},
                'destructive_candidate': destructive,
                'risk_budget': risk_budget,
                'recommended_lane': (
                    'destructive-refactor-lane' if destructive else 'standard-agentic-workflow'
                ),
                'action': primary_action,
                'summary': summary,
                'files': files,
                'goal': _goal_for_opportunity(path=path, domain=domain, action=primary_action),
                'acceptance': _acceptance_for_opportunity(destructive=destructive, path=path),
                'trend': 'new',
            }
        )
    rows.sort(key=lambda item: (-int(item.get('score') or 0), str(item.get('key') or '')))
    return rows


def _apply_trends(
    opportunities: List[Dict[str, object]], previous_payload: Dict[str, object]
) -> None:
    """Apply trend labels by comparing with previous report."""
    previous = previous_payload.get('opportunities', [])
    if not isinstance(previous, list):
        previous = []
    previous_scores: Dict[str, int] = {}
    for item in previous:
        if not isinstance(item, dict):
            continue
        key = str(item.get('key') or '')
        if not key:
            continue
        previous_scores[key] = int(item.get('score') or 0)
    for item in opportunities:
        key = str(item.get('key') or '')
        current = int(item.get('score') or 0)
        old = previous_scores.get(key)
        if old is None:
            item['trend'] = 'new'
            continue
        if current > old:
            item['trend'] = 'up'
            continue
        if current < old:
            item['trend'] = 'down'
            continue
        item['trend'] = 'flat'


def _build_metrics(
    opportunities: List[Dict[str, object]],
    catalog: Dict[str, Dict[str, object]],
) -> Dict[str, object]:
    """Build report metrics."""
    destructive = [item for item in opportunities if bool(item.get('destructive_candidate'))]
    avg_score = None
    if opportunities:
        avg_score = round(
            sum(float(item.get('score') or 0) for item in opportunities)
            / float(len(opportunities)),
            3,
        )
    return {
        'catalog_size': len(catalog),
        'opportunities_total': len(opportunities),
        'destructive_candidates': len(destructive),
        'avg_score': avg_score,
    }


def _write_reports(
    payload: Dict[str, object],
    *,
    output_json_path: Path,
    output_markdown_path: Path,
) -> None:
    """Write JSON and Markdown reports."""
    output_json_path.parent.mkdir(parents=True, exist_ok=True)
    output_markdown_path.parent.mkdir(parents=True, exist_ok=True)
    write_text(
        output_json_path,
        json.dumps(payload, indent=2, sort_keys=True, ensure_ascii=True) + '\n',
        encoding='utf-8',
        newline='\n',
    )
    write_text(
        output_markdown_path,
        _render_markdown(payload),
        encoding='utf-8',
        newline='\n',
    )


def _render_markdown(payload: Dict[str, object]) -> str:
    """Render markdown summary."""
    opportunities = payload.get('opportunities', [])
    if not isinstance(opportunities, list):
        opportunities = []
    metrics = payload.get('metrics', {})
    if not isinstance(metrics, dict):
        metrics = {}
    lines = [
        '# Refactor Opportunities',
        '',
        f'- Generated at: {payload.get("generated_at", "")}',
        f'- Window days: {payload.get("window_days", "")}',
        '',
        '## Metrics',
        '',
        f'- Catalog size: {metrics.get("catalog_size", 0)}',
        f'- Opportunities total: {metrics.get("opportunities_total", 0)}',
        f'- Destructive candidates: {metrics.get("destructive_candidates", 0)}',
        f'- Average score: {metrics.get("avg_score", "n/a")}',
        '',
        '## Top Opportunities',
        '',
    ]
    if not opportunities:
        lines.append('- No opportunities detected.')
        return '\n'.join(lines) + '\n'
    for item in opportunities:
        if not isinstance(item, dict):
            continue
        target = str(item.get('path') or item.get('domain') or '')
        lines.extend(
            [
                '- `{0}` | score={1} | trend={2} | action={3} | destructive={4}'.format(
                    target,
                    item.get('score', 0),
                    item.get('trend', 'new'),
                    item.get('action', ''),
                    bool(item.get('destructive_candidate', False)),
                ),
                '  - summary: {0}'.format(item.get('summary', '')),
            ]
        )
    return '\n'.join(lines) + '\n'


def _iter_event_files(row: Dict[str, object]) -> Iterable[str]:
    """Yield normalized file paths from an event payload."""
    payload = row.get('payload')
    if not isinstance(payload, dict):
        return ()
    files = payload.get('files')
    if isinstance(files, str):
        candidate = _normalize_path(files)
        return (candidate,) if candidate else ()
    if not isinstance(files, list):
        return ()
    normalized: List[str] = []
    for entry in files:
        if not isinstance(entry, str):
            continue
        candidate = _normalize_path(entry)
        if candidate:
            normalized.append(candidate)
    return tuple(normalized)


def _classify_domain(path: str) -> str:
    """Classify domain from path prefix rules."""
    normalized = _normalize_path(path)
    if not normalized:
        return 'feature-delivery'
    for prefixes, domain in DOMAIN_RULES:
        if normalized.startswith(prefixes):
            return domain
    return 'feature-delivery'


def _threshold_for_path(path: str, mapping: Dict[str, int]) -> Optional[int]:
    """Resolve threshold from prefix mapping."""
    normalized = _normalize_path(path)
    for prefix, value in mapping.items():
        if normalized.startswith(prefix):
            return value
    return None


def _count_lines(path: Path) -> int:
    """Count text lines with tolerant decoding."""
    try:
        text = read_text(path, encoding='utf-8', errors='replace')
    except OSError:
        return 0
    return len(text.splitlines())


def _normalize_path(value: str) -> str:
    """Normalize path separators and trim."""
    return value.replace('\\', '/').lstrip('./').strip()


def _extract_issue_path(issue: str) -> Optional[str]:
    """Extract `path` from checker issue string `path:line message`."""
    head, sep, tail = issue.partition(':')
    if not sep or not head:
        return None
    line, sep2, _ = tail.partition(' ')
    if not sep2 or not line.isdigit():
        return None
    normalized = _normalize_path(head)
    return normalized or None


def _priority_from_score(*, score: int, destructive: bool) -> int:
    """Map score to DECP priority scale 0..5."""
    if destructive and score >= 35:
        return 4
    if score >= 45:
        return 4
    if score >= 30:
        return 3
    if score >= 20:
        return 2
    return 1


def _build_summary(*, path: object, domain: str, score: int, primary_action: str) -> str:
    """Build human-readable summary."""
    target = str(path) if isinstance(path, str) and path else domain
    return 'Opportunity detected on {0}: action={1}, score={2}.'.format(
        target,
        primary_action,
        score,
    )


def _goal_for_opportunity(*, path: object, domain: str, action: str) -> str:
    """Build task goal text."""
    target = str(path) if isinstance(path, str) and path else domain
    return 'Reduce structural risk and improve reuse for {0} via {1}.'.format(target, action)


def _acceptance_for_opportunity(*, destructive: bool, path: object) -> List[str]:
    """Build task acceptance criteria."""
    target = str(path) if isinstance(path, str) and path else 'target scope'
    acceptance = [
        '{0} change passes policy + tests + docs checks.'.format(target),
        'Evidence and assumptions are captured under var/evidence/<tag>.',
    ]
    if destructive:
        acceptance.append('Creative charter is present and convergence gates pass.')
    return acceptance


def _load_json(path: Path) -> Dict[str, object]:
    """Load JSON file with safe fallback."""
    if not path.exists():
        return {}
    try:
        payload = json.loads(path.read_text(encoding='utf-8'))
    except ValueError:
        return {}
    if isinstance(payload, dict):
        return payload
    return {}


def _load_jsonl(path: Path) -> List[Dict[str, object]]:
    """Load JSONL rows from disk."""
    if not path.exists():
        return []
    rows: List[Dict[str, object]] = []
    for raw_line in path.read_text(encoding='utf-8').splitlines():
        line = raw_line.strip()
        if not line:
            continue
        try:
            payload = json.loads(line)
        except ValueError:
            continue
        if isinstance(payload, dict):
            rows.append(payload)
    return rows


def _parse_ts(value: str) -> Optional[datetime]:
    """Parse UTC timestamp value."""
    raw = value.strip()
    if not raw:
        return None
    try:
        if raw.endswith('Z'):
            return datetime.strptime(raw, '%Y-%m-%dT%H:%M:%SZ').replace(tzinfo=timezone.utc)
        parsed = datetime.fromisoformat(raw)
        if parsed.tzinfo is None:
            return parsed.replace(tzinfo=timezone.utc)
        return parsed.astimezone(timezone.utc)
    except ValueError:
        return None


def _safe_float(value: object, *, default: float) -> float:
    """Parse float value with fallback."""
    try:
        return float(value)
    except (TypeError, ValueError):
        return default


def _safe_int(value: object, *, default: int) -> int:
    """Parse int value with fallback."""
    try:
        return int(value)
    except (TypeError, ValueError):
        return default


def _utc_now() -> str:
    """Return current UTC timestamp."""
    return datetime.now(timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ')


# ============================================================================
# Main
# ============================================================================


def main() -> int:
    """CLI entrypoint."""
    return run_app(app)


if __name__ == '__main__':
    raise SystemExit(main())
