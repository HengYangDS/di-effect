"""Support helpers for skill opportunity task sync.

Responsibility: Load local-first opportunity/policy artifacts and resolve skill sync thresholds.
Usage: Call from skill opportunity sync scripts before planning or writing sync reports.
Boundary: Repo-local JSON parsing and threshold resolution only; no provider mutations.
"""

# ============================================================================
# Imports
# ============================================================================

import hashlib
import json
import re
from datetime import datetime
from datetime import timezone
from pathlib import Path
from typing import Dict
from typing import List
from typing import Optional
from typing import Tuple

from di_effect_tooling.repo.opportunity_defaults import SKILLS_OPPORTUNITIES_JSON
from di_effect_tooling.repo.opportunity_defaults import SKILLS_OPPORTUNITIES_MARKDOWN
from di_effect_tooling.workflow.opportunity_decision import build_linear_utility
from di_effect_tooling.workflow.opportunity_decision import (
    resolve_utility_payload as resolve_utility_payload_shared,
)
from di_effect_tooling.workflow.telemetry import parse_float
from di_effect_tooling.workflow.telemetry import parse_int

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    '_load_json',
    '_load_opportunities',
    '_resolve_thresholds',
    '_utc_now',
    '_write_history',
    '_write_json',
]

# ============================================================================
# Config
# ============================================================================

SCORE_THRESHOLD_DEFAULT = 20
REACTIVATE_THRESHOLD_DEFAULT = 35
MAX_ACTIONS_DEFAULT = 3
MIN_PRIORITY_SCORE_DEFAULT = 20
MIN_CONFIDENCE_DEFAULT = 0.45
MIN_EXPECTED_ROI_DEFAULT = 0.25

# ============================================================================
# Public API
# ============================================================================


def _resolve_thresholds(args, *, policy_payload: Dict[str, object]) -> Dict[str, object]:  # noqa: ANN001
    """Resolve CLI/policy/default thresholds for skill opportunity sync.

    Args:
        args: CLI/runtime arguments object.
        policy_payload (Dict[str, object]): Loaded policy payload.

    Returns:
        Dict[str, object]: Resolved thresholds and source metadata.
    """
    policy_thresholds = _policy_thresholds(policy_payload)
    min_priority_score, min_priority_score_source = _resolve_int_threshold(
        cli_value=getattr(args, 'min_priority_score', None),
        policy_value=policy_thresholds.get('min_priority_score'),
        default=MIN_PRIORITY_SCORE_DEFAULT,
    )
    min_confidence, min_confidence_source = _resolve_float_threshold(
        cli_value=getattr(args, 'min_confidence', None),
        policy_value=policy_thresholds.get('min_confidence'),
        default=MIN_CONFIDENCE_DEFAULT,
    )
    min_expected_roi, min_expected_roi_source = _resolve_float_threshold(
        cli_value=getattr(args, 'min_expected_roi', None),
        policy_value=policy_thresholds.get('min_expected_roi'),
        default=MIN_EXPECTED_ROI_DEFAULT,
    )
    return {
        'score_threshold': int(getattr(args, 'score_threshold', SCORE_THRESHOLD_DEFAULT)),
        'reactivate_threshold': int(
            getattr(args, 'reactivate_threshold', REACTIVATE_THRESHOLD_DEFAULT)
        ),
        'max_actions': int(getattr(args, 'max_actions', MAX_ACTIONS_DEFAULT)),
        'min_priority_score': min_priority_score,
        'min_confidence': min_confidence,
        'min_expected_roi': min_expected_roi,
        'sources': {
            'min_priority_score': min_priority_score_source,
            'min_confidence': min_confidence_source,
            'min_expected_roi': min_expected_roi_source,
        },
    }


def _load_opportunities(path: Path) -> List[Dict[str, object]]:
    """Load opportunity rows from one JSON report.

    Args:
        path (Path): Report path.

    Returns:
        List[Dict[str, object]]: Opportunity rows.
    """
    payload = _load_json(path)
    rows = payload.get('opportunities')
    if not isinstance(rows, list):
        return []
    return [item for item in rows if isinstance(item, dict)]


def _load_json(path: Path) -> Dict[str, object]:
    """Load one JSON object from disk, returning an empty mapping on failure.

    Args:
        path (Path): JSON file path.

    Returns:
        Dict[str, object]: Loaded payload.
    """
    if not path.exists():
        return {}
    try:
        payload = json.loads(path.read_text(encoding='utf-8'))
    except ValueError:
        return {}
    if isinstance(payload, dict):
        return payload
    return {}


def _write_json(path: Path, payload: Dict[str, object]) -> None:
    """Write one JSON payload to disk.

    Args:
        path (Path): Output path.
        payload (Dict[str, object]): Payload to write.
    """
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        json.dumps(payload, indent=2, sort_keys=True, ensure_ascii=True) + '\n',
        encoding='utf-8',
    )


def _write_history(report_path: Path, payload: Dict[str, object]) -> None:
    """Write one timestamped history snapshot beside the latest report.

    Args:
        report_path (Path): Latest report path.
        payload (Dict[str, object]): Payload to snapshot.
    """
    history_dir = report_path.parent / 'history'
    history_dir.mkdir(parents=True, exist_ok=True)
    stamp = datetime.now(timezone.utc).strftime('%Y%m%d_%H%M%S')
    history_path = history_dir / 'opportunity_tasks_{0}.json'.format(stamp)
    history_path.write_text(
        json.dumps(payload, indent=2, sort_keys=True, ensure_ascii=True) + '\n',
        encoding='utf-8',
    )


