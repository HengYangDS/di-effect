"""Policy gate listing and JSON payload helpers."""

# ============================================================================
# Imports
# ============================================================================

import sys
from collections import OrderedDict
from typing import Dict
from typing import List
from typing import Optional

import di_effect_tooling.repo.policy.shared as policy_shared
from di_effect_stdlib.config.loaders.files import dump_json_document
from di_effect_tooling.cli.output import emit_line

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
    list_verbose: bool,
) -> None:
    """Emit a human-readable gate list.

    Args:
        steps (List[dict]): List of policy steps.
        changed_only (bool): Whether to run in changed-only mode.
        flags (Dict[str, bool]): Governance change flags.
        changed_files (Optional[List[str]]): List of changed files.
        policy_mode (str): Active policy mode.
        list_verbose (bool): Whether to include full commands.
    """
    emit_line(f'Policy gates (mode={policy_mode}):')
    if changed_only:
        if changed_files is None:
            emit_line('changed_only=true (diff unavailable, showing all gates)')
        else:
            emit_line('changed_only=true (changed_files={0})'.format(len(changed_files)))
    grouped = _group_steps_with_decisions(
        steps,
        changed_only=changed_only,
        flags=flags,
        changed_files=changed_files,
        policy_mode=policy_mode,
    )
    total_steps = len(steps)
    run_steps = sum(
        1 for group_steps in grouped.values() for step in group_steps if step['will_run']
    )
    skip_steps = total_steps - run_steps
    emit_line('Summary: run={0} skip={1} total={2}'.format(run_steps, skip_steps, total_steps))
    hidden_groups = 0
    for group, group_steps in grouped.items():
        group_total = len(group_steps)
        group_run = sum(1 for step in group_steps if step['will_run'])
        group_skip = group_total - group_run
        if not list_verbose and group_run == 0:
            hidden_groups += 1
            continue
        emit_line(
            'Group: {0} (run={1}, skip={2}, total={3})'.format(
                group,
                group_run,
                group_skip,
                group_total,
            )
        )
        if list_verbose:
            _emit_group_verbose_steps(group_steps)
            continue
        for step in group_steps:
            if not step['will_run']:
                continue
            emit_line('  [run] {0}'.format(step['label']))
    if not list_verbose:
        if hidden_groups:
            emit_line('Hidden groups with no runnable checks: {0}'.format(hidden_groups))
        emit_line('Tip: add --list-verbose to include skipped steps and full commands.')


def _emit_group_verbose_steps(group_steps: List[dict]) -> None:
    """Emit full per-step detail for one group.

    Args:
        group_steps (List[dict]): Steps in the group.
    """
    for step in group_steps:
        status = 'run' if step['will_run'] else 'skip'
        requires = step.get('requires') or []
        requires_label = ','.join(requires) if requires else '-'
        modes = step.get('modes') or []
        modes_label = ','.join(modes) if modes else '-'
        emit_line(
            '[{0}] {1} (requires: {2}, modes: {3})'.format(
                status,
                step['label'],
                requires_label,
                modes_label,
            )
        )
        emit_line('  {0}'.format(' '.join(step['command'])))


def _group_steps_with_decisions(
    steps: List[dict],
    *,
    changed_only: bool,
    flags: Dict[str, bool],
    changed_files: Optional[List[str]],
    policy_mode: str,
) -> 'OrderedDict[str, List[dict]]':
    """Group steps and attach one run/skip decision for each step.

    Args:
        steps (List[dict]): Raw policy steps.
        changed_only (bool): Whether to run in changed-only mode.
        flags (Dict[str, bool]): Governance change flags.
        changed_files (Optional[List[str]]): List of changed files.
        policy_mode (str): Active policy mode.

    Returns:
        OrderedDict[str, List[dict]]: Grouped steps with decisions.
    """
    grouped: 'OrderedDict[str, List[dict]]' = OrderedDict()
    for step in steps:
        group = str(step.get('group', 'Misc'))
        will_run = policy_shared._should_run_step(
            step,
            changed_only=changed_only,
            flags=flags,
            changed_files=changed_files,
            policy_mode=policy_mode,
        )
        decorated = dict(step)
        decorated['will_run'] = will_run
        grouped.setdefault(group, []).append(decorated)
    return grouped


def _list_steps_payload(
    steps: List[dict],
    *,
    changed_only: bool,
    flags: Dict[str, bool],
    changed_files: Optional[List[str]],
    policy_mode: str,
) -> dict:
    """Resolve and build a complete JSON-serializable listing payload.

    Args:
        steps (List[dict]): Raw policy steps.
        changed_only (bool): Whether to run in changed-only mode.
        flags (Dict[str, bool]): Governance change flags.
        changed_files (Optional[List[str]]): List of changed files.
        policy_mode (str): Active policy mode.

    Returns:
        dict: Policy listing payload.
    """
    payload = {
        'policy_mode': policy_mode,
        'changed_only': changed_only,
        'changed_files': len(changed_files) if changed_files is not None else None,
        'steps': [],
        'summary': {
            'run': 0,
            'skip': 0,
            'total': 0,
            'groups': [],
        },
    }
    grouped = _group_steps_with_decisions(
        steps,
        changed_only=changed_only,
        flags=flags,
        changed_files=changed_files,
        policy_mode=policy_mode,
    )
    for group, group_steps in grouped.items():
        group_total = len(group_steps)
        group_run = sum(1 for step in group_steps if step['will_run'])
        group_skip = group_total - group_run
        payload['summary']['groups'].append(
            {
                'group': group,
                'run': group_run,
                'skip': group_skip,
                'total': group_total,
            }
        )
        payload['summary']['run'] += group_run
        payload['summary']['skip'] += group_skip
        payload['summary']['total'] += group_total
    for step in [item for group_steps in grouped.values() for item in group_steps]:
        payload['steps'].append(
            {
                'label': step['label'],
                'group': str(step.get('group', 'Misc')),
                'group_key': str(step.get('group_key', 'misc')),
                'group_order': int(step.get('group_order', 0)),
                'sequence': int(step.get('sequence', 0)),
                'command': list(step['command']),
                'requires': list(step.get('requires') or []),
                'modes': list(step.get('modes') or []),
                'will_run': bool(step['will_run']),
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
    list_verbose: bool,
) -> None:
    """Emit either text or JSON gate listing.

    Args:
        steps (List[dict]): Raw policy steps.
        changed_only (bool): Whether to run in changed-only mode.
        change_flags (Dict[str, bool]): Governance change flags.
        changed_files (Optional[List[str]]): List of changed files.
        list_json (bool): Whether to emit JSON.
        policy_mode (str): Active policy mode.
        list_verbose (bool): Whether to include full commands.
    """
    if list_json:
        payload = _list_steps_payload(
            steps,
            changed_only=changed_only,
            flags=change_flags,
            changed_files=changed_files,
            policy_mode=policy_mode,
        )
        sys.stdout.write(dump_json_document(payload, indent=2, sort_keys=True) + '\n')
        sys.stdout.flush()
        return
    _print_steps(
        steps,
        changed_only=changed_only,
        flags=change_flags,
        changed_files=changed_files,
        policy_mode=policy_mode,
        list_verbose=list_verbose,
    )
