"""Policy step execution and timing reporting."""

# ============================================================================
# Imports
# ============================================================================

import time
from collections import OrderedDict
from types import SimpleNamespace
from typing import Dict
from typing import List
from typing import Optional

from di_effect_tooling.evidence.session import EvidenceSession
from di_effect_tooling.workflow.evidence import make_evidence_execute
from di_effect_tooling.workflow.steps import run_labeled_command
from scripts.run.policy import shared as policy_shared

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
    grouped = _group_steps_with_decisions(
        steps,
        changed_only=args.changed_only,
        flags=change_flags,
        changed_files=changed_files,
        policy_mode=args.policy_mode,
    )
    for group, group_steps in grouped.items():
        group_run = [step for step in group_steps if step['will_run']]
        group_skip = len(group_steps) - len(group_run)
        if not group_run and not args.verbose_output:
            continue
        evidence.emit(
            'Policy group: {0} (run={1}, skip={2})'.format(group, len(group_run), group_skip)
        )
        if args.verbose_output:
            for step in group_steps:
                if step['will_run']:
                    continue
                evidence.emit('Skipping {0} (no relevant changes).'.format(step['label']))
        for step in group_run:
            label = step['label']
            ran_any = True
            step_env = policy_shared._build_step_env(label, env, policy_mode=args.policy_mode)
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
        if exit_code != 0:
            break
    return exit_code, ran_any, timings


def _group_steps_with_decisions(
    steps: List[dict],
    *,
    changed_only: bool,
    flags: Dict[str, bool],
    changed_files: Optional[List[str]],
    policy_mode: str,
) -> 'OrderedDict[str, List[dict]]':
    """Group steps and attach run decisions for one execution cycle."""
    grouped: 'OrderedDict[str, List[dict]]' = OrderedDict()
    for step in steps:
        group = str(step.get('group', 'Misc'))
        decorated = dict(step)
        decorated['will_run'] = policy_shared._should_run_step(
            step,
            changed_only=changed_only,
            flags=flags,
            changed_files=changed_files,
            policy_mode=policy_mode,
        )
        grouped.setdefault(group, []).append(decorated)
    return grouped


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
