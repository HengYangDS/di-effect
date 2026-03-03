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
TARGET_COMPLETION_DEFAULT = 0.70
MIN_SAMPLES_DEFAULT = 3

EVENTS_PATH_DEFAULT = 'var/tools/agents/events.log'
OUTPUT_JSON_DEFAULT = 'var/artifacts/skills/opportunity_weights.json'

TASK_PREFIX = 'skill-opp-'
OPEN_STATUSES = {'now', 'next', 'blocked'}

DEFAULT_SCORING = {
    'task_hit_weight': 3,
    'revisit_weight': 6,
    'gate_failure_weight': 10,
    'coverage_gap_weight': 100,
    'create_bonus': 8,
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
    window_days: int = typer.Option(
        WINDOW_DAYS_DEFAULT,
        '--window-days',
        help='Lookback window for outcome learning.',
    ),
    target_completion: float = typer.Option(
        TARGET_COMPLETION_DEFAULT,
        '--target-completion',
        help='Target completion rate used for adaptive adjustments.',
    ),
    min_samples: int = typer.Option(
        MIN_SAMPLES_DEFAULT,
        '--min-samples',
        help='Minimum sample count required to apply non-baseline tuning.',
    ),
    config_path: Optional[str] = CONFIG_OPTION,
    config_section: Optional[str] = CONFIG_SECTION_OPTION,
    log_json: bool = LOG_JSON_OPTION,
) -> int:
    """Run weekly scoring-weight tuning."""
    args = SimpleNamespace(
        events_path=events_path,
        output_json=output_json,
        window_days=window_days,
        target_completion=target_completion,
        min_samples=min_samples,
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
    if args.min_samples < 1:
        raise typer.BadParameter('min-samples must be >= 1')
    if args.target_completion <= 0.0 or args.target_completion > 1.0:
        raise typer.BadParameter('target-completion must be between 0 and 1')
    return _run(args)


# ============================================================================
# Helpers
# ============================================================================


def _run(args: SimpleNamespace) -> int:
    """Execute tuning and write learned scoring profile."""
    root = repo_root()
    events_path = root / args.events_path
    output_path = root / args.output_json
    rows = _load_jsonl(events_path)
    metrics = _collect_metrics(rows=rows, window_days=args.window_days)
    scoring, adjustments = _tune_scoring(
        metrics=metrics,
        target_completion=args.target_completion,
        min_samples=args.min_samples,
    )
    payload = {
        'generated_at': _utc_now(),
        'window_days': args.window_days,
        'target_completion': args.target_completion,
        'min_samples': args.min_samples,
        'inputs': {'events_path': str(events_path)},
        'metrics': metrics,
        'baseline_scoring': dict(DEFAULT_SCORING),
        'scoring': scoring,
        'adjustments': adjustments,
    }
    _write_json(output_path, payload)
    _write_history(output_path, payload)
    emit_line(
        'Skill opportunity weights tuned: samples={0}, adjustments={1}, output={2}'.format(
            metrics.get('overall', {}).get('samples', 0),
            len(adjustments),
            output_path,
        )
    )
    return 0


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
    target_completion: float,
    min_samples: int,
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

    if completion_rate < target_completion:
        _inc(scoring, 'revisit_weight', 1, min_value=4, max_value=14)
        _inc(scoring, 'gate_failure_weight', 1, min_value=6, max_value=18)
        _inc(scoring, 'create_bonus', -1, min_value=4, max_value=12)
        adjustments.append(
            {
                'type': 'global',
                'reason': 'completion_below_target',
                'completion_rate': completion_rate,
                'target_completion': target_completion,
            }
        )

    if reopen_rate >= 0.25:
        _inc(scoring, 'revisit_weight', 1, min_value=4, max_value=14)
        _inc(scoring, 'gate_failure_weight', 1, min_value=6, max_value=18)
        _inc(scoring, 'task_hit_weight', -1, min_value=2, max_value=8)
        adjustments.append(
            {
                'type': 'global',
                'reason': 'high_reopen_rate',
                'reopen_rate': reopen_rate,
            }
        )

    if completion_rate >= target_completion + 0.15 and reopen_rate <= 0.10:
        _inc(scoring, 'task_hit_weight', 1, min_value=2, max_value=8)
        _inc(scoring, 'create_bonus', 1, min_value=4, max_value=12)
        adjustments.append(
            {
                'type': 'global',
                'reason': 'stable_high_completion',
                'completion_rate': completion_rate,
                'reopen_rate': reopen_rate,
            }
        )

    domains = metrics.get('domains')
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
                multiplier = 1.20
                reason = 'fragile_domain'
            elif domain_completion < 0.70 and domain_reopen >= 0.20:
                multiplier = 1.10
                reason = 'needs_attention'
            elif domain_completion > 0.85 and domain_reopen == 0.0:
                multiplier = 0.90
                reason = 'stable_domain'
            if multiplier != 1.0:
                normalized = round(multiplier, 2)
                multipliers[str(domain)] = normalized
                adjustments.append(
                    {
                        'type': 'domain',
                        'domain': str(domain),
                        'reason': reason,
                        'multiplier': normalized,
                        'completion_rate': domain_completion,
                        'reopen_rate': domain_reopen,
                    }
                )
        scoring['domain_multipliers'] = dict(sorted(multipliers.items(), key=lambda item: item[0]))
    return scoring, adjustments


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
