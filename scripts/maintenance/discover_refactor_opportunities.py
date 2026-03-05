"""Discover and rank refactor opportunities from repo telemetry and code structure."""

# ============================================================================
# Imports
# ============================================================================

import ast
import hashlib
import json
import re
from collections import defaultdict
from datetime import datetime
from datetime import timedelta
from datetime import timezone
from pathlib import Path
from types import SimpleNamespace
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

PYTHON_PROFILE_PREFIXES: Tuple[str, ...] = ('packages/', 'scripts/', 'tools/', 'skills/')
NON_SNAKE_RE = re.compile(r'^[a-z][a-z0-9_]*$')
MARKDOWN_H1_RE = re.compile(r'^\s*#\s+(.+?)\s*$')
DEPRECATED_MARKER_RE = re.compile(
    r'\b(deprecated|legacy|compatibility\s+shim|compat\s+shim|shim\s+layer|re-?export)\b',
    flags=re.IGNORECASE,
)
GENERIC_FRAGMENTATION_STEMS = {
    '__init__',
    'adapters',
    'api',
    'app',
    'base',
    'cli',
    'common',
    'config',
    'constants',
    'core',
    'helpers',
    'index',
    'main',
    'models',
    'providers',
    'registry',
    'runtime',
    'types',
    'utils',
}
SSOT_SHADOW_DOC_EXCLUDE = {'README.md', 'INDEX.md'}
DRY_MIN_BODY_LINES = 5
DRY_MIN_BODY_CHARS = 120
SEMANTIC_MIN_FUNCTION_LINES = 6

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
GENERIC_SYMBOL_NAMES = {
    'build',
    'check',
    'cli',
    'execute',
    'main',
    'parse',
    'register',
    'run',
    'sync',
    'validate',
}
IR_STEM_HINTS = {'pipeline', 'schema', 'spec', 'normalize', 'planner', 'plan', 'graph', 'ir'}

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

    _merge_signals(catalog, size_signals)
    _merge_signals(catalog, churn_signals)
    _merge_signals(catalog, coverage_signals)
    if quality_signal is not None:
        _merge_signals(catalog, [quality_signal])
    _merge_signals(catalog, cross_platform_signals)
    _merge_signals(catalog, ssot_shadow_signals)
    _merge_signals(catalog, ssot_churn_overlap_signals)
    _merge_signals(catalog, dry_signals)
    _merge_signals(catalog, semantic_clone_signals)
    _merge_signals(catalog, solid_signals)
    _merge_signals(catalog, shim_signals)
    _merge_signals(catalog, mece_signals)
    _merge_signals(catalog, interface_signals)
    _merge_signals(catalog, ir_signals)
    _merge_signals(catalog, rust_signals)
    _merge_signals(catalog, layering_signals)
    _merge_signals(catalog, style_signals)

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


def _collect_python_profiles(root: Path) -> List[Dict[str, object]]:
    """Collect structural profiles for Python modules."""
    profiles: List[Dict[str, object]] = []
    for path in iter_repo_paths_by_suffix(root, suffixes=('.py',)):
        rel = _to_repo_relative(root, path)
        if not rel:
            continue
        if rel.startswith('var/'):
            continue
        if not rel.startswith(PYTHON_PROFILE_PREFIXES):
            continue
        try:
            text = read_text(path, encoding='utf-8', errors='replace')
        except OSError:
            continue
        lines = text.splitlines()
        loc = len(lines)
        deprecated_hits = len(DEPRECATED_MARKER_RE.findall(text))
        profile = {
            'path': rel,
            'domain': _classify_domain(rel),
            'loc': loc,
            'deprecated_hits': deprecated_hits,
            'functions': 0,
            'classes': 0,
            'public_defs': 0,
            'imports': 0,
            'has_all': False,
            'import_only': False,
            'function_bodies': [],
            'semantic_signatures': [],
            'public_names': [],
            'import_modules': [],
            'branch_count': 0,
            'max_function_branches': 0,
        }
        try:
            tree = ast.parse(text)
        except SyntaxError:
            profiles.append(profile)
            continue

        import_only = True
        body_payloads: List[Dict[str, object]] = []
        semantic_payloads: List[Dict[str, object]] = []
        import_modules: Set[str] = set()
        public_names: List[str] = []
        profile['branch_count'] = _count_branch_nodes(tree)
        for node in tree.body:
            if isinstance(node, (ast.Import, ast.ImportFrom)):
                profile['imports'] = int(profile['imports']) + 1
                import_modules.update(_extract_import_modules(node))
                continue
            if _is_docstring_expr(node):
                continue
            if _is_all_assignment(node):
                profile['has_all'] = True
                continue
            import_only = False
            if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
                profile['functions'] = int(profile['functions']) + 1
                if not str(node.name).startswith('_'):
                    profile['public_defs'] = int(profile['public_defs']) + 1
                    public_names.append(str(node.name))
                payload = _function_body_payload(node=node, lines=lines)
                if payload is not None:
                    body_payloads.append(payload)
                    profile['max_function_branches'] = max(
                        int(profile['max_function_branches'] or 0),
                        int(payload.get('branch_count') or 0),
                    )
                semantic_payload = _function_semantic_payload(node=node, lines=lines)
                if semantic_payload is not None:
                    semantic_payloads.append(semantic_payload)
                continue
            if isinstance(node, ast.ClassDef):
                profile['classes'] = int(profile['classes']) + 1
                if not str(node.name).startswith('_'):
                    profile['public_defs'] = int(profile['public_defs']) + 1
                    public_names.append(str(node.name))
        profile['import_only'] = import_only and int(profile['imports']) > 0
        profile['function_bodies'] = body_payloads
        profile['semantic_signatures'] = semantic_payloads
        profile['import_modules'] = sorted(import_modules)
        profile['public_names'] = sorted(set(public_names))
        profiles.append(profile)
    return profiles


