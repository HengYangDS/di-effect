"""Policy step execution helpers.

Responsibility: coordinate policy step execution, optional parallel batches, and reprobe-aware failure handling.
Usage: import from policy orchestration surfaces that execute grouped policy steps.
Boundary: execution control only; timing telemetry and generated-artifact reprobes live in sibling modules.
"""

# ============================================================================
# Imports
# ============================================================================

import os
import time
from pathlib import Path
from typing import Callable
from typing import Dict
from typing import List
from typing import Optional

import di_effect_tooling.repo.policy.runtime.preflight_cache as policy_preflight_cache
from di_effect_core.result.base import Result
from di_effect_tooling.evidence.session import EvidenceSession
from di_effect_tooling.repo.policy.runtime.program import group_policy_steps_with_decisions
from di_effect_tooling.repo.policy.runtime.step_policy.registry import (
    resolve_policy_runtime_step_policy,
)
from di_effect_tooling.repo.runtime.arguments.namespace import RuntimeNamespace
from di_effect_tooling.repo.runtime.command_plane_registry.resolution.argv import (
    resolve_command_plane_command_spec_from_argv,
)
from di_effect_tooling.workflow.execution.support.evidence import make_evidence_execute
from di_effect_tooling.workflow.execution.support.parallel import map_ordered_tasks
from di_effect_tooling.workflow.execution.support.steps import run_labeled_command

from .environment import build_policy_step_env
from .progress import emit_policy_step_progress
from .progress import policy_step_progress_enabled
from .reprobe import _reprobe_failed_generated_artifact_result
from .result.construction import build_policy_step_preflight_cache_hit_result
from .result.construction import build_policy_step_result
from .result.events import emit_policy_step_result
from .result.model import PolicyStepFailure
from .result.model import PolicyStepSuccess
from .result.projection import policy_step_result_exit_code
from .result.projection import policy_step_result_failed
from .result.projection import policy_step_result_label
from .timing import _env_enabled

# ============================================================================
# Types and Constants
# ============================================================================

_POLICY_PARALLEL_READONLY_ENV = 'DI_EFFECT_POLICY_PARALLEL_READONLY'
_POLICY_PARALLEL_WORKERS_ENV = 'DI_EFFECT_POLICY_PARALLEL_WORKERS'
_POLICY_PARALLEL_FULL_WORKERS_ENV = 'DI_EFFECT_POLICY_PARALLEL_FULL_WORKERS'
_POLICY_PARALLEL_CAP_ENV = 'DI_EFFECT_POLICY_PARALLEL_CAP'
_POLICY_PARALLEL_FULL_CAP_ENV = 'DI_EFFECT_POLICY_PARALLEL_FULL_CAP'
_POLICY_PARALLEL_HEAVY_CAP_ENV = 'DI_EFFECT_POLICY_PARALLEL_HEAVY_CAP'
_POLICY_PARALLEL_STANDARD_CAP_ENV = 'DI_EFFECT_POLICY_PARALLEL_STANDARD_CAP'
_POLICY_PARALLEL_LIGHT_CAP_ENV = 'DI_EFFECT_POLICY_PARALLEL_LIGHT_CAP'
_POLICY_PARALLEL_RESOURCE_HEAVY = 'heavy'
_POLICY_PARALLEL_RESOURCE_LIGHT = 'light'
_POLICY_PARALLEL_RESOURCE_STANDARD = 'standard'
_POLICY_PARALLEL_RESOURCES = frozenset(
    (
        _POLICY_PARALLEL_RESOURCE_HEAVY,
        _POLICY_PARALLEL_RESOURCE_LIGHT,
        _POLICY_PARALLEL_RESOURCE_STANDARD,
    )
)
_PYTHON_MODULE_COMMAND_MIN_LEN = 3
_COMPLIANCE_REPORTING_WRITE_MODULES = (
    'di_effect_tooling.repo.compliance.reporting.control',
    'di_effect_tooling.repo.compliance.reporting.diff',
    'di_effect_tooling.repo.compliance.reporting.format_migration',
)
_READ_ONLY_CHECK_MODULE_PREFIXES = (
    'di_effect_tooling.repo.package.cli.',
    'di_effect_tooling.repo.policy.checks.cli.',
)
_READ_ONLY_CHECK_TOOL_ID_PREFIXES = (
    'repo.openspec.check.',
    'repo.openspec.taxonomy.check',
)
_SYNC_WRITE_MODULE_PREFIXES = (
    'di_effect_tooling.mcp.runtime.configuration.projections.',
    'di_effect_tooling.repo.docs.governance.sync.',
    'di_effect_tooling.repo.package.metadata.build.sync_',
    'di_effect_tooling.repo.package.metadata.consistency.sync_',
    'di_effect_tooling.repo.tool_stack.sync.',
    'di_effect_tooling.repo.workspace.ide.control',
)
_SYNC_WRITE_SOURCE_PATH_FRAGMENTS = (
    'di_effect_tooling/mcp/runtime/configuration/projections/',
    'di_effect_tooling/repo/docs/governance/sync/',
    'di_effect_tooling/repo/package/metadata/build/sync_',
    'di_effect_tooling/repo/package/metadata/consistency/sync_',
    'di_effect_tooling/repo/tool_stack/sync/',
    'di_effect_tooling/repo/workspace/ide/control.py',
)
_WRITE_COMMAND_MODULE_PREFIXES = (
    'di_effect_tooling.repo.artifacts.cleanup',
    'di_effect_tooling.repo.layout.normalization.',
    'di_effect_tooling.repo.workspace.cli.clean_branches',
    'di_effect_tooling.repo.workspace.cli.setup_git',
)

