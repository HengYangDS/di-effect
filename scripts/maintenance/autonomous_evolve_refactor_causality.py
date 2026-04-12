"""Refactor-opportunity causality helpers for autonomous evolve workflow."""

# ============================================================================
# Imports
# ============================================================================

from datetime import datetime
from datetime import timezone
from pathlib import Path
from typing import Dict
from typing import List
from typing import Optional
from typing import Set
from typing import Tuple

from di_effect_stdlib.config.loaders.files import write_json_document
from di_effect_tooling.evidence.session import EvidenceSession
from di_effect_tooling.repo.opportunity_defaults import REFACTOR_OPPORTUNITIES_JSON
from di_effect_tooling.repo.opportunity_defaults import REFACTOR_OPPORTUNITY_WEIGHTS_JSON
from scripts.maintenance import autonomous_evolve_causality as shared_causality

# ============================================================================
# Config
# ============================================================================

REFACTOR_WEIGHTS_ARTIFACT = REFACTOR_OPPORTUNITY_WEIGHTS_JSON
REFACTOR_OPPORTUNITIES_ARTIFACT = REFACTOR_OPPORTUNITIES_JSON
REFACTOR_CAUSALITY_REPORT_NAME = 'refactor-opportunity-causality.json'
REFACTOR_CAUSALITY_HISTORY_GLOB = 'var/evidence/*/refactor-opportunity-causality.json'
REFACTOR_CAUSALITY_ALERT_HISTORY_LIMIT = 12
REFACTOR_CAUSALITY_ALERT_MIN_STREAK = 2

# ============================================================================
# Helpers
# ============================================================================


