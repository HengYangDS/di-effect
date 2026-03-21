"""Policy step execution and timing reporting."""

# ============================================================================
# Imports
# ============================================================================

import os
import time
from collections import OrderedDict
from concurrent.futures import ThreadPoolExecutor
from concurrent.futures import as_completed
from types import SimpleNamespace
from typing import Dict
from typing import List
from typing import Optional

from di_effect_tooling.evidence.session import EvidenceSession
from di_effect_tooling.workflow.evidence import make_evidence_execute
from di_effect_tooling.workflow.steps import run_labeled_command
from scripts.run.policy import shared as policy_shared

# ============================================================================
# Config
# ============================================================================

_POLICY_PARALLEL_READONLY_ENV = 'DI_EFFECT_POLICY_PARALLEL_READONLY'
_POLICY_PARALLEL_WORKERS_ENV = 'DI_EFFECT_POLICY_PARALLEL_WORKERS'
_POLICY_PARALLEL_DEFAULT_WORKERS = 3

# ============================================================================
# Helpers
# ============================================================================


def _env_enabled(name: str, *, default: bool = False) -> bool:
    """Return normalized boolean env flag."""
    raw = str(os.environ.get(name, '') or '').strip().lower()
    if not raw:
        return default
    return raw in {'1', 'true', 'yes', 'on'}


def _env_int(name: str, *, default: int, minimum: int = 1) -> int:
    """Return normalized integer env value."""
    raw = str(os.environ.get(name, '') or '').strip()
    try:
        value = int(raw)
    except (TypeError, ValueError):
        value = int(default)
    return value if value >= minimum else minimum


def _parallel_readonly_enabled(args: SimpleNamespace) -> bool:
    """Return whether read-only batch parallelism is enabled."""
    if args.policy_mode not in {'fast', 'local'}:
        return False
    default = not bool(getattr(args, 'verbose_output', False))
    return _env_enabled(_POLICY_PARALLEL_READONLY_ENV, default=default)


def _parallel_workers() -> int:
    """Return worker count for read-only parallel batches."""
    return _env_int(
        _POLICY_PARALLEL_WORKERS_ENV,
        default=_POLICY_PARALLEL_DEFAULT_WORKERS,
        minimum=1,
    )


def _is_read_only_parallel_step(step: dict) -> bool:
    """Return whether step is safe for read-only parallel execution."""
    command = [str(part) for part in step.get('command', [])]
    if not command:
        return False
    if '--fix' in command:
        return False
    lowered = [part.lower() for part in command]
    joined = ' '.join(lowered)
    if 'scripts/maintenance/' in joined and '--check' not in lowered and '--dry-run' not in lowered:
        return False
    if 'run_compliance_report.py' in joined and '--check' not in lowered:
        return False
    if 'scripts/sync/' in joined and '--check' not in lowered:
        return False
    if 'scripts/checks/' in joined or 'scripts.checks.' in joined:
        return True
    return '--check' in lowered


def _run_parallel_batch(
    batch: List[dict],
    *,
    args: SimpleNamespace,
    env: Dict[str, str],
    root,
    evidence: EvidenceSession,
    execute,
) -> tuple:
    """Run one read-only batch in parallel with deterministic completion handling."""
    workers = min(_parallel_workers(), len(batch))
    evidence.emit(
        'Running {0} read-only checks in parallel (workers={1}).'.format(
            len(batch),
            workers,
        )
    )

    def _worker(index: int, step: dict) -> dict:
        label = str(step.get('label', 'policy-step'))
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
        return {
            'index': index,
            'label': label,
            'seconds': time.monotonic() - started,
            'exit_code': exit_code,
        }

    records: List[dict] = []
    with ThreadPoolExecutor(max_workers=workers) as pool:
        future_map = {pool.submit(_worker, idx, step): idx for idx, step in enumerate(batch)}
        for future in as_completed(future_map):
            records.append(future.result())

    failure_code = 0
    for record in sorted(records, key=lambda item: int(item['index'])):
        if int(record['exit_code']) == 0:
            continue
        failure_code = int(record['exit_code'])
        evidence.emit('Failed: {0}'.format(record['label']))
        break
    timings = [
        {
            'label': str(record['label']),
            'seconds': float(record['seconds']),
            'exit_code': int(record['exit_code']),
        }
        for record in records
    ]
    return failure_code, timings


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
        index = 0
        parallel_enabled = _parallel_readonly_enabled(args)
        while index < len(group_run):
            step = group_run[index]
            if parallel_enabled and _is_read_only_parallel_step(step):
                batch: List[dict] = []
                while index < len(group_run):
                    candidate = group_run[index]
                    if not _is_read_only_parallel_step(candidate):
                        break
                    batch.append(candidate)
                    index += 1
                if batch:
                    ran_any = True
                    parallel_exit, parallel_timings = _run_parallel_batch(
                        batch,
                        args=args,
                        env=env,
                        root=root,
                        evidence=evidence,
                        execute=execute,
                    )
                    timings.extend(parallel_timings)
                    if parallel_exit != 0:
                        exit_code = parallel_exit
                        break
                continue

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
            index += 1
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
