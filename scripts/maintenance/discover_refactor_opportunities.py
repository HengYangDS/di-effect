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
from typing import Callable
from typing import Dict
from typing import Iterable
from typing import List
from typing import Optional
from typing import Sequence
from typing import Set
from typing import Tuple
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
from di_effect_tooling.repo.opportunity_defaults import REFACTOR_OPPORTUNITIES_JSON
from di_effect_tooling.repo.opportunity_defaults import REFACTOR_OPPORTUNITIES_MARKDOWN
from di_effect_tooling.repo.root import repo_root
from di_effect_tooling.workflow.jsonio import load_json_object
from di_effect_tooling.workflow.jsonio import load_jsonl_objects
from di_effect_tooling.workflow.jsonio import utc_now_timestamp
from di_effect_tooling.workflow.opportunity_decision import build_linear_utility
from di_effect_tooling.workflow.opportunity_decision import build_selection_trace
from di_effect_tooling.workflow.opportunity_trends import apply_score_trends
from di_effect_tooling.workflow.telemetry import parse_float_or_default
from di_effect_tooling.workflow.telemetry import parse_int_or_default
from di_effect_tooling.workflow.telemetry import parse_utc_timestamp
from scripts.maintenance import refactor_profile_signals as profile_signals
from scripts.maintenance import refactor_ssot_signals as ssot_signals

# ============================================================================
# Config
# ============================================================================

SCRIPT_ROOT = bootstrap_script(Path(__file__))

WINDOW_DAYS_DEFAULT = 14
TOP_DEFAULT = 20
TARGET_COVERAGE_DEFAULT = 0.75

OUTPUT_JSON_DEFAULT = REFACTOR_OPPORTUNITIES_JSON
OUTPUT_MARKDOWN_DEFAULT = REFACTOR_OPPORTUNITIES_MARKDOWN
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

PYTHON_PROFILE_PREFIXES = profile_signals.PYTHON_PROFILE_PREFIXES
NON_SNAKE_RE = profile_signals.NON_SNAKE_RE
DEPRECATED_MARKER_RE = profile_signals.DEPRECATED_MARKER_RE
GENERIC_FRAGMENTATION_STEMS = profile_signals.GENERIC_FRAGMENTATION_STEMS
DRY_MIN_BODY_LINES = profile_signals.DRY_MIN_BODY_LINES
DRY_MIN_BODY_CHARS = profile_signals.DRY_MIN_BODY_CHARS
SEMANTIC_MIN_FUNCTION_LINES = profile_signals.SEMANTIC_MIN_FUNCTION_LINES

ACTION_PRINCIPLE_LABELS = {
    'consolidate-ssot-authority': 'SSOT',
    'extract-shared-kernel': 'DRY',
    'split-by-responsibility': 'SOLID',
    'split-by-responsibility-destructive': 'SOLID',
    'unify-shared-substrate': 'MECE',
    'remove-reexport-shims': 'No-Shim',
    'remove-deprecated-surface': 'No-Deprecated',
    'introduce-ir-substrate': 'MECE',
    'pilot-rust-offload': 'Performance',
}

SIGNAL_PRINCIPLES = {
    'module_size': ['SOLID'],
    'event_churn': ['Reliability'],
    'coverage_gap': ['Quality'],
    'quality_gate_failures': ['Quality'],
    'cross_platform_regression': ['Portability'],
    'dry_duplicate_logic': ['DRY', 'MECE'],
    'semantic_clone_cluster': ['DRY', 'MECE', 'SOLID'],
    'solid_srp_breach': ['SOLID'],
    'reexport_shim_surface': ['No-Shim', 'SSOT'],
    'deprecated_surface': ['No-Deprecated'],
    'mece_fragmentation': ['MECE', 'DRY'],
    'interface_fragmentation': ['MECE', 'DRY'],
    'ir_substrate_candidate': ['MECE', 'DRY', 'SOLID'],
    'rust_offload_candidate': ['Performance', 'Reliability'],
    'style_drift': ['Consistency'],
    'ssot_shadow_surface': ['SSOT'],
    'layer_boundary_violation': ['SOLID', 'MECE'],
}

