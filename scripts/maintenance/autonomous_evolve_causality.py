"""Skill-opportunity causality helpers for autonomous evolve workflow."""

# ============================================================================
# Imports
# ============================================================================

import json
from datetime import datetime
from datetime import timezone
from pathlib import Path
from typing import Dict
from typing import List
from typing import Optional
from typing import Set
from typing import Tuple

from di_effect_tooling.evidence.session import EvidenceSession
from di_effect_tooling.repo.opportunity_defaults import SKILLS_OPPORTUNITIES_JSON
from di_effect_tooling.repo.opportunity_defaults import SKILLS_OPPORTUNITY_WEIGHTS_JSON
from di_effect_tooling.workflow.telemetry import parse_float
from di_effect_tooling.workflow.telemetry import parse_int
from di_effect_tooling.workflow.telemetry import parse_utc_timestamp

# ============================================================================
# Config
# ============================================================================

SKILL_WEIGHTS_ARTIFACT = SKILLS_OPPORTUNITY_WEIGHTS_JSON
SKILL_OPPORTUNITIES_ARTIFACT = SKILLS_OPPORTUNITIES_JSON
SKILL_CAUSALITY_REPORT_NAME = 'skill-opportunity-causality.json'
CAUSALITY_HISTORY_GLOB = 'var/evidence/*/skill-opportunity-causality.json'
CAUSALITY_ALERT_HISTORY_LIMIT = 12
CAUSALITY_ALERT_MIN_STREAK = 2

# ============================================================================
# Helpers
# ============================================================================


