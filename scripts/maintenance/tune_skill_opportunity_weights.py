"""Learn skill opportunity scoring weights from DECP-2 task outcomes."""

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

WINDOW_DAYS_DEFAULT = 56
PROFILE_DEFAULT = 'unattended'

PROFILE_PRESETS: Dict[str, Dict[str, object]] = {
    'interactive': {
        'target_completion': 0.78,
        'min_samples': 2,
        'global_step': 2,
        'domain_step': 0.10,
        'max_global_delta': 2,
        'max_domain_delta': 0.10,
    },
    'supervised': {
        'target_completion': 0.74,
        'min_samples': 3,
        'global_step': 1,
        'domain_step': 0.10,
        'max_global_delta': 1,
        'max_domain_delta': 0.07,
    },
    'unattended': {
        'target_completion': 0.70,
        'min_samples': 4,
        'global_step': 1,
        'domain_step': 0.05,
        'max_global_delta': 1,
        'max_domain_delta': 0.05,
    },
}

EVENTS_PATH_DEFAULT = 'var/tools/agents/events.log'
OUTPUT_JSON_DEFAULT = 'var/artifacts/skills/opportunity_weights.json'
SYNC_TASK_REPORT_PATH_DEFAULT = 'var/artifacts/skills/opportunity_tasks.json'
SYNC_TASK_HISTORY_GLOB_DEFAULT = 'var/artifacts/skills/history/opportunity_tasks_*.json'
CAUSALITY_REPORT_GLOB_DEFAULT = 'var/evidence/*/skill-opportunity-causality.json'

TASK_PREFIX = 'skill-opp-'
OPEN_STATUSES = {'now', 'next', 'blocked'}
SYNC_LOW_SIGNAL_SKIP_REASONS = {
    'below_score_threshold',
    'below_priority_threshold',
    'below_confidence',
    'below_roi',
    'not_promotion_ready',
    'not_reopen_eligible',
}

DEFAULT_SCORING = {
    'task_hit_weight': 3,
    'revisit_weight': 6,
    'gate_failure_weight': 10,
    'coverage_gap_weight': 100,
    'create_bonus': 8,
    'sync_pressure_weight': 4,
    'causality_divergence_weight': 5,
    'domain_multipliers': {},
}

TITLE_DOMAIN_RE = re.compile(r'\(([a-z0-9-]+)\)\s*$')
GOAL_DOMAIN_RE = re.compile(r'domain=([a-z0-9-]+)')

# ============================================================================
# CLI
# ============================================================================

app = typer.Typer(
    help='Tune skill opportunity scoring weights from DECP-2 outcomes.',
    add_completion=False,
)


@app.command()
def run(  # noqa: PLR0913
    ctx: typer.Context,
    events_path: str = typer.Option(
        EVENTS_PATH_DEFAULT,
        '--events-path',
        help='DECP-2 events log path (JSONL).',
    ),
    output_json: str = typer.Option(
        OUTPUT_JSON_DEFAULT,
        '--output-json',
        help='Learned scoring weights output path.',
    ),
    sync_task_report_path: str = typer.Option(
        SYNC_TASK_REPORT_PATH_DEFAULT,
        '--sync-task-report-path',
        help='Latest sync_skill_evolution_tasks report path.',
    ),
    sync_task_history_glob: str = typer.Option(
        SYNC_TASK_HISTORY_GLOB_DEFAULT,
        '--sync-task-history-glob',
        help='Glob for sync_skill_evolution_tasks history snapshots.',
    ),
    causality_report_glob: str = typer.Option(
        CAUSALITY_REPORT_GLOB_DEFAULT,
        '--causality-report-glob',
        help='Glob for skill-opportunity-causality history snapshots.',
    ),
    window_days: int = typer.Option(
        WINDOW_DAYS_DEFAULT,
        '--window-days',
        help='Lookback window for outcome learning.',
    ),
    profile: str = typer.Option(
        PROFILE_DEFAULT,
        '--profile',
        help='Tuning profile: interactive, supervised, or unattended.',
    ),
    target_completion: Optional[float] = typer.Option(
        None,
        '--target-completion',
        help='Target completion rate override (0-1).',
    ),
    min_samples: Optional[int] = typer.Option(
        None,
        '--min-samples',
        help='Minimum sample count override.',
    ),
    global_step: Optional[int] = typer.Option(
        None,
        '--global-step',
        help='Global scoring adjustment step override.',
    ),
    domain_step: Optional[float] = typer.Option(
        None,
        '--domain-step',
        help='Domain multiplier adjustment step override.',
    ),
    max_global_delta: Optional[int] = typer.Option(
        None,
        '--max-global-delta',
        help='Maximum per-run change for integer global scoring fields.',
    ),
    max_domain_delta: Optional[float] = typer.Option(
        None,
        '--max-domain-delta',
        help='Maximum per-run change for per-domain multipliers.',
    ),
    config_path: Optional[str] = CONFIG_OPTION,
    config_section: Optional[str] = CONFIG_SECTION_OPTION,
    log_json: bool = LOG_JSON_OPTION,
) -> int:
    """Run weekly scoring-weight tuning."""
    args = SimpleNamespace(
        events_path=events_path,
        output_json=output_json,
        sync_task_report_path=sync_task_report_path,
        sync_task_history_glob=sync_task_history_glob,
        causality_report_glob=causality_report_glob,
        window_days=window_days,
        profile=profile,
        target_completion=target_completion,
        min_samples=min_samples,
        global_step=global_step,
        domain_step=domain_step,
        max_global_delta=max_global_delta,
        max_domain_delta=max_domain_delta,
    )
    apply_cli_options(
        ctx,
        args,
        config_path=config_path,
        config_section=config_section,
        log_json=log_json,
        script_path=Path(__file__),
    )
    if args.window_days < 7:
        raise typer.BadParameter('window-days must be >= 7')
    resolved = _resolve_tuning_profile(args)
    return _run(resolved)