def _is_docstring_expr(node: ast.AST) -> bool:
    """Return true when node is a module docstring expression."""
    if not isinstance(node, ast.Expr):
        return False
    value = node.value
    constant_type = getattr(ast, 'Constant', None)
    if constant_type is not None and isinstance(value, constant_type):
        return isinstance(getattr(value, 'value', None), str)
    str_type = getattr(ast, 'Str', None)
    return str_type is not None and isinstance(value, str_type)


def _is_all_assignment(node: ast.AST) -> bool:
    """Return true when node assigns to __all__ only."""
    targets: List[ast.AST] = []
    if isinstance(node, ast.Assign):
        targets = list(node.targets)
    elif isinstance(node, ast.AnnAssign):
        targets = [node.target]
    if not targets:
        return False
    normalized: List[str] = []
    for target in targets:
        if isinstance(target, ast.Name):
            normalized.append(str(target.id))
    return bool(normalized) and all(name == '__all__' for name in normalized)


def _function_body_payload(*, node: ast.AST, lines: Sequence[str]) -> Optional[Dict[str, object]]:
    """Build duplicate-detection payload for a top-level function body."""
    if not isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
        return None
    if not node.body:
        return None
    body_start = getattr(node.body[0], 'lineno', getattr(node, 'lineno', 1))
    body_end = _node_end_lineno(node, fallback=len(lines))
    if body_end < body_start:
        return None
    body_lines = list(lines[body_start - 1 : body_end])
    normalized_parts: List[str] = []
    for line in body_lines:
        segment = line.split('#', 1)[0]
        token = ''.join(ch for ch in segment if not ch.isspace())
        if token:
            normalized_parts.append(token)
    if not normalized_parts:
        return None
    normalized_body = '\n'.join(normalized_parts)
    body_line_count = max(0, body_end - body_start + 1)
    if body_line_count < DRY_MIN_BODY_LINES:
        return None
    if len(normalized_body) < DRY_MIN_BODY_CHARS:
        return None
    digest = hashlib.sha1(normalized_body.encode('utf-8')).hexdigest()
    return {
        'digest': digest,
        'body_lines': body_line_count,
        'name': str(node.name),
        'branch_count': _count_branch_nodes(node),
    }


def _function_semantic_payload(
    *, node: ast.AST, lines: Sequence[str]
) -> Optional[Dict[str, object]]:
    """Build semantic-signature payload for cross-file structural clone detection."""
    if not isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
        return None
    if not node.body:
        return None
    start = getattr(node, 'lineno', 1)
    end = _node_end_lineno(node, fallback=len(lines))
    line_count = max(0, end - start + 1)
    if line_count < SEMANTIC_MIN_FUNCTION_LINES:
        return None
    semantic_tokens: List[str] = []
    for child in ast.walk(node):
        token = _semantic_ast_token(child)
        if token:
            semantic_tokens.append(token)
    if len(semantic_tokens) < 24:
        return None
    digest_input = '|'.join(semantic_tokens)
    digest = hashlib.sha1(digest_input.encode('utf-8')).hexdigest()
    return {
        'digest': digest,
        'line_count': line_count,
        'branch_count': _count_branch_nodes(node),
        'name': str(getattr(node, 'name', '') or ''),
    }


def _semantic_ast_token(node: ast.AST) -> Optional[str]:
    """Return canonical semantic token for one AST node."""
    if isinstance(node, ast.Name):
        return 'Name'
    if isinstance(node, ast.Constant):
        value = getattr(node, 'value', None)
        return 'Constant:{0}'.format(type(value).__name__)
    if isinstance(node, ast.Attribute):
        return 'Attribute:{0}'.format(str(getattr(node, 'attr', '') or ''))
    if isinstance(node, ast.Call):
        target = getattr(node, 'func', None)
        if isinstance(target, ast.Name):
            return 'Call:{0}'.format(str(target.id))
        if isinstance(target, ast.Attribute):
            return 'CallAttr:{0}'.format(str(getattr(target, 'attr', '') or ''))
        return 'Call'
    if isinstance(node, ast.BinOp):
        return 'BinOp:{0}'.format(type(node.op).__name__)
    if isinstance(node, ast.BoolOp):
        return 'BoolOp:{0}'.format(type(node.op).__name__)
    if isinstance(node, ast.Compare):
        names = [type(op).__name__ for op in getattr(node, 'ops', [])]
        if names:
            return 'Compare:{0}'.format(','.join(names))
    if isinstance(node, ast.UnaryOp):
        return 'UnaryOp:{0}'.format(type(node.op).__name__)
    if isinstance(node, ast.Assign):
        return 'Assign'
    if isinstance(node, ast.AnnAssign):
        return 'AnnAssign'
    if isinstance(node, ast.AugAssign):
        return 'AugAssign:{0}'.format(type(node.op).__name__)
    if isinstance(node, ast.Return):
        return 'Return'
    if isinstance(node, ast.For):
        return 'For'
    if isinstance(node, ast.While):
        return 'While'
    if isinstance(node, ast.If):
        return 'If'
    if isinstance(node, ast.Try):
        return 'Try'
    if isinstance(node, ast.With):
        return 'With'
    if isinstance(node, ast.AsyncWith):
        return 'AsyncWith'
    if isinstance(node, ast.ListComp):
        return 'ListComp'
    if isinstance(node, ast.DictComp):
        return 'DictComp'
    if isinstance(node, ast.SetComp):
        return 'SetComp'
    if isinstance(node, ast.GeneratorExp):
        return 'GeneratorExp'
    if isinstance(node, ast.Subscript):
        return 'Subscript'
    if isinstance(node, ast.keyword):
        return 'Keyword'
    return type(node).__name__


