"""Skill-discovery diagnostics helpers.

Responsibility: Summarize filtered-domain diagnostics and render operator-facing markdown blocks for skill opportunity discovery surfaces.
Usage: Call from local-first discovery/report surfaces to build or render diagnostics blocks.
Boundary: Pure data summarization only; no filesystem or ranking-side effects.
"""

# ============================================================================
# Imports
# ============================================================================

from datetime import datetime
from typing import Dict
from typing import List
from typing import Optional
from typing import cast

from di_effect_tooling.repo.skill_discovery.health import count_recent_chronicle_rows
from di_effect_tooling.repo.skill_discovery.health import summarize_input_health
from di_effect_tooling.workflow.coercion import parse_float
from di_effect_tooling.workflow.coercion import parse_int

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'build_skill_discovery_diagnostics',
    'record_rank_evaluation',
    'render_skill_discovery_diagnostics_markdown',
]

# ============================================================================
# Public API
# ============================================================================


def record_rank_evaluation(
    evaluation_trace: Optional[List[Dict[str, object]]],
    *,
    domain: str,
    action: str,
    target: str,
    score: int,
    reason: str,
    signals: Dict[str, object],
    samples: List[str],
) -> None:
    """Record one filtered domain evaluation for report diagnostics.

    Args:
        evaluation_trace (Optional[List[Dict[str, object]]]): Mutable diagnostics trace.
        domain (str): Domain name.
        action (str): Selected action.
        target (str): Target skill name.
        score (int): Computed score.
        reason (str): Filter reason.
        signals (Dict[str, object]): Signal payload.
        samples (List[str]): Example signal samples.
    """
    if evaluation_trace is None:
        return
    signal_points = _diagnostic_signal_points(signals)
    if signal_points <= 0:
        return
    evaluation_trace.append(
        {
            'domain': domain,
            'action': action,
            'target': target,
            'score': int(score),
            'reason': reason,
            'signal_points': signal_points,
            'signals': _diagnostic_signal_summary(signals),
            'samples': list(samples[:3]),
        }
    )


def build_skill_discovery_diagnostics(
    *,
    opportunities: List[Dict[str, object]],
    evaluation_trace: List[Dict[str, object]],
    chronicle_rows: List[Dict[str, object]],
    cutoff: datetime,
    assumptions: List[Dict[str, object]],
    input_health: Dict[str, Dict[str, object]],
    quality: Dict[str, object],
    skill_count: int,
) -> Dict[str, object]:
    """Build a compact report diagnostic block for empty or filtered runs.

    Args:
        opportunities (List[Dict[str, object]]): Selected opportunities.
        evaluation_trace (List[Dict[str, object]]): Filtered-domain trace.
        chronicle_rows (List[Dict[str, object]]): Raw chronicle rows.
        cutoff (datetime): Discovery-window cutoff.
        assumptions (List[Dict[str, object]]): In-window assumptions.
        input_health (Dict[str, Dict[str, object]]): Input-health map.
        quality (Dict[str, object]): Quality signal summary.
        skill_count (int): Skills catalog size.

    Returns:
        Dict[str, object]: Operator-facing diagnostics block.
    """
    input_health_summary = summarize_input_health(input_health)
    filtered_rows = [
        row
        for row in evaluation_trace
        if isinstance(row, dict) and str(row.get('reason') or '').strip()
    ]
    filtered_rows.sort(
        key=lambda row: (
            -(parse_int(row.get('signal_points')) or 0),
            -(parse_int(row.get('score')) or 0),
            str(row.get('domain') or ''),
        )
    )
    filtered_reason_counts: Dict[str, int] = {}
    for row in filtered_rows:
        reason = str(row.get('reason') or '').strip()
        if not reason:
            continue
        filtered_reason_counts[reason] = filtered_reason_counts.get(reason, 0) + 1
    active_domain_count = len(filtered_rows) + len(opportunities)
    primary_skip_reason = ''
    if filtered_reason_counts:
        primary_skip_reason = max(
            sorted(filtered_reason_counts),
            key=lambda key: filtered_reason_counts.get(key, 0),
        )
    status = 'opportunities_found'
    if not opportunities:
        status = 'signals_filtered' if filtered_rows else 'no_recent_signals'
    gate_failures = parse_int(quality.get('gate_failures')) or 0
    failed_tests = parse_int(quality.get('failed_tests')) or 0
    coverage_gap = round(parse_float(quality.get('coverage_gap')) or 0.0, 6)
    return {
        'status': status,
        'message': _diagnostic_message(
            status=status,
            primary_skip_reason=primary_skip_reason,
            input_health_summary=input_health_summary,
        ),
        'active_domain_count': active_domain_count,
        'filtered_domain_count': len(filtered_rows),
        'selected_domain_count': len(opportunities),
        'primary_skip_reason': primary_skip_reason,
        'skip_reasons': filtered_reason_counts,
        'input_counts': {
            'chronicle_rows_total': len(chronicle_rows),
            'chronicle_rows_in_window': count_recent_chronicle_rows(chronicle_rows, cutoff),
            'assumptions_in_window': len(assumptions),
            'skills_catalog_size': int(skill_count),
        },
        'input_health': input_health,
        'input_health_summary': input_health_summary,
        'quality_context': {
            'status': str(quality.get('status') or 'unknown'),
            'gate_failures': gate_failures,
            'failed_tests': failed_tests,
            'coverage_ratio': quality.get('coverage_ratio'),
            'coverage_gap': coverage_gap,
        },
        'top_selected_domains': [
            {
                'domain': str(item.get('domain') or ''),
                'action': str(item.get('action') or ''),
                'target': str(item.get('target_skill') or item.get('suggested_skill_name') or ''),
                'score': parse_int(item.get('score')) or 0,
                'priority_score': parse_int(item.get('priority_score')) or 0,
                'signals': _diagnostic_signal_summary(
                    cast(Dict[str, object], item.get('signals'))
                    if isinstance(item.get('signals'), dict)
                    else {}
                ),
                'samples': cast(List[object], item.get('samples'))[:3]
                if isinstance(item.get('samples'), list)
                else [],
            }
            for item in opportunities[:5]
            if isinstance(item, dict)
        ],
        'top_filtered_domains': filtered_rows[:5],
    }