# ============================================================================
# Private Helpers
# ============================================================================


def _resolve_command_plane_spec(step: dict) -> object:
    return resolve_command_plane_command_spec_from_argv(step.get('command', []))


def _parallel_readonly_enabled(args: RuntimeNamespace) -> bool:
    if args.policy_mode not in {'fast', 'local', 'full'}:
        return False
    default = not bool(getattr(args, 'verbose_output', False))
    return _env_enabled(_POLICY_PARALLEL_READONLY_ENV, default=default)


def _parallel_workers(
    policy_mode: str,
    task_count: int,
    resource_class: str,
    controls_env: Dict[str, str],
) -> int:
    return _parallel_worker_count(
        _parallel_worker_decision(
            policy_mode,
            task_count,
            resource_class,
            controls_env,
        )
    )


def _parallel_worker_decision(
    policy_mode: str,
    task_count: int,
    resource_class: str,
    controls_env: Dict[str, str],
) -> Dict[str, object]:
    count = max(1, int(task_count or 1))
    resource = _normalized_parallel_resource(resource_class)
    cpu_count = _os_cpu_count()
    override_name, override = _parallel_worker_override_value(policy_mode, controls_env)
    if override is not None:
        workers = min(max(1, int(override)), count)
        return {
            'workers': workers,
            'source': f'override:{override_name}',
            'task_count': count,
            'resource': resource,
            'cpu_count': cpu_count,
            'desired_workers': workers,
            'mode_cap': workers,
            'resource_cap': workers,
            'effective_cap': workers,
        }
    desired = _auto_parallel_desired_workers(cpu_count, resource)
    cap_decision = _parallel_worker_cap_decision(
        policy_mode,
        resource,
        controls_env,
        cpu_count=cpu_count,
    )
    workers = min(count, desired, int(cap_decision['effective_cap']))
    return {
        'workers': workers,
        'source': 'auto',
        'task_count': count,
        'resource': resource,
        'cpu_count': cpu_count,
        'desired_workers': desired,
        'mode_cap': cap_decision['mode_cap'],
        'resource_cap': cap_decision['resource_cap'],
        'effective_cap': cap_decision['effective_cap'],
    }


def _parallel_worker_override_value(
    policy_mode: str,
    controls_env: Dict[str, str],
) -> tuple:
    if str(policy_mode or '').strip().lower() == 'full':
        override = _env_auto_int(controls_env, _POLICY_PARALLEL_FULL_WORKERS_ENV)
        if override is not None:
            return _POLICY_PARALLEL_FULL_WORKERS_ENV, override
    override = _env_auto_int(controls_env, _POLICY_PARALLEL_WORKERS_ENV)
    if override is not None:
        return _POLICY_PARALLEL_WORKERS_ENV, override
    return None, None


def _parallel_worker_count(decision: Dict[str, object]) -> int:
    value = decision.get('workers', 1)
    if isinstance(value, int):
        return value
    return int(str(value))