def _extract_import_modules(node: ast.AST) -> List[str]:
    """Extract canonical module tokens from import nodes."""
    modules: Set[str] = set()
    if isinstance(node, ast.Import):
        for alias in node.names:
            name = str(getattr(alias, 'name', '') or '').strip()
            if name:
                modules.add(name)
    elif isinstance(node, ast.ImportFrom):
        module = str(getattr(node, 'module', '') or '').strip()
        if module:
            modules.add(module)
        for alias in node.names:
            alias_name = str(getattr(alias, 'name', '') or '').strip()
            if module and alias_name:
                modules.add('{0}.{1}'.format(module, alias_name))
    return sorted(modules)


def _count_branch_nodes(node: ast.AST) -> int:
    """Count branch/control-flow nodes as a lightweight complexity signal."""
    branch_nodes = (
        ast.If,
        ast.For,
        ast.AsyncFor,
        ast.While,
        ast.Try,
        ast.With,
        ast.AsyncWith,
        ast.BoolOp,
    )
    match_type = getattr(ast, 'Match', None)
    if match_type is not None:
        branch_nodes = (*branch_nodes, match_type)
    return sum(1 for child in ast.walk(node) if isinstance(child, branch_nodes))


def _node_end_lineno(node: ast.AST, *, fallback: int) -> int:
    """Return safe end line for an AST node."""
    end = getattr(node, 'end_lineno', None)
    if isinstance(end, int) and end >= 1:
        return end
    lineno = getattr(node, 'lineno', 1)
    if not isinstance(lineno, int) or lineno < 1:
        lineno = 1
    return min(max(lineno, 1), max(fallback, 1))