def render_skill_discovery_diagnostics_markdown(diagnostics: object) -> List[str]:  # noqa: C901
    """Render markdown lines for the diagnostics section of the skill report.

    Args:
        diagnostics (object): Diagnostics payload.

    Returns:
        List[str]: Markdown lines.
    """
    lines = ['## Diagnostics', '']
    if isinstance(diagnostics, dict):
        lines.append('- Status: {0}'.format(diagnostics.get('status', 'unknown')))
        message = str(diagnostics.get('message') or '').strip()
        if message:
            lines.append('- Message: {0}'.format(message))
        lines.append(
            '- Domains: active={0}, selected={1}, filtered={2}'.format(
                diagnostics.get('active_domain_count', 0),
                diagnostics.get('selected_domain_count', 0),
                diagnostics.get('filtered_domain_count', 0),
            )
        )
        primary_skip_reason = str(diagnostics.get('primary_skip_reason') or '').strip()
        if primary_skip_reason:
            lines.append('- Primary skip reason: {0}'.format(primary_skip_reason))
        input_counts = diagnostics.get('input_counts')
        if isinstance(input_counts, dict):
            lines.append(
                '- Inputs: chronicle_rows={0} ({1} in window), assumptions={2}, skills={3}'.format(
                    input_counts.get('chronicle_rows_total', 0),
                    input_counts.get('chronicle_rows_in_window', 0),
                    input_counts.get('assumptions_in_window', 0),
                    input_counts.get('skills_catalog_size', 0),
                )
            )
        input_health = diagnostics.get('input_health')
        if isinstance(input_health, dict):
            lines.append('- Input health:')
            for name in (
                'chronicle',
                'assumptions_root',
                'tests_summary',
                'coverage_xml',
                'sync_task_report',
            ):
                state = input_health.get(name)
                if not isinstance(state, dict):
                    continue
                extras = []
                last_modified_at = str(state.get('last_modified_at') or '').strip()
                if last_modified_at:
                    extras.append('last_modified={0}'.format(last_modified_at))
                if name == 'assumptions_root':
                    extras.append(
                        'files={0} ({1} recent)'.format(
                            int(state.get('files_total') or 0),
                            int(state.get('files_in_window') or 0),
                        )
                    )
                suffix = ''
                if extras:
                    suffix = ', ' + ', '.join(extras)
                lines.append(
                    '  - `{0}`: status={1}{2}'.format(
                        name,
                        state.get('status', 'unknown'),
                        suffix,
                    )
                )
        top_filtered = diagnostics.get('top_filtered_domains')
        if isinstance(top_filtered, list) and top_filtered:
            lines.append('- Top filtered domains:')
            for row in top_filtered[:3]:
                if not isinstance(row, dict):
                    continue
                lines.append(
                    '  - `{0}`: reason={1}, score={2}, signal_points={3}, action={4}, target=`{5}`'.format(
                        row.get('domain', '-'),
                        row.get('reason', '-'),
                        row.get('score', 0),
                        row.get('signal_points', 0),
                        row.get('action', '-'),
                        row.get('target', '-'),
                    )
                )
    else:
        lines.append('- Status: unavailable')
    lines.append('')
    return lines


