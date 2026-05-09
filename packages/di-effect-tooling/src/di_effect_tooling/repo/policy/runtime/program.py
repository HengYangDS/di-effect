"""Resolved repo-policy step program views.

Responsibility: Build grouped runtime step views with resolved run/skip decisions.
Usage: Import from policy execution and listing owners that need one canonical step program view.
Boundary: Program shaping only; command execution and rendering stay in sibling owners.
"""

# ============================================================================
# Imports
# ============================================================================

from collections import OrderedDict
from typing import Dict
from typing import List
from typing import Optional

from di_effect_tooling.workflow.execution.support.policy_runtime import (
    should_run_step as should_run_policy_step,
)

# ============================================================================
# Public API
# ============================================================================


def group_policy_steps_with_decisions(
    steps: List[dict],
    *,
    changed_only: bool,
    flags: Dict[str, bool],
    changed_files: Optional[List[str]],
    policy_mode: str,
) -> 'OrderedDict[str, List[dict]]':
    """Return the grouped policy step program with resolved run/skip decisions."""
    grouped: OrderedDict[str, List[dict]] = OrderedDict()
    for step in steps:
        group = str(step.get('group', 'Misc'))
        decorated = dict(step)
        decorated['will_run'] = should_run_policy_step(
            step,
            changed_only=changed_only,
            flags=flags,
            changed_files=changed_files,
            policy_mode=policy_mode,
        )
        grouped.setdefault(group, []).append(decorated)
    return grouped