# ============================================================================
# Helpers
# ============================================================================


def _run(args: SimpleNamespace) -> int:
    """Execute tuning and write learned scoring profile."""
    root = repo_root()
    events_path = root / args.events_path
    sync_task_report_path = root / args.sync_task_report_path
    output_path = root / args.output_json
    rows = _load_jsonl(events_path)
    metrics = _collect_metrics(rows=rows, window_days=args.window_days)
    sync_feedback_metrics = _collect_sync_feedback_metrics(
        root=root,
        latest_report_path=sync_task_report_path,
        history_glob=args.sync_task_history_glob,
        window_days=args.window_days,
    )
    causality_feedback_metrics = _collect_causality_feedback_metrics(
        root=root,
        history_glob=args.causality_report_glob,
        window_days=args.window_days,
    )
    candidate_scoring, adjustments = _tune_scoring(
        metrics=metrics,
        sync_feedback_metrics=sync_feedback_metrics,
        causality_feedback_metrics=causality_feedback_metrics,
        target_completion=args.target_completion,
        min_samples=args.min_samples,
        global_step=args.global_step,
        domain_step=args.domain_step,
    )
    previous_scoring, has_previous = _load_previous_scoring(output_path)
    drift_guard_adjustments: List[Dict[str, object]] = []
    scoring = candidate_scoring
    if has_previous:
        scoring, drift_guard_adjustments = _apply_drift_guard(
            scoring=candidate_scoring,
            previous_scoring=previous_scoring,
            max_global_delta=args.max_global_delta,
            max_domain_delta=args.max_domain_delta,
        )
    payload = {
        'generated_at': _utc_now(),
        'window_days': args.window_days,
        'profile': args.profile,
        'target_completion': args.target_completion,
        'min_samples': args.min_samples,
        'global_step': args.global_step,
        'domain_step': args.domain_step,
        'max_global_delta': args.max_global_delta,
        'max_domain_delta': args.max_domain_delta,
        'inputs': {
            'events_path': str(events_path),
            'sync_task_report_path': str(sync_task_report_path),
            'sync_task_history_glob': args.sync_task_history_glob,
            'causality_report_glob': args.causality_report_glob,
        },
        'metrics': metrics,
        'sync_feedback_metrics': sync_feedback_metrics,
        'causality_feedback_metrics': causality_feedback_metrics,
        'baseline_scoring': dict(DEFAULT_SCORING),
        'previous_scoring': previous_scoring if has_previous else None,
        'scoring_candidate': candidate_scoring,
        'scoring': scoring,
        'adjustments': adjustments,
        'drift_guard_adjustments': drift_guard_adjustments,
    }
    _write_json(output_path, payload)
    _write_history(output_path, payload)
    emit_line(
        'Skill opportunity weights tuned: profile={0}, samples={1}, adjustments={2}, drift={3}, output={4}'.format(
            args.profile,
            metrics.get('overall', {}).get('samples', 0),
            len(adjustments),
            len(drift_guard_adjustments),
            output_path,
        )
    )
    return 0


def _resolve_tuning_profile(args: SimpleNamespace) -> SimpleNamespace:
    """Resolve profile presets with explicit CLI overrides."""
    defaults = _profile_defaults(str(args.profile))
    target_completion = (
        float(args.target_completion)
        if args.target_completion is not None
        else float(defaults['target_completion'])
    )
    min_samples = (
        int(args.min_samples) if args.min_samples is not None else int(defaults['min_samples'])
    )
    global_step = (
        int(args.global_step) if args.global_step is not None else int(defaults['global_step'])
    )
    domain_step = (
        float(args.domain_step) if args.domain_step is not None else float(defaults['domain_step'])
    )
    max_global_delta = (
        int(args.max_global_delta)
        if args.max_global_delta is not None
        else int(defaults['max_global_delta'])
    )
    max_domain_delta = (
        float(args.max_domain_delta)
        if args.max_domain_delta is not None
        else float(defaults['max_domain_delta'])
    )

    if min_samples < 1:
        raise typer.BadParameter('min-samples must be >= 1')
    if target_completion <= 0.0 or target_completion > 1.0:
        raise typer.BadParameter('target-completion must be between 0 and 1')
    if global_step < 1 or global_step > 3:
        raise typer.BadParameter('global-step must be between 1 and 3')
    if domain_step <= 0.0 or domain_step > 0.20:
        raise typer.BadParameter('domain-step must be between 0 and 0.20')
    if max_global_delta < 0 or max_global_delta > 5:
        raise typer.BadParameter('max-global-delta must be between 0 and 5')
    if max_domain_delta < 0.0 or max_domain_delta > 0.30:
        raise typer.BadParameter('max-domain-delta must be between 0 and 0.30')

    return SimpleNamespace(
        events_path=args.events_path,
        output_json=args.output_json,
        sync_task_report_path=args.sync_task_report_path,
        sync_task_history_glob=args.sync_task_history_glob,
        causality_report_glob=args.causality_report_glob,
        window_days=int(args.window_days),
        profile=str(args.profile),
        target_completion=target_completion,
        min_samples=min_samples,
        global_step=global_step,
        domain_step=domain_step,
        max_global_delta=max_global_delta,
        max_domain_delta=max_domain_delta,
    )


