"""Policy preflight cache dispatcher.

Responsibility: Dispatch cache-hit probes for expensive read-only policy steps.
Usage: Imported by policy execution before child processes are spawned.
Boundary: Emit skip evidence only; concrete cache probes live in runtime.preflight.
"""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import Dict

from di_effect_tooling.evidence.session import EvidenceSession
from di_effect_tooling.repo.policy.model.step_identity.resolution import resolve_policy_step_id
from di_effect_tooling.repo.policy.runtime.preflight.cache_hits.core import env_mapping_enabled
from di_effect_tooling.repo.policy.runtime.step_policy.registry import (
    resolve_policy_runtime_preflight_policy,
)
from di_effect_tooling.repo.policy.runtime.step_policy.registry import (
    resolve_policy_runtime_step_policy,
)

# ============================================================================
# Private Helpers
# ============================================================================


def _maybe_emit_preflight_cache_skip(
    *,
    step: dict,
    step_env: Dict[str, str],
    root: Path,
    evidence: EvidenceSession,
) -> bool:
    preflight_policy = resolve_policy_runtime_preflight_policy(step)
    if preflight_policy is None or preflight_policy.checker is None:
        _emit_preflight_diagnostic(
            step,
            step_env,
            evidence,
            status='policy_missing',
            reason='no declared preflight cache policy',
            preflight_policy=preflight_policy,
        )
        return False
    if not _preflight_cache_probe_enabled(step, step_env):
        _emit_preflight_diagnostic(
            step,
            step_env,
            evidence,
            status='disabled',
            reason='cache controls disabled',
            preflight_policy=preflight_policy,
        )
        return False
    if not preflight_policy.checker(root, step, step_env):
        _emit_preflight_diagnostic(
            step,
            step_env,
            evidence,
            status='miss',
            reason='cache miss',
            preflight_policy=preflight_policy,
        )
        return False
    for message in preflight_policy.messages:
        evidence.emit(message)
    _emit_preflight_diagnostic(
        step,
        step_env,
        evidence,
        status='hit',
        reason='cache hit',
        preflight_policy=preflight_policy,
    )
    return True


def _preflight_cache_probe_enabled(step: dict, step_env: Dict[str, str]) -> bool:
    command = [str(part) for part in step.get('command', [])]
    if '--no-cache' in command:
        return False
    if '--cache' in command:
        return True
    runtime_policy = resolve_policy_runtime_step_policy(step)
    if runtime_policy is None or not runtime_policy.fast_env:
        return True
    cache_env_names = tuple(
        name for name, _value in runtime_policy.fast_env if 'CACHE' in str(name or '').upper()
    )
    if not cache_env_names:
        return True
    return any(env_mapping_enabled(step_env, name, default=False) for name in cache_env_names)


def _emit_preflight_diagnostic(
    step: dict,
    step_env: Dict[str, str],
    evidence: EvidenceSession,
    *,
    status: str,
    reason: str,
    preflight_policy: object = None,
) -> None:
    if not env_mapping_enabled(step_env, 'DI_EFFECT_POLICY_CACHE_DIAGNOSTICS', default=False):
        return
    label = str(step.get('label', 'policy-step') or 'policy-step')
    step_id = resolve_policy_step_id(step, fallback_label=label)
    evidence.emit(
        'Preflight cache diagnostic: {} ({}) status={} reason={} checker={} messages={}.'.format(
            label,
            step_id,
            str(status or 'unknown'),
            str(reason or 'unknown'),
            _preflight_checker_name(preflight_policy),
            _preflight_message_count(preflight_policy),
        )
    )


def _preflight_checker_name(preflight_policy: object) -> str:
    checker = getattr(preflight_policy, 'checker', None)
    if checker is None:
        return 'none'
    module = str(getattr(checker, '__module__', '') or '').strip()
    name = str(
        getattr(checker, '__qualname__', '') or getattr(checker, '__name__', '') or ''
    ).strip()
    if module and name:
        return f'{module}.{name}'
    return name or repr(checker)


def _preflight_message_count(preflight_policy: object) -> int:
    messages = getattr(preflight_policy, 'messages', ()) or ()
    try:
        return len(tuple(messages))
    except TypeError:
        return 0
