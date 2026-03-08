"""Policy step execution and timing reporting."""

# ============================================================================
# Imports
# ============================================================================

import time
from types import SimpleNamespace
from typing import Dict
from typing import List
from typing import Optional

from di_effect_tooling.evidence.session import EvidenceSession
from di_effect_tooling.workflow.evidence import make_evidence_execute
from di_effect_tooling.workflow.steps import run_labeled_command
from scripts.run.policy.shared import build_step_env
from scripts.run.policy.shared import should_run_step

# ============================================================================
# Public API
# ============================================================================


def run_steps(
    steps: List[dict],
    *,
    args: SimpleNamespace,
    env: Dict[str, str],
    root,
    evidence: EvidenceSession,
    change_flags: Dict[str, bool],
    changed_files: Optional[List[str]],
) -> tuple:
    """Execute policy steps respecting changed-only and mode filters."""
    return _run_steps(
        steps,
        args=args,
        env=env,
        root=root,
        evidence=evidence,
        change_flags=change_flags,
        changed_files=changed_files,
    )


def emit_timing_summary(
    evidence: EvidenceSession,
    timings: List[dict],
    *,
    verbose: bool = False,
    top_n: int = 8,
) -> None:
    """Emit timing summary for executed policy steps."""
    _emit_timing_summary(evidence, timings, verbose=verbose, top_n=top_n)


# ============================================================================
# Helpers
# ============================================================================


def _run_steps(
    steps: List[dict],
    *,
    args: SimpleNamespace,
    env: Dict[str, str],
    root,
    evidence: EvidenceSession,
    change_flags: Dict[str, bool],
    changed_files: Optional[List[str]],
) -> tuple:
    """Execute policy steps respecting changed-only and mode filters."""
    exit_code = 0
    ran_any = False
    timings: List[dict] = []
    execute = make_evidence_execute(evidence)
    for step in steps:
        label = step['label']
        if not should_run_step(
            step,
            changed_only=args.changed_only,
            flags=change_flags,
            changed_files=changed_files,
            policy_mode=args.policy_mode,
        ):
            evidence.emit(f'Skipping {label} (no relevant changes).')
            continue
        ran_any = True
        step_env = build_step_env(label, env, policy_mode=args.policy_mode)
        started = time.monotonic()
        exit_code = run_labeled_command(
            label,
            step['command'],
            cwd=root,
            env=step_env,
            emit=evidence.emit,
            execute=execute,
            emit_failure=False,
        )
        elapsed = time.monotonic() - started
        timings.append({'label': label, 'seconds': elapsed, 'exit_code': exit_code})
        if exit_code != 0:
            break
    return exit_code, ran_any, timings


def _emit_timing_summary(
    evidence: EvidenceSession,
    timings: List[dict],
    *,
    verbose: bool = False,
    top_n: int = 8,
) -> None:
    """Emit timing summary for executed policy steps."""
    if not timings:
        return
    total = sum(entry['seconds'] for entry in timings)
    evidence.emit('Policy timing total: {0:.2f}s across {1} step(s).'.format(total, len(timings)))
    ordered = sorted(timings, key=lambda entry: entry['seconds'], reverse=True)
    evidence.emit('Slowest policy steps:')
    for idx, entry in enumerate(ordered[:top_n], start=1):
        status = 'ok' if entry['exit_code'] == 0 else 'fail({0})'.format(entry['exit_code'])
        evidence.emit(
            '{0}. {1} - {2:.2f}s [{3}]'.format(idx, entry['label'], entry['seconds'], status)
        )
    if verbose and len(ordered) > top_n:
        evidence.emit('All policy step timings:')
        for idx, entry in enumerate(ordered, start=1):
            evidence.emit('{0}. {1} - {2:.2f}s'.format(idx, entry['label'], entry['seconds']))