CORE_PRINCIPLES: Tuple[str, ...] = (
    'SSOT',
    'MECE',
    'DRY',
    'SOLID',
    'No-Shim',
    'No-Deprecated',
)
GENERIC_SYMBOL_NAMES = profile_signals.GENERIC_SYMBOL_NAMES
IR_STEM_HINTS = profile_signals.IR_STEM_HINTS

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
        help='control-plane event log path (JSONL).',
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
    python_profiles = _collect_python_profiles(root)

    size_signals = _collect_module_size_signals(root)
    churn_signals = _collect_churn_signals(events_path, cutoff=cutoff)
    coverage_signals = _collect_coverage_signals(coverage_xml_path, target=target_coverage)
    quality_signal = _collect_quality_signal(quality_trends_path, cutoff=cutoff)
    cross_platform_signals = _collect_cross_platform_signals(cross_platform_report_path)
    ssot_shadow_signals = _collect_ssot_shadow_signals(root)
    ssot_churn_overlap_signals = _collect_ssot_churn_overlap_signals(events_path, cutoff=cutoff)
    dry_signals = _collect_dry_duplicate_signals(python_profiles)
    semantic_clone_signals = _collect_semantic_clone_signals(python_profiles)
    solid_signals = _collect_solid_signals(python_profiles)
    shim_signals = _collect_shim_reexport_signals(python_profiles)
    mece_signals = _collect_mece_fragmentation_signals(python_profiles)
    interface_signals = _collect_interface_fragmentation_signals(python_profiles)
    ir_signals = _collect_ir_substrate_signals(python_profiles)
    rust_signals = _collect_rust_offload_signals(python_profiles)
    layering_signals = _collect_layer_boundary_signals(python_profiles)
    style_signals = _collect_style_drift_signals(python_profiles)

    _merge_signal_batches(
        catalog,
        [
            size_signals,
            churn_signals,
            coverage_signals,
            cross_platform_signals,
            ssot_shadow_signals,
            ssot_churn_overlap_signals,
            dry_signals,
            semantic_clone_signals,
            solid_signals,
            shim_signals,
            mece_signals,
            interface_signals,
            ir_signals,
            rust_signals,
            layering_signals,
            style_signals,
        ],
    )
    if quality_signal is not None:
        _merge_signals(catalog, [quality_signal])

    opportunities = _finalize_opportunities(catalog)
    previous = _load_json(previous_report_path)
    _apply_trends(opportunities, previous)
    opportunities = _select_top_with_principle_coverage(opportunities, top=top)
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
        rel = _to_repo_relative(root, path)
        if not rel:
            continue
        if rel.startswith('var/'):
            continue
        soft = _threshold_for_path(rel, SOFT_LOC_BY_PREFIX)
        hard = _threshold_for_path(rel, HARD_LOC_BY_PREFIX)
        if soft is None or hard is None:
            continue
        loc = _count_lines(path)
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
    """Collect file churn signals from control-plane events."""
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


_iter_module_level_definitions = profile_signals._iter_module_level_definitions
_is_docstring_expr = profile_signals._is_docstring_expr
_is_all_assignment = profile_signals._is_all_assignment
_function_body_payload = profile_signals._function_body_payload
_function_semantic_payload = profile_signals._function_semantic_payload
_semantic_ast_token = profile_signals._semantic_ast_token
_extract_import_modules = profile_signals._extract_import_modules
_extract_import_bindings = profile_signals._extract_import_bindings
_assignment_value_name = profile_signals._assignment_value_name
_is_import_alias_assignment = profile_signals._is_import_alias_assignment
_count_branch_nodes = profile_signals._count_branch_nodes
_node_end_lineno = profile_signals._node_end_lineno
_module_matches_prefix = profile_signals._module_matches_prefix
_collect_dry_duplicate_signals = profile_signals._collect_dry_duplicate_signals
_collect_semantic_clone_signals = profile_signals._collect_semantic_clone_signals
_collect_solid_signals = profile_signals._collect_solid_signals
_collect_shim_reexport_signals = profile_signals._collect_shim_reexport_signals