# ============================================================================
# Private Helpers
# ============================================================================


def _diagnostic_signal_points(signals: Dict[str, object]) -> int:
    """Return compact signal activity count for diagnostics only.

    Args:
        signals (Dict[str, object]): Signal payload.

    Returns:
        int: Signal activity count.
    """
    total = 0
    for key in (
        'task_hits',
        'text_hits',
        'blocked_hits',
        'conflict_hits',
        'revisit_hits',
        'sync_pressure_hits',
        'sync_noise_hits',
        'sync_failed_hits',
        'causality_diverged_hits',
        'causality_aligned_hits',
        'causality_shift_hits',
        'gate_failures',
    ):
        total += parse_int(signals.get(key)) or 0
    if (parse_float(signals.get('coverage_gap')) or 0.0) > 0.0:
        total += 1
    return total


def _diagnostic_signal_summary(signals: Dict[str, object]) -> Dict[str, object]:
    """Build a compact non-zero signal summary for diagnostics.

    Args:
        signals (Dict[str, object]): Signal payload.

    Returns:
        Dict[str, object]: Compact signal summary.
    """
    summary: Dict[str, object] = {}
    for key in (
        'task_hits',
        'text_hits',
        'blocked_hits',
        'conflict_hits',
        'revisit_hits',
        'sync_pressure_hits',
        'sync_noise_hits',
        'sync_failed_hits',
        'causality_diverged_hits',
        'causality_aligned_hits',
        'causality_shift_hits',
        'gate_failures',
        'dynamic_hits',
    ):
        value = parse_int(signals.get(key)) or 0
        if value > 0:
            summary[key] = value
    coverage_gap = round(parse_float(signals.get('coverage_gap')) or 0.0, 6)
    if coverage_gap > 0.0:
        summary['coverage_gap'] = coverage_gap
    if bool(signals.get('dynamic_domain')):
        summary['dynamic_domain'] = True
    return summary


def _diagnostic_message(
    *,
    status: str,
    primary_skip_reason: str,
    input_health_summary: Dict[str, object],
) -> str:
    """Render a short human-readable diagnostic status message.

    Args:
        status (str): Diagnostic status token.
        primary_skip_reason (str): Dominant skip reason.
        input_health_summary (Dict[str, object]): Input-health summary.

    Returns:
        str: Human-readable diagnostic message.
    """
    degraded_inputs = input_health_summary.get('degraded_inputs')
    warning_inputs_raw = input_health_summary.get('warning_inputs')
    blocking_inputs_raw = input_health_summary.get('blocking_inputs')
    nonhealthy_inputs = list(degraded_inputs) if isinstance(degraded_inputs, list) else []
    warning_inputs = list(warning_inputs_raw) if isinstance(warning_inputs_raw, list) else []
    blocking_inputs = list(blocking_inputs_raw) if isinstance(blocking_inputs_raw, list) else []
    if status == 'opportunities_found':
        if blocking_inputs:
            return (
                'Recent discovery signals produced ranked skill opportunities, but some core '
                'discovery inputs are missing, empty, or stale: {0}.'.format(
                    ', '.join(blocking_inputs)
                )
            )
        if warning_inputs:
            return (
                'Recent discovery signals produced ranked skill opportunities, but some '
                'supplementary discovery inputs are missing, empty, or stale: {0}.'.format(
                    ', '.join(warning_inputs)
                )
            )
        return 'Recent discovery signals produced ranked skill opportunities.'
    if status == 'no_recent_signals':
        if nonhealthy_inputs:
            return (
                'No recent task, assumption, quality, sync, or causality signals were observed '
                'inside the configured discovery window. Some discovery inputs are missing, '
                'empty, or stale: {0}.'.format(', '.join(nonhealthy_inputs))
            )
        return (
            'No recent task, assumption, quality, sync, or causality signals were observed '
            'inside the configured discovery window.'
        )
    if primary_skip_reason == 'insufficient_dynamic_hits':
        return (
            'Discovery signals were observed, but emerging domains have not yet repeated often '
            'enough to promote into ranked opportunities.'
        )
    if primary_skip_reason == 'non_positive_score':
        return (
            'Discovery signals were observed, but no domain produced a positive ranking score '
            'after penalties and thresholds.'
        )
    return 'Discovery signals were observed, but no opportunity passed ranking gates.'
