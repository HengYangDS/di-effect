"""Policy and report helpers for refactor opportunity task synchronization."""

# ============================================================================
# Imports
# ============================================================================

import hashlib
import json
from datetime import datetime
from datetime import timezone
from pathlib import Path
from types import SimpleNamespace
from typing import Callable
from typing import Dict
from typing import Iterable
from typing import List
from typing import Optional
from typing import Tuple

from di_effect_tooling.workflow.jsonio import load_json_object
from di_effect_tooling.workflow.opportunity_decision import build_filter_trace
from di_effect_tooling.workflow.opportunity_decision import resolve_utility_payload
from di_effect_tooling.workflow.telemetry import parse_float
from di_effect_tooling.workflow.telemetry import parse_int

# ============================================================================
# Config
# ============================================================================

APPLY_MODES = {'full', 'canary'}
SCORE_THRESHOLD_DEFAULT = 24
REACTIVATE_THRESHOLD_DEFAULT = 36
MAX_ACTIONS_DEFAULT = 4
MIN_PRIORITY_DEFAULT = 2
MIN_UTILITY_SCORE_DEFAULT = 18.0
APPLY_MODE_DEFAULT = 'full'
CANARY_CREATE_LIMIT_DEFAULT = 1
DESTRUCTIVE_CREATE_LIMIT_DEFAULT = 1

# ============================================================================
# Helpers
# ============================================================================


def _load_json(path: Path) -> Dict[str, object]:
    """Load JSON payload with dict fallback."""
    payload = load_json_object(path)
    if isinstance(payload, dict):
        return payload
    return {}


def _resolve_thresholds(
    *, args: SimpleNamespace, policy_payload: Dict[str, object]
) -> Dict[str, object]:
    """Resolve thresholds from CLI overrides, then policy, then defaults."""
    policy_thresholds = _policy_thresholds(policy_payload)
    score_threshold, score_source = _resolve_int_threshold(
        cli_value=getattr(args, 'score_threshold', None),
        policy_value=policy_thresholds.get('score_threshold'),
        default=SCORE_THRESHOLD_DEFAULT,
        minimum=1,
    )
    reactivate_threshold, reactivate_source = _resolve_int_threshold(
        cli_value=getattr(args, 'reactivate_threshold', None),
        policy_value=policy_thresholds.get('reactivate_threshold'),
        default=REACTIVATE_THRESHOLD_DEFAULT,
        minimum=1,
    )
    max_actions, max_actions_source = _resolve_int_threshold(
        cli_value=getattr(args, 'max_actions', None),
        policy_value=policy_thresholds.get('max_actions'),
        default=MAX_ACTIONS_DEFAULT,
        minimum=1,
    )
    min_priority, min_priority_source = _resolve_int_threshold(
        cli_value=getattr(args, 'min_priority', None),
        policy_value=policy_thresholds.get('min_priority'),
        default=MIN_PRIORITY_DEFAULT,
        minimum=1,
    )
    min_utility_score, min_utility_source = _resolve_float_threshold(
        cli_value=getattr(args, 'min_utility_score', None),
        policy_value=policy_thresholds.get('min_utility_score'),
        default=MIN_UTILITY_SCORE_DEFAULT,
        minimum=0.0,
    )
    apply_mode, apply_mode_source = _resolve_mode_threshold(
        cli_value=getattr(args, 'apply_mode', None),
        policy_value=policy_thresholds.get('apply_mode'),
        default=APPLY_MODE_DEFAULT,
    )
    canary_create_limit, canary_source = _resolve_int_threshold(
        cli_value=getattr(args, 'canary_create_limit', None),
        policy_value=policy_thresholds.get('canary_create_limit'),
        default=CANARY_CREATE_LIMIT_DEFAULT,
        minimum=1,
    )
    destructive_create_limit, destructive_source = _resolve_int_threshold(
        cli_value=getattr(args, 'destructive_create_limit', None),
        policy_value=policy_thresholds.get('destructive_create_limit'),
        default=DESTRUCTIVE_CREATE_LIMIT_DEFAULT,
        minimum=1,
    )
    return {
        'score_threshold': score_threshold,
        'reactivate_threshold': reactivate_threshold,
        'max_actions': max_actions,
        'min_priority': min_priority,
        'min_utility_score': min_utility_score,
        'apply_mode': apply_mode,
        'canary_create_limit': canary_create_limit,
        'destructive_create_limit': destructive_create_limit,
        'sources': {
            'score_threshold': score_source,
            'reactivate_threshold': reactivate_source,
            'max_actions': max_actions_source,
            'min_priority': min_priority_source,
            'min_utility_score': min_utility_source,
            'apply_mode': apply_mode_source,
            'canary_create_limit': canary_source,
            'destructive_create_limit': destructive_source,
        },
    }


