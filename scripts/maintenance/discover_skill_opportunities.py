"""Discover and rank skill evolution opportunities from repo telemetry."""

# ============================================================================
# Imports
# ============================================================================

import json
import re
from datetime import datetime
from datetime import timedelta
from datetime import timezone
from pathlib import Path
from types import SimpleNamespace
from typing import Dict
from typing import Iterable
from typing import List
from typing import Optional
from typing import Tuple
from xml.etree import ElementTree as ET

from di_effect_tooling.cli.config import CONFIG_OPTION
from di_effect_tooling.cli.config import CONFIG_SECTION_OPTION
from di_effect_tooling.cli.config import LOG_JSON_OPTION
from di_effect_tooling.cli.config import apply_cli_options
from di_effect_tooling.cli.output import emit_line
from di_effect_tooling.cli.runtime import run_app
from di_effect_tooling.cli.runtime import typer
from di_effect_tooling.repo.bootstrap import bootstrap_script
from di_effect_tooling.repo.root import repo_root
from di_effect_tooling.workflow.jsonio import load_json_object
from di_effect_tooling.workflow.jsonio import load_jsonl_objects
from di_effect_tooling.workflow.jsonio import utc_now_timestamp
from di_effect_tooling.workflow.opportunity_decision import build_linear_utility
from di_effect_tooling.workflow.opportunity_decision import build_selection_trace
from di_effect_tooling.workflow.opportunity_trends import apply_score_trends
from di_effect_tooling.workflow.opportunity_trends import build_previous_item_map
from di_effect_tooling.workflow.telemetry import clamp_float
from di_effect_tooling.workflow.telemetry import parse_float
from di_effect_tooling.workflow.telemetry import parse_utc_timestamp

# ============================================================================
# Config
# ============================================================================

SCRIPT_ROOT = bootstrap_script(Path(__file__))
TARGET_COVERAGE_DEFAULT = 0.95
WINDOW_DAYS_DEFAULT = 14
TOP_DEFAULT = 12
COVERAGE_SIGNAL_FLOOR = 0.50
SCORING_WEIGHTS_PATH_DEFAULT = 'var/artifacts/skills/opportunity_weights.json'
DYNAMIC_DOMAIN_MIN_HITS = 2
SYNC_TASK_REPORT_PATH_DEFAULT = 'var/artifacts/skills/opportunity_tasks.json'
SYNC_TASK_HISTORY_GLOB_DEFAULT = 'var/artifacts/skills/history/opportunity_tasks_*.json'
SYNC_FEEDBACK_MIN_SAMPLES = 3

DEFAULT_SCORING_WEIGHTS = {
    'task_hit_weight': 3,
    'revisit_weight': 6,
    'gate_failure_weight': 10,
    'coverage_gap_weight': 100,
    'create_bonus': 8,
    'sync_pressure_weight': 4,
    'causality_divergence_weight': 5,
    'domain_multipliers': {},
}

DOMAIN_SKILL_MAP = {
    'coordination': 'di-effect-decp2-coordination',
    'docs-governance': 'di-effect-ssot-doc-governance',
    'mcp-profile': 'di-effect-mcp-profile-ops',
    'quality-gates': 'di-effect-quality-gate-triage',
    'feature-delivery': 'di-effect-feature-delivery',
    'skills-platform': 'di-effect-skill-evolution-ops',
}

PATH_DOMAIN_RULES = [
    (('docs/ssot/', 'docs/', 'rules/'), 'docs-governance'),
    (('tools/mcp/',), 'mcp-profile'),
    (('var/tools/agents/', '.config/tooling/agents/'), 'coordination'),
    (
        (
            'scripts/checks/',
            'scripts/run/run_policy',
            'scripts/run/run_tests',
            'scripts/run/run_changed_tests',
            'tests/',
            'pyproject.toml',
            'tox.ini',
        ),
        'quality-gates',
    ),
    (('skills/',), 'skills-platform'),
    (('packages/', 'examples/', 'tools/'), 'feature-delivery'),
]

TEXT_DOMAIN_KEYWORDS = {
    'coordination': ('decp', 'agent', 'claim', 'release', 'autopilot'),
    'docs-governance': ('ssot', 'doc', 'registry', 'guideline', 'adr'),
    'mcp-profile': ('mcp', 'profile', 'inspector', 'doctor', 'render'),
    'quality-gates': ('coverage', 'test', 'policy', 'lint', 'mypy', 'gate'),
    'skills-platform': ('skill', 'skills', 'agent instruction', 'opportunity'),
    'feature-delivery': ('package', 'module', 'api', 'refactor', 'feature'),
}

DOMAIN_HINT_RE = re.compile(r'domain=([a-z0-9-]{3,48})')

EVENT_TEXT_FIELDS = (
    'title',
    'goal',
    'reason',
    'summary',
    'message',
    'decision',
    'context',
)

DYNAMIC_ROOT_BLACKLIST = {
    '',
    '.config',
    '.github',
    '.idea',
    'artifacts',
    'cache',
    'changes',
    'config',
    'configs',
    'data',
    'docs',
    'examples',
    'reports',
    'rules',
    'scripts',
    'skills',
    'src',
    'test',
    'tests',
    'tmp',
    'tools',
    'var',
}

SECOND_SEGMENT_DYNAMIC_ROOTS = {
    'domains',
    'pipelines',
    'services',
}

SYNC_POSITIVE_STATUSES = {'created', 'reopened', 'planned'}
SYNC_NEGATIVE_STATUSES = {'failed'}
SYNC_LOW_SIGNAL_SKIP_REASONS = {
    'below_score_threshold',
    'below_priority_threshold',
    'below_confidence',
    'below_roi',
    'not_promotion_ready',
    'not_reopen_eligible',
}
SYNC_PRESSURE_SKIP_REASONS = {
    'not_promotion_ready',
    'not_reopen_eligible',
    'canary_create_limited',
    'max_actions_reached',
}
CAUSALITY_HISTORY_GLOB_DEFAULT = '*/skill-opportunity-causality.json'

# ============================================================================
# CLI
# ============================================================================

app = typer.Typer(help='Discover and rank skill evolution opportunities.', add_completion=False)


