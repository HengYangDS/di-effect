"""Runtime helpers for skill opportunity discovery scoring and classification."""

# ============================================================================
# Imports
# ============================================================================

import re
from datetime import datetime
from datetime import timedelta
from datetime import timezone
from pathlib import Path
from typing import Dict
from typing import List
from typing import Optional
from typing import Tuple

from di_effect_contracts.repo.event_rows import event_status
from di_effect_contracts.repo.event_rows import event_text

from di_effect_tooling.repo.artifact_io import load_artifact_mapping
from di_effect_tooling.repo.opportunity_defaults import SKILLS_HISTORY_DIR
from di_effect_tooling.repo.opportunity_defaults import SKILLS_OPPORTUNITIES_JSON
from di_effect_tooling.repo.opportunity_defaults import SKILLS_OPPORTUNITY_TASKS_JSON
from di_effect_tooling.repo.skill_discovery.diagnostics import (
    render_skill_discovery_diagnostics_markdown,
)
from di_effect_tooling.workflow.coercion import clamp_float
from di_effect_tooling.workflow.coercion import parse_float
from di_effect_tooling.workflow.coercion import parse_utc_timestamp
from di_effect_tooling.workflow.jsonio import utc_now_timestamp
from di_effect_tooling.workflow.opportunity_trends import build_previous_item_map

# ============================================================================
# Config
# ============================================================================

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
    'coordination': 'di-effect-control-plane-coordination',
    'docs-governance': 'di-effect-ssot-doc-governance',
    'mcp-profile': 'di-effect-mcp-profile-ops',
    'quality-gates': 'di-effect-quality-gate-triage',
    'feature-delivery': 'di-effect-feature-delivery',
    'skills-platform': 'di-effect-skill-evolution-ops',
}

PATH_DOMAIN_RULES = [
    (
        (
            'docs/architecture/',
            'docs/guides/',
            'docs/adr/',
            'docs/dec/',
            'docs/planning/',
            'docs/',
            'rules/',
        ),
        'docs-governance',
    ),
    (('tools/mcp/', '.config/tooling/mcp/'), 'mcp-profile'),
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
    'coordination': ('control-plane', 'agent', 'claim', 'release', 'autopilot'),
    'docs-governance': ('ssot', 'doc', 'registry', 'guideline', 'adr'),
    'mcp-profile': ('mcp', 'profile', 'inspector', 'doctor', 'render'),
    'quality-gates': ('coverage', 'test', 'policy', 'lint', 'mypy', 'gate'),
    'skills-platform': ('skill', 'skills', 'agent instruction', 'opportunity'),
    'feature-delivery': ('package', 'module', 'api', 'refactor', 'feature'),
}

DOMAIN_HINT_RE = re.compile(r'domain=([a-z0-9-]{3,48})')