def _policy_thresholds(policy_payload: Dict[str, object]) -> Dict[str, object]:
    """Return thresholds mapping from policy payload."""
    thresholds = policy_payload.get('thresholds')
    if isinstance(thresholds, dict):
        return thresholds
    return policy_payload if isinstance(policy_payload, dict) else {}


def _resolve_int_threshold(
    *, cli_value: Optional[int], policy_value: object, default: int, minimum: int
) -> Tuple[int, str]:
    """Resolve integer threshold and source label."""
    if cli_value is not None:
        return int(cli_value), 'cli'
    parsed = _safe_int(policy_value)
    if parsed is not None and parsed >= minimum:
        return parsed, 'policy'
    return default, 'default'


def _resolve_float_threshold(
    *, cli_value: Optional[float], policy_value: object, default: float, minimum: float
) -> Tuple[float, str]:
    """Resolve float threshold and source label."""
    if cli_value is not None:
        return float(cli_value), 'cli'
    parsed = _safe_float(policy_value)
    if parsed is not None and parsed >= minimum:
        return float(parsed), 'policy'
    return default, 'default'


def _resolve_mode_threshold(
    *, cli_value: Optional[str], policy_value: object, default: str
) -> Tuple[str, str]:
    """Resolve apply mode and source label."""
    if cli_value is not None:
        return str(cli_value), 'cli'
    candidate = str(policy_value or '').strip().lower()
    if candidate in APPLY_MODES:
        return candidate, 'policy'
    return default, 'default'


def _load_opportunities(path: Path) -> List[Dict[str, object]]:
    """Load opportunities list from a report file."""
    if not path.exists():
        return []
    try:
        payload = json.loads(path.read_text(encoding='utf-8'))
    except ValueError:
        return []
    rows = payload.get('opportunities')
    if not isinstance(rows, list):
        return []
    return [item for item in rows if isinstance(item, dict)]


def _write_history(report_path: Path, payload: Dict[str, object]) -> None:
    """Write timestamped history snapshot beside the latest report."""
    history_dir = report_path.parent / 'history'
    history_dir.mkdir(parents=True, exist_ok=True)
    history_path = history_dir / 'opportunity_tasks_{0}.json'.format(
        datetime.now(timezone.utc).strftime('%Y%m%d_%H%M%S')
    )
    history_path.write_text(
        json.dumps(payload, indent=2, sort_keys=True, ensure_ascii=True) + '\n',
        encoding='utf-8',
    )


def _safe_float(raw: object) -> Optional[float]:
    """Parse float safely."""
    return parse_float(raw)


def _safe_int(raw: object) -> Optional[int]:
    """Parse int safely."""
    return parse_int(raw)


