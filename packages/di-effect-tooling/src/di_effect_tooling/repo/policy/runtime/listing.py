"""Policy gate listing and JSON payload helpers.

Responsibility: render human and JSON listings for resolved policy gate payloads.
Usage: import from policy CLI surfaces when exposing list-mode views of assembled steps.
Boundary: listing and rendering only; no policy-step execution.
"""

# ============================================================================
# Imports
# ============================================================================

import sys
from typing import Dict
from typing import List
from typing import Optional

from di_effect_stdlib.config.loaders.formats.json.dump import dump_json_document
from di_effect_tooling.cli.reporting.output import emit_line
from di_effect_tooling.repo.policy.model.step_identity.resolution import resolve_policy_step_id

from .program import group_policy_steps_with_decisions

# ============================================================================
# Private Helpers
# ============================================================================


def _print_steps(
    steps: List[dict],
    *,
    changed_only: bool,
    flags: Dict[str, bool],
    changed_files: Optional[List[str]],
    policy_mode: str,
    list_verbose: bool,
    profile_name: Optional[str],
    profile_description: str,
) -> None:
    emit_line(f'Policy gates: mode={policy_mode}')
    _emit_profile_header(profile_name, profile_description)
    if changed_only:
        if changed_files is None:
            emit_line('Changed scope: requested; diff unavailable, showing every gate.')
        else:
            emit_line(f'Changed scope: {len(changed_files)} changed file(s).')
    grouped = group_policy_steps_with_decisions(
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
    emit_line(f'Summary: {run_steps} run, {skip_steps} skipped, {total_steps} total.')
    hidden_groups = 0
    for group, group_steps in grouped.items():
        group_total = len(group_steps)
        group_run = sum(1 for step in group_steps if step['will_run'])
        group_skip = group_total - group_run
        if not list_verbose and group_run == 0:
            hidden_groups += 1
            continue
        emit_line(f'{group}: {group_run} run, {group_skip} skipped, {group_total} total.')
        if list_verbose:
            _emit_group_verbose_steps(group_steps)
            continue
        for step in group_steps:
            if not step['will_run']:
                continue
            emit_line('  [run] {}'.format(step['label']))
    if not list_verbose:
        if hidden_groups:
            emit_line(f'Skipped-only groups hidden: {hidden_groups}.')
        emit_line('Use --list-verbose to show skipped gates and full commands.')


def _emit_group_verbose_steps(group_steps: List[dict]) -> None:
    for step in group_steps:
        status = 'run' if step['will_run'] else 'skip'
        requires = step.get('requires') or []
        requires_label = ','.join(requires) if requires else '-'
        modes = step.get('modes') or []
        modes_label = ','.join(modes) if modes else '-'
        emit_line(
            '[{}] {} (requires: {}, modes: {})'.format(
                status,
                step['label'],
                requires_label,
                modes_label,
            )
        )
        emit_line('  {}'.format(' '.join(step['command'])))


def _emit_profile_header(profile_name: Optional[str], profile_description: str) -> None:
    if not profile_name:
        return
    suffix = f': {profile_description}' if profile_description else ''
    emit_line(f'Profile: {profile_name}{suffix}')


def _list_steps_payload(
    steps: List[dict],
    *,
    changed_only: bool,
    flags: Dict[str, bool],
    changed_files: Optional[List[str]],
    policy_mode: str,
    profile_name: Optional[str],
    profile_description: str,
) -> dict:
    payload = {
        'policy_mode': policy_mode,
        'profile': profile_name,
        'profile_description': profile_description,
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
    grouped = group_policy_steps_with_decisions(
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
                'step_id': resolve_policy_step_id(step),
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
    profile_name: Optional[str] = None,
    profile_description: str = '',
) -> None:
    if list_json:
        payload = _list_steps_payload(
            steps,
            changed_only=changed_only,
            flags=change_flags,
            changed_files=changed_files,
            policy_mode=policy_mode,
            profile_name=profile_name,
            profile_description=profile_description,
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
        profile_name=profile_name,
        profile_description=profile_description,
    )