def _collect_dry_duplicate_signals(
    profiles: Sequence[Dict[str, object]],
) -> List[Dict[str, object]]:
    """Collect DRY duplicate-function-body signals."""
    groups: Dict[str, List[Dict[str, object]]] = defaultdict(list)
    for profile in profiles:
        path = str(profile.get('path') or '')
        domain = str(profile.get('domain') or _classify_domain(path))
        payloads = profile.get('function_bodies')
        if not isinstance(payloads, list):
            continue
        for payload in payloads:
            if not isinstance(payload, dict):
                continue
            digest = str(payload.get('digest') or '')
            if not digest:
                continue
            groups[digest].append(
                {
                    'path': path,
                    'domain': domain,
                    'body_lines': int(payload.get('body_lines') or 0),
                    'name': str(payload.get('name') or ''),
                }
            )

    path_buckets: Dict[str, Dict[str, object]] = {}
    for rows in groups.values():
        files = sorted({str(item.get('path') or '') for item in rows if item.get('path')})
        if len(files) < 2:
            continue
        domains = sorted(
            {str(item.get('domain') or '') for item in rows if str(item.get('domain') or '')}
        )
        max_body_lines = max(int(item.get('body_lines') or 0) for item in rows)
        if len(files) == 2 and max_body_lines < 12:
            continue
        function_names = sorted({str(item.get('name') or '') for item in rows if item.get('name')})
        for path in files:
            bucket = path_buckets.get(path)
            if bucket is None:
                bucket = {
                    'path': path,
                    'domain': _classify_domain(path),
                    'group_count': 0,
                    'max_group_size': 0,
                    'max_body_lines': 0,
                    'domain_span': 0,
                    'sample_paths': [],
                    'sample_functions': [],
                }
                path_buckets[path] = bucket
            bucket['group_count'] = int(bucket.get('group_count') or 0) + 1
            bucket['max_group_size'] = max(int(bucket.get('max_group_size') or 0), len(files))
            bucket['max_body_lines'] = max(int(bucket.get('max_body_lines') or 0), max_body_lines)
            bucket['domain_span'] = max(int(bucket.get('domain_span') or 0), len(domains))
            sample_paths = {str(value) for value in bucket.get('sample_paths', [])}
            sample_paths.update(files[:6])
            bucket['sample_paths'] = sorted(sample_paths)[:6]
            sample_functions = {str(value) for value in bucket.get('sample_functions', [])}
            sample_functions.update(function_names[:6])
            bucket['sample_functions'] = sorted(sample_functions)[:6]

    signals: List[Dict[str, object]] = []
    for path, bucket in sorted(path_buckets.items(), key=lambda item: item[0]):
        group_count = int(bucket.get('group_count') or 0)
        max_group_size = int(bucket.get('max_group_size') or 0)
        max_body_lines = int(bucket.get('max_body_lines') or 0)
        domain_span = int(bucket.get('domain_span') or 0)
        score = min(
            34,
            8 + group_count * 3 + max_group_size + max(0, (max_body_lines - 8) // 8),
        )
        action = (
            'unify-shared-substrate'
            if max_group_size >= 4 and domain_span >= 2
            else 'extract-shared-kernel'
        )
        destructive = max_group_size >= 5 or (
            action == 'unify-shared-substrate' and group_count >= 2
        )
        signals.append(
            {
                'key': path,
                'path': path,
                'domain': str(bucket.get('domain') or _classify_domain(path)),
                'signal': 'dry_duplicate_logic',
                'score': score,
                'destructive_candidate': destructive,
                'details': {
                    'group_count': group_count,
                    'duplicate_group_size': max_group_size,
                    'max_body_lines': max_body_lines,
                    'domain_span': domain_span,
                    'sample_paths': list(bucket.get('sample_paths') or []),
                    'sample_functions': list(bucket.get('sample_functions') or []),
                },
                'action': action,
            }
        )
    return signals


def _collect_semantic_clone_signals(
    profiles: Sequence[Dict[str, object]],
) -> List[Dict[str, object]]:
    """Collect cross-file semantic-clone clusters for abstraction/unification opportunities."""
    groups: Dict[str, List[Dict[str, object]]] = defaultdict(list)
    for profile in profiles:
        path = str(profile.get('path') or '')
        if not path:
            continue
        domain = str(profile.get('domain') or _classify_domain(path))
        payloads = profile.get('semantic_signatures')
        if not isinstance(payloads, list):
            continue
        for payload in payloads:
            if not isinstance(payload, dict):
                continue
            digest = str(payload.get('digest') or '')
            if not digest:
                continue
            groups[digest].append(
                {
                    'path': path,
                    'domain': domain,
                    'line_count': int(payload.get('line_count') or 0),
                    'branch_count': int(payload.get('branch_count') or 0),
                    'name': str(payload.get('name') or ''),
                }
            )

    path_buckets: Dict[str, Dict[str, object]] = {}
    for rows in groups.values():
        files = sorted({str(item.get('path') or '') for item in rows if item.get('path')})
        domains = sorted(
            {str(item.get('domain') or '') for item in rows if str(item.get('domain') or '')}
        )
        if len(files) < 3 or len(domains) < 2:
            continue
        max_lines = max(int(item.get('line_count') or 0) for item in rows)
        max_branches = max(int(item.get('branch_count') or 0) for item in rows)
        if max_lines < 10 and max_branches < 3:
            continue
        function_names = sorted({str(item.get('name') or '') for item in rows if item.get('name')})
        for path in files:
            bucket = path_buckets.get(path)
            if bucket is None:
                bucket = {
                    'path': path,
                    'domain': _classify_domain(path),
                    'cluster_count': 0,
                    'max_cluster_size': 0,
                    'max_domain_count': 0,
                    'max_lines': 0,
                    'max_branches': 0,
                    'sample_paths': [],
                    'sample_functions': [],
                }
                path_buckets[path] = bucket
            bucket['cluster_count'] = int(bucket.get('cluster_count') or 0) + 1
            bucket['max_cluster_size'] = max(int(bucket.get('max_cluster_size') or 0), len(files))
            bucket['max_domain_count'] = max(
                int(bucket.get('max_domain_count') or 0),
                len(domains),
            )
            bucket['max_lines'] = max(int(bucket.get('max_lines') or 0), max_lines)
            bucket['max_branches'] = max(int(bucket.get('max_branches') or 0), max_branches)
            sample_paths = {str(value) for value in bucket.get('sample_paths', [])}
            sample_paths.update(files[:8])
            bucket['sample_paths'] = sorted(sample_paths)[:8]
            sample_functions = {str(value) for value in bucket.get('sample_functions', [])}
            sample_functions.update(function_names[:8])
            bucket['sample_functions'] = sorted(sample_functions)[:8]

    signals: List[Dict[str, object]] = []
    for path, bucket in sorted(path_buckets.items(), key=lambda item: item[0]):
        cluster_count = int(bucket.get('cluster_count') or 0)
        max_cluster_size = int(bucket.get('max_cluster_size') or 0)
        max_domain_count = int(bucket.get('max_domain_count') or 0)
        max_lines = int(bucket.get('max_lines') or 0)
        max_branches = int(bucket.get('max_branches') or 0)
        score = min(
            36,
            10
            + cluster_count * 3
            + max_cluster_size
            + max(0, max_domain_count - 1) * 2
            + max(0, (max_lines - 12) // 8)
            + max(0, max_branches - 3),
        )
        action = (
            'unify-shared-substrate'
            if (
                (max_cluster_size >= 4 and max_domain_count >= 2)
                or (max_cluster_size >= 3 and max_domain_count >= 3)
            )
            else 'extract-shared-kernel'
        )
        destructive = (
            max_cluster_size >= 6
            or (max_cluster_size >= 5 and max_domain_count >= 3)
            or (cluster_count >= 3 and action == 'unify-shared-substrate')
        )
        signals.append(
            {
                'key': path,
                'path': path,
                'domain': str(bucket.get('domain') or _classify_domain(path)),
                'signal': 'semantic_clone_cluster',
                'score': score,
                'destructive_candidate': destructive,
                'details': {
                    'cluster_count': cluster_count,
                    'max_cluster_size': max_cluster_size,
                    'max_domain_count': max_domain_count,
                    'max_lines': max_lines,
                    'max_branches': max_branches,
                    'sample_paths': list(bucket.get('sample_paths') or []),
                    'sample_functions': list(bucket.get('sample_functions') or []),
                },
                'action': action,
            }
        )
    return signals


def _collect_solid_signals(profiles: Sequence[Dict[str, object]]) -> List[Dict[str, object]]:
    """Collect SOLID/SRP structural signals for oversized responsibility surfaces."""
    signals: List[Dict[str, object]] = []
    for profile in profiles:
        path = str(profile.get('path') or '')
        if not path:
            continue
        loc = int(profile.get('loc') or 0)
        public_defs = int(profile.get('public_defs') or 0)
        functions = int(profile.get('functions') or 0)
        classes = int(profile.get('classes') or 0)
        branch_count = int(profile.get('branch_count') or 0)
        max_function_branches = int(profile.get('max_function_branches') or 0)
        srp_surface = loc >= 380 and public_defs >= 14
        complex_surface = max_function_branches >= 20 or (branch_count >= 120 and public_defs >= 10)
        if not (srp_surface or complex_surface):
            continue
        score = min(
            40,
            10
            + max(0, public_defs - 12) * 2
            + max(0, (loc - 320) // 120)
            + max(0, (max_function_branches - 12) // 3)
            + max(0, (branch_count - 50) // 15),
        )
        destructive = (
            public_defs >= 24 or loc >= 900 or max_function_branches >= 24 or branch_count >= 150
        )
        signals.append(
            {
                'key': path,
                'path': path,
                'domain': str(profile.get('domain') or _classify_domain(path)),
                'signal': 'solid_srp_breach',
                'score': score,
                'destructive_candidate': destructive,
                'details': {
                    'loc': loc,
                    'public_defs': public_defs,
                    'functions': functions,
                    'classes': classes,
                    'branch_count': branch_count,
                    'max_function_branches': max_function_branches,
                },
                'action': (
                    'split-by-responsibility-destructive'
                    if destructive
                    else 'split-by-responsibility'
                ),
            }
        )
    return signals


def _collect_shim_reexport_signals(
    profiles: Sequence[Dict[str, object]],
) -> List[Dict[str, object]]:
    """Collect no-deprecated/no-shim signals."""
    signals: List[Dict[str, object]] = []
    for profile in profiles:
        path = str(profile.get('path') or '')
        if not path or not path.startswith(('packages/', 'scripts/')):
            continue
        loc = int(profile.get('loc') or 0)
        imports = int(profile.get('imports') or 0)
        has_all = bool(profile.get('has_all', False))
        import_only = bool(profile.get('import_only', False))
        deprecated_hits = int(profile.get('deprecated_hits') or 0)
        public_defs = int(profile.get('public_defs') or 0)
        functions = int(profile.get('functions') or 0)
        classes = int(profile.get('classes') or 0)
        domain = str(profile.get('domain') or _classify_domain(path))
        thin_export_surface = (
            has_all
            and imports >= 2
            and public_defs == 0
            and functions == 0
            and classes == 0
            and loc <= 220
        )

        if (import_only and has_all and imports >= 2 and loc <= 160) or thin_export_surface:
            score = min(30, 8 + imports * 3 + (2 if thin_export_surface and not import_only else 0))
            signals.append(
                {
                    'key': path,
                    'path': path,
                    'domain': domain,
                    'signal': 'reexport_shim_surface',
                    'score': score,
                    'destructive_candidate': True,
                    'details': {
                        'imports': imports,
                        'has_all': has_all,
                        'loc': loc,
                        'import_only': import_only,
                        'thin_export_surface': thin_export_surface,
                        'public_defs': public_defs,
                        'functions': functions,
                        'classes': classes,
                    },
                    'action': 'remove-reexport-shims',
                }
            )
        if deprecated_hits >= 2:
            score = min(24, 8 + deprecated_hits * 3)
            signals.append(
                {
                    'key': path,
                    'path': path,
                    'domain': domain,
                    'signal': 'deprecated_surface',
                    'score': score,
                    'destructive_candidate': deprecated_hits >= 4,
                    'details': {'deprecated_hits': deprecated_hits, 'loc': loc},
                    'action': 'remove-deprecated-surface',
                }
            )
    return signals


def _collect_mece_fragmentation_signals(
    profiles: Sequence[Dict[str, object]],
) -> List[Dict[str, object]]:
    """Collect MECE fragmentation signals for convergent substrate candidates."""
    by_stem: Dict[str, List[Dict[str, object]]] = defaultdict(list)
    for profile in profiles:
        path = str(profile.get('path') or '')
        if not path:
            continue
        stem = Path(path).stem
        token = stem.lower()
        if len(token) < 4 or token in GENERIC_FRAGMENTATION_STEMS:
            continue
        by_stem[token].append(profile)

    signals: List[Dict[str, object]] = []
    for stem, rows in sorted(by_stem.items(), key=lambda item: item[0]):
        files = sorted({str(item.get('path') or '') for item in rows if item.get('path')})
        domains = sorted(
            {str(item.get('domain') or '') for item in rows if str(item.get('domain') or '')}
        )
        if len(files) < 4 or len(domains) < 2:
            continue
        score = min(30, 8 + len(files) + max(0, len(domains) - 1) * 3)
        signals.append(
            {
                'key': '__domain__/core-architecture/mece-fragmentation/{0}'.format(stem),
                'path': None,
                'domain': 'core-architecture',
                'signal': 'mece_fragmentation',
                'score': score,
                'destructive_candidate': len(files) >= 8,
                'details': {
                    'stem': stem,
                    'file_count': len(files),
                    'domain_count': len(domains),
                    'sample_files': files[:8],
                    'domains': domains,
                },
                'action': 'unify-shared-substrate',
            }
        )
    return signals


def _collect_interface_fragmentation_signals(
    profiles: Sequence[Dict[str, object]],
) -> List[Dict[str, object]]:
    """Collect repeated public API symbol fragmentation (abstraction candidates)."""
    by_symbol: Dict[str, List[Dict[str, str]]] = defaultdict(list)
    for profile in profiles:
        path = str(profile.get('path') or '')
        if not path:
            continue
        names = profile.get('public_names')
        if not isinstance(names, list):
            continue
        domain = str(profile.get('domain') or _classify_domain(path))
        for raw in names:
            name = str(raw or '').strip()
            token = name.lower()
            if len(token) < 6:
                continue
            if token in GENERIC_SYMBOL_NAMES:
                continue
            by_symbol[token].append({'path': path, 'domain': domain})

    path_buckets: Dict[str, Dict[str, object]] = {}
    for symbol, rows in sorted(by_symbol.items(), key=lambda item: item[0]):
        files = sorted({str(item.get('path') or '') for item in rows if item.get('path')})
        domains = sorted(
            {str(item.get('domain') or '') for item in rows if str(item.get('domain') or '')}
        )
        if len(files) < 3 or len(domains) < 2:
            continue
        for path in files:
            bucket = path_buckets.get(path)
            if bucket is None:
                bucket = {
                    'path': path,
                    'domain': _classify_domain(path),
                    'symbol_count': 0,
                    'max_file_count': 0,
                    'max_domain_count': 0,
                    'sample_symbols': [],
                    'sample_paths': [],
                }
                path_buckets[path] = bucket
            bucket['symbol_count'] = int(bucket.get('symbol_count') or 0) + 1
            bucket['max_file_count'] = max(int(bucket.get('max_file_count') or 0), len(files))
            bucket['max_domain_count'] = max(int(bucket.get('max_domain_count') or 0), len(domains))
            sample_symbols = {str(item) for item in bucket.get('sample_symbols', [])}
            sample_symbols.add(symbol)
            bucket['sample_symbols'] = sorted(sample_symbols)[:8]
            sample_paths = {str(item) for item in bucket.get('sample_paths', [])}
            sample_paths.update(files[:8])
            bucket['sample_paths'] = sorted(sample_paths)[:8]

    signals: List[Dict[str, object]] = []
    for path, bucket in sorted(path_buckets.items(), key=lambda item: item[0]):
        symbol_count = int(bucket.get('symbol_count') or 0)
        max_file_count = int(bucket.get('max_file_count') or 0)
        max_domain_count = int(bucket.get('max_domain_count') or 0)
        score = min(
            26,
            8 + symbol_count * 2 + max_file_count + max(0, max_domain_count - 1) * 2,
        )
        signals.append(
            {
                'key': path,
                'path': path,
                'domain': str(bucket.get('domain') or _classify_domain(path)),
                'signal': 'interface_fragmentation',
                'score': score,
                'destructive_candidate': (
                    max_file_count >= 8 and max_domain_count >= 3 and symbol_count >= 2
                ),
                'details': {
                    'symbol_count': symbol_count,
                    'max_file_count': max_file_count,
                    'max_domain_count': max_domain_count,
                    'sample_symbols': list(bucket.get('sample_symbols') or []),
                    'sample_paths': list(bucket.get('sample_paths') or []),
                },
                'action': 'unify-shared-substrate',
            }
        )
    return signals


def _collect_ir_substrate_signals(profiles: Sequence[Dict[str, object]]) -> List[Dict[str, object]]:
    """Collect IR substrate opportunities from cross-domain pipeline/schema surfaces."""
    by_hint: Dict[str, List[Dict[str, object]]] = defaultdict(list)
    for profile in profiles:
        path = str(profile.get('path') or '')
        if not path:
            continue
        stem = Path(path).stem.lower()
        matched = [hint for hint in IR_STEM_HINTS if hint in stem]
        if not matched:
            continue
        entry = {
            'path': path,
            'domain': str(profile.get('domain') or _classify_domain(path)),
            'loc': int(profile.get('loc') or 0),
        }
        for hint in matched:
            by_hint[hint].append(entry)

    signals: List[Dict[str, object]] = []
    for hint, rows in sorted(by_hint.items(), key=lambda item: item[0]):
        files = sorted({str(item.get('path') or '') for item in rows if item.get('path')})
        domains = sorted(
            {str(item.get('domain') or '') for item in rows if str(item.get('domain') or '')}
        )
        max_loc = max(int(item.get('loc') or 0) for item in rows)
        if len(files) < 3 or len(domains) < 2:
            continue
        score = min(28, 8 + len(files) + len(domains) * 2 + max(0, (max_loc - 180) // 120))
        signals.append(
            {
                'key': '__domain__/core-architecture/ir-substrate/{0}'.format(hint),
                'path': None,
                'domain': 'core-architecture',
                'signal': 'ir_substrate_candidate',
                'score': score,
                'destructive_candidate': len(files) >= 6 and len(domains) >= 3,
                'details': {
                    'hint': hint,
                    'file_count': len(files),
                    'domain_count': len(domains),
                    'max_loc': max_loc,
                    'sample_files': files[:8],
                    'domains': domains,
                },
                'action': 'introduce-ir-substrate',
            }
        )
    return signals


def _collect_rust_offload_signals(profiles: Sequence[Dict[str, object]]) -> List[Dict[str, object]]:
    """Collect Python hotspots suitable for Rust offload pilot."""
    signals: List[Dict[str, object]] = []
    for profile in profiles:
        path = str(profile.get('path') or '')
        if not path or not path.startswith('packages/'):
            continue
        loc = int(profile.get('loc') or 0)
        branch_count = int(profile.get('branch_count') or 0)
        max_function_branches = int(profile.get('max_function_branches') or 0)
        functions = int(profile.get('functions') or 0)
        deprecated_hits = int(profile.get('deprecated_hits') or 0)
        if deprecated_hits > 0:
            continue
        if loc < 260 or functions < 6:
            continue
        if max_function_branches < 16 and (branch_count < 45 or functions < 10):
            continue
        score = min(
            26,
            8
            + max(0, (loc - 220) // 80)
            + max(0, (max_function_branches - 12) // 2)
            + branch_count // 40,
        )
        signals.append(
            {
                'key': path,
                'path': path,
                'domain': str(profile.get('domain') or _classify_domain(path)),
                'signal': 'rust_offload_candidate',
                'score': score,
                'destructive_candidate': loc >= 420 and max_function_branches >= 24,
                'details': {
                    'loc': loc,
                    'branch_count': branch_count,
                    'max_function_branches': max_function_branches,
                    'functions': functions,
                },
                'action': 'pilot-rust-offload',
            }
        )
    return signals


def _collect_layer_boundary_signals(
    profiles: Sequence[Dict[str, object]],
) -> List[Dict[str, object]]:
    """Collect cross-layer dependency violations (boundary hardening opportunities)."""
    signals: List[Dict[str, object]] = []
    for profile in profiles:
        path = str(profile.get('path') or '')
        if not path:
            continue
        modules = profile.get('import_modules')
        if not isinstance(modules, list):
            continue
        violations: Set[str] = set()
        for module in modules:
            token = str(module or '')
            if not token:
                continue
            if path.startswith('packages/') and _module_matches_prefix(token, 'scripts'):
                violations.add('packages-imports-scripts')
            if path.startswith('packages/') and _module_matches_prefix(token, 'tests'):
                violations.add('packages-imports-tests')
            if path.startswith(('scripts/', 'tools/', 'skills/')) and _module_matches_prefix(
                token, 'tests'
            ):
                violations.add('runtime-imports-tests')
        if not violations:
            continue
        score = min(24, 8 + len(violations) * 4 + len(modules) // 6)
        signals.append(
            {
                'key': path,
                'path': path,
                'domain': str(profile.get('domain') or _classify_domain(path)),
                'signal': 'layer_boundary_violation',
                'score': score,
                'destructive_candidate': len(violations) >= 2 and score >= 18,
                'details': {
                    'violations': sorted(violations),
                    'sample_imports': sorted(str(item) for item in modules[:8]),
                },
                'action': 'stabilize-boundary',
            }
        )
    return signals


def _module_matches_prefix(module: str, prefix: str) -> bool:
    """Return true when module token maps to a layer prefix."""
    normalized = module.strip('.')
    return (
        normalized == prefix
        or normalized.startswith(prefix + '.')
        or ('.' + prefix + '.') in normalized
    )


def _collect_style_drift_signals(profiles: Sequence[Dict[str, object]]) -> List[Dict[str, object]]:
    """Collect naming-style drift signals by directory."""
    stems_by_dir: Dict[str, List[str]] = defaultdict(list)
    for profile in profiles:
        path = str(profile.get('path') or '')
        if '/' not in path:
            continue
        directory = path.rsplit('/', 1)[0]
        stem = Path(path).stem
        stems_by_dir[directory].append(stem)

    signals: List[Dict[str, object]] = []
    for directory, stems in sorted(stems_by_dir.items(), key=lambda item: item[0]):
        total = len(stems)
        if total < 8:
            continue
        non_snake = [stem for stem in stems if NON_SNAKE_RE.match(stem) is None]
        if len(non_snake) < 2:
            continue
        ratio = len(non_snake) / float(total)
        if ratio < 0.20:
            continue
        score = min(20, 6 + len(non_snake) * 2 + int(ratio * 10))
        target = '{0}/**/*.py'.format(directory)
        signals.append(
            {
                'key': '__dir__/{0}'.format(directory),
                'path': target,
                'domain': _classify_domain(directory),
                'signal': 'style_drift',
                'score': score,
                'destructive_candidate': False,
                'details': {
                    'directory': directory,
                    'total_files': total,
                    'non_snake_files': len(non_snake),
                    'non_snake_ratio': round(ratio, 3),
                    'sample_stems': sorted(non_snake)[:8],
                },
                'action': 'normalize-module-layout',
            }
        )
    return signals


def _collect_ssot_shadow_signals(root: Path) -> List[Dict[str, object]]:
    """Collect SSOT shadow-surface signals for docs naming overlaps."""
    ssot: Dict[str, List[str]] = defaultdict(list)
    other_docs: Dict[str, List[str]] = defaultdict(list)
    ssot_titles: Dict[str, List[str]] = defaultdict(list)
    other_titles: Dict[str, List[str]] = defaultdict(list)
    for path in iter_repo_paths_by_suffix(root, suffixes=('.md',)):
        rel = _to_repo_relative(root, path)
        if not rel:
            continue
        if rel.startswith('var/'):
            continue
        if not rel.startswith('docs/'):
            continue
        name = Path(rel).name
        if name in SSOT_SHADOW_DOC_EXCLUDE:
            continue
        title_key = _markdown_primary_heading_key(path)
        if rel.startswith('docs/ssot/'):
            ssot[name].append(rel)
            if title_key:
                ssot_titles[title_key].append(rel)
        else:
            other_docs[name].append(rel)
            if title_key:
                other_titles[title_key].append(rel)

    signals: List[Dict[str, object]] = []
    overlap_names = sorted(set(ssot.keys()).intersection(other_docs.keys()))
    for name in overlap_names:
        ssot_paths = sorted(ssot.get(name, []))
        doc_paths = sorted(other_docs.get(name, []))
        overlap = len(ssot_paths) + len(doc_paths)
        if overlap < 3:
            continue
        score = min(22, 8 + overlap * 2)
        signals.append(
            {
                'key': '__domain__/docs-governance/ssot-shadow/{0}'.format(name.lower()),
                'path': None,
                'domain': 'docs-governance',
                'signal': 'ssot_shadow_surface',
                'score': score,
                'destructive_candidate': overlap >= 6,
                'details': {
                    'name': name,
                    'ssot_count': len(ssot_paths),
                    'docs_count': len(doc_paths),
                    'ssot_sample': ssot_paths[:4],
                    'docs_sample': doc_paths[:4],
                },
                'action': 'consolidate-ssot-authority',
            }
        )
    overlap_titles = sorted(set(ssot_titles.keys()).intersection(other_titles.keys()))
    for title_key in overlap_titles:
        ssot_paths = sorted(ssot_titles.get(title_key, []))
        doc_paths = sorted(other_titles.get(title_key, []))
        overlap = len(ssot_paths) + len(doc_paths)
        if overlap < 2:
            continue
        score = min(22, 7 + overlap * 3)
        signals.append(
            {
                'key': '__domain__/docs-governance/ssot-shadow-title/{0}'.format(
                    _slugify_shadow_key(title_key)
                ),
                'path': None,
                'domain': 'docs-governance',
                'signal': 'ssot_shadow_surface',
                'score': score,
                'destructive_candidate': overlap >= 5,
                'details': {
                    'title': title_key,
                    'ssot_count': len(ssot_paths),
                    'docs_count': len(doc_paths),
                    'ssot_sample': ssot_paths[:4],
                    'docs_sample': doc_paths[:4],
                },
                'action': 'consolidate-ssot-authority',
            }
        )
    return signals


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
        touched_ssot = any(path.startswith('docs/ssot/') for path in files)
        if not touched_ssot:
            continue
        non_ssot_docs = [
            path for path in files if path.startswith('docs/') and not path.startswith('docs/ssot/')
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
    best = opportunities[0]
    if isinstance(best, dict):
        key = str(best.get('key') or '')
        if key:
            selected.append(best)
            selected_keys.add(key)
    for principle in CORE_PRINCIPLES:
        for item in opportunities:
            if not isinstance(item, dict):
                continue
            key = str(item.get('key') or '')
            if not key or key in selected_keys:
                continue
            principles = item.get('principles')
            if not isinstance(principles, list):
                continue
            if principle in principles:
                selected.append(item)
                selected_keys.add(key)
                break
        if len(selected) >= top:
            return selected[:top]
    for item in opportunities:
        if not isinstance(item, dict):
            continue
        key = str(item.get('key') or '')
        if not key or key in selected_keys:
            continue
        selected.append(item)
        selected_keys.add(key)
        if len(selected) >= top:
            break
    selected.sort(key=lambda row: (-int(row.get('score') or 0), str(row.get('key') or '')))
    return selected[:top]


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
    try:
        lines = read_text(path, encoding='utf-8', errors='replace').splitlines()
    except OSError:
        return None
    index = 0
    while index < len(lines) and not lines[index].strip():
        index += 1
    if index < len(lines) and lines[index].strip() == '---':
        index += 1
        while index < len(lines):
            if lines[index].strip() == '---':
                index += 1
                break
            index += 1
    while index < len(lines):
        line = lines[index].strip()
        index += 1
        if not line:
            continue
        match = MARKDOWN_H1_RE.match(line)
        if not match:
            continue
        heading = match.group(1)
        heading = re.sub(r'[`*_~<>\[\]\(\)]', ' ', heading)
        heading = re.sub(r'\s+', ' ', heading).strip().lower()
        return heading or None
    return None


def _slugify_shadow_key(value: str) -> str:
    """Build stable slug token for SSOT shadow keys."""
    token = re.sub(r'[^a-z0-9]+', '-', value.lower()).strip('-')
    return token or 'unknown'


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
