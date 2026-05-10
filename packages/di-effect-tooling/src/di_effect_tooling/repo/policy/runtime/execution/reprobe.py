"""Generated-artifact reprobe helpers for policy execution.

Responsibility: rerun canonical sync/check pairs so generated-artifact failures can be classified precisely.
Usage: import from policy execution orchestration when failed steps need reprobe handling.
Boundary: reprobe logic only; step scheduling and timing stay in sibling modules.
"""

# ============================================================================
# Imports
# ============================================================================

import sys
import time
from pathlib import Path
from typing import Callable
from typing import Dict
from typing import Optional
from typing import Sequence
from typing import Tuple

from di_effect_core.result.base import Result
from di_effect_core.result.outcomes import Failure
from di_effect_tooling.evidence.session import EvidenceSession
from di_effect_tooling.process.commands.argv import build_module_command
from di_effect_tooling.repo.runtime.arguments.namespace import RuntimeNamespace
from di_effect_tooling.repo.runtime.command_plane_registry.execution.commands import (
    build_command_plane_module_command,
)
from di_effect_tooling.repo.runtime.command_plane_registry.resolution.argv import (
    resolve_command_plane_path_and_args_from_argv,
)

from .environment import build_policy_step_env
from .result.construction import build_policy_step_reprobe_resolved_result
from .result.construction import update_policy_step_result
from .result.model import PolicyStepFailure
from .result.model import PolicyStepSuccess
from .result.projection import policy_step_result_label
from .result.projection import policy_step_result_seconds

# ============================================================================
# Types and Constants
# ============================================================================

_CommandParts = Tuple[str, ...]
_ReprobeRule = Dict[str, object]
_RunCommand = Callable[..., int]
_PYTHON_MODULE_COMMAND_MIN_LEN = 3
_REPROBE_RULES: Tuple[_ReprobeRule, ...] = (
    {
        'check_module': 'di_effect_tooling.docs.artifacts.control',
        'check_args': ('--check',),
        'sync_label': 'Reprobe DocOS artifacts sync',
        'sync_module': 'di_effect_tooling.docs.artifacts.control',
        'sync_args': (),
        'check_label': 'Reprobe DocOS artifacts check',
    },
    {
        'check_path': ('docs', 'inventory', 'check'),
        'check_args': (),
        'sync_label': 'Reprobe CLI inventory sync',
        'sync_module': 'di_effect_tooling.repo.docs.governance.cli.runbook_inventory',
        'sync_args': (),
        'check_label': 'Reprobe CLI inventory check',
        'check_module': 'di_effect_tooling.repo.docs.governance.cli.runbook_inventory_check',
    },
    {
        'check_path': ('repo', 'quality-inventory', 'generate'),
        'check_args': ('--check',),
        'sync_label': 'Reprobe quality tooling inventory sync',
        'sync_module': 'di_effect_tooling.repo.quality_tool_inventory.cli.generate',
        'sync_args': (),
        'check_label': 'Reprobe quality tooling inventory check',
        'check_module': 'di_effect_tooling.repo.quality_tool_inventory.cli.generate',
    },
)

# ============================================================================
# Private Helpers
# ============================================================================


def _normalized_command_parts(command: object) -> _CommandParts:
    if not isinstance(command, (list, tuple)):
        return ()
    return tuple(str(part) for part in command)


def _resolve_python_executable(command: Sequence[str]) -> str:
    if len(command) >= _PYTHON_MODULE_COMMAND_MIN_LEN and command[1] == '-m':
        return str(command[0])
    return sys.executable


def _match_reprobe_rule(step: dict) -> Optional[_ReprobeRule]:
    command = _normalized_command_parts(step.get('command'))
    path, args = resolve_command_plane_path_and_args_from_argv(command)
    raw_args = (
        command[3:] if len(command) >= _PYTHON_MODULE_COMMAND_MIN_LEN and command[1] == '-m' else ()
    )
    module = (
        command[2] if len(command) >= _PYTHON_MODULE_COMMAND_MIN_LEN and command[1] == '-m' else ''
    )
    for rule in _REPROBE_RULES:
        rule_path = _rule_string_tuple(rule, 'check_path')
        check_args = _rule_string_tuple(rule, 'check_args')
        if rule_path:
            if path == rule_path and args == check_args:
                return rule
            continue
        if module == _rule_string(rule, 'check_module') and raw_args == check_args:
            return rule
    return None