def _utc_now() -> str:
    """Return current UTC timestamp."""
    return datetime.now(timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ')


def _action_record(item: Dict[str, object], status: str, code: int) -> Dict[str, object]:
    """Build action record for one refactor sync action."""
    return {
        'status': status,
        'exit_code': code,
        'operation': item.get('operation', ''),
        'task_id': item.get('task_id', ''),
        'opportunity_id': item.get('opportunity_id', ''),
        'domain': item.get('domain', ''),
        'score': item.get('score', 0),
        'priority': item.get('priority', 0),
        'title': item.get('title', ''),
        'summary': item.get('summary', ''),
        'action': item.get('action', ''),
        'trend': item.get('trend', ''),
        'destructive_candidate': bool(item.get('destructive_candidate', False)),
        'sync_destructive_candidate': bool(item.get('sync_destructive_candidate', False)),
        'utility_score': item.get('utility_score', item.get('score', 0)),
        'refresh_fields': list(item.get('refresh_fields') or []),
        'selection_trace': item.get('selection_trace'),
        'stability_runs': item.get('stability_runs', 1),
        'promotion_ready': item.get('promotion_ready', True),
    }


def _plan_stale_closures(
    *,
    tasks: Dict[str, Dict],
    active_task_ids: Iterable[str],
    limit: int,
    is_managed_open_task: Callable[[str, Dict], bool],
) -> List[Dict[str, object]]:
    """Plan deterministic close actions for managed open tasks no longer active."""
    if limit <= 0:
        return []
    active_ids = {str(task_id).strip() for task_id in active_task_ids if str(task_id).strip()}
    planned: List[Dict[str, object]] = []
    for task_id in sorted(tasks):
        task = tasks.get(task_id)
        if not isinstance(task, dict):
            continue
        if task_id in active_ids or not is_managed_open_task(task_id, task):
            continue
        planned.append(
            {
                'operation': 'close',
                'task_id': task_id,
                'title': str(task.get('title') or ''),
                'summary': str(task.get('summary') or 'refactor opportunity no longer selected'),
                'priority': int(task.get('priority') or 0),
                'scope': str(task.get('scope') or ''),
            }
        )
        if len(planned) >= limit:
            break
    return planned


def _resolve_opportunity_utility(*, item: Dict[str, object], score: int) -> Dict[str, object]:
    """Resolve normalized utility payload for refactor opportunity planning."""
    trend = str(item.get('trend') or '')
    trend_bonus = 2.0 if trend in {'new', 'up'} else 0.0
    destructive_penalty = 1.0 if bool(item.get('destructive_candidate', False)) else 0.0
    return resolve_utility_payload(
        utility=item.get('utility'),
        utility_score=item.get('utility_score'),
        fallback_positive_terms={
            'score': float(score),
            'trend_bonus': trend_bonus,
        },
        fallback_penalty_terms={'destructive_candidate': destructive_penalty},
        fallback_scale=1.0,
        fallback_score=float(score),
    )


def _append_skip(
    *,
    skipped: List[Dict[str, object]],
    skip_reasons: Dict[str, int],
    opportunity: Dict[str, object],
    reason: str,
    utility: Dict[str, object],
    details: Dict[str, object],
) -> None:
    """Append skipped-opportunity diagnostic payload."""
    key = str(reason).strip() or 'unknown'
    skip_reasons[key] = int(skip_reasons.get(key) or 0) + 1
    item = {
        'opportunity_id': _opportunity_id(opportunity),
        'path': str(opportunity.get('path') or ''),
        'domain': str(opportunity.get('domain') or ''),
        'score': int(opportunity.get('score') or 0),
        'priority': int(opportunity.get('priority') or 0),
        'trend': str(opportunity.get('trend') or ''),
        'reason': key,
        'utility_score': float(utility.get('utility_score') or 0.0),
        'promotion_ready': bool(opportunity.get('promotion_ready', True)),
        'stability_runs': int(opportunity.get('stability_runs') or 1),
    }
    item['filter_trace'] = build_filter_trace(reason=key, utility=utility, details=details)
    skipped.append(item)


def _opportunity_id(opportunity: Dict[str, object]) -> str:
    """Return stable opportunity id for diagnostics."""
    value = str(opportunity.get('id') or '').strip()
    if value:
        return value
    return _task_id_for_opportunity(opportunity)


def _task_id_for_opportunity(opportunity: Dict[str, object]) -> str:
    """Build deterministic task id for a refactor opportunity."""
    explicit = str(opportunity.get('id') or '').strip()
    if explicit:
        return 'refactor-{0}'.format(explicit)
    key = str(opportunity.get('key') or opportunity.get('path') or opportunity.get('domain') or '')
    digest = hashlib.sha1(key.encode('utf-8')).hexdigest()[:12]
    return 'refactor-{0}'.format(digest)