def _collect_python_profiles(root: Path) -> List[Dict[str, object]]:
    """Collect structural profiles for Python modules."""
    return profile_signals._collect_python_profiles(
        root,
        classify_domain=_classify_domain,
        to_repo_relative=_to_repo_relative,
    )


def _collect_mece_fragmentation_signals(
    profiles: Sequence[Dict[str, object]],
) -> List[Dict[str, object]]:
    """Collect MECE fragmentation signals for convergent substrate candidates."""
    return profile_signals._collect_mece_fragmentation_signals(profiles)


def _collect_interface_fragmentation_signals(
    profiles: Sequence[Dict[str, object]],
) -> List[Dict[str, object]]:
    """Collect repeated public API symbol fragmentation (abstraction candidates)."""
    return _collect_profile_signals_with_domain(
        profile_signals._collect_interface_fragmentation_signals,
        profiles,
    )


def _collect_ir_substrate_signals(profiles: Sequence[Dict[str, object]]) -> List[Dict[str, object]]:
    """Collect IR substrate opportunities from cross-domain pipeline/schema surfaces."""
    return _collect_profile_signals_with_domain(
        profile_signals._collect_ir_substrate_signals, profiles
    )


def _collect_rust_offload_signals(profiles: Sequence[Dict[str, object]]) -> List[Dict[str, object]]:
    """Collect Python hotspots suitable for Rust offload pilot."""
    return _collect_profile_signals_with_domain(
        profile_signals._collect_rust_offload_signals,
        profiles,
    )


def _collect_layer_boundary_signals(
    profiles: Sequence[Dict[str, object]],
) -> List[Dict[str, object]]:
    """Collect cross-layer dependency violations (boundary hardening opportunities)."""
    return _collect_profile_signals_with_domain(
        profile_signals._collect_layer_boundary_signals,
        profiles,
        module_matches_prefix=_module_matches_prefix,
    )


def _collect_style_drift_signals(profiles: Sequence[Dict[str, object]]) -> List[Dict[str, object]]:
    """Collect naming-style drift signals by directory."""
    return _collect_profile_signals_with_domain(
        profile_signals._collect_style_drift_signals, profiles
    )


def _collect_ssot_shadow_signals(root: Path) -> List[Dict[str, object]]:
    """Collect SSOT shadow-surface signals for docs naming overlaps."""
    return ssot_signals.collect_ssot_shadow_signals(root)