@app.command()
def run(  # noqa: PLR0913
    ctx: typer.Context,
    skills_root: str = typer.Option(
        'skills',
        '--skills-root',
        help='Skills directory root.',
    ),
    evidence_root: str = typer.Option(
        'var/evidence',
        '--evidence-root',
        help='Evidence directory root used for assumptions scan.',
    ),
    events_path: str = typer.Option(
        'var/tools/agents/events.log',
        '--events-path',
        help='DECP-2 events log path (jsonl).',
    ),
    tests_summary_path: str = typer.Option(
        'var/reports/tests/summary.json',
        '--tests-summary-path',
        help='Test summary json path.',
    ),
    coverage_xml_path: str = typer.Option(
        'var/reports/tests/coverage.xml',
        '--coverage-xml-path',
        help='Coverage xml path.',
    ),
    output_json: str = typer.Option(
        'var/artifacts/skills/opportunities.json',
        '--output-json',
        help='Latest opportunity report json path.',
    ),
    output_markdown: str = typer.Option(
        'var/artifacts/skills/opportunities.md',
        '--output-markdown',
        help='Latest opportunity report markdown path.',
    ),
    scoring_weights_path: str = typer.Option(
        SCORING_WEIGHTS_PATH_DEFAULT,
        '--scoring-weights-path',
        help='Scoring weights JSON path from tune_skill_opportunity_weights.',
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
        help='Coverage target as ratio (0-1).',
    ),
    config_path: Optional[str] = CONFIG_OPTION,
    config_section: Optional[str] = CONFIG_SECTION_OPTION,
    log_json: bool = LOG_JSON_OPTION,
) -> int:
    """Run opportunity discovery and write reports."""
    args = SimpleNamespace(
        skills_root=skills_root,
        evidence_root=evidence_root,
        events_path=events_path,
        tests_summary_path=tests_summary_path,
        coverage_xml_path=coverage_xml_path,
        output_json=output_json,
        output_markdown=output_markdown,
        scoring_weights_path=scoring_weights_path,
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
    payload = _build_report(
        root=root,
        skills_root=root / args.skills_root,
        evidence_root=root / args.evidence_root,
        events_path=root / args.events_path,
        tests_summary_path=root / args.tests_summary_path,
        coverage_xml_path=root / args.coverage_xml_path,
        previous_report_path=output_json_path,
        scoring_weights_path=root / args.scoring_weights_path,
        window_days=args.window_days,
        top=args.top,
        target_coverage=args.target_coverage,
    )
    _write_report(payload, output_json_path, output_markdown_path)
    emit_line(
        'Skill opportunities: {0} item(s), output={1}'.format(
            len(payload.get('opportunities', [])),
            output_json_path,
        )
    )
    return 0


# ============================================================================
# Helpers
# ============================================================================


def _build_report(
    *,
    root: Path,
    skills_root: Path,
    evidence_root: Path,
    events_path: Path,
    tests_summary_path: Path,
    coverage_xml_path: Path,
    previous_report_path: Path,
    window_days: int,
    top: int,
    target_coverage: float,
    scoring_weights_path: Optional[Path] = None,
) -> Dict[str, object]:
    """Build the opportunity report payload."""
    skill_catalog = _load_skill_catalog(skills_root)
    previous_payload = _load_json(output_path=previous_report_path)
    effective_scoring_path = scoring_weights_path or (root / SCORING_WEIGHTS_PATH_DEFAULT)
    scoring_payload = _load_json(output_path=effective_scoring_path)
    scoring = _load_scoring_weights(effective_scoring_path)
    outcome_stats = _extract_outcome_stats(scoring_payload)
    sync_feedback = _load_sync_feedback_weights(
        root=root,
        window_days=window_days,
        latest_report_path=root / SYNC_TASK_REPORT_PATH_DEFAULT,
        history_glob=SYNC_TASK_HISTORY_GLOB_DEFAULT,
    )
    sync_pressure = _load_sync_pressure_signals(
        root=root,
        window_days=window_days,
        latest_report_path=root / SYNC_TASK_REPORT_PATH_DEFAULT,
        history_glob=SYNC_TASK_HISTORY_GLOB_DEFAULT,
    )
    causality_feedback = _load_causality_signals(
        evidence_root=evidence_root,
        window_days=window_days,
        history_glob=CAUSALITY_HISTORY_GLOB_DEFAULT,
    )
    cutoff = datetime.now(timezone.utc) - timedelta(days=window_days)
    domain_signals = _init_domain_signals()

    event_rows = _load_jsonl(events_path)
    _apply_event_signals(domain_signals, event_rows, cutoff)

    assumptions = _load_assumptions(evidence_root)
    _apply_assumption_signals(domain_signals, assumptions)

    quality = _collect_quality_signals(
        tests_summary_path=tests_summary_path,
        coverage_xml_path=coverage_xml_path,
        target_coverage=target_coverage,
    )
    _apply_quality_signals(domain_signals, quality)
    _apply_sync_pressure_signals(domain_signals, sync_pressure)
    _apply_causality_signals(domain_signals, causality_feedback)

    opportunities = _rank_opportunities(
        domain_signals=domain_signals,
        existing_skills=skill_catalog,
        scoring=scoring,
        outcome_stats=outcome_stats,
        top=top,
        previous_payload=previous_payload,
        adaptive_domain_weights=sync_feedback.get('weights')
        if isinstance(sync_feedback.get('weights'), dict)
        else {},
    )
    _apply_trends(opportunities, previous_payload)
    _apply_stability(opportunities, previous_payload)
    metrics = _build_metrics(opportunities, previous_payload)

    return {
        'generated_at': _utc_now(),
        'window_days': window_days,
        'inputs': {
            'root': str(root),
            'skills_root': str(skills_root),
            'evidence_root': str(evidence_root),
            'events_path': str(events_path),
            'tests_summary_path': str(tests_summary_path),
            'coverage_xml_path': str(coverage_xml_path),
            'scoring_weights_path': str(effective_scoring_path),
            'sync_task_report_path': str(root / SYNC_TASK_REPORT_PATH_DEFAULT),
            'sync_task_history_glob': SYNC_TASK_HISTORY_GLOB_DEFAULT,
            'causality_history_glob': CAUSALITY_HISTORY_GLOB_DEFAULT,
        },
        'skills': sorted(skill_catalog.keys()),
        'scoring': scoring,
        'outcome_stats': outcome_stats,
        'sync_feedback': sync_feedback,
        'sync_pressure': sync_pressure,
        'causality_feedback': causality_feedback,
        'quality': quality,
        'metrics': metrics,
        'opportunities': opportunities,
    }


def _load_skill_catalog(skills_root: Path) -> Dict[str, Dict[str, str]]:
    """Load available skills from SKILL.md frontmatter."""
    catalog: Dict[str, Dict[str, str]] = {}
    if not skills_root.exists():
        return catalog
    for entry in sorted(skills_root.iterdir()):
        if not entry.is_dir():
            continue
        skill_md = entry / 'SKILL.md'
        if not skill_md.exists():
            continue
        frontmatter = _parse_frontmatter(skill_md)
        name = frontmatter.get('name') or entry.name
        catalog[name] = {
            'path': str(skill_md),
            'description': frontmatter.get('description', ''),
        }
    return catalog


def _parse_frontmatter(path: Path) -> Dict[str, str]:
    """Parse simple YAML frontmatter fields from SKILL.md."""
    text = path.read_text(encoding='utf-8')
    lines = text.splitlines()
    if len(lines) < 3 or lines[0].strip() != '---':
        return {}
    payload: Dict[str, str] = {}
    for line in lines[1:]:
        if line.strip() == '---':
            break
        if ':' not in line:
            continue
        key, value = line.split(':', 1)
        payload[key.strip()] = value.strip().strip('"')
    return payload


def _load_jsonl(path: Path) -> List[Dict[str, object]]:
    """Load JSONL rows from path."""
    return load_jsonl_objects(path)


def _load_assumptions(evidence_root: Path) -> List[Dict[str, object]]:
    """Load assumption records from evidence directories."""
    rows: List[Dict[str, object]] = []
    if not evidence_root.exists():
        return rows
    for path in evidence_root.rglob('assumptions.json'):
        try:
            payload = json.loads(path.read_text(encoding='utf-8'))
        except ValueError:
            continue
        if not isinstance(payload, list):
            continue
        for item in payload:
            if isinstance(item, dict):
                rows.append(item)
    return rows


def _collect_quality_signals(
    *,
    tests_summary_path: Path,
    coverage_xml_path: Path,
    target_coverage: float,
) -> Dict[str, object]:
    """Collect gate and coverage signals from test reports."""
    status = 'missing'
    gate_failures = 0
    failed_tests = 0
    if tests_summary_path.exists():
        summary = _load_json(output_path=tests_summary_path)
        status = str(summary.get('status') or 'unknown')
        exit_code = int(summary.get('exit_code') or 0)
        outcomes = summary.get('outcomes')
        if isinstance(outcomes, dict):
            failed_tests = int(outcomes.get('failed') or 0) + int(outcomes.get('error') or 0)
        if exit_code != 0 or failed_tests > 0:
            gate_failures = 1
    coverage_ratio = None
    coverage_gap = 0.0
    hotspots: List[Dict[str, object]] = []
    if coverage_xml_path.exists():
        coverage_ratio, hotspots = _extract_coverage_hotspots(coverage_xml_path)
        if (
            coverage_ratio is not None
            and coverage_ratio >= COVERAGE_SIGNAL_FLOOR
            and coverage_ratio < target_coverage
        ):
            coverage_gap = round(target_coverage - coverage_ratio, 6)
        elif coverage_ratio is not None and coverage_ratio < COVERAGE_SIGNAL_FLOOR:
            hotspots = []
    return {
        'status': status,
        'gate_failures': gate_failures,
        'failed_tests': failed_tests,
        'coverage_ratio': coverage_ratio,
        'target_coverage': target_coverage,
        'coverage_signal_floor': COVERAGE_SIGNAL_FLOOR,
        'coverage_gap': coverage_gap,
        'hotspots': hotspots,
    }


def _extract_coverage_hotspots(path: Path) -> Tuple[Optional[float], List[Dict[str, object]]]:
    """Extract total coverage and top missed-line hotspots from coverage XML."""
    try:
        root = ET.fromstring(path.read_text(encoding='utf-8'))
    except ET.ParseError:
        return None, []
    ratio = _safe_float(root.attrib.get('line-rate'))
    misses_by_file: Dict[str, int] = {}
    for class_node in root.findall('.//class'):
        filename = str(class_node.attrib.get('filename') or '').strip()
        if not filename:
            continue
        missed = 0
        for line_node in class_node.findall('./lines/line'):
            hits = int(line_node.attrib.get('hits') or 0)
            if hits == 0:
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


def _init_domain_signals() -> Dict[str, Dict[str, object]]:
    """Initialize per-domain signal buckets."""
    domains = set(DOMAIN_SKILL_MAP.keys()) | {'general'}
    result: Dict[str, Dict[str, object]] = {}
    for domain in sorted(domains):
        _ensure_domain_bucket(result, domain)
    return result


def _ensure_domain_bucket(
    domain_signals: Dict[str, Dict[str, object]],
    domain: str,
) -> Dict[str, object]:
    """Ensure a domain bucket exists and return it."""
    bucket = domain_signals.get(domain)
    if isinstance(bucket, dict):
        return bucket
    bucket = {
        'task_hits': 0,
        'text_hits': 0,
        'blocked_hits': 0,
        'conflict_hits': 0,
        'dynamic_hits': 0,
        'revisit_hits': 0,
        'sync_pressure_hits': 0,
        'sync_noise_hits': 0,
        'sync_failed_hits': 0,
        'causality_diverged_hits': 0,
        'causality_aligned_hits': 0,
        'causality_shift_hits': 0,
        'gate_failures': 0,
        'coverage_gap': 0.0,
        'dynamic_domain': domain not in DOMAIN_SKILL_MAP and domain != 'general',
        'samples': [],
    }
    domain_signals[domain] = bucket
    return bucket


def _apply_event_signals(
    domain_signals: Dict[str, Dict[str, object]],
    rows: Iterable[Dict[str, object]],
    cutoff: datetime,
) -> None:
    """Apply task and file activity signals from events."""
    for row in rows:
        ts = _parse_ts(str(row.get('ts') or ''))
        if ts is not None and ts < cutoff:
            continue
        event_domains = set()
        files = _extract_event_files(row)
        for file_path in files:
            domain = _classify_path(file_path)
            if domain == 'general':
                inferred = _infer_emerging_domain_from_path(file_path)
                if inferred:
                    domain = inferred
            bucket = _ensure_domain_bucket(domain_signals, domain)
            event_domains.add(domain)
            if domain not in DOMAIN_SKILL_MAP and domain != 'general':
                bucket['dynamic_hits'] = int(bucket.get('dynamic_hits') or 0) + 1
            _add_sample(bucket, file_path)

        event_text = _extract_event_text(row)
        text_domain = _classify_text(event_text)
        if text_domain == 'general':
            inferred_text_domain = _infer_emerging_domain_from_text(event_text)
            if inferred_text_domain:
                text_domain = inferred_text_domain
        if text_domain != 'general':
            text_bucket = _ensure_domain_bucket(domain_signals, text_domain)
            text_bucket['text_hits'] = int(text_bucket.get('text_hits') or 0) + 1
            event_domains.add(text_domain)
            if text_domain not in DOMAIN_SKILL_MAP:
                text_bucket['dynamic_hits'] = int(text_bucket.get('dynamic_hits') or 0) + 1
            _add_sample(text_bucket, 'event-text: {0}'.format(event_text[:140]))

        if len(event_domains) > 1:
            conflict_size = len(event_domains) - 1
            for domain in event_domains:
                bucket = _ensure_domain_bucket(domain_signals, domain)
                bucket['conflict_hits'] = int(bucket.get('conflict_hits') or 0) + conflict_size
                _add_sample(bucket, 'domain-conflict: {0}'.format(','.join(sorted(event_domains))))

        if _event_is_blocked(row):
            blocked_domains = event_domains or {text_domain}
            for domain in blocked_domains:
                bucket = _ensure_domain_bucket(domain_signals, domain)
                bucket['blocked_hits'] = int(bucket.get('blocked_hits') or 0) + 1
                _add_sample(bucket, 'blocked event')

        for domain in event_domains:
            bucket = _ensure_domain_bucket(domain_signals, domain)
            bucket['task_hits'] = int(bucket.get('task_hits') or 0) + 1


def _apply_assumption_signals(
    domain_signals: Dict[str, Dict[str, object]],
    assumptions: Iterable[Dict[str, object]],
) -> None:
    """Apply revisit assumption signals."""
    for item in assumptions:
        if not bool(item.get('revisit')):
            continue
        text = ' '.join(
            [
                str(item.get('context') or ''),
                str(item.get('decision') or ''),
                str(item.get('reason') or ''),
            ]
        )
        domain = _classify_text(text)
        bucket = _ensure_domain_bucket(domain_signals, domain)
        bucket['revisit_hits'] = int(bucket.get('revisit_hits') or 0) + 1
        _add_sample(bucket, 'assumption: {0}'.format(text.strip()[:140]))


def _apply_quality_signals(
    domain_signals: Dict[str, Dict[str, object]],
    quality: Dict[str, object],
) -> None:
    """Apply quality gate and coverage signals to quality domain."""
    bucket = _ensure_domain_bucket(domain_signals, 'quality-gates')
    bucket['gate_failures'] = int(quality.get('gate_failures') or 0)
    bucket['coverage_gap'] = float(quality.get('coverage_gap') or 0.0)
    for hotspot in quality.get('hotspots', []):
        if not isinstance(hotspot, dict):
            continue
        file_path = str(hotspot.get('file') or '')
        missed = int(hotspot.get('missed_lines') or 0)
        _add_sample(bucket, 'coverage hotspot: {0} ({1} missed)'.format(file_path, missed))


def _apply_sync_pressure_signals(
    domain_signals: Dict[str, Dict[str, object]],
    sync_pressure: Dict[str, object],
) -> None:
    """Apply sync execution pressure/noise signals to each domain."""
    domain_stats = sync_pressure.get('domain_stats')
    if not isinstance(domain_stats, dict):
        return
    for domain, stats in domain_stats.items():
        if not isinstance(stats, dict):
            continue
        bucket = _ensure_domain_bucket(domain_signals, str(domain))
        pressure_hits = int(stats.get('pressure_hits') or 0)
        noise_hits = int(stats.get('noise_hits') or 0)
        failed_hits = int(stats.get('failed_hits') or 0)
        success_hits = int(stats.get('success_hits') or 0)
        if pressure_hits > 0:
            bucket['sync_pressure_hits'] = (
                int(bucket.get('sync_pressure_hits') or 0) + pressure_hits
            )
            _add_sample(bucket, 'sync pressure: {0}'.format(pressure_hits))
        if noise_hits > 0:
            bucket['sync_noise_hits'] = int(bucket.get('sync_noise_hits') or 0) + noise_hits
            _add_sample(bucket, 'sync noise: {0}'.format(noise_hits))
        if failed_hits > 0:
            bucket['sync_failed_hits'] = int(bucket.get('sync_failed_hits') or 0) + failed_hits
            _add_sample(bucket, 'sync failed: {0}'.format(failed_hits))
        if success_hits > 0:
            _add_sample(bucket, 'sync success: {0}'.format(success_hits))


def _apply_causality_signals(
    domain_signals: Dict[str, Dict[str, object]],
    causality_feedback: Dict[str, object],
) -> None:
    """Apply causal drift/alignment signals from unattended evidence."""
    domain_stats = causality_feedback.get('domain_stats')
    if not isinstance(domain_stats, dict):
        return
    for domain, stats in domain_stats.items():
        if not isinstance(stats, dict):
            continue
        bucket = _ensure_domain_bucket(domain_signals, str(domain))
        diverged_hits = int(stats.get('diverged_hits') or 0)
        aligned_hits = int(stats.get('aligned_hits') or 0)
        shift_hits = int(stats.get('shift_hits') or 0)
        if diverged_hits > 0:
            bucket['causality_diverged_hits'] = (
                int(bucket.get('causality_diverged_hits') or 0) + diverged_hits
            )
            _add_sample(bucket, 'causality diverged: {0}'.format(diverged_hits))
        if aligned_hits > 0:
            bucket['causality_aligned_hits'] = (
                int(bucket.get('causality_aligned_hits') or 0) + aligned_hits
            )
            _add_sample(bucket, 'causality aligned: {0}'.format(aligned_hits))
        if shift_hits > 0:
            bucket['causality_shift_hits'] = (
                int(bucket.get('causality_shift_hits') or 0) + shift_hits
            )
            _add_sample(bucket, 'causality shift: {0}'.format(shift_hits))


def _load_sync_pressure_signals(
    *,
    root: Path,
    window_days: int,
    latest_report_path: Path,
    history_glob: str,
) -> Dict[str, object]:
    """Load per-domain execution pressure from task sync reports."""
    cutoff = datetime.now(timezone.utc) - timedelta(days=window_days)
    stats: Dict[str, Dict[str, int]] = {}
    paths: List[Path] = []
    if latest_report_path.exists():
        paths.append(latest_report_path)
    paths.extend(sorted(root.glob(history_glob)))
    for path in paths:
        payload = _load_json(output_path=path)
        generated_at = _parse_ts(str(payload.get('generated_at') or ''))
        if generated_at is not None and generated_at < cutoff:
            continue
        _collect_sync_pressure_stats(payload, stats)

    domain_stats: Dict[str, Dict[str, int]] = {}
    totals = {
        'pressure_hits': 0,
        'noise_hits': 0,
        'failed_hits': 0,
        'success_hits': 0,
    }
    for domain, bucket in sorted(stats.items(), key=lambda item: item[0]):
        pressure_hits = int(bucket.get('pressure_hits') or 0)
        noise_hits = int(bucket.get('noise_hits') or 0)
        failed_hits = int(bucket.get('failed_hits') or 0)
        success_hits = int(bucket.get('success_hits') or 0)
        samples = pressure_hits + noise_hits + failed_hits + success_hits
        if samples <= 0:
            continue
        domain_stats[domain] = {
            'samples': samples,
            'pressure_hits': pressure_hits,
            'noise_hits': noise_hits,
            'failed_hits': failed_hits,
            'success_hits': success_hits,
        }
        totals['pressure_hits'] += pressure_hits
        totals['noise_hits'] += noise_hits
        totals['failed_hits'] += failed_hits
        totals['success_hits'] += success_hits
    return {
        'window_days': window_days,
        'domain_count': len(domain_stats),
        'domain_stats': domain_stats,
        'totals': totals,
    }


def _collect_sync_pressure_stats(
    payload: Dict[str, object],
    stats: Dict[str, Dict[str, int]],
) -> None:
    """Collect execution pressure and noise from one sync report payload."""
    actions = payload.get('actions')
    if isinstance(actions, list):
        for row in actions:
            if not isinstance(row, dict):
                continue
            domain = _slug(str(row.get('domain') or ''))
            if not domain:
                continue
            bucket = _ensure_sync_pressure_bucket(stats, domain)
            status = str(row.get('status') or '').strip().lower()
            if status in SYNC_NEGATIVE_STATUSES:
                bucket['failed_hits'] += 1
            elif status in SYNC_POSITIVE_STATUSES:
                bucket['success_hits'] += 1
    planning = payload.get('planning')
    if isinstance(planning, dict):
        skipped = planning.get('skipped')
        if isinstance(skipped, list):
            for row in skipped:
                if not isinstance(row, dict):
                    continue
                domain = _slug(str(row.get('domain') or ''))
                if not domain:
                    continue
                bucket = _ensure_sync_pressure_bucket(stats, domain)
                reason = str(row.get('reason') or '').strip()
                if reason in SYNC_PRESSURE_SKIP_REASONS:
                    bucket['pressure_hits'] += 1
                elif reason in SYNC_LOW_SIGNAL_SKIP_REASONS:
                    bucket['noise_hits'] += 1


def _ensure_sync_pressure_bucket(
    stats: Dict[str, Dict[str, int]],
    domain: str,
) -> Dict[str, int]:
    """Ensure sync-pressure stats bucket."""
    bucket = stats.get(domain)
    if isinstance(bucket, dict):
        return bucket
    bucket = {'pressure_hits': 0, 'noise_hits': 0, 'failed_hits': 0, 'success_hits': 0}
    stats[domain] = bucket
    return bucket


def _load_causality_signals(
    *,
    evidence_root: Path,
    window_days: int,
    history_glob: str,
) -> Dict[str, object]:
    """Load per-domain causality feedback from unattended evidence reports."""
    cutoff = datetime.now(timezone.utc) - timedelta(days=window_days)
    stats: Dict[str, Dict[str, int]] = {}
    files_considered = 0
    for path in sorted(evidence_root.glob(history_glob)):
        payload = _load_json(output_path=path)
        generated_at = _parse_ts(str(payload.get('generated_at') or ''))
        if generated_at is not None and generated_at < cutoff:
            continue
        _collect_causality_stats(payload, stats)
        files_considered += 1
    domain_stats: Dict[str, Dict[str, int]] = {}
    totals = {'diverged_hits': 0, 'aligned_hits': 0, 'shift_hits': 0}
    for domain, bucket in sorted(stats.items(), key=lambda item: item[0]):
        diverged_hits = int(bucket.get('diverged_hits') or 0)
        aligned_hits = int(bucket.get('aligned_hits') or 0)
        shift_hits = int(bucket.get('shift_hits') or 0)
        samples = diverged_hits + aligned_hits + shift_hits
        if samples <= 0:
            continue
        domain_stats[domain] = {
            'samples': samples,
            'diverged_hits': diverged_hits,
            'aligned_hits': aligned_hits,
            'shift_hits': shift_hits,
        }
        totals['diverged_hits'] += diverged_hits
        totals['aligned_hits'] += aligned_hits
        totals['shift_hits'] += shift_hits
    return {
        'window_days': window_days,
        'files_considered': files_considered,
        'domain_count': len(domain_stats),
        'domain_stats': domain_stats,
        'totals': totals,
    }


def _collect_causality_stats(
    payload: Dict[str, object],
    stats: Dict[str, Dict[str, int]],
) -> None:
    """Collect divergence/alignment counts from one causality report."""
    links = payload.get('inferred_links')
    if isinstance(links, list):
        for row in links:
            if not isinstance(row, dict):
                continue
            domain = _slug(str(row.get('domain') or ''))
            if not domain:
                continue
            relation = str(row.get('relation') or '').strip().lower()
            bucket = _ensure_causality_bucket(stats, domain)
            if relation == 'diverged':
                bucket['diverged_hits'] += 1
            elif relation == 'aligned':
                bucket['aligned_hits'] += 1
    ranking_deltas = payload.get('ranking_deltas')
    if isinstance(ranking_deltas, list):
        for row in ranking_deltas:
            if not isinstance(row, dict):
                continue
            domain = _slug(str(row.get('domain') or ''))
            if not domain:
                continue
            state = str(row.get('state') or '').strip().lower()
            if state in {'', 'stable'}:
                continue
            bucket = _ensure_causality_bucket(stats, domain)
            bucket['shift_hits'] += 1


def _ensure_causality_bucket(
    stats: Dict[str, Dict[str, int]],
    domain: str,
) -> Dict[str, int]:
    """Ensure causality stats bucket."""
    bucket = stats.get(domain)
    if isinstance(bucket, dict):
        return bucket
    bucket = {'diverged_hits': 0, 'aligned_hits': 0, 'shift_hits': 0}
    stats[domain] = bucket
    return bucket


def _rank_opportunities(
    *,
    domain_signals: Dict[str, Dict[str, object]],
    existing_skills: Dict[str, Dict[str, str]],
    scoring: Dict[str, object],
    outcome_stats: Dict[str, object],
    top: int,
    previous_payload: Optional[Dict[str, object]] = None,
    adaptive_domain_weights: Optional[Dict[str, float]] = None,
) -> List[Dict[str, object]]:
    """Rank domain signals into create/update opportunities."""
    opportunities: List[Dict[str, object]] = []
    previous_map = _previous_opportunity_map(previous_payload or {})
    adaptive_weights = adaptive_domain_weights if isinstance(adaptive_domain_weights, dict) else {}
    for domain, signals in domain_signals.items():
        if domain == 'general':
            continue
        task_hits = int(signals['task_hits'])
        text_hits = int(signals.get('text_hits') or 0)
        blocked_hits = int(signals.get('blocked_hits') or 0)
        conflict_hits = int(signals.get('conflict_hits') or 0)
        dynamic_hits = int(signals.get('dynamic_hits') or 0)
        sync_pressure_hits = int(signals.get('sync_pressure_hits') or 0)
        sync_noise_hits = int(signals.get('sync_noise_hits') or 0)
        sync_failed_hits = int(signals.get('sync_failed_hits') or 0)
        causality_diverged_hits = int(signals.get('causality_diverged_hits') or 0)
        causality_aligned_hits = int(signals.get('causality_aligned_hits') or 0)
        causality_shift_hits = int(signals.get('causality_shift_hits') or 0)
        dynamic_domain = bool(signals.get('dynamic_domain'))
        revisit_hits = int(signals['revisit_hits'])
        gate_failures = int(signals['gate_failures'])
        coverage_gap = float(signals['coverage_gap'])
        blocked_weight = max(2, int(scoring.get('revisit_weight') or 0) // 2)
        blocked_score = blocked_hits * blocked_weight
        conflict_penalty_weight = max(1, int(scoring.get('task_hit_weight') or 0) // 2)
        conflict_penalty = round(conflict_hits * conflict_penalty_weight * 0.25)
        sync_pressure_weight = max(0, int(scoring.get('sync_pressure_weight') or 0))
        sync_pressure_score = (
            (sync_pressure_hits + 2 * sync_failed_hits) * sync_pressure_weight
            if sync_pressure_weight > 0
            else 0
        )
        sync_noise_penalty = (
            round(sync_noise_hits * max(1, sync_pressure_weight // 2))
            if sync_pressure_weight > 0
            else 0
        )
        causality_weight = max(0, int(scoring.get('causality_divergence_weight') or 0))
        causality_divergence_score = (
            causality_diverged_hits * causality_weight if causality_weight > 0 else 0
        )
        causality_shift_score = (
            causality_shift_hits * max(1, causality_weight // 2) if causality_weight > 0 else 0
        )
        causality_alignment_bonus = (
            causality_aligned_hits * max(1, causality_weight // 3) if causality_weight > 0 else 0
        )
        base_score = (
            task_hits * int(scoring.get('task_hit_weight') or 0)
            + text_hits
            + revisit_hits * int(scoring.get('revisit_weight') or 0)
            + blocked_score
            + gate_failures * int(scoring.get('gate_failure_weight') or 0)
            + round(coverage_gap * float(scoring.get('coverage_gap_weight') or 0.0))
            + sync_pressure_score
            + causality_divergence_score
            + causality_shift_score
            + causality_alignment_bonus
            - conflict_penalty
            - sync_noise_penalty
        )
        score = int(base_score)
        if dynamic_domain and dynamic_hits < DYNAMIC_DOMAIN_MIN_HITS:
            continue
        if score <= 0:
            continue
        target_skill = DOMAIN_SKILL_MAP.get(domain, '')
        has_skill = bool(target_skill and target_skill in existing_skills)
        action = 'update' if has_skill else 'create'
        suggested = target_skill or _suggest_skill_name(domain)
        if action == 'create':
            score += int(scoring.get('create_bonus') or 0)
        score_multiplier = _domain_multiplier(scoring, domain)
        adaptive_multiplier = _domain_adaptive_multiplier(adaptive_weights, domain)
        multiplier = _clamp(score_multiplier * adaptive_multiplier, 0.60, 1.50)
        score = round(score * multiplier)
        opportunity_id = '{0}:{1}:{2}'.format(action, suggested, domain)
        previous_item = previous_map.get(opportunity_id)
        confidence = _estimate_confidence(
            task_hits=task_hits,
            text_hits=text_hits,
            blocked_hits=blocked_hits,
            conflict_hits=conflict_hits,
            revisit_hits=revisit_hits,
            gate_failures=gate_failures,
            coverage_gap=coverage_gap,
            sync_pressure_hits=sync_pressure_hits,
            sync_noise_hits=sync_noise_hits,
            sync_failed_hits=sync_failed_hits,
            causality_diverged_hits=causality_diverged_hits,
            causality_aligned_hits=causality_aligned_hits,
            causality_shift_hits=causality_shift_hits,
            dynamic_domain=dynamic_domain,
            sample_count=len(signals['samples']) if isinstance(signals.get('samples'), list) else 0,
        )
        novelty = _estimate_novelty(
            action=action,
            dynamic_domain=dynamic_domain,
            task_hits=task_hits,
            text_hits=text_hits,
            blocked_hits=blocked_hits,
            revisit_hits=revisit_hits,
            sync_failed_hits=sync_failed_hits,
            causality_diverged_hits=causality_diverged_hits,
        )
        novelty_decay = _novelty_decay_factor(
            action=action,
            previous_item=previous_item,
        )
        novelty = round(_clamp(novelty * novelty_decay, 0.05, 0.95), 2)
        expected_roi = _estimate_expected_roi(
            domain=domain,
            action=action,
            dynamic_domain=dynamic_domain,
            revisit_hits=revisit_hits,
            blocked_hits=blocked_hits,
            gate_failures=gate_failures,
            sync_failed_hits=sync_failed_hits,
            causality_diverged_hits=causality_diverged_hits,
            causality_aligned_hits=causality_aligned_hits,
            outcome_stats=outcome_stats,
        )
        priority_score = _priority_score(
            score=score,
            confidence=confidence,
            novelty=novelty,
            expected_roi=expected_roi,
        )
        utility = build_linear_utility(
            positive_terms={
                'task_signal': task_hits * int(scoring.get('task_hit_weight') or 0),
                'text_signal': text_hits,
                'revisit_signal': revisit_hits * int(scoring.get('revisit_weight') or 0),
                'blocked_signal': blocked_score,
                'gate_failure_signal': gate_failures * int(scoring.get('gate_failure_weight') or 0),
                'coverage_gap_signal': round(
                    coverage_gap * float(scoring.get('coverage_gap_weight') or 0.0),
                    6,
                ),
                'sync_pressure_signal': sync_pressure_score,
                'causality_divergence_signal': causality_divergence_score,
                'causality_shift_signal': causality_shift_score,
                'causality_alignment_bonus': causality_alignment_bonus,
                'create_bonus': int(scoring.get('create_bonus') or 0) if action == 'create' else 0,
            },
            penalty_terms={
                'conflict_penalty': conflict_penalty,
                'sync_noise_penalty': sync_noise_penalty,
            },
            scale=multiplier,
        )
        opportunities.append(
            {
                'id': opportunity_id,
                'domain': domain,
                'action': action,
                'target_skill': target_skill if has_skill else None,
                'suggested_skill_name': suggested if action == 'create' else None,
                'score': score,
                'priority_score': priority_score,
                'score_multiplier': multiplier,
                'score_multiplier_base': score_multiplier,
                'adaptive_multiplier': adaptive_multiplier,
                'confidence': confidence,
                'novelty': novelty,
                'novelty_decay': novelty_decay,
                'expected_roi': expected_roi,
                'utility': utility,
                'utility_score': float(utility.get('utility_score') or 0.0),
                'signals': {
                    'task_hits': task_hits,
                    'text_hits': text_hits,
                    'blocked_hits': blocked_hits,
                    'conflict_hits': conflict_hits,
                    'revisit_hits': revisit_hits,
                    'sync_pressure_hits': sync_pressure_hits,
                    'sync_noise_hits': sync_noise_hits,
                    'sync_failed_hits': sync_failed_hits,
                    'causality_diverged_hits': causality_diverged_hits,
                    'causality_aligned_hits': causality_aligned_hits,
                    'causality_shift_hits': causality_shift_hits,
                    'gate_failures': gate_failures,
                    'coverage_gap': round(coverage_gap, 6),
                    'dynamic_hits': dynamic_hits,
                },
                'samples': list(signals['samples']),
                'rationale': _build_rationale(
                    domain=domain,
                    action=action,
                    task_hits=task_hits,
                    text_hits=text_hits,
                    blocked_hits=blocked_hits,
                    conflict_hits=conflict_hits,
                    revisit_hits=revisit_hits,
                    gate_failures=gate_failures,
                    coverage_gap=coverage_gap,
                    dynamic_hits=dynamic_hits,
                    conflict_penalty=conflict_penalty,
                    sync_pressure_score=sync_pressure_score,
                    sync_noise_penalty=sync_noise_penalty,
                    causality_divergence_score=causality_divergence_score,
                    causality_shift_score=causality_shift_score,
                    causality_alignment_bonus=causality_alignment_bonus,
                    score_multiplier=multiplier,
                    score_multiplier_base=score_multiplier,
                    adaptive_multiplier=adaptive_multiplier,
                    confidence=confidence,
                    novelty=novelty,
                    novelty_decay=novelty_decay,
                    expected_roi=expected_roi,
                ),
            }
        )
    opportunities.sort(
        key=lambda item: (
            -int(item.get('priority_score') or 0),
            -int(item['score']),
            str(item['id']),
        )
    )
    selected = opportunities[:top]
    for rank, item in enumerate(selected, start=1):
        utility = item.get('utility')
        if not isinstance(utility, dict):
            utility = {'utility_score': float(item.get('utility_score') or 0.0)}
        item['selection_trace'] = build_selection_trace(
            selected_by=['priority_score_rank'],
            utility=utility,
            details={
                'rank': rank,
                'top': top,
                'priority_score': int(item.get('priority_score') or 0),
                'score': int(item.get('score') or 0),
            },
        )
    return selected


def _apply_trends(
    opportunities: List[Dict[str, object]],
    previous_payload: Dict[str, object],
) -> None:
    """Attach trend labels based on previous report snapshot."""
    apply_score_trends(
        opportunities,
        previous_payload=previous_payload,
        key_field='id',
        delta_field='delta',
    )


def _apply_stability(
    opportunities: List[Dict[str, object]],
    previous_payload: Dict[str, object],
) -> None:
    """Attach stability and promotion readiness for unattended create actions."""
    previous = previous_payload.get('opportunities')
    previous_runs: Dict[str, int] = {}
    if isinstance(previous, list):
        for item in previous:
            if not isinstance(item, dict):
                continue
            item_id = str(item.get('id') or '')
            if not item_id:
                continue
            previous_runs[item_id] = int(item.get('stability_runs') or 1)

    for item in opportunities:
        item_id = str(item.get('id') or '')
        action = str(item.get('action') or 'update')
        domain = str(item.get('domain') or '')
        confidence = float(item.get('confidence', 0.0) or 0.0)
        dynamic_hits = 0
        signals = item.get('signals')
        if isinstance(signals, dict):
            dynamic_hits = int(signals.get('dynamic_hits') or 0)
        previous_run_count = previous_runs.get(item_id, 0)
        stability_runs = previous_run_count + 1 if previous_run_count > 0 else 1
        promotion_ready = True
        if action == 'create':
            promotion_ready = stability_runs >= 2 or confidence >= 0.80
            if dynamic_hits > 0 and domain not in DOMAIN_SKILL_MAP:
                promotion_ready = promotion_ready and stability_runs >= 2
        item['stability_runs'] = stability_runs
        item['promotion_ready'] = promotion_ready


def _build_metrics(
    opportunities: List[Dict[str, object]],
    previous_payload: Dict[str, object],
) -> Dict[str, int]:
    """Build summary metrics for dashboarding."""
    current_ids = {str(item.get('id') or '') for item in opportunities}
    previous_ids = set()
    previous = previous_payload.get('opportunities')
    if isinstance(previous, list):
        for item in previous:
            if isinstance(item, dict):
                previous_ids.add(str(item.get('id') or ''))
    previous_ids.discard('')
    current_ids.discard('')
    return {
        'current_count': len(current_ids),
        'new_count': len(current_ids - previous_ids),
        'resolved_count': len(previous_ids - current_ids),
        'persistent_count': len(current_ids & previous_ids),
    }


def _write_report(
    payload: Dict[str, object], output_json_path: Path, output_markdown_path: Path
) -> None:
    """Write latest report and history snapshots."""
    output_json_path.parent.mkdir(parents=True, exist_ok=True)
    output_markdown_path.parent.mkdir(parents=True, exist_ok=True)
    output_json_path.write_text(
        json.dumps(payload, indent=2, sort_keys=True, ensure_ascii=True) + '\n',
        encoding='utf-8',
    )
    output_markdown_path.write_text(_render_markdown(payload), encoding='utf-8')
    history_dir = output_json_path.parent / 'history'
    history_dir.mkdir(parents=True, exist_ok=True)
    stamp = datetime.now(timezone.utc).strftime('%Y%m%d_%H%M%S')
    history_path = history_dir / 'opportunities_{0}.json'.format(stamp)
    history_path.write_text(
        json.dumps(payload, indent=2, sort_keys=True, ensure_ascii=True) + '\n',
        encoding='utf-8',
    )


def _render_markdown(payload: Dict[str, object]) -> str:
    """Render markdown summary from report payload."""
    lines = []
    lines.append('# Skills Opportunity Report')
    lines.append('')
    lines.append('- Generated at: {0}'.format(payload.get('generated_at')))
    lines.append('- Window days: {0}'.format(payload.get('window_days')))
    metrics = payload.get('metrics', {})
    if isinstance(metrics, dict):
        lines.append('- Current opportunities: {0}'.format(metrics.get('current_count', 0)))
        lines.append('- New opportunities: {0}'.format(metrics.get('new_count', 0)))
        lines.append('- Resolved opportunities: {0}'.format(metrics.get('resolved_count', 0)))
    scoring = payload.get('scoring')
    if isinstance(scoring, dict):
        lines.append(
            '- Scoring weights: task={0}, revisit={1}, gate={2}, cov={3}, create={4}, sync={5}, causality={6}'.format(
                scoring.get('task_hit_weight', 0),
                scoring.get('revisit_weight', 0),
                scoring.get('gate_failure_weight', 0),
                scoring.get('coverage_gap_weight', 0),
                scoring.get('create_bonus', 0),
                scoring.get('sync_pressure_weight', 0),
                scoring.get('causality_divergence_weight', 0),
            )
        )
    lines.append('')
    lines.append('## Ranked Opportunities')
    lines.append('')
    lines.append(
        '| rank | priority | score | confidence | roi | runs | ready | trend | action | domain | target | key signals |'
    )
    lines.append('| ---: | ---: | ---: | ---: | ---: | ---: | --- | --- | --- | --- | --- | --- |')
    opportunities = payload.get('opportunities', [])
    if isinstance(opportunities, list) and opportunities:
        for idx, item in enumerate(opportunities, start=1):
            if not isinstance(item, dict):
                continue
            signals = item.get('signals', {})
            signal_text = '-'
            if isinstance(signals, dict):
                signal_text = 'tasks={0}, text={1}, blocked={2}, conflict={3}, revisit={4}, sync_p={5}, sync_f={6}, causal_d={7}, causal_s={8}, gate={9}, cov_gap={10}'.format(
                    signals.get('task_hits', 0),
                    signals.get('text_hits', 0),
                    signals.get('blocked_hits', 0),
                    signals.get('conflict_hits', 0),
                    signals.get('revisit_hits', 0),
                    signals.get('sync_pressure_hits', 0),
                    signals.get('sync_failed_hits', 0),
                    signals.get('causality_diverged_hits', 0),
                    signals.get('causality_shift_hits', 0),
                    signals.get('gate_failures', 0),
                    signals.get('coverage_gap', 0),
                )
            target = item.get('target_skill') or item.get('suggested_skill_name') or '-'
            lines.append(
                '| {0} | {1} | {2} | {3:.2f} | {4:.2f} | {5} | {6} | {7} | {8} | {9} | `{10}` | {11} |'.format(
                    idx,
                    item.get('priority_score', 0),
                    item.get('score', 0),
                    float(item.get('confidence', 0.0) or 0.0),
                    float(item.get('expected_roi', 0.0) or 0.0),
                    item.get('stability_runs', 1),
                    'yes' if bool(item.get('promotion_ready', True)) else 'no',
                    item.get('trend', 'new'),
                    item.get('action', '-'),
                    item.get('domain', '-'),
                    target,
                    signal_text,
                )
            )
    else:
        lines.append(
            '| 1 | 0 | 0 | 0.00 | 0.00 | 1 | yes | flat | monitor | general | `-` | no actionable signals |'
        )
    lines.append('')
    lines.append('## Automation Loop')
    lines.append('')
    lines.append(
        '- Tune weekly: `python -m scripts.maintenance.tune_skill_opportunity_weights --profile unattended`'
    )
    lines.append('- Run daily: `python -m scripts.maintenance.discover_skill_opportunities`')
    lines.append(
        '- Sync backlog: `python -m scripts.maintenance.sync_skill_evolution_tasks --apply`'
    )
    lines.append('- Consume output: `var/artifacts/skills/opportunities.json`')
    lines.append('- Task sync report: `var/artifacts/skills/opportunity_tasks.json`')
    lines.append('- Track trends: `var/artifacts/skills/history/`')
    return '\n'.join(lines) + '\n'


def _extract_event_files(row: Dict[str, object]) -> List[str]:
    """Extract file list from event row and payload."""
    files = row.get('files')
    if isinstance(files, list):
        return [str(item) for item in files if str(item).strip()]
    payload = row.get('payload')
    if isinstance(payload, dict):
        nested = payload.get('files')
        if isinstance(nested, list):
            return [str(item) for item in nested if str(item).strip()]
    return []


def _extract_event_text(row: Dict[str, object]) -> str:
    """Extract free-form event text fields for domain inference."""
    parts: List[str] = []
    for field in EVENT_TEXT_FIELDS:
        value = row.get(field)
        if isinstance(value, str) and value.strip():
            parts.append(value.strip())
    payload = row.get('payload')
    if isinstance(payload, dict):
        for field in EVENT_TEXT_FIELDS:
            value = payload.get(field)
            if isinstance(value, str) and value.strip():
                parts.append(value.strip())
        acceptance = payload.get('acceptance')
        if isinstance(acceptance, list):
            for item in acceptance:
                if isinstance(item, str) and item.strip():
                    parts.append(item.strip())
    text = ' '.join(parts)
    return re.sub(r'\s+', ' ', text).strip().lower()


def _event_is_blocked(row: Dict[str, object]) -> bool:
    """Return True when event indicates blocked state."""
    status = str(row.get('status') or '').strip().lower()
    if status == 'blocked':
        return True
    payload = row.get('payload')
    if isinstance(payload, dict):
        nested = str(payload.get('status') or '').strip().lower()
        if nested == 'blocked':
            return True
    return False


def _infer_emerging_domain_from_path(path: str) -> str:
    """Infer a candidate dynamic domain from an unmapped path."""
    normalized = path.replace('\\', '/').strip().lower().lstrip('./')
    if not normalized:
        return ''
    segments = [item for item in normalized.split('/') if item]
    if not segments:
        return ''
    if len(segments) == 1:
        # Ignore root-level filenames (justfile, README, dotfiles) to reduce noise.
        return ''
    root = segments[0]
    token = root
    if root in SECOND_SEGMENT_DYNAMIC_ROOTS and len(segments) > 1:
        token = segments[1]
    token = _slug(token)
    if token in DYNAMIC_ROOT_BLACKLIST or len(token) < 4:
        return ''
    return token


def _infer_emerging_domain_from_text(text: str) -> str:
    """Infer dynamic domain hint from free-form text."""
    if not text:
        return ''
    match = DOMAIN_HINT_RE.search(text)
    if not match:
        return ''
    token = _slug(match.group(1))
    if token in DYNAMIC_ROOT_BLACKLIST or token in DOMAIN_SKILL_MAP:
        return ''
    return token


def _classify_path(path: str) -> str:
    """Classify file path into a domain."""
    normalized = path.replace('\\', '/').strip().lower().lstrip('./')
    for prefixes, domain in PATH_DOMAIN_RULES:
        for prefix in prefixes:
            if normalized.startswith(prefix):
                return domain
    return 'general'


def _classify_text(text: str) -> str:
    """Classify free-form text into a domain by keyword."""
    lower = text.lower()
    match = DOMAIN_HINT_RE.search(lower)
    if match:
        return _slug(match.group(1))
    for domain, keywords in TEXT_DOMAIN_KEYWORDS.items():
        for keyword in keywords:
            if keyword in lower:
                return domain
    return 'general'


def _suggest_skill_name(domain: str) -> str:
    """Suggest a normalized skill name for a domain."""
    slug = re.sub(r'[^a-z0-9-]+', '-', domain.lower()).strip('-')
    if not slug:
        slug = 'general'
    return 'di-effect-{0}'.format(slug)


def _slug(value: str) -> str:
    """Normalize slug-like values."""
    return re.sub(r'[^a-z0-9-]+', '-', value.lower()).strip('-')


def _domain_multiplier(scoring: Dict[str, object], domain: str) -> float:
    """Return optional per-domain score multiplier from scoring profile."""
    multipliers = scoring.get('domain_multipliers')
    if not isinstance(multipliers, dict):
        return 1.0
    raw = multipliers.get(domain)
    if raw is None:
        return 1.0
    value = _safe_float(raw)
    if value is None:
        return 1.0
    return max(0.7, min(1.3, value))


def _estimate_confidence(  # noqa: PLR0913
    *,
    task_hits: int,
    text_hits: int,
    blocked_hits: int,
    conflict_hits: int,
    revisit_hits: int,
    gate_failures: int,
    coverage_gap: float,
    sync_pressure_hits: int,
    sync_noise_hits: int,
    sync_failed_hits: int,
    causality_diverged_hits: int,
    causality_aligned_hits: int,
    causality_shift_hits: int,
    dynamic_domain: bool,
    sample_count: int,
) -> float:
    """Estimate confidence of an opportunity from evidence breadth and depth."""
    evidence_points = (
        task_hits
        + text_hits
        + revisit_hits
        + blocked_hits
        + sync_pressure_hits
        + (2 * sync_failed_hits)
        + causality_diverged_hits
        + causality_aligned_hits
        + causality_shift_hits
        + (2 * gate_failures)
    )
    source_kinds = 0
    if task_hits > 0:
        source_kinds += 1
    if text_hits > 0:
        source_kinds += 1
    if revisit_hits > 0:
        source_kinds += 1
    if blocked_hits > 0:
        source_kinds += 1
    if gate_failures > 0 or coverage_gap > 0:
        source_kinds += 1
    if sync_pressure_hits > 0 or sync_noise_hits > 0 or sync_failed_hits > 0:
        source_kinds += 1
    if causality_diverged_hits > 0 or causality_aligned_hits > 0 or causality_shift_hits > 0:
        source_kinds += 1
    raw = 0.20
    raw += min(0.50, evidence_points / 20.0)
    raw += min(0.20, source_kinds * 0.04)
    raw += min(0.10, sample_count * 0.02)
    raw -= min(0.16, conflict_hits * 0.03)
    raw -= min(0.08, causality_diverged_hits * 0.03)
    raw -= min(0.08, sync_noise_hits * 0.02)
    raw += min(0.05, causality_aligned_hits * 0.02)
    if dynamic_domain:
        raw -= 0.08
    return round(_clamp(raw, 0.10, 0.99), 2)


def _estimate_novelty(
    *,
    action: str,
    dynamic_domain: bool,
    task_hits: int,
    text_hits: int,
    blocked_hits: int,
    revisit_hits: int,
    sync_failed_hits: int,
    causality_diverged_hits: int,
) -> float:
    """Estimate opportunity novelty for exploration-vs-exploitation balance."""
    novelty = 0.30
    if action == 'create':
        novelty += 0.20
    if dynamic_domain:
        novelty += 0.20
    if task_hits == 0 and text_hits > 0:
        novelty += 0.10
    if blocked_hits > 0:
        novelty += 0.10
    if sync_failed_hits > 0:
        novelty += 0.05
    if causality_diverged_hits > 0:
        novelty += 0.08
    if revisit_hits >= 3:
        novelty -= 0.10
    return round(_clamp(novelty, 0.05, 0.95), 2)


def _estimate_expected_roi(  # noqa: PLR0913
    *,
    domain: str,
    action: str,
    dynamic_domain: bool,
    revisit_hits: int,
    blocked_hits: int,
    gate_failures: int,
    sync_failed_hits: int,
    causality_diverged_hits: int,
    causality_aligned_hits: int,
    outcome_stats: Dict[str, object],
) -> float:
    """Estimate expected ROI from historical completion/reopen outcomes."""
    completion, reopen, reliability = _domain_outcome_rates(
        domain=domain,
        outcome_stats=outcome_stats,
    )
    success = _clamp(completion * (1.0 - reopen), 0.0, 1.0)
    effort_penalty = 0.85 if action == 'create' else 1.0
    friction_penalty = _clamp(1.0 - (revisit_hits * 0.04 + blocked_hits * 0.03), 0.60, 1.0)
    quality_penalty = _clamp(1.0 - gate_failures * 0.10, 0.70, 1.0)
    sync_penalty = _clamp(1.0 - sync_failed_hits * 0.08, 0.70, 1.0)
    causality_factor = _clamp(
        1.0 + causality_aligned_hits * 0.02 - causality_diverged_hits * 0.03,
        0.75,
        1.10,
    )
    dynamic_penalty = 0.90 if dynamic_domain else 1.0
    reliability_factor = 0.80 + 0.20 * reliability
    roi = success * effort_penalty * friction_penalty * quality_penalty * dynamic_penalty
    roi *= sync_penalty * causality_factor
    roi *= reliability_factor
    return round(_clamp(roi, 0.05, 0.99), 2)


def _domain_outcome_rates(
    *,
    domain: str,
    outcome_stats: Dict[str, object],
) -> Tuple[float, float, float]:
    """Return domain completion/reopen rates with reliability-aware fallback."""
    prior_completion = 0.65
    prior_reopen = 0.15
    overall = outcome_stats.get('overall')
    domains = outcome_stats.get('domains')
    overall_completion = prior_completion
    overall_reopen = prior_reopen
    overall_samples = 0.0
    if isinstance(overall, dict):
        overall_completion = _safe_float(overall.get('completion_rate')) or overall_completion
        overall_reopen = _safe_float(overall.get('reopen_rate')) or overall_reopen
        overall_samples = _safe_float(overall.get('samples')) or 0.0
    completion = overall_completion
    reopen = overall_reopen
    samples = overall_samples
    if isinstance(domains, dict):
        bucket = domains.get(domain)
        if isinstance(bucket, dict):
            completion = _safe_float(bucket.get('completion_rate')) or completion
            reopen = _safe_float(bucket.get('reopen_rate')) or reopen
            samples = _safe_float(bucket.get('samples')) or samples
    reliability = _clamp(samples / 8.0, 0.0, 1.0)
    blended_completion = completion * reliability + prior_completion * (1.0 - reliability)
    blended_reopen = reopen * reliability + prior_reopen * (1.0 - reliability)
    return (
        _clamp(blended_completion, 0.0, 1.0),
        _clamp(blended_reopen, 0.0, 1.0),
        reliability,
    )


def _priority_score(*, score: int, confidence: float, novelty: float, expected_roi: float) -> int:
    """Blend base score with quality/confidence metadata for scheduling."""
    blended = float(score)
    blended *= 0.65 + 0.35 * confidence
    blended *= 0.75 + 0.25 * expected_roi
    blended += novelty * 8.0
    return round(max(0.0, blended))


def _load_scoring_weights(path: Path) -> Dict[str, object]:
    """Load learned scoring profile from tuning output with safe fallbacks."""
    payload = _load_json(output_path=path)
    candidate = payload.get('scoring') if isinstance(payload.get('scoring'), dict) else payload
    if not isinstance(candidate, dict):
        return dict(DEFAULT_SCORING_WEIGHTS)
    scoring: Dict[str, object] = dict(DEFAULT_SCORING_WEIGHTS)
    int_fields = (
        'task_hit_weight',
        'revisit_weight',
        'gate_failure_weight',
        'coverage_gap_weight',
        'create_bonus',
        'sync_pressure_weight',
        'causality_divergence_weight',
    )
    for key in int_fields:
        raw = candidate.get(key)
        try:
            scoring[key] = int(raw)
        except (TypeError, ValueError):
            continue
    multipliers = candidate.get('domain_multipliers')
    if isinstance(multipliers, dict):
        normalized: Dict[str, float] = {}
        for domain, raw_value in multipliers.items():
            value = _safe_float(raw_value)
            if value is None:
                continue
            normalized[str(domain)] = round(max(0.7, min(1.3, value)), 2)
        scoring['domain_multipliers'] = normalized
    return scoring


def _extract_outcome_stats(payload: Dict[str, object]) -> Dict[str, object]:
    """Extract domain/overall completion stats from tuning payload if available."""
    default_overall = {'completion_rate': 0.65, 'reopen_rate': 0.15, 'samples': 0}
    if not payload:
        return {'overall': default_overall, 'domains': {}}
    metrics = payload.get('metrics')
    if not isinstance(metrics, dict):
        return {'overall': default_overall, 'domains': {}}
    overall_raw = metrics.get('overall')
    overall = _normalize_outcome_bucket(overall_raw, default_overall)
    domains_raw = metrics.get('domains')
    domains: Dict[str, Dict[str, float]] = {}
    if isinstance(domains_raw, dict):
        for domain, value in domains_raw.items():
            if not isinstance(value, dict):
                continue
            domains[str(domain)] = _normalize_outcome_bucket(value, overall)
    return {'overall': overall, 'domains': domains}


def _normalize_outcome_bucket(
    bucket: object,
    fallback: Dict[str, float],
) -> Dict[str, float]:
    """Normalize completion/reopen rate bucket."""
    if not isinstance(bucket, dict):
        return dict(fallback)
    completion = _safe_float(bucket.get('completion_rate'))
    reopen = _safe_float(bucket.get('reopen_rate'))
    samples = _safe_float(bucket.get('samples'))
    return {
        'completion_rate': _clamp(
            completion if completion is not None else fallback['completion_rate'], 0.0, 1.0
        ),
        'reopen_rate': _clamp(reopen if reopen is not None else fallback['reopen_rate'], 0.0, 1.0),
        'samples': max(0.0, samples if samples is not None else fallback.get('samples', 0.0)),
    }


def _load_sync_feedback_weights(
    *,
    root: Path,
    window_days: int,
    latest_report_path: Path,
    history_glob: str,
) -> Dict[str, object]:
    """Load per-domain adaptive weights from sync-task outcomes and skips."""
    cutoff = datetime.now(timezone.utc) - timedelta(days=window_days)
    stats: Dict[str, Dict[str, int]] = {}
    paths: List[Path] = []
    if latest_report_path.exists():
        paths.append(latest_report_path)
    paths.extend(sorted(root.glob(history_glob)))
    for path in paths:
        payload = _load_json(output_path=path)
        generated_at = _parse_ts(str(payload.get('generated_at') or ''))
        if generated_at is not None and generated_at < cutoff:
            continue
        _collect_sync_feedback_stats(payload, stats)
    weights: Dict[str, float] = {}
    diagnostics: Dict[str, Dict[str, object]] = {}
    for domain, bucket in sorted(stats.items(), key=lambda item: item[0]):
        positives = int(bucket.get('positives') or 0)
        negatives = int(bucket.get('negatives') or 0)
        low_signal_skips = int(bucket.get('low_signal_skips') or 0)
        neutral_skips = int(bucket.get('neutral_skips') or 0)
        samples = positives + negatives + low_signal_skips + neutral_skips
        if samples < SYNC_FEEDBACK_MIN_SAMPLES:
            continue
        quality = (positives - negatives) / max(1.0, float(positives + negatives))
        stability = 1.0 - (low_signal_skips / max(1.0, float(samples)))
        reliability = _clamp(samples / 10.0, 0.0, 1.0)
        delta = (0.60 * quality + 0.40 * (stability - 0.5)) * 0.35 * reliability
        weight = round(_clamp(1.0 + delta, 0.80, 1.20), 2)
        weights[domain] = weight
        diagnostics[domain] = {
            'samples': samples,
            'positives': positives,
            'negatives': negatives,
            'low_signal_skips': low_signal_skips,
            'neutral_skips': neutral_skips,
            'quality': round(quality, 3),
            'stability': round(stability, 3),
            'weight': weight,
        }
    return {
        'window_days': window_days,
        'weights': weights,
        'diagnostics': diagnostics,
        'domains': len(weights),
    }


def _collect_sync_feedback_stats(
    payload: Dict[str, object],
    stats: Dict[str, Dict[str, int]],
) -> None:
    """Collect per-domain stats from sync-task report payload."""
    actions = payload.get('actions')
    if isinstance(actions, list):
        for row in actions:
            if not isinstance(row, dict):
                continue
            domain = str(row.get('domain') or '').strip()
            if not domain:
                continue
            bucket = _ensure_feedback_bucket(stats, domain)
            status = str(row.get('status') or '').strip().lower()
            if status in SYNC_POSITIVE_STATUSES:
                bucket['positives'] = int(bucket.get('positives') or 0) + 1
            elif status in SYNC_NEGATIVE_STATUSES:
                bucket['negatives'] = int(bucket.get('negatives') or 0) + 1
    planning = payload.get('planning')
    if isinstance(planning, dict):
        skipped = planning.get('skipped')
        if isinstance(skipped, list):
            for row in skipped:
                if not isinstance(row, dict):
                    continue
                domain = str(row.get('domain') or '').strip()
                if not domain:
                    continue
                bucket = _ensure_feedback_bucket(stats, domain)
                reason = str(row.get('reason') or '').strip()
                if reason in SYNC_LOW_SIGNAL_SKIP_REASONS:
                    bucket['low_signal_skips'] = int(bucket.get('low_signal_skips') or 0) + 1
                else:
                    bucket['neutral_skips'] = int(bucket.get('neutral_skips') or 0) + 1


def _ensure_feedback_bucket(
    stats: Dict[str, Dict[str, int]],
    domain: str,
) -> Dict[str, int]:
    """Ensure sync-feedback stats bucket."""
    bucket = stats.get(domain)
    if isinstance(bucket, dict):
        return bucket
    bucket = {'positives': 0, 'negatives': 0, 'low_signal_skips': 0, 'neutral_skips': 0}
    stats[domain] = bucket
    return bucket


def _domain_adaptive_multiplier(adaptive_weights: Dict[str, float], domain: str) -> float:
    """Return adaptive multiplier learned from sync-task outcomes."""
    raw = adaptive_weights.get(domain)
    if raw is None:
        return 1.0
    value = _safe_float(raw)
    if value is None:
        return 1.0
    return _clamp(value, 0.80, 1.20)


def _previous_opportunity_map(previous_payload: Dict[str, object]) -> Dict[str, Dict[str, object]]:
    """Build previous opportunity id -> payload map."""
    return build_previous_item_map(previous_payload, key_field='id')


def _novelty_decay_factor(*, action: str, previous_item: Optional[Dict[str, object]]) -> float:
    """Compute novelty decay factor from persistence and previous trend."""
    if not isinstance(previous_item, dict):
        return 1.0
    previous_runs = int(previous_item.get('stability_runs') or 1)
    previous_trend = str(previous_item.get('trend') or '').lower()
    decay = 1.0
    if previous_runs > 1:
        decay -= min(0.30, (previous_runs - 1) * 0.06)
    if action == 'update' and previous_trend in {'flat', 'down'}:
        decay -= 0.10
    if previous_trend == 'up':
        decay += 0.05
    return round(_clamp(decay, 0.55, 1.10), 2)


def _build_rationale(
    *,
    domain: str,
    action: str,
    task_hits: int,
    text_hits: int,
    blocked_hits: int,
    conflict_hits: int,
    revisit_hits: int,
    gate_failures: int,
    coverage_gap: float,
    dynamic_hits: int,
    conflict_penalty: int,
    sync_pressure_score: int,
    sync_noise_penalty: int,
    causality_divergence_score: int,
    causality_shift_score: int,
    causality_alignment_bonus: int,
    score_multiplier: float,
    score_multiplier_base: float,
    adaptive_multiplier: float,
    confidence: float,
    novelty: float,
    novelty_decay: float,
    expected_roi: float,
) -> str:
    """Build a concise rationale string."""
    parts = [
        'domain={0}'.format(domain),
        'action={0}'.format(action),
        'task_hits={0}'.format(task_hits),
        'text_hits={0}'.format(text_hits),
        'blocked_hits={0}'.format(blocked_hits),
        'conflict_hits={0}'.format(conflict_hits),
        'revisit_hits={0}'.format(revisit_hits),
        'gate_failures={0}'.format(gate_failures),
    ]
    if dynamic_hits > 0:
        parts.append('dynamic_hits={0}'.format(dynamic_hits))
    if conflict_penalty > 0:
        parts.append('conflict_penalty={0}'.format(conflict_penalty))
    if sync_pressure_score > 0:
        parts.append('sync_pressure_score={0}'.format(sync_pressure_score))
    if sync_noise_penalty > 0:
        parts.append('sync_noise_penalty={0}'.format(sync_noise_penalty))
    if causality_divergence_score > 0:
        parts.append('causality_divergence_score={0}'.format(causality_divergence_score))
    if causality_shift_score > 0:
        parts.append('causality_shift_score={0}'.format(causality_shift_score))
    if causality_alignment_bonus > 0:
        parts.append('causality_alignment_bonus={0}'.format(causality_alignment_bonus))
    if coverage_gap > 0:
        parts.append('coverage_gap={0:.3f}'.format(coverage_gap))
    if abs(score_multiplier_base - 1.0) > 0.001:
        parts.append('score_multiplier_base={0:.2f}'.format(score_multiplier_base))
    if abs(adaptive_multiplier - 1.0) > 0.001:
        parts.append('adaptive_multiplier={0:.2f}'.format(adaptive_multiplier))
    if (
        abs(score_multiplier - 1.0) > 0.001
        and abs(score_multiplier - score_multiplier_base) > 0.001
    ):
        parts.append('score_multiplier={0:.2f}'.format(score_multiplier))
    parts.append('confidence={0:.2f}'.format(confidence))
    parts.append('novelty={0:.2f}'.format(novelty))
    if abs(novelty_decay - 1.0) > 0.001:
        parts.append('novelty_decay={0:.2f}'.format(novelty_decay))
    parts.append('expected_roi={0:.2f}'.format(expected_roi))
    return ', '.join(parts)


def _add_sample(bucket: Dict[str, object], sample: str) -> None:
    """Append sample while keeping a small fixed-size list."""
    samples = bucket.get('samples')
    if not isinstance(samples, list):
        samples = []
        bucket['samples'] = samples
    if sample in samples:
        return
    samples.append(sample)
    if len(samples) > 6:
        del samples[0]


def _load_json(*, output_path: Path) -> Dict[str, object]:
    """Load JSON object from path."""
    return load_json_object(output_path)


def _parse_ts(raw: str) -> Optional[datetime]:
    """Parse an event timestamp."""
    return parse_utc_timestamp(raw)


def _safe_float(raw: object) -> Optional[float]:
    """Parse a float value safely."""
    return parse_float(raw)


def _clamp(value: float, minimum: float, maximum: float) -> float:
    """Clamp a numeric value to [minimum, maximum]."""
    return clamp_float(value, minimum, maximum)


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
