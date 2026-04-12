"""Scoring and task-descriptor helpers for refactor opportunity discovery."""

# ============================================================================
# Imports
# ============================================================================

from datetime import datetime
from pathlib import Path
from typing import Dict
from typing import List
from typing import Optional
from typing import Sequence
from typing import Set

from di_effect_contracts.repo.task_kernel_metadata import merge_task_kernel_metadata_snapshots

from di_effect_stdlib.config.loaders.files import load_optional_jsonl_mappings
from di_effect_tooling.repo.artifact_io import load_artifact_mapping
from di_effect_tooling.workflow.coercion import parse_float_or_default
from di_effect_tooling.workflow.coercion import parse_int_or_default
from di_effect_tooling.workflow.coercion import parse_utc_timestamp
from di_effect_tooling.workflow.jsonio import utc_now_timestamp

# ============================================================================
# Config
# ============================================================================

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

# ============================================================================
# Helpers
# ============================================================================


def _load_scoring_weights(path: Path) -> Dict[str, object]:
    """Load optional scoring weights payload."""
    if not path.exists():
        return {'signal_weights': {}, 'domain_multipliers': {}}
    payload = load_artifact_mapping(path)
    if not isinstance(payload, dict):
        return {'signal_weights': {}, 'domain_multipliers': {}}
    candidate = payload.get('scoring') if isinstance(payload.get('scoring'), dict) else payload
    if not isinstance(candidate, dict):
        return {'signal_weights': {}, 'domain_multipliers': {}}
    signal_weights_raw = candidate.get('signal_weights')
    domain_multipliers_raw = candidate.get('domain_multipliers')
    signal_weights: Dict[str, float] = {}
    if isinstance(signal_weights_raw, dict):
        for signal_name, raw in signal_weights_raw.items():
            signal_weights[str(signal_name)] = round(
                parse_float_or_default(raw, default=1.0),
                4,
            )
    domain_multipliers: Dict[str, float] = {}
    if isinstance(domain_multipliers_raw, dict):
        for domain, raw in domain_multipliers_raw.items():
            domain_multipliers[str(domain)] = round(
                parse_float_or_default(raw, default=1.0),
                4,
            )
    return {
        'signal_weights': signal_weights,
        'domain_multipliers': domain_multipliers,
    }


def _signal_weight(*, signal_name: str, scoring: Dict[str, object]) -> float:
    """Return configured weight for one signal."""
    weights = scoring.get('signal_weights')
    if isinstance(weights, dict):
        return parse_float_or_default(weights.get(signal_name), default=1.0)
    return 1.0


def _domain_multiplier(*, domain: str, scoring: Dict[str, object]) -> float:
    """Return configured domain multiplier."""
    multipliers = scoring.get('domain_multipliers')
    if isinstance(multipliers, dict):
        return parse_float_or_default(multipliers.get(domain), default=1.0)
    return 1.0


def _weighted_signal_score(
    *, raw_score: int, signal_name: str, domain: str, scoring: Dict[str, object]
) -> int:
    """Apply configured weights to one signal contribution."""
    if raw_score <= 0:
        return 0
    weighted = float(raw_score) * _signal_weight(signal_name=signal_name, scoring=scoring)
    weighted *= _domain_multiplier(domain=domain, scoring=scoring)
    return max(1, round(weighted))


def _priority_from_score(*, score: int, destructive: bool, kernel_compaction: bool = False) -> int:
    """Map score to priority with destructive bias."""
    if destructive and score >= 35:
        return 4
    if score >= 45:
        return 4
    if kernel_compaction and score >= 16:
        return 3
    if score >= 30:
        return 3
    if score >= 20:
        return 2
    return 1


def _risk_budget_from_score(
    *, score: int, destructive: bool, kernel_compaction: bool = False
) -> str:
    """Map score and extraction pressure to a stable risk budget."""
    if destructive:
        return 'high'
    if kernel_compaction or score >= 25:
        return 'medium'
    return 'low'


def opportunity_task_kernel_metadata_snapshot(opportunity: Dict[str, object]) -> Dict[str, object]:
    """Return the canonical kernel metadata snapshot for one opportunity row."""
    return merge_task_kernel_metadata_snapshots(
        opportunity,
        _kernel_compaction_metadata(
            action=str(opportunity.get('action') or ''),
            signals=opportunity.get('signals'),
            details=opportunity.get('details'),
            signal_rows=opportunity.get('signal_rows'),
        ),
    )


def _kernel_compaction_metadata(
    *,
    action: str,
    signals: Optional[Sequence[object]] = None,
    details: object = None,
    signal_rows: Optional[Sequence[Dict[str, object]]] = None,
) -> Dict[str, object]:
    """Return normalized compaction metadata from mixed opportunity evidence."""
    frontload = _kernel_compaction_frontload(
        action=action,
        signals=signals,
        details=details,
        signal_rows=signal_rows,
    )
    detail_sources = list(_compaction_detail_sources(details=details, signal_rows=signal_rows))
    return {
        'kernel_compaction_frontload': frontload,
        'compaction_required': frontload
        or any(bool(source.get('compaction_required')) for source in detail_sources),
        'transition_reuse_decisions': _merged_detail_tokens(
            detail_sources,
            key='reuse_decisions',
        ),
        'subject_ids': _merged_detail_tokens(detail_sources, key='subject_ids'),
        'transition_ids': _merged_detail_tokens(detail_sources, key='transition_ids'),
    }