def _profile_defaults(profile: str) -> Dict[str, object]:
    """Return profile preset values."""
    if profile not in PROFILE_PRESETS:
        raise typer.BadParameter('profile must be interactive, supervised, or unattended')
    return PROFILE_PRESETS[profile]


def _collect_metrics(*, rows: Iterable[Dict[str, object]], window_days: int) -> Dict[str, object]:
    """Collect per-domain completion/reopen metrics for skill-opportunity tasks."""
    ordered = sorted(
        [row for row in rows if isinstance(row, dict)],
        key=lambda row: (
            _parse_ts(str(row.get('ts') or '')) or datetime.min.replace(tzinfo=timezone.utc)
        ),
    )
    task_domain = _build_task_domain_map(ordered)
    cutoff = datetime.now(timezone.utc) - timedelta(days=window_days)
    task_status: Dict[str, str] = {}
    per_domain: Dict[str, Dict[str, int]] = {}

    for row in ordered:
        task_id = str(row.get('task_id') or '')
        if not task_id.startswith(TASK_PREFIX):
            continue
        when = _parse_ts(str(row.get('ts') or ''))
        if when is None or when < cutoff:
            continue
        domain = task_domain.get(task_id) or _extract_domain(row)
        if not domain:
            domain = 'skills-platform'
        bucket = per_domain.setdefault(domain, {'created': 0, 'completed': 0, 'reopened': 0})

        event_type = str(row.get('type') or '')
        next_status = _status_from_event(row)
        if event_type == 'task.add':
            bucket['created'] += 1
        if not next_status:
            continue

        previous = task_status.get(task_id, '')
        if previous != 'done' and next_status == 'done':
            bucket['completed'] += 1
        if previous == 'done' and next_status in OPEN_STATUSES:
            bucket['reopened'] += 1
        task_status[task_id] = next_status

    domain_metrics: Dict[str, Dict[str, object]] = {}
    total_created = 0
    total_completed = 0
    total_reopened = 0
    for domain, bucket in per_domain.items():
        created = int(bucket.get('created') or 0)
        completed = int(bucket.get('completed') or 0)
        reopened = int(bucket.get('reopened') or 0)
        total_created += created
        total_completed += completed
        total_reopened += reopened
        completion_rate = round(completed / max(created, 1), 4)
        reopen_rate = round(reopened / max(completed, 1), 4)
        regression_rate = round(reopened / max(created, 1), 4)
        domain_metrics[domain] = {
            'created': created,
            'completed': completed,
            'reopened': reopened,
            'samples': created + completed,
            'completion_rate': completion_rate,
            'reopen_rate': reopen_rate,
            'regression_rate': regression_rate,
        }

    overall = {
        'created': total_created,
        'completed': total_completed,
        'reopened': total_reopened,
        'samples': total_created + total_completed,
        'completion_rate': round(total_completed / max(total_created, 1), 4),
        'reopen_rate': round(total_reopened / max(total_completed, 1), 4),
        'regression_rate': round(total_reopened / max(total_created, 1), 4),
    }
    return {
        'overall': overall,
        'domains': dict(sorted(domain_metrics.items(), key=lambda item: item[0])),
    }


def _collect_sync_feedback_metrics(
    *,
    root: Path,
    latest_report_path: Path,
    history_glob: str,
    window_days: int,
) -> Dict[str, object]:
    """Collect per-domain sync feedback metrics from task sync reports."""
    cutoff = datetime.now(timezone.utc) - timedelta(days=window_days)
    paths: List[Path] = []
    if latest_report_path.exists():
        paths.append(latest_report_path)
    paths.extend(sorted(root.glob(history_glob)))
    per_domain: Dict[str, Dict[str, int]] = {}
    for path in paths:
        payload = _load_json(path)
        generated_at = _parse_ts(str(payload.get('generated_at') or ''))
        if generated_at is not None and generated_at < cutoff:
            continue
        _collect_sync_feedback_rows(payload, per_domain)
    domain_metrics: Dict[str, Dict[str, object]] = {}
    totals = {
        'positives': 0,
        'negatives': 0,
        'low_signal_skips': 0,
        'neutral_skips': 0,
    }
    for domain, bucket in sorted(per_domain.items(), key=lambda item: item[0]):
        positives = int(bucket.get('positives') or 0)
        negatives = int(bucket.get('negatives') or 0)
        low_signal_skips = int(bucket.get('low_signal_skips') or 0)
        neutral_skips = int(bucket.get('neutral_skips') or 0)
        samples = positives + negatives + low_signal_skips + neutral_skips
        quality = (positives - negatives) / max(1.0, float(positives + negatives))
        stability = 1.0 - (low_signal_skips / max(1.0, float(samples)))
        domain_metrics[domain] = {
            'samples': samples,
            'positives': positives,
            'negatives': negatives,
            'low_signal_skips': low_signal_skips,
            'neutral_skips': neutral_skips,
            'quality': round(quality, 4),
            'stability': round(stability, 4),
        }
        totals['positives'] += positives
        totals['negatives'] += negatives
        totals['low_signal_skips'] += low_signal_skips
        totals['neutral_skips'] += neutral_skips
    total_samples = (
        totals['positives']
        + totals['negatives']
        + totals['low_signal_skips']
        + totals['neutral_skips']
    )
    overall_quality = (totals['positives'] - totals['negatives']) / max(
        1.0, float(totals['positives'] + totals['negatives'])
    )
    overall_stability = 1.0 - (totals['low_signal_skips'] / max(1.0, float(total_samples)))
    return {
        'overall': {
            'samples': total_samples,
            'positives': totals['positives'],
            'negatives': totals['negatives'],
            'low_signal_skips': totals['low_signal_skips'],
            'neutral_skips': totals['neutral_skips'],
            'quality': round(overall_quality, 4),
            'stability': round(overall_stability, 4),
        },
        'domains': domain_metrics,
    }