def _utc_now() -> str:
    """Return current UTC timestamp in ISO8601 Z format."""
    return datetime.now(timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ')


def _capture_refactor_snapshot(root: Path) -> Dict[str, object]:
    """Capture current refactor scoring/opportunity snapshot."""
    weights_payload = shared_causality.load_artifact_mapping(root / REFACTOR_WEIGHTS_ARTIFACT)
    opportunities_payload = shared_causality.load_artifact_mapping(
        root / REFACTOR_OPPORTUNITIES_ARTIFACT
    )
    return {
        'weights': _extract_scoring(weights_payload),
        'opportunities': shared_causality._extract_opportunity_rows(opportunities_payload),
    }


def _extract_scoring(payload: Dict[str, object]) -> Dict[str, object]:
    """Extract refactor scoring fields from opportunity weights payload."""
    candidate = payload.get('scoring') if isinstance(payload.get('scoring'), dict) else payload
    if not isinstance(candidate, dict):
        return {}
    signal_weights_raw = candidate.get('signal_weights')
    domain_multipliers_raw = candidate.get('domain_multipliers')
    signal_weights: Dict[str, float] = {}
    if isinstance(signal_weights_raw, dict):
        for signal_name, raw in signal_weights_raw.items():
            value = shared_causality._safe_float(raw)
            if value is None:
                continue
            signal_weights[str(signal_name)] = round(value, 4)
    domain_multipliers: Dict[str, float] = {}
    if isinstance(domain_multipliers_raw, dict):
        for domain, raw in domain_multipliers_raw.items():
            value = shared_causality._safe_float(raw)
            if value is None:
                continue
            domain_multipliers[str(domain)] = round(value, 4)
    return {
        'signal_weights': signal_weights,
        'domain_multipliers': domain_multipliers,
    }


def _build_refactor_causality_report(
    *,
    before_snapshot: Dict[str, object],
    after_snapshot: Dict[str, object],
    steps: List[Dict[str, object]],
    root: Optional[Path] = None,
) -> Dict[str, object]:
    """Build causal comparison report for refactor weight and ranking evolution."""
    step_status = {
        'tune_refactor_opportunity_weights': shared_causality._step_status(
            steps,
            'tune_refactor_opportunity_weights',
        ),
        'discover_refactor_opportunities': shared_causality._step_status(
            steps,
            'discover_refactor_opportunities',
        ),
        'sync_refactor_opportunity_tasks': shared_causality._step_status(
            steps,
            'sync_refactor_opportunity_tasks',
        ),
    }
    before_scoring = before_snapshot.get('weights')
    after_scoring = after_snapshot.get('weights')
    before_rows = before_snapshot.get('opportunities')
    after_rows = after_snapshot.get('opportunities')
    resolved_before_scoring = before_scoring if isinstance(before_scoring, dict) else {}
    resolved_after_scoring = after_scoring if isinstance(after_scoring, dict) else {}
    resolved_before_rows = before_rows if isinstance(before_rows, list) else []
    resolved_after_rows = after_rows if isinstance(after_rows, list) else []

    weight_deltas = _weight_deltas(resolved_before_scoring, resolved_after_scoring)
    ranking_deltas = shared_causality._ranking_deltas(
        resolved_before_rows,
        resolved_after_rows,
    )
    inferred_links = _infer_weight_rank_links(
        before_scoring=resolved_before_scoring,
        after_scoring=resolved_after_scoring,
        before_rows=resolved_before_rows,
        after_rows=resolved_after_rows,
    )
    divergence_alerts = _build_causality_divergence_alerts(
        root=root,
        current_report={
            'generated_at': _utc_now(),
            'inferred_links': inferred_links,
            'ranking_deltas': ranking_deltas,
        },
        min_streak=REFACTOR_CAUSALITY_ALERT_MIN_STREAK,
        max_reports=REFACTOR_CAUSALITY_ALERT_HISTORY_LIMIT,
    )
    auto_denoise_recommendations = _build_auto_denoise_recommendations(divergence_alerts)
    return {
        'generated_at': _utc_now(),
        'step_status': step_status,
        'analysis_ready': (
            step_status['tune_refactor_opportunity_weights'] == 'ok'
            and step_status['discover_refactor_opportunities'] == 'ok'
        ),
        'weights_changed': bool(weight_deltas.get('signal') or weight_deltas.get('domain')),
        'opportunity_ranking_changed': bool(ranking_deltas),
        'weight_deltas': weight_deltas,
        'ranking_deltas': ranking_deltas,
        'inferred_links': inferred_links,
        'divergence_alerts': divergence_alerts,
        'auto_denoise_recommendations': auto_denoise_recommendations,
        'counts': {
            'before_opportunities': len(resolved_before_rows),
            'after_opportunities': len(resolved_after_rows),
            'weight_signal_changes': len(weight_deltas.get('signal', [])),
            'weight_domain_changes': len(weight_deltas.get('domain', [])),
            'ranking_changes': len(ranking_deltas),
            'divergence_alerts': len(divergence_alerts),
        },
    }


def _weight_deltas(
    before_scoring: Dict[str, object],
    after_scoring: Dict[str, object],
) -> Dict[str, List[Dict[str, object]]]:
    """Compute signal-weight and domain-multiplier deltas."""
    before_signals_raw = before_scoring.get('signal_weights')
    after_signals_raw = after_scoring.get('signal_weights')
    before_signals = before_signals_raw if isinstance(before_signals_raw, dict) else {}
    after_signals = after_signals_raw if isinstance(after_signals_raw, dict) else {}
    signal_changes: List[Dict[str, object]] = []
    for signal_name in sorted(set(before_signals.keys()) | set(after_signals.keys())):
        before_value = shared_causality._safe_float(before_signals.get(signal_name))
        after_value = shared_causality._safe_float(after_signals.get(signal_name))
        if before_value is None and after_value is None:
            continue
        if (
            before_value is not None
            and after_value is not None
            and abs(after_value - before_value) < 1e-9
        ):
            continue
        signal_changes.append(
            {
                'signal': signal_name,
                'before': round(before_value, 4) if before_value is not None else None,
                'after': round(after_value, 4) if after_value is not None else None,
                'delta': round((after_value or 1.0) - (before_value or 1.0), 4),
            }
        )
    before_domains_raw = before_scoring.get('domain_multipliers')
    after_domains_raw = after_scoring.get('domain_multipliers')
    before_domains = before_domains_raw if isinstance(before_domains_raw, dict) else {}
    after_domains = after_domains_raw if isinstance(after_domains_raw, dict) else {}
    domain_changes: List[Dict[str, object]] = []
    for domain in sorted(set(before_domains.keys()) | set(after_domains.keys())):
        before_value = shared_causality._safe_float(before_domains.get(domain))
        after_value = shared_causality._safe_float(after_domains.get(domain))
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
    return {'signal': signal_changes, 'domain': domain_changes}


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
    before_mean = shared_causality._domain_mean_score(before_rows)
    after_mean = shared_causality._domain_mean_score(after_rows)
    links: List[Dict[str, object]] = []
    for domain in sorted(set(before_domains.keys()) | set(after_domains.keys())):
        before_mult = shared_causality._safe_float(before_domains.get(domain))
        after_mult = shared_causality._safe_float(after_domains.get(domain))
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
    """Build per-domain divergence alerts from recent refactor causality history."""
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
        domain = str(alert.get('domain') or '').strip()
        if not domain:
            continue
        diverged_streak = int(alert.get('consecutive_diverged_runs') or 0)
        shifted_streak = int(alert.get('consecutive_shift_runs') or 0)
        action = 'review_domain_multiplier_and_signal_weights'
        if diverged_streak >= 3:
            action = 'tighten_destructive_create_limit_and_raise_min_priority'
        elif shifted_streak >= 3:
            action = 'raise_refactor_score_threshold'
        recommendations.append(
            {
                'domain': domain,
                'action': action,
                'why': 'persistent_refactor_causality_drift',
                'diverged_streak': diverged_streak,
                'shifted_streak': shifted_streak,
            }
        )
    return recommendations


def _load_recent_causality_reports(
    *,
    root: Optional[Path],
    max_reports: int,
) -> List[Dict[str, object]]:
    """Load recent refactor causality reports from evidence history."""
    if root is None or max_reports < 1:
        return []
    rows: List[Tuple[datetime, Dict[str, object]]] = []
    for path in root.glob(REFACTOR_CAUSALITY_HISTORY_GLOB):
        payload = shared_causality.load_artifact_mapping(path)
        if not payload:
            continue
        generated_at = shared_causality._parse_ts(str(payload.get('generated_at') or ''))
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
        if str(row.get('relation') or '').strip().lower() != 'diverged':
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


def _write_refactor_causality_report(
    evidence: EvidenceSession,
    report: Dict[str, object],
) -> Optional[Path]:
    """Persist refactor causality report to evidence directory."""
    if not evidence.evidence_dir:
        return None
    report_path = evidence.evidence_dir / REFACTOR_CAUSALITY_REPORT_NAME
    write_json_document(
        report_path,
        report,
        indent=2,
        sort_keys=True,
        ensure_ascii=True,
        encoding='utf-8',
    )
    return report_path