def _kernel_compaction_frontload(
    *,
    action: str,
    signals: Optional[Sequence[object]] = None,
    details: object = None,
    signal_rows: Optional[Sequence[Dict[str, object]]] = None,
) -> bool:
    """Return True when the opportunity is backed by chronicle compaction evidence."""
    action_token = str(action).strip()
    if 'chronicle_compaction_required' in _normalized_tokens(signals):
        return True
    for detail in _compaction_detail_sources(details=details, signal_rows=signal_rows):
        if _details_flag(detail, 'compaction_required'):
            return True
        if action_token == 'extract-shared-kernel' and 'extract' in _details_tokens(
            detail,
            key='reuse_decisions',
        ):
            return True
    if not isinstance(signal_rows, Sequence):
        return False
    for row in signal_rows:
        if not isinstance(row, dict):
            continue
        if str(row.get('type') or '').strip() == 'chronicle_compaction_required':
            return True
        if bool(row.get('compaction_required')):
            return True
    return False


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


def _goal_for_opportunity(
    *, path: object, domain: str, action: str, kernel_compaction: bool = False
) -> str:
    """Build task goal text."""
    target = str(path) if isinstance(path, str) and path else domain
    if action == 'consolidate-ssot-authority':
        return (
            'Consolidate duplicate documentation authority for {0} so SSOT stays unique '
            'and downstream docs become derived views only.'
        ).format(target)
    if action == 'extract-shared-kernel':
        if kernel_compaction:
            return (
                'Extract reusable shared kernel for {0}, discharge chronicle compaction residue, '
                'and remove duplicate logic copies.'
            ).format(target)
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
    *,
    destructive: bool,
    path: object,
    action: str = 'refactor',
    kernel_compaction: bool = False,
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
    if kernel_compaction:
        acceptance.append(
            'Chronicle compaction residue is cleared; touched scope converges on one canonical shared kernel.'
        )
        acceptance.append(
            'Transition reuse evidence is updated so the next cycle can verify the `extract` decision is resolved.'
        )
    if destructive:
        acceptance.append('Creative brief is present and convergence gates pass.')
    return acceptance


def _load_jsonl(path: Path) -> List[Dict[str, object]]:
    """Load JSONL rows from disk."""
    return load_optional_jsonl_mappings(path, skip_invalid=True)


def _parse_ts(value: str) -> Optional[datetime]:
    """Parse UTC timestamp value."""
    return parse_utc_timestamp(value)


def _safe_float(value: object, *, default: float) -> float:
    """Parse float value with fallback."""
    return parse_float_or_default(value, default=default)


def _safe_int(value: object, *, default: int) -> int:
    """Parse int value with fallback."""
    return parse_int_or_default(value, default=default)


def _utc_now() -> str:
    """Return current UTC timestamp."""
    return utc_now_timestamp()


def _compaction_detail_sources(
    *, details: object, signal_rows: Optional[Sequence[Dict[str, object]]]
) -> Sequence[Dict[str, object]]:
    """Yield detail mappings that may carry compaction metadata."""
    sources: List[Dict[str, object]] = []
    seen: Set[int] = set()
    if isinstance(details, dict):
        _append_detail_source(sources, seen, details)
        nested = details.get('chronicle_compaction_required')
        if isinstance(nested, dict):
            _append_detail_source(sources, seen, nested)
        for value in details.values():
            if isinstance(value, dict) and _looks_like_compaction_details(value):
                _append_detail_source(sources, seen, value)
    if isinstance(signal_rows, Sequence):
        for row in signal_rows:
            if not isinstance(row, dict):
                continue
            row_details = row.get('details')
            if isinstance(row_details, dict) and (
                str(row.get('type') or '').strip() == 'chronicle_compaction_required'
                or _looks_like_compaction_details(row_details)
            ):
                _append_detail_source(sources, seen, row_details)
            if bool(row.get('compaction_required')):
                _append_detail_source(sources, seen, {'compaction_required': True})
    return sources


def _normalized_tokens(values: object) -> List[str]:
    """Normalize sequence or scalar tokens into unique non-empty strings."""
    if isinstance(values, str):
        raw_values = [values]
    elif isinstance(values, Sequence):
        raw_values = list(values)
    else:
        return []
    tokens: List[str] = []
    seen = set()
    for value in raw_values:
        token = str(value).strip()
        if not token or token in seen:
            continue
        seen.add(token)
        tokens.append(token)
    return tokens


def _details_flag(details: object, key: str) -> bool:
    """Return a boolean flag from details mapping."""
    if not isinstance(details, dict):
        return False
    return bool(details.get(key))


def _details_tokens(details: object, *, key: str) -> List[str]:
    """Return normalized token list from details mapping."""
    if not isinstance(details, dict):
        return []
    return _normalized_tokens(details.get(key))


def _merged_detail_tokens(details: Sequence[Dict[str, object]], *, key: str) -> List[str]:
    """Return merged unique tokens from multiple detail mappings."""
    values: List[str] = []
    seen = set()
    for detail in details:
        for token in _details_tokens(detail, key=key):
            if token in seen:
                continue
            seen.add(token)
            values.append(token)
    return values


def _append_detail_source(
    sources: List[Dict[str, object]], seen: Set[int], detail: Dict[str, object]
) -> None:
    """Append one unique detail mapping."""
    marker = id(detail)
    if marker in seen:
        return
    seen.add(marker)
    sources.append(detail)


def _looks_like_compaction_details(detail: Dict[str, object]) -> bool:
    """Return True when a detail mapping carries compaction metadata."""
    return any(
        key in detail
        for key in (
            'compaction_required',
            'reuse_decisions',
            'subject_ids',
            'transition_ids',
        )
    )