def _collect_causality_feedback_metrics(
    *,
    root: Path,
    history_glob: str,
    window_days: int,
) -> Dict[str, object]:
    """Collect per-domain causality metrics from unattended evidence history."""
    cutoff = datetime.now(timezone.utc) - timedelta(days=window_days)
    per_domain: Dict[str, Dict[str, int]] = {}
    for path in sorted(root.glob(history_glob)):
        payload = _load_json(path)
        generated_at = _parse_ts(str(payload.get('generated_at') or ''))
        if generated_at is not None and generated_at < cutoff:
            continue
        _collect_causality_feedback_rows(payload, per_domain)

    domain_metrics: Dict[str, Dict[str, object]] = {}
    totals = {
        'diverged': 0,
        'aligned': 0,
        'weak': 0,
        'shifts': 0,
    }
    for domain, bucket in sorted(per_domain.items(), key=lambda item: item[0]):
        diverged = int(bucket.get('diverged') or 0)
        aligned = int(bucket.get('aligned') or 0)
        weak = int(bucket.get('weak') or 0)
        shifts = int(bucket.get('shifts') or 0)
        samples = diverged + aligned + weak + shifts
        if samples <= 0:
            continue
        evidence = diverged + aligned
        divergence_rate = diverged / max(1.0, float(evidence))
        alignment_rate = aligned / max(1.0, float(evidence))
        shift_rate = shifts / max(1.0, float(samples))
        domain_metrics[domain] = {
            'samples': samples,
            'diverged': diverged,
            'aligned': aligned,
            'weak': weak,
            'shifts': shifts,
            'divergence_rate': round(divergence_rate, 4),
            'alignment_rate': round(alignment_rate, 4),
            'shift_rate': round(shift_rate, 4),
        }
        totals['diverged'] += diverged
        totals['aligned'] += aligned
        totals['weak'] += weak
        totals['shifts'] += shifts

    total_samples = totals['diverged'] + totals['aligned'] + totals['weak'] + totals['shifts']
    total_evidence = totals['diverged'] + totals['aligned']
    overall_divergence_rate = totals['diverged'] / max(1.0, float(total_evidence))
    overall_alignment_rate = totals['aligned'] / max(1.0, float(total_evidence))
    overall_shift_rate = totals['shifts'] / max(1.0, float(total_samples))
    return {
        'overall': {
            'samples': total_samples,
            'diverged': totals['diverged'],
            'aligned': totals['aligned'],
            'weak': totals['weak'],
            'shifts': totals['shifts'],
            'divergence_rate': round(overall_divergence_rate, 4),
            'alignment_rate': round(overall_alignment_rate, 4),
            'shift_rate': round(overall_shift_rate, 4),
        },
        'domains': domain_metrics,
    }


def _collect_causality_feedback_rows(
    payload: Dict[str, object],
    per_domain: Dict[str, Dict[str, int]],
) -> None:
    """Collect causality rows from one evidence payload."""
    links = payload.get('inferred_links')
    if isinstance(links, list):
        for item in links:
            if not isinstance(item, dict):
                continue
            domain = _slug(str(item.get('domain') or ''))
            if not domain:
                continue
            bucket = _ensure_causality_feedback_bucket(per_domain, domain)
            relation = str(item.get('relation') or '').strip().lower()
            if relation == 'diverged':
                bucket['diverged'] += 1
            elif relation == 'aligned':
                bucket['aligned'] += 1
            elif relation:
                bucket['weak'] += 1
    ranking_deltas = payload.get('ranking_deltas')
    if isinstance(ranking_deltas, list):
        for item in ranking_deltas:
            if not isinstance(item, dict):
                continue
            domain = _slug(str(item.get('domain') or ''))
            if not domain:
                continue
            state = str(item.get('state') or '').strip().lower()
            if state in {'', 'stable'}:
                continue
            bucket = _ensure_causality_feedback_bucket(per_domain, domain)
            bucket['shifts'] += 1


def _ensure_causality_feedback_bucket(
    per_domain: Dict[str, Dict[str, int]],
    domain: str,
) -> Dict[str, int]:
    """Ensure causality feedback bucket exists for a domain."""
    bucket = per_domain.get(domain)
    if isinstance(bucket, dict):
        return bucket
    bucket = {'diverged': 0, 'aligned': 0, 'weak': 0, 'shifts': 0}
    per_domain[domain] = bucket
    return bucket


def _collect_sync_feedback_rows(
    payload: Dict[str, object],
    per_domain: Dict[str, Dict[str, int]],
) -> None:
    """Collect action and skip feedback rows from one sync report payload."""
    actions = payload.get('actions')
    if isinstance(actions, list):
        for item in actions:
            if not isinstance(item, dict):
                continue
            domain = _slug(str(item.get('domain') or ''))
            if not domain:
                continue
            bucket = _ensure_sync_feedback_bucket(per_domain, domain)
            status = str(item.get('status') or '').strip().lower()
            if status in {'created', 'reopened'}:
                bucket['positives'] += 1
            elif status == 'failed':
                bucket['negatives'] += 1
    planning = payload.get('planning')
    if isinstance(planning, dict):
        skipped = planning.get('skipped')
        if isinstance(skipped, list):
            for item in skipped:
                if not isinstance(item, dict):
                    continue
                domain = _slug(str(item.get('domain') or ''))
                if not domain:
                    continue
                bucket = _ensure_sync_feedback_bucket(per_domain, domain)
                reason = str(item.get('reason') or '')
                if reason in SYNC_LOW_SIGNAL_SKIP_REASONS:
                    bucket['low_signal_skips'] += 1
                else:
                    bucket['neutral_skips'] += 1


