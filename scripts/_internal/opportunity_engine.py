"""Compatibility wrapper for opportunity engine helpers.

Prefer imports from ``scripts.maintenance.opportunity_engine``.
"""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import Dict
from typing import List
from typing import Tuple

from di_effect_tooling.workflow.steps import run_labeled_command
from scripts.maintenance import opportunity_engine as _opportunity_engine

# ============================================================================
# Helpers
# ============================================================================

CommandSpec = _opportunity_engine.CommandSpec
Detector = _opportunity_engine.Detector
CommandBuilder = _opportunity_engine.CommandBuilder
RemainingCounter = _opportunity_engine.RemainingCounter


def _run_command_specs(
    *,
    root: Path,
    specs: List[CommandSpec],
    continue_on_failure: bool = True,
) -> Tuple[List[Dict[str, object]], int]:
    """Run command specs while honoring monkeypatches on this compatibility module."""
    original = _opportunity_engine.run_labeled_command
    try:
        _opportunity_engine.run_labeled_command = run_labeled_command
        return _opportunity_engine.run_command_specs(
            root=root,
            specs=specs,
            continue_on_failure=continue_on_failure,
        )
    finally:
        _opportunity_engine.run_labeled_command = original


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
    """Execute opportunity cycle while honoring monkeypatches on this module."""
    original = _opportunity_engine.run_labeled_command
    try:
        _opportunity_engine.run_labeled_command = run_labeled_command
        return _opportunity_engine.execute_opportunity_cycle(
            root=root,
            scope=scope,
            detector=detector,
            build_actions=build_actions,
            build_checks=build_checks,
            count_remaining=count_remaining,
            apply=apply,
            checks=checks,
            fail_on_unfixed=fail_on_unfixed,
        )
    finally:
        _opportunity_engine.run_labeled_command = original


# Public names with backward-compatible behavior.
run_command_specs = _run_command_specs
execute_opportunity_cycle = _execute_opportunity_cycle


def __getattr__(name: str):
    """Delegate unknown attributes to the public module."""
    return getattr(_opportunity_engine, name)