def _auto_parallel_desired_workers(cpu_count: int, resource_class: str) -> int:
    cpu = max(1, int(cpu_count or 1))
    resource = _normalized_parallel_resource(resource_class)
    if resource == _POLICY_PARALLEL_RESOURCE_HEAVY:
        return max(1, cpu // 3)
    if resource == _POLICY_PARALLEL_RESOURCE_LIGHT:
        return max(2, cpu)
    return max(2, cpu - 1)


def _auto_parallel_workers(
    policy_mode: str,
    task_count: int,
    *,
    resource_class: str,
    controls_env: Dict[str, str],
) -> int:
    count = max(1, int(task_count or 1))
    cpu_count = _os_cpu_count()
    resource = _normalized_parallel_resource(resource_class)
    desired = _auto_parallel_desired_workers(cpu_count, resource)
    return min(
        count,
        desired,
        _parallel_worker_cap(
            policy_mode,
            resource,
            controls_env,
            cpu_count=cpu_count,
        ),
    )


def _parallel_worker_cap(
    policy_mode: str,
    resource_class: str,
    controls_env: Dict[str, str],
    *,
    cpu_count: int,
) -> int:
    return int(
        _parallel_worker_cap_decision(
            policy_mode,
            resource_class,
            controls_env,
            cpu_count=cpu_count,
        )['effective_cap']
    )


def _parallel_worker_cap_decision(
    policy_mode: str,
    resource_class: str,
    controls_env: Dict[str, str],
    *,
    cpu_count: int,
) -> Dict[str, int]:
    mode_cap = _env_control_int(
        controls_env,
        _POLICY_PARALLEL_FULL_CAP_ENV
        if str(policy_mode or '').strip().lower() == 'full'
        else _POLICY_PARALLEL_CAP_ENV,
        default=_mode_parallel_cap_default(policy_mode, cpu_count),
        minimum=1,
    )
    resource = _normalized_parallel_resource(resource_class)
    if resource == _POLICY_PARALLEL_RESOURCE_HEAVY:
        resource_cap = _env_control_int(
            controls_env,
            _POLICY_PARALLEL_HEAVY_CAP_ENV,
            default=_resource_parallel_cap_default(resource, cpu_count),
            minimum=1,
        )
    elif resource == _POLICY_PARALLEL_RESOURCE_LIGHT:
        resource_cap = _env_control_int(
            controls_env,
            _POLICY_PARALLEL_LIGHT_CAP_ENV,
            default=_resource_parallel_cap_default(resource, cpu_count),
            minimum=1,
        )
    else:
        resource_cap = _env_control_int(
            controls_env,
            _POLICY_PARALLEL_STANDARD_CAP_ENV,
            default=_resource_parallel_cap_default(resource, cpu_count),
            minimum=1,
        )
    return {
        'mode_cap': int(mode_cap),
        'resource_cap': int(resource_cap),
        'effective_cap': int(min(mode_cap, resource_cap)),
    }


def _mode_parallel_cap_default(policy_mode: str, cpu_count: int) -> int:
    cpu = max(1, int(cpu_count or 1))
    if str(policy_mode or '').strip().lower() == 'full':
        return max(2, cpu - 1)
    return max(2, cpu - 1)


def _resource_parallel_cap_default(resource_class: str, cpu_count: int) -> int:
    cpu = max(1, int(cpu_count or 1))
    resource = _normalized_parallel_resource(resource_class)
    if resource == _POLICY_PARALLEL_RESOURCE_HEAVY:
        return max(1, cpu // 3)
    if resource == _POLICY_PARALLEL_RESOURCE_LIGHT:
        return max(2, cpu)
    return max(2, cpu - 1)


def _env_auto_int(controls_env: Dict[str, str], name: str) -> Optional[int]:
    raw = _env_control_value(controls_env, name).lower()
    if not raw or raw == 'auto':
        return None
    try:
        value = int(raw)
    except (TypeError, ValueError):
        return None
    return value if value >= 1 else 1


def _env_control_int(
    controls_env: Dict[str, str],
    name: str,
    *,
    default: int,
    minimum: int = 1,
) -> int:
    raw = _env_control_value(controls_env, name)
    try:
        value = int(raw)
    except (TypeError, ValueError):
        value = int(default)
    return value if value >= minimum else minimum


def _env_control_value(controls_env: Dict[str, str], name: str) -> str:
    if name in controls_env:
        return str(controls_env.get(name, '') or '').strip()
    return str(os.environ.get(name, '') or '').strip()


def _os_cpu_count() -> int:
    return os.cpu_count() or 1


def _normalized_parallel_resource(resource_class: str) -> str:
    token = str(resource_class or '').strip().lower()
    if token in _POLICY_PARALLEL_RESOURCES:
        return token
    return _POLICY_PARALLEL_RESOURCE_STANDARD


def _parallel_resource_class(step: dict) -> str:
    runtime_policy = resolve_policy_runtime_step_policy(step)
    if runtime_policy is not None:
        declared = _normalized_parallel_resource(
            str(getattr(runtime_policy, 'parallel_resource', '') or '')
        )
        if declared:
            return declared
    command = [str(part).lower() for part in step.get('command', [])]
    joined = ' '.join(command)
    if any(token in joined for token in ('mypy', 'pydoclint', 'deptry', 'module-layout')):
        return _POLICY_PARALLEL_RESOURCE_HEAVY
    return _POLICY_PARALLEL_RESOURCE_STANDARD


def _is_python_module_command(command: List[str], module: str) -> bool:
    return (
        len(command) >= _PYTHON_MODULE_COMMAND_MIN_LEN
        and command[1] == '-m'
        and command[2] == module
    )


def _is_compliance_reporting_write(command: List[str], lowered: List[str]) -> bool:
    if '--check' in lowered:
        return False
    return any(
        _is_python_module_command(command, module) for module in _COMPLIANCE_REPORTING_WRITE_MODULES
    )


def _is_sync_write(command: List[str], joined: str, *, has_check: bool) -> bool:
    if has_check:
        return False
    if (
        len(command) >= _PYTHON_MODULE_COMMAND_MIN_LEN
        and command[1] == '-m'
        and command[2].startswith(_SYNC_WRITE_MODULE_PREFIXES)
    ):
        return True
    return any(fragment in joined for fragment in _SYNC_WRITE_SOURCE_PATH_FRAGMENTS)


def _is_read_only_parallel_step(step: dict) -> bool:
    command = [str(part) for part in step.get('command', [])]
    if not command:
        return False
    if '--fix' in command:
        return False
    lowered = [part.lower() for part in command]
    joined = ' '.join(lowered)
    has_check = '--check' in lowered
    is_maintenance_write = (
        len(command) >= _PYTHON_MODULE_COMMAND_MIN_LEN
        and command[1] == '-m'
        and command[2].startswith(_WRITE_COMMAND_MODULE_PREFIXES)
        and not has_check
        and '--dry-run' not in lowered
    )
    is_compliance_write = _is_compliance_reporting_write(command, lowered)
    is_sync_write = _is_sync_write(command, joined, has_check=has_check)
    if is_maintenance_write or is_compliance_write or is_sync_write:
        return False
    spec = _resolve_command_plane_spec(step)
    bound_read_only = spec is not None and any(
        str(module).startswith(_READ_ONLY_CHECK_MODULE_PREFIXES)
        for module in getattr(spec, 'bound_modules', ())
    )
    tool_read_only = spec is not None and str(getattr(spec, 'tool_id', '') or '').startswith(
        _READ_ONLY_CHECK_TOOL_ID_PREFIXES
    )
    module_read_only = (
        len(command) >= _PYTHON_MODULE_COMMAND_MIN_LEN
        and command[1] == '-m'
        and command[2].startswith(_READ_ONLY_CHECK_MODULE_PREFIXES)
    )
    return bound_read_only or tool_read_only or module_read_only or has_check


def _run_step_result(
    step: dict,
    *,
    args: RuntimeNamespace,
    env: Dict[str, str],
    root: Path,
    evidence: EvidenceSession,
    execute: Callable,
) -> Result[PolicyStepFailure, PolicyStepSuccess]:
    label = str(step.get('label', 'policy-step'))
    step_env = build_policy_step_env(
        step,
        env,
        policy_mode=args.policy_mode,
    )
    started = time.monotonic()
    if policy_preflight_cache._maybe_emit_preflight_cache_skip(
        step=step,
        step_env=step_env,
        root=root,
        evidence=evidence,
    ):
        return build_policy_step_preflight_cache_hit_result(
            step,
            seconds=time.monotonic() - started,
        )
    exit_code = run_labeled_command(
        label,
        step['command'],
        cwd=root,
        env=step_env,
        emit=evidence.emit,
        execute=execute,
        emit_failure=False,
    )
    return build_policy_step_result(
        step,
        seconds=time.monotonic() - started,
        exit_code=int(exit_code),
    )


def _run_parallel_batch(
    batch: List[dict],
    *,
    args: RuntimeNamespace,
    env: Dict[str, str],
    root: Path,
    evidence: EvidenceSession,
    execute: Callable,
    resource_class: str,
) -> tuple:
    resource = _normalized_parallel_resource(resource_class)
    worker_decision = _parallel_worker_decision(args.policy_mode, len(batch), resource, env)
    workers = _parallel_worker_count(worker_decision)
    evidence.emit(
        f'Running {len(batch)} read-only gate(s) in parallel: workers={workers}, '
        f'resource={resource}, cpu={worker_decision["cpu_count"]}, '
        f'desired={worker_decision["desired_workers"]}, '
        f'cap={worker_decision["effective_cap"]}, source={worker_decision["source"]}.'
    )

    def _worker(step: dict) -> Result[PolicyStepFailure, PolicyStepSuccess]:
        return _run_step_result(
            step,
            args=args,
            env=env,
            root=root,
            evidence=evidence,
            execute=execute,
        )

    records = map_ordered_tasks(batch, runner=_worker, workers=workers)

    failure_code = 0
    for index, record in enumerate(records):
        updated_record = _reprobe_failed_generated_artifact_result(
            record,
            batch[index],
            args=args,
            env=env,
            root=root,
            evidence=evidence,
            execute=execute,
            run_command=run_labeled_command,
        )
        updated_record = emit_policy_step_result(updated_record)
        records[index] = updated_record
        if not policy_step_result_failed(updated_record):
            continue
        failure_code = policy_step_result_exit_code(updated_record)
        evidence.emit(f'Failed: {policy_step_result_label(updated_record)}')
        break
    return failure_code, records


def _run_group_steps(
    group_run: List[dict],
    *,
    parallel_enabled: bool,
    args: RuntimeNamespace,
    env: Dict[str, str],
    root: Path,
    evidence: EvidenceSession,
    execute: Callable,
) -> tuple:
    timings: List[Result[PolicyStepFailure, PolicyStepSuccess]] = []
    index = 0
    while index < len(group_run):
        step = group_run[index]
        if parallel_enabled and _is_read_only_parallel_step(step):
            resource_class = _parallel_resource_class(step)
            batch: List[dict] = []
            while index < len(group_run):
                candidate = group_run[index]
                if not _is_read_only_parallel_step(candidate):
                    break
                if _parallel_resource_class(candidate) != resource_class:
                    break
                batch.append(candidate)
                index += 1
            parallel_exit, parallel_timings = _run_parallel_batch(
                batch,
                args=args,
                env=env,
                root=root,
                evidence=evidence,
                execute=execute,
                resource_class=resource_class,
            )
            timings.extend(parallel_timings)
            if parallel_exit != 0:
                return parallel_exit, timings
            continue

        if policy_step_progress_enabled(step):
            emit_policy_step_progress(
                step,
                args=args,
                evidence=evidence,
                step_index=index + 1,
                step_count=len(group_run),
                resource_class=_parallel_resource_class(step),
            )
        record = _run_step_result(
            step,
            args=args,
            env=env,
            root=root,
            evidence=evidence,
            execute=execute,
        )
        record = _reprobe_failed_generated_artifact_result(
            record,
            step,
            args=args,
            env=env,
            root=root,
            evidence=evidence,
            execute=execute,
            run_command=run_labeled_command,
        )
        record = emit_policy_step_result(record)
        exit_code = policy_step_result_exit_code(record)
        timings.append(record)
        index += 1
        if exit_code != 0:
            return exit_code, timings
    return 0, timings


def _run_steps(
    steps: List[dict],
    *,
    args: RuntimeNamespace,
    env: Dict[str, str],
    root: Path,
    evidence: EvidenceSession,
    change_flags: Dict[str, bool],
    changed_files: Optional[List[str]],
) -> tuple:
    exit_code = 0
    ran_any = False
    timings: List[Result[PolicyStepFailure, PolicyStepSuccess]] = []
    execute = make_evidence_execute(evidence)
    grouped = group_policy_steps_with_decisions(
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
        evidence.emit(f'Policy group {group}: {len(group_run)} run, {group_skip} skipped.')
        if args.verbose_output:
            for step in group_steps:
                if step['will_run']:
                    continue
                evidence.emit('Skipping {}: no relevant changes.'.format(step['label']))
        ran_any = True
        group_exit, group_timings = _run_group_steps(
            group_run,
            parallel_enabled=_parallel_readonly_enabled(args),
            args=args,
            env=env,
            root=root,
            evidence=evidence,
            execute=execute,
        )
        timings.extend(group_timings)
        if group_exit != 0:
            exit_code = group_exit
            break
        if exit_code != 0:
            break
    return exit_code, ran_any, timings