def _utc_now() -> str:
    """Return current UTC timestamp.

    Returns:
        str: UTC timestamp.
    """
    return datetime.now(timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ')


# ============================================================================
# Helpers
# ============================================================================


def _candidate_files(skill_name: str) -> List[str]:
    """Return candidate file list for the generated task.

    Args:
        skill_name (str): Candidate skill folder name.

    Returns:
        List[str]: Candidate file paths.
    """
    files = [
        SKILLS_OPPORTUNITIES_JSON,
        SKILLS_OPPORTUNITIES_MARKDOWN,
    ]
    if skill_name and _is_skill_name(skill_name):
        files.extend(
            [
                'skills/{0}/SKILL.md'.format(skill_name),
                'skills/{0}/agents/interface.yaml'.format(skill_name),
            ]
        )
    return files


def _is_skill_name(value: str) -> bool:
    """Return True when a value looks like a skill folder name.

    Args:
        value (str): Candidate folder token.

    Returns:
        bool: True when the token looks like a valid skill folder name.
    """
    return bool(re.match(r'^[a-z0-9][a-z0-9-]{1,63}$', value))


def _priority_from_score(score: int) -> int:
    """Map opportunity score to task priority range [0,5].

    Args:
        score (int): Opportunity score.

    Returns:
        int: Task priority.
    """
    if score >= 80:
        return 5
    if score >= 50:
        return 4
    if score >= 35:
        return 3
    if score >= 20:
        return 2
    return 1


def _task_id_for_opportunity(opportunity: Dict[str, object]) -> str:
    """Build deterministic task id from opportunity id/domain.

    Args:
        opportunity (Dict[str, object]): Opportunity payload.

    Returns:
        str: Stable task identifier.
    """
    opportunity_id = str(opportunity.get('id') or '')
    domain = _slug(str(opportunity.get('domain') or 'skill'))
    digest = hashlib.sha1(opportunity_id.encode('utf-8')).hexdigest()[:8]
    return 'skill-opp-{0}-{1}'.format(domain[:16] or 'skill', digest)


def _slug(value: str) -> str:
    """Normalize a slug to lowercase letters/digits/hyphens.

    Args:
        value (str): Raw token.

    Returns:
        str: Normalized slug.
    """
    slug = re.sub(r'[^a-z0-9]+', '-', value.lower()).strip('-')
    return slug or 'skill'


def _resolve_utility_payload(
    *,
    item: Dict[str, object],
    score: int,
    priority_score: int,
) -> Tuple[Dict[str, object], float]:
    """Resolve normalized utility payload and utility score.

    Args:
        item (Dict[str, object]): Opportunity payload.
        score (int): Raw opportunity score.
        priority_score (int): Blended priority score.

    Returns:
        Tuple[Dict[str, object], float]: Utility payload and normalized utility score.
    """
    resolved = resolve_utility_payload_shared(
        utility=item.get('utility'),
        utility_score=item.get('utility_score'),
        fallback_positive_terms={'priority_score': float(priority_score)},
        fallback_scale=1.0,
        fallback_score=float(priority_score if priority_score > 0 else score),
    )
    utility = resolved['utility']
    if isinstance(utility, dict):
        return utility, float(resolved['utility_score'])
    return build_linear_utility(
        positive_terms={'priority_score': float(priority_score)},
        scale=1.0,
    ), float(priority_score if priority_score > 0 else score)


def _safe_float(raw: object) -> Optional[float]:
    """Parse float safely.

    Args:
        raw (object): Candidate value.

    Returns:
        Optional[float]: Parsed float, or None.
    """
    return parse_float(raw)


def _safe_int(raw: object) -> Optional[int]:
    """Parse int safely.

    Args:
        raw (object): Candidate value.

    Returns:
        Optional[int]: Parsed int, or None.
    """
    return parse_int(raw)


def _fallback_confidence_from_score(score: int) -> float:
    """Fallback confidence when opportunity payload is missing confidence.

    Args:
        score (int): Raw opportunity score.

    Returns:
        float: Fallback confidence ratio.
    """
    return max(0.30, min(0.95, score / 100.0))


def _fallback_expected_roi_from_score(score: int) -> float:
    """Fallback expected ROI when opportunity payload is missing ROI.

    Args:
        score (int): Raw opportunity score.

    Returns:
        float: Fallback ROI ratio.
    """
    return max(0.20, min(0.90, score / 120.0))


def _policy_thresholds(policy_payload: Dict[str, object]) -> Dict[str, object]:
    """Return threshold mapping from one policy payload.

    Args:
        policy_payload (Dict[str, object]): Policy payload.

    Returns:
        Dict[str, object]: Threshold mapping.
    """
    thresholds = policy_payload.get('thresholds')
    if isinstance(thresholds, dict):
        return thresholds
    return {}


def _resolve_int_threshold(
    *,
    cli_value: object,
    policy_value: object,
    default: int,
) -> Tuple[int, str]:
    """Resolve one integer threshold from cli, policy, then default.

    Args:
        cli_value (object): CLI override.
        policy_value (object): Policy override.
        default (int): Default value.

    Returns:
        Tuple[int, str]: Resolved value and source.
    """
    for value, source in ((cli_value, 'cli'), (policy_value, 'policy')):
        try:
            if value is None:
                continue
            return int(value), source
        except (TypeError, ValueError):
            continue
    return default, 'default'


def _resolve_float_threshold(
    *,
    cli_value: object,
    policy_value: object,
    default: float,
) -> Tuple[float, str]:
    """Resolve one float threshold from cli, policy, then default.

    Args:
        cli_value (object): CLI override.
        policy_value (object): Policy override.
        default (float): Default value.

    Returns:
        Tuple[float, str]: Resolved value and source.
    """
    for value, source in ((cli_value, 'cli'), (policy_value, 'policy')):
        parsed = parse_float(value)
        if parsed is not None:
            return parsed, source
    return default, 'default'