def _collect_ssot_churn_overlap_signals(
    events_path: Path, *, cutoff: datetime
) -> List[Dict[str, object]]:
    """Collect SSOT shadow signals when SSOT and non-SSOT docs churn together."""
    rows = _load_jsonl(events_path)
    overlap_hits: Dict[str, int] = {}
    for row in rows:
        when = _parse_ts(str(row.get('ts') or ''))
        if when is None or when < cutoff:
            continue
        files = list(_iter_event_files(row))
        if not files:
            continue
        touched_ssot = any(path.startswith('docs/') for path in files)
        if not touched_ssot:
            continue
        _SSOT_DOMAIN_PREFIXES = ('docs/architecture/', 'docs/guides/', 'docs/adr/', 'docs/dec/', 'docs/planning/')
        non_ssot_docs = [
            path for path in files if path.startswith('docs/') and not path.startswith(_SSOT_DOMAIN_PREFIXES)
        ]
        for path in non_ssot_docs:
            overlap_hits[path] = overlap_hits.get(path, 0) + 1

    signals: List[Dict[str, object]] = []
    for path, hits in sorted(overlap_hits.items(), key=lambda item: item[0]):
        if hits < 2:
            continue
        score = min(24, 8 + hits * 3)
        signals.append(
            {
                'key': path,
                'path': path,
                'domain': 'docs-governance',
                'signal': 'ssot_shadow_surface',
                'score': score,
                'destructive_candidate': hits >= 5,
                'details': {'cochurn_hits': hits},
                'action': 'consolidate-ssot-authority',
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
                'signal_rows': [],
                'destructive_candidate': False,
                'actions': [],
            }
            catalog[key] = bucket
        contribution = int(signal.get('score') or 0)
        bucket['score'] = int(bucket.get('score') or 0) + contribution
        signal_name = str(signal.get('signal') or 'unknown')
        signals_list = bucket['signals']
        if isinstance(signals_list, list) and signal_name not in signals_list:
            signals_list.append(signal_name)
        details = bucket['details']
        if isinstance(details, dict):
            details[signal_name] = signal.get('details', {})
        signal_rows = bucket.get('signal_rows')
        if isinstance(signal_rows, list):
            signal_rows.append(
                {
                    'type': signal_name,
                    'score': contribution,
                    'action': str(signal.get('action') or ''),
                    'destructive_candidate': bool(signal.get('destructive_candidate', False)),
                    'details': signal.get('details', {}),
                }
            )
        if bool(signal.get('destructive_candidate', False)):
            bucket['destructive_candidate'] = True
        action = str(signal.get('action') or '')
        actions = bucket['actions']
        if isinstance(actions, list) and action and action not in actions:
            actions.append(action)


def _merge_signal_batches(
    catalog: Dict[str, Dict[str, object]],
    batches: Sequence[Iterable[Dict[str, object]]],
) -> None:
    """Merge multiple signal batches into catalog in deterministic input order."""
    for batch in batches:
        _merge_signals(catalog, batch)


def _collect_profile_signals_with_domain(
    collector: Callable[..., List[Dict[str, object]]],
    profiles: Sequence[Dict[str, object]],
    **kwargs: object,
) -> List[Dict[str, object]]:
    """Collect profile signals using shared domain classifier wiring."""
    return collector(profiles, classify_domain=_classify_domain, **kwargs)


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
        signal_rows = _normalize_signal_rows(bucket.get('signal_rows'))
        principles = _derive_principles(
            signals=list(bucket.get('signals') or []),
            signal_rows=signal_rows,
            primary_action=primary_action,
        )
        confidence = _confidence_from_evidence(score=score, signal_rows=signal_rows)
        utility = build_linear_utility(
            positive_terms=_signal_utility_terms(signal_rows=signal_rows, fallback_score=score),
            scale=1.0,
        )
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
                'signal_rows': signal_rows,
                'principles': principles,
                'confidence': confidence,
                'utility': utility,
                'utility_score': float(utility.get('utility_score') or 0.0),
                'destructive_candidate': destructive,
                'risk_budget': risk_budget,
                'recommended_lane': (
                    'destructive-refactor-lane' if destructive else 'standard-agentic-workflow'
                ),
                'action': primary_action,
                'summary': summary,
                'files': files,
                'goal': _goal_for_opportunity(path=path, domain=domain, action=primary_action),
                'acceptance': _acceptance_for_opportunity(
                    destructive=destructive,
                    path=path,
                    action=primary_action,
                ),
                'trend': 'new',
            }
        )
    rows.sort(key=lambda item: (-int(item.get('score') or 0), str(item.get('key') or '')))
    return rows


def _normalize_signal_rows(value: object) -> List[Dict[str, object]]:
    """Normalize signal evidence rows into stable sorted records."""
    if not isinstance(value, list):
        return []
    rows: List[Dict[str, object]] = []
    for item in value:
        if not isinstance(item, dict):
            continue
        rows.append(
            {
                'type': str(item.get('type') or 'unknown'),
                'score': int(item.get('score') or 0),
                'action': str(item.get('action') or ''),
                'destructive_candidate': bool(item.get('destructive_candidate', False)),
                'details': item.get('details') if isinstance(item.get('details'), dict) else {},
            }
        )
    rows.sort(key=lambda row: (-int(row.get('score') or 0), str(row.get('type') or '')))
    return rows


