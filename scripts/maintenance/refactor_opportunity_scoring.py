"""Scoring and task-descriptor helpers for refactor opportunity discovery."""

# ============================================================================
# Imports
# ============================================================================

from datetime import datetime
from pathlib import Path
from typing import Dict
from typing import List
from typing import Optional

from di_effect_tooling.workflow.jsonio import load_json_object
from di_effect_tooling.workflow.jsonio import load_jsonl_objects
from di_effect_tooling.workflow.jsonio import utc_now_timestamp
from di_effect_tooling.workflow.telemetry import parse_float_or_default
from di_effect_tooling.workflow.telemetry import parse_int_or_default
from di_effect_tooling.workflow.telemetry import parse_utc_timestamp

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
    payload = load_json_object(path)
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


def _priority_from_score(*, score: int, destructive: bool) -> int:
    """Map score to priority with destructive bias."""
    if destructive and score >= 35:
        return 4
    if score >= 45:
        return 4
    if score >= 30:
        return 3
    if score >= 20:
        return 2
    return 1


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


def _goal_for_opportunity(*, path: object, domain: str, action: str) -> str:
    """Build task goal text."""
    target = str(path) if isinstance(path, str) and path else domain
    if action == 'consolidate-ssot-authority':
        return (
            'Consolidate duplicate documentation authority for {0} so SSOT stays unique '
            'and downstream docs become derived views only.'
        ).format(target)
    if action == 'extract-shared-kernel':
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
    *, destructive: bool, path: object, action: str = 'refactor'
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
    if destructive:
        acceptance.append('Creative charter is present and convergence gates pass.')
    return acceptance


def _load_json(path: Path) -> Dict[str, object]:
    """Load JSON file with safe fallback."""
    return load_json_object(path)


def _load_jsonl(path: Path) -> List[Dict[str, object]]:
    """Load JSONL rows from disk."""
    return load_jsonl_objects(path)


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
