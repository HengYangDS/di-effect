"""Reusable opportunity discovery and execution engine."""

# ============================================================================
# Imports
# ============================================================================

from inspect import signature
from pathlib import Path
from typing import Callable
from typing import Dict
from typing import List
from typing import NamedTuple
from typing import Tuple

from di_effect_tooling.workflow.steps import run_labeled_command

# ============================================================================
# Types and Constants
# ============================================================================


class CommandSpec(NamedTuple):
    """Command execution descriptor."""

    label: str
    command: List[str]
    required: bool = True


Detector = Callable[..., Dict[str, object]]
CommandBuilder = Callable[[Dict[str, object]], List[CommandSpec]]
RemainingCounter = Callable[[Dict[str, object]], int]

# ============================================================================
# Helpers
# ============================================================================


def _run_command_specs(
    *,
    root: Path,
    specs: List[CommandSpec],
    continue_on_failure: bool = True,
) -> Tuple[List[Dict[str, object]], int]:
    """Run command specs and return execution records + first non-zero exit code."""
    records: List[Dict[str, object]] = []
    exit_code = 0
    for spec in specs:
        code = int(run_labeled_command(spec.label, spec.command, cwd=root))
        records.append(
            {
                'label': spec.label,
                'command': list(spec.command),
                'required': bool(spec.required),
                'exit_code': code,
            }
        )
        if code != 0 and exit_code == 0 and spec.required:
            exit_code = code
            if not continue_on_failure:
                break
    return records, exit_code


def _invoke_detector(detector: Detector, *, scope: List[Path], root: Path) -> Dict[str, object]:
    """Call detector with keyword or positional style."""
    params = signature(detector).parameters
    if 'scope' in params or 'root' in params:
        return detector(scope=scope, root=root)
    return detector(scope, root)


def _execute_opportunity_cycle(
    *,
    root: Path,
    scope: List[Path],
    detector: Detector,
    build_actions: CommandBuilder,
    build_checks: CommandBuilder,
    count_remaining: RemainingCounter,
    apply: bool,
    checks: bool,
    fail_on_unfixed: bool,
) -> Dict[str, object]:
    """Execute discovery/actions/checks and return a structured result payload."""
    before = _invoke_detector(detector, scope=scope, root=root)
    action_records: List[Dict[str, object]] = []
    check_records: List[Dict[str, object]] = []
    exit_code = 0

    if apply:
        action_records, action_exit = _run_command_specs(root=root, specs=build_actions(before))
        if action_exit != 0:
            exit_code = action_exit

    if checks:
        check_records, checks_exit = _run_command_specs(root=root, specs=build_checks(before))
        if checks_exit != 0 and exit_code == 0:
            exit_code = checks_exit

    after = _invoke_detector(detector, scope=scope, root=root)
    remaining = int(count_remaining(after))
    if fail_on_unfixed and remaining > 0 and exit_code == 0:
        exit_code = 2

    return {
        'detected_before': before,
        'detected_after': after,
        'actions': action_records,
        'checks_run': check_records,
        'summary': {
            'remaining_opportunities': remaining,
            'exit_code': exit_code,
            'status': 'ok' if exit_code == 0 else 'failed',
        },
    }


# ============================================================================
# Public API
# ============================================================================

run_command_specs = _run_command_specs
execute_opportunity_cycle = _execute_opportunity_cycle