def _signal_utility_terms(
    *, signal_rows: Sequence[Dict[str, object]], fallback_score: int
) -> Dict[str, float]:
    """Build stable utility terms from normalized signal rows."""
    terms: Dict[str, float] = {}
    for row in signal_rows:
        signal_type = str(row.get('type') or 'unknown').strip() or 'unknown'
        contribution = max(0, int(row.get('score') or 0))
        key = 'signal:{0}'.format(signal_type)
        terms[key] = float(terms.get(key, 0.0) + contribution)
    if terms:
        return terms
    return {'composite_score': float(max(0, fallback_score))}


def _derive_principles(
    *, signals: Sequence[str], signal_rows: Sequence[Dict[str, object]], primary_action: str
) -> List[str]:
    """Derive principle labels from signals and action intent."""
    labels: Set[str] = set()
    action_label = ACTION_PRINCIPLE_LABELS.get(primary_action)
    if isinstance(action_label, str) and action_label:
        labels.add(action_label)
    for name in signals:
        for label in SIGNAL_PRINCIPLES.get(str(name), []):
            labels.add(label)
    for row in signal_rows:
        row_type = str(row.get('type') or '')
        for label in SIGNAL_PRINCIPLES.get(row_type, []):
            labels.add(label)
    return sorted(labels)


def _confidence_from_evidence(*, score: int, signal_rows: Sequence[Dict[str, object]]) -> str:
    """Estimate confidence level from composite signal evidence."""
    if score >= 45 and len(signal_rows) >= 3:
        return 'high'
    if score >= 24 and len(signal_rows) >= 2:
        return 'medium'
    return 'low'


def _select_top_with_principle_coverage(
    opportunities: List[Dict[str, object]], *, top: int
) -> List[Dict[str, object]]:
    """Select top opportunities while preserving core-principle coverage when available."""
    if top <= 0 or not opportunities:
        return []
    selected: List[Dict[str, object]] = []
    selected_keys: Set[str] = set()
    selected_reasons: Dict[str, List[str]] = {}

    def _append_selected(item: Dict[str, object], *, reason: str) -> bool:
        """Append selected item with deterministic reason trace."""
        key = str(item.get('key') or '')
        if not key or key in selected_keys:
            return False
        selected.append(item)
        selected_keys.add(key)
        reasons = selected_reasons.setdefault(key, [])
        if reason not in reasons:
            reasons.append(reason)
        return True

    best = opportunities[0]
    if isinstance(best, dict):
        _append_selected(best, reason='top_score_seed')
    for principle in CORE_PRINCIPLES:
        for item in opportunities:
            if not isinstance(item, dict):
                continue
            principles = item.get('principles')
            if not isinstance(principles, list):
                continue
            if principle in principles and _append_selected(
                item, reason='principle_coverage:{0}'.format(principle)
            ):
                break
        if len(selected) >= top:
            break
    for item in opportunities:
        if not isinstance(item, dict):
            continue
        _append_selected(item, reason='rank_fill')
        if len(selected) >= top:
            break
    selected.sort(key=lambda row: (-int(row.get('score') or 0), str(row.get('key') or '')))
    final_selected = selected[:top]
    for rank, item in enumerate(final_selected, start=1):
        key = str(item.get('key') or '')
        reasons = selected_reasons.get(key) or ['priority_rank']
        utility = item.get('utility')
        if not isinstance(utility, dict):
            utility = {'utility_score': float(item.get('utility_score') or 0.0)}
        item['selected_by'] = list(reasons)
        item['selection_trace'] = build_selection_trace(
            selected_by=reasons,
            utility=utility,
            details={
                'rank': rank,
                'top': top,
                'score': int(item.get('score') or 0),
                'principles': list(item.get('principles') or []),
            },
        )
    return final_selected


