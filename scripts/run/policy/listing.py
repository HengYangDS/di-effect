"""Policy gate listing and JSON payload helpers."""

# ============================================================================
# Imports
# ============================================================================

import json
import sys
from typing import Dict
from typing import List
from typing import Optional

from di_effect_tooling.cli.output import emit_line
from scripts.run.policy.shared import should_run_step

# ============================================================================
# Public API
# ============================================================================


def print_steps(
    steps: List[dict],
    *,
    changed_only: bool,
    flags: Dict[str, bool],
    changed_files: Optional[List[str]],
    policy_mode: str,
) -> None:
    """Emit a human-readable gate list."""
    _print_steps(
        steps,
        changed_only=changed_only,
        flags=flags,
        changed_files=changed_files,
        policy_mode=policy_mode,
    )


def list_steps_payload(
    steps: List[dict],
    *,
    changed_only: bool,
    flags: Dict[str, bool],
    changed_files: Optional[List[str]],
    policy_mode: str,
) -> dict:
    """Build machine-readable gate payload."""
    return _list_steps_payload(
        steps,
        changed_only=changed_only,
        flags=flags,
        changed_files=changed_files,
        policy_mode=policy_mode,
    )


def emit_gate_list(
    steps: List[dict],
    *,
    changed_only: bool,
    change_flags: Dict[str, bool],
    changed_files: Optional[List[str]],
    list_json: bool,
    policy_mode: str,
) -> None:
    """Emit either text or JSON gate listing."""
    _emit_gate_list(
        steps,
        changed_only=changed_only,
        change_flags=change_flags,
        changed_files=changed_files,
        list_json=list_json,
        policy_mode=policy_mode,
    )


# ============================================================================
# Helpers
# ============================================================================


def _print_steps(
    steps: List[dict],
    *,
    changed_only: bool,
    flags: Dict[str, bool],
    changed_files: Optional[List[str]],
    policy_mode: str,
) -> None:
    """Emit a human-readable gate list."""
    emit_line(f'Policy gates (mode={policy_mode}):')
    if changed_only:
        if changed_files is None:
            emit_line('changed_only=true (diff unavailable, showing all gates)')
        else:
            emit_line('changed_only=true (changed_files={0})'.format(len(changed_files)))
    for step in steps:
        will_run = should_run_step(
            step,
            changed_only=changed_only,
            flags=flags,
            changed_files=changed_files,
            policy_mode=policy_mode,
        )
        status = 'run' if will_run else 'skip'
        requires = step.get('requires') or []
        requires_label = ','.join(requires) if requires else '-'
        modes = step.get('modes') or []
        modes_label = ','.join(modes) if modes else '-'
        emit_line(
            '[{0}] {1} (requires: {2}, modes: {3})'.format(
                status, step['label'], requires_label, modes_label
            )
        )
        emit_line('  {0}'.format(' '.join(step['command'])))


def _list_steps_payload(
    steps: List[dict],
    *,
    changed_only: bool,
    flags: Dict[str, bool],
    changed_files: Optional[List[str]],
    policy_mode: str,
) -> dict:
    """Build machine-readable gate payload."""
    payload = {
        'policy_mode': policy_mode,
        'changed_only': changed_only,
        'changed_files': len(changed_files) if changed_files is not None else None,
        'steps': [],
    }
    for step in steps:
        payload['steps'].append(
            {
                'label': step['label'],
                'command': list(step['command']),
                'requires': list(step.get('requires') or []),
                'modes': list(step.get('modes') or []),
                'will_run': should_run_step(
                    step,
                    changed_only=changed_only,
                    flags=flags,
                    changed_files=changed_files,
                    policy_mode=policy_mode,
                ),
            }
        )
    return payload


def _emit_gate_list(
    steps: List[dict],
    *,
    changed_only: bool,
    change_flags: Dict[str, bool],
    changed_files: Optional[List[str]],
    list_json: bool,
    policy_mode: str,
) -> None:
    """Emit either text or JSON gate listing."""
    if list_json:
        payload = _list_steps_payload(
            steps,
            changed_only=changed_only,
            flags=change_flags,
            changed_files=changed_files,
            policy_mode=policy_mode,
        )
        sys.stdout.write(json.dumps(payload, indent=2, sort_keys=True) + '\n')
        sys.stdout.flush()
        return
    _print_steps(
        steps,
        changed_only=changed_only,
        flags=change_flags,
        changed_files=changed_files,
        policy_mode=policy_mode,
    )