def _ensure_sync_feedback_bucket(
    per_domain: Dict[str, Dict[str, int]],
    domain: str,
) -> Dict[str, int]:
    """Ensure sync feedback bucket exists for a domain."""
    bucket = per_domain.get(domain)
    if isinstance(bucket, dict):
        return bucket
    bucket = {'positives': 0, 'negatives': 0, 'low_signal_skips': 0, 'neutral_skips': 0}
    per_domain[domain] = bucket
    return bucket


def _build_task_domain_map(rows: Iterable[Dict[str, object]]) -> Dict[str, str]:
    """Build task_id -> domain map from any task.add/task.update payload."""
    mapping: Dict[str, str] = {}
    for row in rows:
        task_id = str(row.get('task_id') or '')
        if not task_id.startswith(TASK_PREFIX):
            continue
        domain = _extract_domain(row)
        if domain:
            mapping[task_id] = domain
    return mapping


def _status_from_event(row: Dict[str, object]) -> str:
    """Extract normalized status transition from event."""
    event_type = str(row.get('type') or '')
    if event_type == 'claim':
        return 'now'
    status = str(row.get('status') or '').strip()
    if status:
        return status
    payload = row.get('payload')
    if isinstance(payload, dict):
        nested_status = str(payload.get('status') or '').strip()
        if nested_status:
            return nested_status
    return ''


def _extract_domain(row: Dict[str, object]) -> str:
    """Extract domain from event fields."""
    title = str(row.get('title') or '')
    goal = str(row.get('goal') or '')
    payload = row.get('payload')
    if isinstance(payload, dict):
        if not title:
            title = str(payload.get('title') or '')
        if not goal:
            goal = str(payload.get('goal') or '')
        direct_domain = str(payload.get('domain') or '')
        if direct_domain:
            return _slug(direct_domain)
    direct = str(row.get('domain') or '')
    if direct:
        return _slug(direct)
    match = TITLE_DOMAIN_RE.search(title)
    if match:
        return _slug(match.group(1))
    match = GOAL_DOMAIN_RE.search(goal)
    if match:
        return _slug(match.group(1))
    return ''