def _apply_trends(
    opportunities: List[Dict[str, object]], previous_payload: Dict[str, object]
) -> None:
    """Apply trend labels by comparing with previous report."""
    apply_score_trends(
        opportunities,
        previous_payload=previous_payload,
        key_field='key',
    )


def _build_metrics(
    opportunities: List[Dict[str, object]],
    catalog: Dict[str, Dict[str, object]],
) -> Dict[str, object]:
    """Build report metrics."""
    destructive = [item for item in opportunities if bool(item.get('destructive_candidate'))]
    signal_counts: Dict[str, int] = {}
    principle_counts: Dict[str, int] = {}
    for bucket in catalog.values():
        names = bucket.get('signals')
        if not isinstance(names, list):
            continue
        for name in names:
            signal = str(name)
            signal_counts[signal] = signal_counts.get(signal, 0) + 1
    for signal_name in SIGNAL_PRINCIPLES:
        signal_counts.setdefault(signal_name, 0)
    for item in opportunities:
        labels = item.get('principles')
        if not isinstance(labels, list):
            continue
        for label in labels:
            principle = str(label)
            principle_counts[principle] = principle_counts.get(principle, 0) + 1
    for principle in CORE_PRINCIPLES:
        principle_counts.setdefault(principle, 0)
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
        'signal_counts': dict(sorted(signal_counts.items(), key=lambda item: item[0])),
        'principle_counts': dict(sorted(principle_counts.items(), key=lambda item: item[0])),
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
        '### Signal Coverage',
        '',
    ]
    signal_counts = metrics.get('signal_counts')
    if isinstance(signal_counts, dict) and signal_counts:
        for key in sorted(signal_counts):
            lines.append('- `{0}`: {1}'.format(key, signal_counts.get(key, 0)))
    else:
        lines.append('- No signal coverage available.')
    lines.extend(['', '### Principle Coverage', ''])
    principle_counts = metrics.get('principle_counts')
    if isinstance(principle_counts, dict) and principle_counts:
        for key in sorted(principle_counts):
            lines.append('- `{0}`: {1}'.format(key, principle_counts.get(key, 0)))
    else:
        lines.append('- No principle coverage available.')
    lines.extend(
        [
            '',
            '## Top Opportunities',
            '',
        ]
    )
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
                '  - principles: {0}'.format(', '.join(item.get('principles', []))),
                '  - confidence: {0}'.format(item.get('confidence', 'low')),
                '  - signals: {0}'.format(', '.join(item.get('signals', []))),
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


def _to_repo_relative(root: Path, path: Path) -> str:
    """Convert filesystem path to normalized repo-relative path when possible."""
    try:
        rel = path.relative_to(root)
    except ValueError:
        rel = path
    return _normalize_path(rel.as_posix())


def _normalize_path(value: str) -> str:
    """Normalize path separators and trim."""
    return value.replace('\\', '/').lstrip('./').strip()


def _markdown_primary_heading_key(path: Path) -> Optional[str]:
    """Return normalized first markdown H1 heading, excluding front matter."""
    return ssot_signals.markdown_primary_heading_key(path)


def _slugify_shadow_key(value: str) -> str:
    """Build stable slug token for SSOT shadow keys."""
    return ssot_signals.slugify_shadow_key(value)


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
    """Map score to control-plane priority scale 0..5."""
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
    principle = ACTION_PRINCIPLE_LABELS.get(primary_action)
    if principle:
        return 'Opportunity detected on {0}: action={1} [{2}], score={3}.'.format(
            target,
            primary_action,
            principle,
            score,
        )
    return 'Opportunity detected on {0}: action={1}, score={2}.'.format(
        target,
        primary_action,
        score,
    )