def _utc_now() -> str:
    """Return current UTC timestamp in ISO8601 Z format."""
    return datetime.now(timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ')


def _capture_skill_snapshot(root: Path) -> Dict[str, object]:
    """Capture current skill scoring/opportunity snapshot."""
    weights_payload = _load_json_object(root / SKILL_WEIGHTS_ARTIFACT)
    opportunities_payload = _load_json_object(root / SKILL_OPPORTUNITIES_ARTIFACT)
    return {
        'weights': _extract_scoring(weights_payload),
        'opportunities': _extract_opportunity_rows(opportunities_payload),
    }


def _load_json_object(path: Path) -> Dict[str, object]:
    """Load JSON object safely."""
    if not path.exists():
        return {}
    try:
        payload = json.loads(path.read_text(encoding='utf-8'))
    except ValueError:
        return {}
    if isinstance(payload, dict):
        return payload
    return {}


def _extract_scoring(payload: Dict[str, object]) -> Dict[str, object]:
    """Extract scoring fields from opportunity weights payload."""
    candidate = payload.get('scoring') if isinstance(payload.get('scoring'), dict) else payload
    if not isinstance(candidate, dict):
        return {}
    scoring: Dict[str, object] = {}
    for field in (
        'task_hit_weight',
        'revisit_weight',
        'gate_failure_weight',
        'coverage_gap_weight',
        'create_bonus',
        'sync_pressure_weight',
        'causality_divergence_weight',
    ):
        value = _safe_int(candidate.get(field))
        if value is not None:
            scoring[field] = value
    multipliers = candidate.get('domain_multipliers')
    normalized_multipliers: Dict[str, float] = {}
    if isinstance(multipliers, dict):
        for domain, raw in multipliers.items():
            value = _safe_float(raw)
            if value is None:
                continue
            normalized_multipliers[str(domain)] = round(value, 4)
    scoring['domain_multipliers'] = normalized_multipliers
    return scoring


def _extract_opportunity_rows(payload: Dict[str, object]) -> List[Dict[str, object]]:
    """Extract lightweight opportunity rows with rank and key scores."""
    rows = payload.get('opportunities')
    if not isinstance(rows, list):
        return []
    extracted: List[Dict[str, object]] = []
    for rank, item in enumerate(rows, start=1):
        if not isinstance(item, dict):
            continue
        row_id = str(item.get('id') or '').strip()
        if not row_id:
            continue
        extracted.append(
            {
                'id': row_id,
                'domain': str(item.get('domain') or '').strip(),
                'rank': rank,
                'score': int(item.get('score') or 0),
                'priority_score': int(item.get('priority_score') or item.get('score') or 0),
            }
        )
    return extracted


def _build_skill_causality_report(
    *,
    before_snapshot: Dict[str, object],
    after_snapshot: Dict[str, object],
    steps: List[Dict[str, object]],
    root: Optional[Path] = None,
) -> Dict[str, object]:
    """Build causal comparison report for weight and ranking evolution."""
    step_status = {
        'tune_skill_opportunity_weights': _step_status(steps, 'tune_skill_opportunity_weights'),
        'discover_skill_opportunities': _step_status(steps, 'discover_skill_opportunities'),
        'sync_skill_evolution_tasks': _step_status(steps, 'sync_skill_evolution_tasks'),
    }
    weights_before = before_snapshot.get('weights')
    weights_after = after_snapshot.get('weights')
    opportunities_before = before_snapshot.get('opportunities')
    opportunities_after = after_snapshot.get('opportunities')
    before_scoring = weights_before if isinstance(weights_before, dict) else {}
    after_scoring = weights_after if isinstance(weights_after, dict) else {}
    before_rows = opportunities_before if isinstance(opportunities_before, list) else []
    after_rows = opportunities_after if isinstance(opportunities_after, list) else []

    weight_deltas = _weight_deltas(before_scoring, after_scoring)
    ranking_deltas = _ranking_deltas(before_rows, after_rows)
    inferred_links = _infer_weight_rank_links(
        before_scoring=before_scoring,
        after_scoring=after_scoring,
        before_rows=before_rows,
        after_rows=after_rows,
    )
    divergence_alerts = _build_causality_divergence_alerts(
        root=root,
        current_report={
            'inferred_links': inferred_links,
            'ranking_deltas': ranking_deltas,
            'generated_at': _utc_now(),
        },
        min_streak=CAUSALITY_ALERT_MIN_STREAK,
        max_reports=CAUSALITY_ALERT_HISTORY_LIMIT,
    )
    auto_denoise_recommendations = _build_auto_denoise_recommendations(divergence_alerts)
    return {
        'generated_at': _utc_now(),
        'step_status': step_status,
        'analysis_ready': (
            step_status['tune_skill_opportunity_weights'] == 'ok'
            and step_status['discover_skill_opportunities'] == 'ok'
        ),
        'weights_changed': bool(weight_deltas.get('global') or weight_deltas.get('domain')),
        'opportunity_ranking_changed': bool(ranking_deltas),
        'weight_deltas': weight_deltas,
        'ranking_deltas': ranking_deltas,
        'inferred_links': inferred_links,
        'divergence_alerts': divergence_alerts,
        'auto_denoise_recommendations': auto_denoise_recommendations,
        'counts': {
            'before_opportunities': len(before_rows),
            'after_opportunities': len(after_rows),
            'weight_global_changes': len(weight_deltas.get('global', [])),
            'weight_domain_changes': len(weight_deltas.get('domain', [])),
            'ranking_changes': len(ranking_deltas),
            'divergence_alerts': len(divergence_alerts),
        },
    }


def _weight_deltas(
    before_scoring: Dict[str, object],
    after_scoring: Dict[str, object],
) -> Dict[str, List[Dict[str, object]]]:
    """Compute global and domain multiplier deltas."""
    global_changes: List[Dict[str, object]] = []
    for field in (
        'task_hit_weight',
        'revisit_weight',
        'gate_failure_weight',
        'coverage_gap_weight',
        'create_bonus',
        'sync_pressure_weight',
        'causality_divergence_weight',
    ):
        before_value = _safe_int(before_scoring.get(field))
        after_value = _safe_int(after_scoring.get(field))
        if before_value is None and after_value is None:
            continue
        if before_value == after_value:
            continue
        global_changes.append(
            {
                'field': field,
                'before': before_value,
                'after': after_value,
                'delta': (after_value or 0) - (before_value or 0),
            }
        )
    before_domains_raw = before_scoring.get('domain_multipliers')
    after_domains_raw = after_scoring.get('domain_multipliers')
    before_domains = before_domains_raw if isinstance(before_domains_raw, dict) else {}
    after_domains = after_domains_raw if isinstance(after_domains_raw, dict) else {}
    domain_changes: List[Dict[str, object]] = []
    for domain in sorted(set(before_domains.keys()) | set(after_domains.keys())):
        before_value = _safe_float(before_domains.get(domain))
        after_value = _safe_float(after_domains.get(domain))
        if before_value is None and after_value is None:
            continue
        if (
            before_value is not None
            and after_value is not None
            and abs(after_value - before_value) < 1e-9
        ):
            continue
        domain_changes.append(
            {
                'domain': domain,
                'before': round(before_value, 4) if before_value is not None else None,
                'after': round(after_value, 4) if after_value is not None else None,
                'delta': round((after_value or 1.0) - (before_value or 1.0), 4),
            }
        )
    return {'global': global_changes, 'domain': domain_changes}


def _ranking_deltas(
    before_rows: List[Dict[str, object]],
    after_rows: List[Dict[str, object]],
) -> List[Dict[str, object]]:
    """Compute per-opportunity ranking/score deltas."""
    before_map = {str(item.get('id') or ''): item for item in before_rows if isinstance(item, dict)}
    after_map = {str(item.get('id') or ''): item for item in after_rows if isinstance(item, dict)}
    results: List[Dict[str, object]] = []
    for row_id in sorted(set(before_map.keys()) | set(after_map.keys())):
        if not row_id:
            continue
        before = before_map.get(row_id) or {}
        after = after_map.get(row_id) or {}
        before_rank = _safe_int(before.get('rank'))
        after_rank = _safe_int(after.get('rank'))
        before_priority = _safe_int(before.get('priority_score')) or 0
        after_priority = _safe_int(after.get('priority_score')) or 0
        before_score = _safe_int(before.get('score')) or 0
        after_score = _safe_int(after.get('score')) or 0
        state = 'stable'
        if row_id not in before_map:
            state = 'new'
        elif row_id not in after_map:
            state = 'resolved'
        rank_delta = None
        if before_rank is not None and after_rank is not None:
            rank_delta = before_rank - after_rank
        changed = (
            state != 'stable'
            or rank_delta not in (None, 0)
            or before_priority != after_priority
            or before_score != after_score
        )
        if not changed:
            continue
        results.append(
            {
                'id': row_id,
                'domain': str(after.get('domain') or before.get('domain') or ''),
                'state': state,
                'before_rank': before_rank,
                'after_rank': after_rank,
                'rank_delta': rank_delta,
                'before_priority_score': before_priority,
                'after_priority_score': after_priority,
                'priority_delta': after_priority - before_priority,
                'before_score': before_score,
                'after_score': after_score,
                'score_delta': after_score - before_score,
            }
        )
    results.sort(
        key=lambda item: (
            0 if str(item.get('state') or '') != 'stable' else 1,
            -abs(_safe_int(item.get('rank_delta')) or 0),
            -abs(_safe_int(item.get('priority_delta')) or 0),
            str(item.get('id') or ''),
        )
    )
    return results[:40]


def _infer_weight_rank_links(
    *,
    before_scoring: Dict[str, object],
    after_scoring: Dict[str, object],
    before_rows: List[Dict[str, object]],
    after_rows: List[Dict[str, object]],
) -> List[Dict[str, object]]:
    """Infer simple domain-level links between multiplier and score shifts."""
    before_domains_raw = before_scoring.get('domain_multipliers')
    after_domains_raw = after_scoring.get('domain_multipliers')
    before_domains = before_domains_raw if isinstance(before_domains_raw, dict) else {}
    after_domains = after_domains_raw if isinstance(after_domains_raw, dict) else {}
    before_mean = _domain_mean_score(before_rows)
    after_mean = _domain_mean_score(after_rows)
    links: List[Dict[str, object]] = []
    for domain in sorted(set(before_domains.keys()) | set(after_domains.keys())):
        before_mult = _safe_float(before_domains.get(domain))
        after_mult = _safe_float(after_domains.get(domain))
        if before_mult is None and after_mult is None:
            continue
        delta_mult = (after_mult or 1.0) - (before_mult or 1.0)
        if abs(delta_mult) < 0.0001:
            continue
        score_before = before_mean.get(domain)
        score_after = after_mean.get(domain)
        if score_before is None or score_after is None:
            relation = 'insufficient_domain_scores'
            delta_score = None
        else:
            delta_score = score_after - score_before
            if abs(delta_score) < 0.5:
                relation = 'weak'
            elif delta_mult * delta_score > 0:
                relation = 'aligned'
            else:
                relation = 'diverged'
        links.append(
            {
                'domain': domain,
                'multiplier_before': round(before_mult, 4) if before_mult is not None else None,
                'multiplier_after': round(after_mult, 4) if after_mult is not None else None,
                'multiplier_delta': round(delta_mult, 4),
                'mean_score_before': round(score_before, 4) if score_before is not None else None,
                'mean_score_after': round(score_after, 4) if score_after is not None else None,
                'mean_score_delta': round(delta_score, 4) if delta_score is not None else None,
                'relation': relation,
            }
        )
    return links


def _build_causality_divergence_alerts(
    *,
    root: Optional[Path],
    current_report: Dict[str, object],
    min_streak: int,
    max_reports: int,
) -> List[Dict[str, object]]:
    """Build per-domain divergence alerts from recent causality history."""
    reports = _load_recent_causality_reports(root=root, max_reports=max_reports)
    reports.insert(0, current_report)
    reports = reports[: max_reports + 1]
    if len(reports) <= 1:
        return []
    domain_universe: Set[str] = set()
    domain_sequences: List[Dict[str, Set[str]]] = []
    for payload in reports:
        diverged = _collect_diverged_domains(payload)
        shifted = _collect_shift_domains(payload)
        domain_universe.update(diverged)
        domain_universe.update(shifted)
        domain_sequences.append({'diverged': diverged, 'shifted': shifted})
    alerts: List[Dict[str, object]] = []
    for domain in sorted(domain_universe):
        diverged_streak = _leading_membership_streak(domain_sequences, domain, key='diverged')
        shifted_streak = _leading_membership_streak(domain_sequences, domain, key='shifted')
        if diverged_streak < min_streak and shifted_streak < min_streak:
            continue
        severity = (
            'high'
            if diverged_streak >= min_streak + 1 or shifted_streak >= min_streak + 2
            else 'medium'
        )
        alerts.append(
            {
                'domain': domain,
                'severity': severity,
                'consecutive_diverged_runs': diverged_streak,
                'consecutive_shift_runs': shifted_streak,
                'min_streak': min_streak,
                'history_runs_considered': len(reports),
            }
        )
    alerts.sort(
        key=lambda item: (
            0 if str(item.get('severity') or '') == 'high' else 1,
            -int(item.get('consecutive_diverged_runs') or 0),
            -int(item.get('consecutive_shift_runs') or 0),
            str(item.get('domain') or ''),
        )
    )
    return alerts[:20]


def _build_auto_denoise_recommendations(
    alerts: List[Dict[str, object]],
) -> List[Dict[str, object]]:
    """Build lightweight auto-denoise recommendations from divergence alerts."""
    recommendations: List[Dict[str, object]] = []
    for alert in alerts[:8]:
        if not isinstance(alert, dict):
            continue
        domain = str(alert.get('domain') or '')
        if not domain:
            continue
        diverged_streak = int(alert.get('consecutive_diverged_runs') or 0)
        shifted_streak = int(alert.get('consecutive_shift_runs') or 0)
        action = 'increase_causality_weight'
        if diverged_streak >= 3:
            action = 'increase_causality_weight_and_reduce_create_bonus'
        elif shifted_streak >= 3:
            action = 'raise_sync_priority_threshold'
        recommendations.append(
            {
                'domain': domain,
                'action': action,
                'why': 'persistent_causality_drift',
                'diverged_streak': diverged_streak,
                'shifted_streak': shifted_streak,
            }
        )
    return recommendations


def _load_recent_causality_reports(
    *, root: Optional[Path], max_reports: int
) -> List[Dict[str, object]]:
    """Load recent causality reports from evidence history."""
    if root is None or max_reports < 1:
        return []
    rows: List[Tuple[datetime, Dict[str, object]]] = []
    for path in root.glob(CAUSALITY_HISTORY_GLOB):
        payload = _load_json(path)
        if not payload:
            continue
        generated_at = _parse_ts(str(payload.get('generated_at') or ''))
        if generated_at is None:
            try:
                generated_at = datetime.fromtimestamp(path.stat().st_mtime, tz=timezone.utc)
            except OSError:
                generated_at = datetime.min.replace(tzinfo=timezone.utc)
        rows.append((generated_at, payload))
    rows.sort(key=lambda item: item[0], reverse=True)
    return [payload for _, payload in rows[:max_reports]]


def _collect_diverged_domains(payload: Dict[str, object]) -> Set[str]:
    """Collect domains marked as diverged in inferred links."""
    domains: Set[str] = set()
    links = payload.get('inferred_links')
    if not isinstance(links, list):
        return domains
    for row in links:
        if not isinstance(row, dict):
            continue
        relation = str(row.get('relation') or '').strip().lower()
        if relation != 'diverged':
            continue
        domain = str(row.get('domain') or '').strip()
        if domain:
            domains.add(domain)
    return domains


def _collect_shift_domains(payload: Dict[str, object]) -> Set[str]:
    """Collect domains with non-stable ranking shifts."""
    domains: Set[str] = set()
    ranking_deltas = payload.get('ranking_deltas')
    if not isinstance(ranking_deltas, list):
        return domains
    for row in ranking_deltas:
        if not isinstance(row, dict):
            continue
        state = str(row.get('state') or '').strip().lower()
        if state in {'', 'stable'}:
            continue
        domain = str(row.get('domain') or '').strip()
        if domain:
            domains.add(domain)
    return domains


def _leading_membership_streak(
    sequence: List[Dict[str, Set[str]]],
    domain: str,
    *,
    key: str,
) -> int:
    """Count consecutive reports from head where domain appears in key-set."""
    streak = 0
    for row in sequence:
        members = row.get(key)
        if not isinstance(members, set):
            break
        if domain in members:
            streak += 1
            continue
        break
    return streak


def _domain_mean_score(rows: List[Dict[str, object]]) -> Dict[str, float]:
    """Compute per-domain mean opportunity score."""
    accum: Dict[str, Dict[str, float]] = {}
    for row in rows:
        if not isinstance(row, dict):
            continue
        domain = str(row.get('domain') or '').strip()
        if not domain:
            continue
        score = float(_safe_int(row.get('score')) or 0)
        bucket = accum.get(domain)
        if not isinstance(bucket, dict):
            bucket = {'sum': 0.0, 'count': 0.0}
            accum[domain] = bucket
        bucket['sum'] += score
        bucket['count'] += 1.0
    result: Dict[str, float] = {}
    for domain, bucket in accum.items():
        count = float(bucket.get('count') or 0.0)
        if count <= 0.0:
            continue
        result[domain] = float(bucket.get('sum') or 0.0) / count
    return result


def _step_status(steps: List[Dict[str, object]], name: str) -> str:
    """Return status label for a named step."""
    for step in reversed(steps):
        if str(step.get('name') or '') != name:
            continue
        code = _safe_int(step.get('exit_code'))
        return 'ok' if code == 0 else 'failed'
    return 'missing'


def _write_skill_causality_report(
    evidence: EvidenceSession,
    report: Dict[str, object],
) -> Optional[Path]:
    """Persist skill causality report to evidence directory."""
    if not evidence.evidence_dir:
        return None
    report_path = evidence.evidence_dir / SKILL_CAUSALITY_REPORT_NAME
    report_path.write_text(
        json.dumps(report, indent=2, sort_keys=True, ensure_ascii=True) + '\n',
        encoding='utf-8',
    )
    return report_path


def _safe_int(raw: object) -> Optional[int]:
    """Parse int safely."""
    return parse_int(raw)


def _safe_float(raw: object) -> Optional[float]:
    """Parse float safely."""
    return parse_float(raw)


def _parse_ts(raw: str) -> Optional[datetime]:
    """Parse timestamp in ISO8601 / UTC formats."""
    return parse_utc_timestamp(raw)


def _load_json(path: Path) -> Dict[str, object]:
    """Load JSON object from path with safe fallback."""
    if not path.exists():
        return {}
    try:
        payload = json.loads(path.read_text(encoding='utf-8'))
    except ValueError:
        return {}
    if isinstance(payload, dict):
        return payload
    return {}