def _tune_scoring(
    *,
    metrics: Dict[str, object],
    sync_feedback_metrics: Optional[Dict[str, object]] = None,
    causality_feedback_metrics: Optional[Dict[str, object]] = None,
    target_completion: float,
    min_samples: int,
    global_step: int = 1,
    domain_step: float = 0.10,
) -> Tuple[Dict[str, object], List[Dict[str, object]]]:
    """Tune scoring weights from outcome metrics."""
    overall = metrics.get('overall')
    if not isinstance(overall, dict):
        return dict(DEFAULT_SCORING), []
    samples = int(overall.get('samples') or 0)
    scoring: Dict[str, object] = dict(DEFAULT_SCORING)
    scoring['domain_multipliers'] = {}
    adjustments: List[Dict[str, object]] = []
    if samples < min_samples:
        return scoring, adjustments

    completion_rate = float(overall.get('completion_rate') or 0.0)
    reopen_rate = float(overall.get('reopen_rate') or 0.0)
    feedback_overall = _sync_feedback_overall(sync_feedback_metrics)
    feedback_samples = int(feedback_overall.get('samples') or 0)
    feedback_quality = float(feedback_overall.get('quality') or 0.0)
    feedback_stability = float(feedback_overall.get('stability') or 0.0)
    causality_overall = _causality_feedback_overall(causality_feedback_metrics)
    causality_samples = int(causality_overall.get('samples') or 0)
    causality_divergence = float(causality_overall.get('divergence_rate') or 0.0)
    causality_alignment = float(causality_overall.get('alignment_rate') or 0.0)
    causality_shift = float(causality_overall.get('shift_rate') or 0.0)

    if completion_rate < target_completion:
        _inc(scoring, 'revisit_weight', global_step, min_value=4, max_value=14)
        _inc(scoring, 'gate_failure_weight', global_step, min_value=6, max_value=18)
        _inc(scoring, 'create_bonus', -global_step, min_value=4, max_value=12)
        adjustments.append(
            {
                'type': 'global',
                'reason': 'completion_below_target',
                'completion_rate': completion_rate,
                'target_completion': target_completion,
                'global_step': global_step,
            }
        )

    if reopen_rate >= 0.25:
        _inc(scoring, 'revisit_weight', global_step, min_value=4, max_value=14)
        _inc(scoring, 'gate_failure_weight', global_step, min_value=6, max_value=18)
        _inc(scoring, 'task_hit_weight', -global_step, min_value=2, max_value=8)
        adjustments.append(
            {
                'type': 'global',
                'reason': 'high_reopen_rate',
                'reopen_rate': reopen_rate,
                'global_step': global_step,
            }
        )

    if completion_rate >= target_completion + 0.15 and reopen_rate <= 0.10:
        _inc(scoring, 'task_hit_weight', global_step, min_value=2, max_value=8)
        _inc(scoring, 'create_bonus', global_step, min_value=4, max_value=12)
        adjustments.append(
            {
                'type': 'global',
                'reason': 'stable_high_completion',
                'completion_rate': completion_rate,
                'reopen_rate': reopen_rate,
                'global_step': global_step,
            }
        )

    if feedback_samples >= min_samples:
        if feedback_quality < -0.20:
            _inc(scoring, 'create_bonus', -global_step, min_value=4, max_value=12)
            _inc(scoring, 'revisit_weight', global_step, min_value=4, max_value=14)
            _inc(scoring, 'sync_pressure_weight', global_step, min_value=1, max_value=12)
            adjustments.append(
                {
                    'type': 'global',
                    'reason': 'sync_feedback_negative_quality',
                    'feedback_quality': round(feedback_quality, 4),
                    'feedback_samples': feedback_samples,
                    'global_step': global_step,
                }
            )
        if feedback_stability < 0.70:
            _inc(scoring, 'task_hit_weight', -global_step, min_value=2, max_value=8)
            _inc(scoring, 'revisit_weight', global_step, min_value=4, max_value=14)
            _inc(scoring, 'sync_pressure_weight', global_step, min_value=1, max_value=12)
            adjustments.append(
                {
                    'type': 'global',
                    'reason': 'sync_feedback_low_stability',
                    'feedback_stability': round(feedback_stability, 4),
                    'feedback_samples': feedback_samples,
                    'global_step': global_step,
                }
            )
        if feedback_quality > 0.35 and feedback_stability >= 0.85:
            _inc(scoring, 'task_hit_weight', global_step, min_value=2, max_value=8)
            _inc(scoring, 'sync_pressure_weight', -global_step, min_value=1, max_value=12)
            adjustments.append(
                {
                    'type': 'global',
                    'reason': 'sync_feedback_high_quality',
                    'feedback_quality': round(feedback_quality, 4),
                    'feedback_stability': round(feedback_stability, 4),
                    'feedback_samples': feedback_samples,
                    'global_step': global_step,
                }
            )
    if causality_samples >= min_samples:
        if causality_divergence >= 0.40:
            _inc(scoring, 'task_hit_weight', -global_step, min_value=2, max_value=8)
            _inc(scoring, 'revisit_weight', global_step, min_value=4, max_value=14)
            _inc(scoring, 'causality_divergence_weight', global_step, min_value=1, max_value=12)
            adjustments.append(
                {
                    'type': 'global',
                    'reason': 'causality_high_divergence',
                    'divergence_rate': round(causality_divergence, 4),
                    'alignment_rate': round(causality_alignment, 4),
                    'shift_rate': round(causality_shift, 4),
                    'causality_samples': causality_samples,
                    'global_step': global_step,
                }
            )
        if causality_shift >= 0.45:
            _inc(scoring, 'create_bonus', -global_step, min_value=4, max_value=12)
            _inc(scoring, 'causality_divergence_weight', global_step, min_value=1, max_value=12)
            adjustments.append(
                {
                    'type': 'global',
                    'reason': 'causality_high_shift',
                    'divergence_rate': round(causality_divergence, 4),
                    'shift_rate': round(causality_shift, 4),
                    'causality_samples': causality_samples,
                    'global_step': global_step,
                }
            )
        if causality_alignment >= 0.65 and causality_divergence <= 0.15 and causality_shift <= 0.20:
            _inc(scoring, 'task_hit_weight', global_step, min_value=2, max_value=8)
            _inc(scoring, 'causality_divergence_weight', -global_step, min_value=1, max_value=12)
            adjustments.append(
                {
                    'type': 'global',
                    'reason': 'causality_high_alignment',
                    'alignment_rate': round(causality_alignment, 4),
                    'divergence_rate': round(causality_divergence, 4),
                    'shift_rate': round(causality_shift, 4),
                    'causality_samples': causality_samples,
                    'global_step': global_step,
                }
            )

    domains = metrics.get('domains')
    feedback_domains = _sync_feedback_domains(sync_feedback_metrics)
    causality_domains = _causality_feedback_domains(causality_feedback_metrics)
    if isinstance(domains, dict):
        multipliers: Dict[str, float] = {}
        for domain, value in domains.items():
            if not isinstance(value, dict):
                continue
            domain_samples = int(value.get('samples') or 0)
            if domain_samples < 2:
                continue
            domain_completion = float(value.get('completion_rate') or 0.0)
            domain_reopen = float(value.get('reopen_rate') or 0.0)
            multiplier = 1.0
            reason = ''
            if domain_completion < 0.50 and domain_reopen >= 0.20:
                multiplier = 1.0 + (2 * domain_step)
                reason = 'fragile_domain'
            elif domain_completion < 0.70 and domain_reopen >= 0.20:
                multiplier = 1.0 + domain_step
                reason = 'needs_attention'
            elif domain_completion > 0.85 and domain_reopen == 0.0:
                multiplier = 1.0 - domain_step
                reason = 'stable_domain'
            feedback_multiplier = _domain_feedback_multiplier(
                domain=domain,
                feedback_domains=feedback_domains,
                domain_step=domain_step,
            )
            causality_multiplier = _domain_causality_multiplier(
                domain=domain,
                causality_domains=causality_domains,
                domain_step=domain_step,
            )
            changed = (
                abs(multiplier - 1.0) > 0.001
                or abs(feedback_multiplier - 1.0) > 0.001
                or abs(causality_multiplier - 1.0) > 0.001
            )
            if not changed:
                continue
            combined = multiplier * feedback_multiplier * causality_multiplier
            normalized = round(max(0.7, min(1.3, combined)), 2)
            if abs(normalized - 1.0) > 0.001:
                multipliers[str(domain)] = normalized
            feedback_bucket = feedback_domains.get(str(domain), {})
            causality_bucket = causality_domains.get(str(domain), {})
            combined_reason = reason or 'sync_causality_feedback'
            adjustments.append(
                {
                    'type': 'domain',
                    'domain': str(domain),
                    'reason': combined_reason,
                    'multiplier': normalized,
                    'metric_multiplier': round(multiplier, 2),
                    'feedback_multiplier': round(feedback_multiplier, 2),
                    'causality_multiplier': round(causality_multiplier, 2),
                    'completion_rate': domain_completion,
                    'reopen_rate': domain_reopen,
                    'feedback_samples': int(feedback_bucket.get('samples') or 0),
                    'feedback_quality': round(float(feedback_bucket.get('quality') or 0.0), 4),
                    'feedback_stability': round(float(feedback_bucket.get('stability') or 0.0), 4),
                    'causality_samples': int(causality_bucket.get('samples') or 0),
                    'causality_divergence': round(
                        float(causality_bucket.get('divergence_rate') or 0.0), 4
                    ),
                    'causality_alignment': round(
                        float(causality_bucket.get('alignment_rate') or 0.0), 4
                    ),
                    'causality_shift': round(float(causality_bucket.get('shift_rate') or 0.0), 4),
                }
            )
        scoring['domain_multipliers'] = dict(sorted(multipliers.items(), key=lambda item: item[0]))
    return scoring, adjustments