EVENT_TEXT_FIELDS = ('title', 'goal', 'reason', 'summary', 'message', 'decision', 'context')
EVENT_FILE_FIELDS = (
    'files',
    'changed_files',
    'final_changed_files',
    'baseline_changed_files',
    'inscription_refs',
    'paths',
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

SECOND_SEGMENT_DYNAMIC_ROOTS = {'domains', 'pipelines', 'services'}

SYNC_POSITIVE_STATUSES = {'created', 'reopened'}
SYNC_PREVIEW_STATUSES = {'planned'}
SYNC_NEGATIVE_STATUSES = {'failed'}
SYNC_FEEDBACK_BUCKET_KEYS = (
    'positives',
    'negatives',
    'low_signal_skips',
    'neutral_skips',
    'converged_skips',
    'preview_actions',
)
SYNC_CONVERGED_SKIP_REASONS = {'already_open'}
SYNC_LOW_SIGNAL_SKIP_REASONS = {
    'below_score_threshold',
    'below_priority_threshold',
    'below_confidence',
    'below_roi',
    'not_promotion_ready',
    'not_reopen_eligible',
}

# ============================================================================
# Helpers
# ============================================================================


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
    lines.extend(render_skill_discovery_diagnostics_markdown(payload.get('diagnostics')))
    lines.append('## Automation Loop')
    lines.append('')
    lines.append(
        '- Tune weekly: `python -m scripts.maintenance.tune_skill_opportunity_weights --profile unattended`'
    )
    lines.append('- Run daily: `python -m scripts.maintenance.discover_skill_opportunities`')
    lines.append(
        '- Sync backlog: `python -m scripts.maintenance.sync_skill_evolution_tasks --apply`'
    )
    lines.append('- Consume output: `{0}`'.format(SKILLS_OPPORTUNITIES_JSON))
    lines.append('- Task sync report: `{0}`'.format(SKILLS_OPPORTUNITY_TASKS_JSON))
    lines.append('- Track trends: `{0}/`'.format(SKILLS_HISTORY_DIR))
    return '\n'.join(lines) + '\n'


def _extract_event_files(row: Dict[str, object]) -> List[str]:
    """Extract file list from event row and payload."""
    results: List[str] = []
    seen = set()
    for source in (row, row.get('payload')):
        if not isinstance(source, dict):
            continue
        for field in EVENT_FILE_FIELDS:
            raw_value = source.get(field)
            if isinstance(raw_value, str):
                values = (raw_value,)
            elif isinstance(raw_value, list):
                values = tuple(item for item in raw_value if isinstance(item, str))
            else:
                values = ()
            for item in values:
                text = str(item).strip()
                if not text or text in seen:
                    continue
                results.append(text)
                seen.add(text)
        raw_path = source.get('path')
        if isinstance(raw_path, str):
            text = raw_path.strip()
            if text and text not in seen:
                results.append(text)
                seen.add(text)
    return results


def _extract_event_text(row: Dict[str, object]) -> str:
    """Extract free-form event text fields for domain inference."""
    parts: List[str] = []
    for field in EVENT_TEXT_FIELDS:
        value = event_text(row, field).strip()
        if value:
            parts.append(value)
    payload = row.get('payload')
    if isinstance(payload, dict):
        acceptance = payload.get('acceptance')
        if isinstance(acceptance, list):
            for item in acceptance:
                if isinstance(item, str) and item.strip():
                    parts.append(item.strip())
    text = ' '.join(parts)
    return re.sub(r'\s+', ' ', text).strip().lower()


def _event_is_blocked(row: Dict[str, object]) -> bool:
    """Return True when event indicates blocked state."""
    return event_status(row) == 'blocked'


def _infer_emerging_domain_from_path(path: str) -> str:
    """Infer a candidate dynamic domain from an unmapped path."""
    normalized = _normalize_repo_path(path)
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
    normalized = _normalize_repo_path(path)
    for prefixes, domain in PATH_DOMAIN_RULES:
        for prefix in prefixes:
            if normalized.startswith(prefix):
                return domain
    return 'general'


def _normalize_repo_path(path: str) -> str:
    """Normalize one repo-relative path while preserving dotted roots."""
    normalized = path.replace('\\', '/').strip().lower()
    while normalized.startswith('./'):
        normalized = normalized[2:]
    return normalized.lstrip('/')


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
    payload = load_artifact_mapping(path)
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
        payload = load_artifact_mapping(path)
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
        converged_skips = int(bucket.get('converged_skips') or 0)
        preview_actions = int(bucket.get('preview_actions') or 0)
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
            'converged_skips': converged_skips,
            'preview_actions': preview_actions,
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
            elif status in SYNC_PREVIEW_STATUSES:
                bucket['preview_actions'] = int(bucket.get('preview_actions') or 0) + 1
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
                if reason in SYNC_CONVERGED_SKIP_REASONS:
                    bucket['converged_skips'] = int(bucket.get('converged_skips') or 0) + 1
                elif reason in SYNC_LOW_SIGNAL_SKIP_REASONS:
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
    bucket = dict.fromkeys(SYNC_FEEDBACK_BUCKET_KEYS, 0)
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