def _build_reprobe_command(
    module: str,
    *args: str,
    python_executable: str,
) -> Sequence[str]:
    command = build_command_plane_module_command(
        module,
        *args,
        python_executable=python_executable,
    )
    if command is not None:
        return command
    return build_module_command(
        module,
        *args,
        python_executable=python_executable,
    )


def _build_reprobe_steps(step: dict) -> Optional[Tuple[dict, dict]]:
    rule = _match_reprobe_rule(step)
    if rule is None:
        return None
    command = _normalized_command_parts(step.get('command'))
    python_executable = _resolve_python_executable(command)
    sync_step = {
        'label': _rule_string(rule, 'sync_label'),
        'command': _build_reprobe_command(
            _rule_string(rule, 'sync_module'),
            *_rule_string_tuple(rule, 'sync_args'),
            python_executable=python_executable,
        ),
    }
    check_step = {
        'label': _rule_string(rule, 'check_label'),
        'command': _build_reprobe_command(
            _rule_string(rule, 'check_module'),
            *_rule_string_tuple(rule, 'check_args'),
            python_executable=python_executable,
        ),
    }
    return sync_step, check_step


def _run_reprobe_step(
    step: dict,
    *,
    source_step: dict,
    args: RuntimeNamespace,
    env: Dict[str, str],
    root: Path,
    evidence: EvidenceSession,
    execute: Callable,
    run_command: _RunCommand,
) -> int:
    step_env = build_policy_step_env(
        source_step,
        env,
        policy_mode=args.policy_mode,
    )
    return int(
        run_command(
            str(step['label']),
            step['command'],
            cwd=root,
            env=step_env,
            emit=evidence.emit,
            execute=execute,
            emit_failure=False,
        )
    )


def _reprobe_failed_generated_artifact_result(
    result: Result[PolicyStepFailure, PolicyStepSuccess],
    step: dict,
    *,
    args: RuntimeNamespace,
    env: Dict[str, str],
    root: Path,
    evidence: EvidenceSession,
    execute: Callable,
    run_command: _RunCommand,
) -> Result[PolicyStepFailure, PolicyStepSuccess]:
    if not isinstance(result, Failure):
        return result
    reprobe_steps = _build_reprobe_steps(step)
    if reprobe_steps is None:
        return result
    sync_step, check_step = reprobe_steps
    reprobe_started = time.monotonic()
    sync_exit = _run_reprobe_step(
        sync_step,
        source_step=step,
        args=args,
        env=env,
        root=root,
        evidence=evidence,
        execute=execute,
        run_command=run_command,
    )
    total_seconds = policy_step_result_seconds(result) + (time.monotonic() - reprobe_started)
    if sync_exit != 0:
        evidence.emit(
            f'Generated-artifact reprobe for {policy_step_result_label(result)} indicates stable regression: sync failed.'
        )
        return update_policy_step_result(
            result,
            seconds=total_seconds,
            reprobe_state='sync_failed',
        )
    check_exit = _run_reprobe_step(
        check_step,
        source_step=step,
        args=args,
        env=env,
        root=root,
        evidence=evidence,
        execute=execute,
        run_command=run_command,
    )
    total_seconds = policy_step_result_seconds(result) + (time.monotonic() - reprobe_started)
    if check_exit != 0:
        evidence.emit(
            f'Generated-artifact reprobe for {policy_step_result_label(result)} indicates stable regression: '
            'check still fails after sync.'
        )
        return update_policy_step_result(
            result,
            seconds=total_seconds,
            reprobe_state='stable_failure',
        )
    evidence.emit(
        f'Generated-artifact reprobe for {policy_step_result_label(result)} resolved as concurrent drift after sync.'
    )
    return build_policy_step_reprobe_resolved_result(
        step,
        seconds=total_seconds,
    )


def _rule_string(rule: _ReprobeRule, field: str) -> str:
    return str(rule.get(field, '') or '')


def _rule_string_tuple(rule: _ReprobeRule, field: str) -> _CommandParts:
    value = rule.get(field, ())
    if not isinstance(value, (list, tuple)):
        return ()
    return tuple(str(part) for part in value)