def _goal_for_opportunity(*, path: object, domain: str, action: str) -> str:
    """Build task goal text."""
    target = str(path) if isinstance(path, str) and path else domain
    if action == 'consolidate-ssot-authority':
        return (
            'Consolidate duplicate documentation authority for {0} so SSOT stays unique '
            'and downstream docs become derived views only.'
        ).format(target)
    if action == 'extract-shared-kernel':
        return 'Extract reusable shared kernel for {0} and remove duplicate logic copies.'.format(
            target
        )
    if action in {'split-by-responsibility', 'split-by-responsibility-destructive'}:
        return (
            'Split {0} by cohesive responsibilities (SOLID/SRP) and enforce explicit boundaries.'
        ).format(target)
    if action == 'unify-shared-substrate':
        return (
            'Unify overlapping implementations for {0} into a single substrate with clear extension points.'
        ).format(target)
    if action == 'introduce-ir-substrate':
        return (
            'Introduce a canonical IR substrate for {0} to unify parse/normalize/plan semantics '
            'across domains with one contract.'
        ).format(target)
    if action == 'pilot-rust-offload':
        return (
            'Pilot Rust offload for hotspot logic in {0} with strict parity checks and rollback hooks.'
        ).format(target)
    if action in {'remove-reexport-shims', 'remove-deprecated-surface'}:
        return (
            'Remove compatibility layers around {0}; no deprecated aliases, re-exports, or shims remain.'
        ).format(target)
    return 'Reduce structural risk and improve reuse for {0} via {1}.'.format(target, action)


def _acceptance_for_opportunity(
    *, destructive: bool, path: object, action: str = 'refactor'
) -> List[str]:
    """Build task acceptance criteria."""
    target = str(path) if isinstance(path, str) and path else 'target scope'
    acceptance = [
        '{0} change passes policy + tests + docs checks.'.format(target),
        'Evidence and assumptions are captured under var/evidence/<tag>.',
    ]
    if action in {
        'consolidate-ssot-authority',
        'extract-shared-kernel',
        'unify-shared-substrate',
        'remove-reexport-shims',
        'remove-deprecated-surface',
        'split-by-responsibility-destructive',
        'introduce-ir-substrate',
        'pilot-rust-offload',
    }:
        acceptance.append(
            'No deprecated aliases, compatibility shims, or re-export-only layers remain in touched scope.'
        )
    if action == 'consolidate-ssot-authority':
        acceptance.append(
            'SSOT path remains authoritative; duplicate shadow docs are removed or linked.'
        )
    if action == 'introduce-ir-substrate':
        acceptance.append(
            'IR schema and adapters are centralized; call sites consume IR instead of bespoke intermediates.'
        )
    if action == 'pilot-rust-offload':
        acceptance.append(
            'Rust path demonstrates measured speedup and behavior parity with Python baseline tests.'
        )
    if destructive:
        acceptance.append('Creative charter is present and convergence gates pass.')
    return acceptance


def _load_json(path: Path) -> Dict[str, object]:
    """Load JSON file with safe fallback."""
    return load_json_object(path)


def _load_jsonl(path: Path) -> List[Dict[str, object]]:
    """Load JSONL rows from disk."""
    return load_jsonl_objects(path)


def _parse_ts(value: str) -> Optional[datetime]:
    """Parse UTC timestamp value."""
    return parse_utc_timestamp(value)


def _safe_float(value: object, *, default: float) -> float:
    """Parse float value with fallback."""
    return parse_float_or_default(value, default=default)


def _safe_int(value: object, *, default: int) -> int:
    """Parse int value with fallback."""
    return parse_int_or_default(value, default=default)


def _utc_now() -> str:
    """Return current UTC timestamp."""
    return utc_now_timestamp()


# ============================================================================
# Main
# ============================================================================


def main() -> int:
    """CLI entrypoint."""
    return run_app(app)


if __name__ == '__main__':
    raise SystemExit(main())