def _sync_feedback_overall(sync_feedback_metrics: Optional[Dict[str, object]]) -> Dict[str, object]:
    """Return normalized sync feedback overall bucket."""
    if not isinstance(sync_feedback_metrics, dict):
        return {}
    overall = sync_feedback_metrics.get('overall')
    if isinstance(overall, dict):
        return overall
    return {}


def _sync_feedback_domains(
    sync_feedback_metrics: Optional[Dict[str, object]],
) -> Dict[str, Dict[str, object]]:
    """Return normalized per-domain sync feedback buckets."""
    if not isinstance(sync_feedback_metrics, dict):
        return {}
    domains = sync_feedback_metrics.get('domains')
    if not isinstance(domains, dict):
        return {}
    normalized: Dict[str, Dict[str, object]] = {}
    for domain, bucket in domains.items():
        if isinstance(bucket, dict):
            normalized[str(domain)] = bucket
    return normalized


def _causality_feedback_overall(
    causality_feedback_metrics: Optional[Dict[str, object]],
) -> Dict[str, object]:
    """Return normalized causality feedback overall bucket."""
    if not isinstance(causality_feedback_metrics, dict):
        return {}
    overall = causality_feedback_metrics.get('overall')
    if isinstance(overall, dict):
        return overall
    return {}


def _causality_feedback_domains(
    causality_feedback_metrics: Optional[Dict[str, object]],
) -> Dict[str, Dict[str, object]]:
    """Return normalized per-domain causality feedback buckets."""
    if not isinstance(causality_feedback_metrics, dict):
        return {}
    domains = causality_feedback_metrics.get('domains')
    if not isinstance(domains, dict):
        return {}
    normalized: Dict[str, Dict[str, object]] = {}
    for domain, bucket in domains.items():
        if isinstance(bucket, dict):
            normalized[str(domain)] = bucket
    return normalized


def _domain_feedback_multiplier(
    *,
    domain: str,
    feedback_domains: Dict[str, Dict[str, object]],
    domain_step: float,
) -> float:
    """Return additional domain multiplier derived from sync feedback."""
    bucket = feedback_domains.get(str(domain))
    if not isinstance(bucket, dict):
        return 1.0
    samples = int(bucket.get('samples') or 0)
    if samples < 2:
        return 1.0
    quality = float(bucket.get('quality') or 0.0)
    stability = float(bucket.get('stability') or 0.0)
    reliability = max(0.0, min(1.0, samples / 10.0))
    delta = (0.65 * quality + 0.35 * (stability - 0.5)) * domain_step * reliability
    return max(0.80, min(1.20, 1.0 + delta))


def _domain_causality_multiplier(
    *,
    domain: str,
    causality_domains: Dict[str, Dict[str, object]],
    domain_step: float,
) -> float:
    """Return additional domain multiplier derived from causality drift."""
    bucket = causality_domains.get(str(domain))
    if not isinstance(bucket, dict):
        return 1.0
    samples = int(bucket.get('samples') or 0)
    if samples < 2:
        return 1.0
    divergence = float(bucket.get('divergence_rate') or 0.0)
    alignment = float(bucket.get('alignment_rate') or 0.0)
    shift = float(bucket.get('shift_rate') or 0.0)
    reliability = max(0.0, min(1.0, samples / 10.0))
    # Bias toward escalation when divergence/shift persist; dampen when alignment dominates.
    delta = (0.60 * (divergence - alignment) + 0.40 * shift) * domain_step * reliability
    return max(0.80, min(1.20, 1.0 + delta))


def _load_previous_scoring(path: Path) -> Tuple[Dict[str, object], bool]:
    """Load previous scoring profile from output path."""
    payload = _load_json(path)
    if not payload:
        return _normalize_scoring(DEFAULT_SCORING), False
    candidate = payload.get('scoring')
    if not isinstance(candidate, dict):
        candidate = payload
    if not isinstance(candidate, dict):
        return _normalize_scoring(DEFAULT_SCORING), False
    return _normalize_scoring(candidate), True


def _normalize_scoring(candidate: Dict[str, object]) -> Dict[str, object]:
    """Normalize scoring payload into canonical bounds."""
    scoring: Dict[str, object] = dict(DEFAULT_SCORING)
    bounds = {
        'task_hit_weight': (2, 8),
        'revisit_weight': (4, 14),
        'gate_failure_weight': (6, 18),
        'coverage_gap_weight': (20, 200),
        'create_bonus': (4, 12),
        'sync_pressure_weight': (1, 12),
        'causality_divergence_weight': (1, 12),
    }
    for key, (minimum, maximum) in bounds.items():
        raw = candidate.get(key)
        try:
            value = int(raw)
        except (TypeError, ValueError):
            value = int(scoring[key])
        scoring[key] = max(minimum, min(maximum, value))
    normalized_domains: Dict[str, float] = {}
    multipliers = candidate.get('domain_multipliers')
    if isinstance(multipliers, dict):
        for domain, raw in multipliers.items():
            try:
                value = float(raw)
            except (TypeError, ValueError):
                continue
            clamped = round(max(0.7, min(1.3, value)), 2)
            if abs(clamped - 1.0) <= 0.001:
                continue
            normalized_domains[str(domain)] = clamped
    scoring['domain_multipliers'] = dict(
        sorted(normalized_domains.items(), key=lambda item: item[0])
    )
    return scoring


def _apply_drift_guard(
    *,
    scoring: Dict[str, object],
    previous_scoring: Dict[str, object],
    max_global_delta: int,
    max_domain_delta: float,
) -> Tuple[Dict[str, object], List[Dict[str, object]]]:
    """Clamp scoring drift compared with previous output."""
    candidate = _normalize_scoring(scoring)
    baseline = _normalize_scoring(previous_scoring)
    guarded = dict(candidate)
    drift_adjustments: List[Dict[str, object]] = []
    fields = (
        'task_hit_weight',
        'revisit_weight',
        'gate_failure_weight',
        'coverage_gap_weight',
        'create_bonus',
        'sync_pressure_weight',
        'causality_divergence_weight',
    )
    for key in fields:
        previous_value = int(baseline.get(key) or 0)
        candidate_value = int(candidate.get(key) or 0)
        applied = max(
            previous_value - max_global_delta,
            min(previous_value + max_global_delta, candidate_value),
        )
        guarded[key] = int(applied)
        if applied != candidate_value:
            drift_adjustments.append(
                {
                    'type': 'global',
                    'field': key,
                    'previous': previous_value,
                    'candidate': candidate_value,
                    'applied': int(applied),
                }
            )

    previous_domains = baseline.get('domain_multipliers')
    candidate_domains = candidate.get('domain_multipliers')
    previous_map = previous_domains if isinstance(previous_domains, dict) else {}
    candidate_map = candidate_domains if isinstance(candidate_domains, dict) else {}
    merged_domains = sorted(set(previous_map.keys()) | set(candidate_map.keys()))
    guarded_domains: Dict[str, float] = {}
    for domain in merged_domains:
        previous_value = float(previous_map.get(domain, 1.0))
        candidate_value = float(candidate_map.get(domain, 1.0))
        applied = max(
            previous_value - max_domain_delta,
            min(previous_value + max_domain_delta, candidate_value),
        )
        applied = round(max(0.7, min(1.3, applied)), 2)
        if abs(applied - candidate_value) > 0.0001:
            drift_adjustments.append(
                {
                    'type': 'domain',
                    'domain': domain,
                    'previous': round(previous_value, 2),
                    'candidate': round(candidate_value, 2),
                    'applied': applied,
                }
            )
        if abs(applied - 1.0) > 0.001:
            guarded_domains[domain] = applied
    guarded['domain_multipliers'] = guarded_domains
    return guarded, drift_adjustments


# Utility helpers


def _inc(
    scoring: Dict[str, object],
    key: str,
    step: int,
    *,
    min_value: int,
    max_value: int,
) -> None:
    """Increment/decrement an integer scoring field with clamp."""
    current = int(scoring.get(key) or 0)
    next_value = current + step
    scoring[key] = max(min_value, min(max_value, next_value))


def _slug(value: str) -> str:
    """Normalize a domain-like slug."""
    return re.sub(r'[^a-z0-9-]+', '-', value.lower()).strip('-')


def _load_jsonl(path: Path) -> List[Dict[str, object]]:
    """Load JSONL rows from path."""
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


def _load_json(path: Path) -> Dict[str, object]:
    """Load JSON object from path."""
    if not path.exists():
        return {}
    try:
        payload = json.loads(path.read_text(encoding='utf-8'))
    except ValueError:
        return {}
    if isinstance(payload, dict):
        return payload
    return {}


def _parse_ts(raw: str) -> Optional[datetime]:
    """Parse UTC timestamp."""
    value = raw.strip()
    if not value:
        return None
    try:
        if value.endswith('Z'):
            return datetime.strptime(value, '%Y-%m-%dT%H:%M:%SZ').replace(tzinfo=timezone.utc)
        parsed = datetime.fromisoformat(value)
        if parsed.tzinfo is None:
            return parsed.replace(tzinfo=timezone.utc)
        return parsed.astimezone(timezone.utc)
    except ValueError:
        return None


def _write_json(path: Path, payload: Dict[str, object]) -> None:
    """Write latest tuning payload."""
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        json.dumps(payload, indent=2, sort_keys=True, ensure_ascii=True) + '\n',
        encoding='utf-8',
    )


def _write_history(output_path: Path, payload: Dict[str, object]) -> None:
    """Write timestamped history snapshot."""
    history_dir = output_path.parent / 'history'
    history_dir.mkdir(parents=True, exist_ok=True)
    stamp = datetime.now(timezone.utc).strftime('%Y%m%d_%H%M%S')
    history_path = history_dir / 'opportunity_weights_{0}.json'.format(stamp)
    history_path.write_text(
        json.dumps(payload, indent=2, sort_keys=True, ensure_ascii=True) + '\n',
        encoding='utf-8',
    )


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
