"""Global agentic execution capsule.

Responsibility: combine coordination, transition readiness, and design-prep queue facts into one
bounded continuation payload.
Usage: invoke through ``di-effect repo autonomy execution-capsule`` before long-running work.
Boundary: read-only projection only; no branch, worktree, OpenSpec, proof, provider, or mutation
side effects.
"""

# ============================================================================
# Imports
# ============================================================================

import argparse
import json
import sys
from collections.abc import Mapping
from collections.abc import Sequence
from pathlib import Path
from typing import cast

from di_effect_governance.epoch.python312 import build_python312_epoch_readiness
from di_effect_stdlib.runtime.time import utc_now_iso
from di_effect_tooling.repo.autonomy.coordination_status import build_autonomy_coordination_status
from di_effect_tooling.repo.autonomy.deferred_pack_selection import build_deferred_pack_capsule_ref
from di_effect_tooling.repo.autonomy.promotion_readiness import build_promotion_readiness_payload
from di_effect_tooling.repo.autonomy.promotion_readiness_proof import PROMOTION_READINESS_PROOF_REF
from di_effect_tooling.repo.autonomy.promotion_readiness_proof import (
    build_promotion_readiness_proof_ref,
)
from di_effect_tooling.repo.autonomy.tao_convergence import build_tao_convergence_payload
from di_effect_tooling.repo.autonomy.tao_convergence import tao_convergence_summary_line
from di_effect_tooling.repo.runtime.command_plane_registry.execution.commands import (
    build_command_plane_tool_text,
)
from di_effect_tooling.repo.runtime.paths.root import repo_root
from di_effect_tooling.repo.runtime.paths.root import resolve_primary_checkout_root
from di_effect_tooling.repo.task_branch.design_prep.deferred_packs import (
    build_design_prep_deferred_pack_ledger,
)
from di_effect_tooling.repo.task_branch.design_prep.slices import (
    build_design_prep_terminal_slice_queue,
)
from di_effect_tooling.repo.transition_packs.readiness.projection import (
    transition_readiness_capsule_payload,
)

# ============================================================================
# Types and Constants
# ============================================================================

AUTONOMY_EXECUTION_CAPSULE_SCHEMA_VERSION = 'di-effect.autonomy-execution-capsule.v1'
_DEFAULT_COMMAND_NAME = build_command_plane_tool_text('repo.autonomy.execution-capsule')
_DEFAULT_MAX_DESIGN_PREP_SLICES = 6
_DEFAULT_MAX_DESIGN_PREP_PATHS = 6
_DEFAULT_MAX_DEFERRED_PACK_PATHS = 4
_DEFAULT_MAX_WORKTREES = 8
_CAPABILITY_NEXT_SLICE_ID = 'capability-pack-generalization'

# ============================================================================
# Public API
# ============================================================================


def build_autonomy_execution_capsule(
    *,
    root: Path | None = None,
    readiness_slice: str = '',
    max_design_prep_slices: int = _DEFAULT_MAX_DESIGN_PREP_SLICES,
    max_worktrees: int = _DEFAULT_MAX_WORKTREES,
    generated_at: str = '',
) -> Mapping[str, object]:
    """Return one bounded global execution capsule for agentic continuation."""
    effective_root = root or repo_root()
    primary_root = resolve_primary_checkout_root(effective_root)
    coordination = build_autonomy_coordination_status(
        root=effective_root,
        max_worktrees=max_worktrees,
    )
    governance_readiness = transition_readiness_capsule_payload(slice_id=readiness_slice)
    capability_readiness = transition_readiness_capsule_payload(
        rail='capability',
        slice_id=_CAPABILITY_NEXT_SLICE_ID,
    )
    design_prep_queue = build_design_prep_terminal_slice_queue(
        primary_root,
        max_paths_per_slice=_DEFAULT_MAX_DESIGN_PREP_PATHS,
        max_slices=max_design_prep_slices,
    )
    design_prep_deferred_packs = build_design_prep_deferred_pack_ledger(
        primary_root,
        max_paths_per_pack=_DEFAULT_MAX_DEFERRED_PACK_PATHS,
    )
    python312_epoch = build_python312_epoch_readiness(
        primary_root,
        design_prep_deferred_packs=design_prep_deferred_packs,
    )
    promotion_readiness = build_promotion_readiness_payload(
        root=primary_root,
        run_checks=False,
    )
    promotion_readiness_proof = build_promotion_readiness_proof_ref(
        root=primary_root,
        readiness_payload=promotion_readiness,
    )
    tao_convergence = build_tao_convergence_payload(
        governance_readiness=governance_readiness,
        capability_readiness=capability_readiness,
        design_prep_queue=design_prep_queue,
        design_prep_deferred_packs=design_prep_deferred_packs,
        promotion_readiness=promotion_readiness,
        latest_promotion_proof=promotion_readiness_proof,
    )
    next_action = _next_action(
        coordination=coordination,
        governance_readiness=governance_readiness,
        capability_readiness=capability_readiness,
        design_prep_queue=design_prep_queue,
        design_prep_deferred_packs=design_prep_deferred_packs,
    )
    return {
        'schema_version': AUTONOMY_EXECUTION_CAPSULE_SCHEMA_VERSION,
        'scope': 'agentic-global-execution-capsule',
        'generated_at': generated_at or utc_now_iso(),
        'root': effective_root.resolve().as_posix(),
        'primary_root': primary_root.as_posix(),
        'command': build_command_plane_tool_text('repo.autonomy.execution-capsule'),
        'coordination': _coordination_ref(coordination),
        'readiness': {
            'governance': _readiness_ref(governance_readiness),
            'capability': _readiness_ref(capability_readiness),
            'blocked_runtime_actions': list(
                _sequence(governance_readiness.get('blocked_runtime_actions'))
            ),
            'target_only': list(_sequence(governance_readiness.get('target_only'))),
        },
        'design_prep': _design_prep_ref(design_prep_queue),
        'design_prep_deferred_packs': build_deferred_pack_capsule_ref(design_prep_deferred_packs),
        'python312_epoch': _python312_epoch_ref(python312_epoch),
        'promotion_readiness': _promotion_readiness_ref(
            promotion_readiness,
            latest_proof=promotion_readiness_proof,
        ),
        'tao_convergence': tao_convergence,
        'next_action': next_action,
        'validation_commands': _validation_commands(),
        'deep_context_refs': {
            'coordination_status_command': build_command_plane_tool_text(
                'repo.autonomy.coordination-status',
                '--output',
                'json',
            ),
            'governance_readiness_command': build_command_plane_tool_text(
                'repo.transition.readiness',
                '--capsule',
                '--output',
                'json',
            ),
            'capability_readiness_command': build_command_plane_tool_text(
                'repo.transition.readiness',
                '--capsule',
                '--rail',
                'capability',
                '--output',
                'json',
            ),
            'design_prep_slices_command': build_command_plane_tool_text(
                'repo.task-branch.design-prep-slices',
                '--max-slices',
                str(max_design_prep_slices),
            ),
            'design_prep_deferred_packs_command': build_command_plane_tool_text(
                'repo.task-branch.design-prep-deferred-packs',
            ),
            'python312_epoch_command': build_command_plane_tool_text(
                'repo.epoch.python312-readiness',
                '--output',
                'json',
            ),
            'promotion_readiness_command': build_command_plane_tool_text(
                'repo.autonomy.promotion-readiness',
                '--run-checks',
                '--record-proof',
                '--strict',
            ),
            'promotion_readiness_proof_ref': PROMOTION_READINESS_PROOF_REF,
            'tao_convergence_ref': 'execution_capsule.tao_convergence',
        },
        'policy': {
            'read_only': True,
            'writes_artifacts': False,
            'mutates_worktrees': False,
            'mutates_branches': False,
            'mutates_openspec': False,
            'mutates_design_prep': False,
            'executes_proofs': False,
            'executes_providers': False,
            'persists_provider_state': False,
            'performs_rollback': False,
        },
    }


def autonomy_execution_capsule_summary_lines(payload: Mapping[str, object]) -> tuple[str, ...]:
    """Return compact human-readable execution-capsule summary lines."""
    coordination = _mapping(payload.get('coordination'))
    readiness = _mapping(payload.get('readiness'))
    design_prep = _mapping(payload.get('design_prep'))
    deferred_packs = _mapping(payload.get('design_prep_deferred_packs'))
    python312_epoch = _mapping(payload.get('python312_epoch'))
    promotion_readiness = _mapping(payload.get('promotion_readiness'))
    tao_convergence = _mapping(payload.get('tao_convergence'))
    next_action = _mapping(payload.get('next_action'))
    governance = _mapping(readiness.get('governance'))
    capability = _mapping(readiness.get('capability'))
    iteration_preflight = _mapping(promotion_readiness.get('iteration_preflight'))
    local_setup = _mapping(promotion_readiness.get('local_setup'))
    return (
        'schema: {}'.format(
            payload.get('schema_version') or AUTONOMY_EXECUTION_CAPSULE_SCHEMA_VERSION
        ),
        'scope: {}'.format(payload.get('scope') or 'agentic-global-execution-capsule'),
        'coordination: {} reason={}'.format(
            coordination.get('attention_state') or 'clear',
            coordination.get('attention_reason') or '-',
        ),
        'governance_slice: {} status={}'.format(
            governance.get('slice_id') or '-',
            governance.get('implementation_status') or '-',
        ),
        'capability_slice: {} status={}'.format(
            capability.get('slice_id') or '-',
            capability.get('implementation_status') or '-',
        ),
        'design_prep: actionable={} visible_slices={} ready_for_deletion={}'.format(
            design_prep.get('current_lts_actionable_count') or 0,
            design_prep.get('visible_slice_count') or 0,
            str(bool(design_prep.get('ready_for_deletion'))).lower(),
        ),
        'design_prep_terminal: current_lts_closed={} deferred_post_lts={}'.format(
            str(bool(design_prep.get('current_lts_terminal'))).lower(),
            design_prep.get('deferred_post_lts_count') or 0,
        ),
        'design_prep_deferred_packs: packs={} entries={} next={}'.format(
            deferred_packs.get('pack_count') or 0,
            deferred_packs.get('entry_count') or 0,
            deferred_packs.get('recommended_pack_id') or '-',
        ),
        'python312_epoch: state={} root_default={} package_below_target={} blockers={}'.format(
            python312_epoch.get('state') or 'unknown',
            python312_epoch.get('root_default') or '-',
            python312_epoch.get('packages_below_target_count') or 0,
            python312_epoch.get('blocking_gate_count') or 0,
        ),
        'promotion_readiness: effective={} payload={} proof={} unresolved={}'.format(
            promotion_readiness.get('effective_state') or 'blocked',
            promotion_readiness.get('status') or 'blocked',
            _mapping(promotion_readiness.get('latest_proof')).get('status') or 'missing',
            iteration_preflight.get('unresolved_blocking_gate_count') or 0,
        ),
        'iteration_setup: status={} blocking={} advisory={} repairs={}'.format(
            local_setup.get('status') or 'unknown',
            local_setup.get('blocking_issue_count') or 0,
            local_setup.get('advisory_issue_count') or 0,
            len(_sequence(local_setup.get('repair_commands'))),
        ),
        'iteration_preflight: state={} status={} strict_push_ready={} host_env={} issues={}'.format(
            iteration_preflight.get('readiness_state') or 'blocked',
            iteration_preflight.get('status') or 'blocked',
            str(bool(iteration_preflight.get('strict_push_ready'))).lower(),
            str(bool(iteration_preflight.get('host_env_ready'))).lower(),
            iteration_preflight.get('host_env_issue_count') or 0,
        ),
        'promotion_effective: ready={} blockers={}'.format(
            str(bool(promotion_readiness.get('effective_promotion_ready'))).lower(),
            promotion_readiness.get('effective_blocking_gate_count') or 0,
        ),
        tao_convergence_summary_line(tao_convergence),
        'design_prep_batch: {}'.format(
            _mapping(design_prep.get('active_absorption_batch')).get('slice_id') or '-'
        ),
        'next_action: {}'.format(next_action.get('summary') or '-'),
        'autocontinue: {}'.format(str(bool(next_action.get('autocontinue_allowed'))).lower()),
        'deep_refs: coordination readiness capability design-prep python312 promotion-readiness',
    )


def main(
    args: Sequence[str] | None = None,
    *,
    command_name: str = _DEFAULT_COMMAND_NAME,
) -> int:
    """Run the global execution capsule command."""
    namespace = _parser(command_name).parse_args(list(args or ()))
    payload = build_autonomy_execution_capsule(
        readiness_slice=namespace.readiness_slice,
        max_design_prep_slices=namespace.max_design_prep_slices,
        max_worktrees=namespace.max_worktrees,
    )
    if namespace.output == 'json':
        sys.stdout.write(json.dumps(payload, indent=2, sort_keys=True))
        sys.stdout.write('\n')
    else:
        sys.stdout.write('\n'.join(autonomy_execution_capsule_summary_lines(payload)))
        sys.stdout.write('\n')
    return 0


# ============================================================================
# Private Helpers
# ============================================================================


def _parser(command_name: str) -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog=command_name,
        description='Emit a bounded global execution capsule for agentic continuation.',
    )
    parser.add_argument(
        '--readiness-slice',
        default='',
        help='Preferred transition-readiness slice id for the governance rail.',
    )
    parser.add_argument(
        '--max-design-prep-slices',
        type=int,
        default=_DEFAULT_MAX_DESIGN_PREP_SLICES,
        help='Maximum design-prep slice rows to include.',
    )
    parser.add_argument(
        '--max-worktrees',
        type=int,
        default=_DEFAULT_MAX_WORKTREES,
        help='Maximum coordination worktree rows to include.',
    )
    parser.add_argument(
        '--output',
        default='summary',
        choices=('summary', 'json'),
        help='Output format.',
    )
    return parser


def _coordination_ref(payload: Mapping[str, object]) -> Mapping[str, object]:
    attention = _mapping(payload.get('attention'))
    current = _mapping(payload.get('current'))
    worktrees = _mapping(payload.get('worktrees'))
    openspec = _mapping(payload.get('openspec'))
    longrun = _mapping(payload.get('longrun'))
    storage = _mapping(payload.get('storage'))
    bounded_history = _mapping(payload.get('bounded_history'))
    worktree_rows = _sequence(worktrees.get('rows'))
    return {
        'status_schema': payload.get('schema_version') or '',
        'branch': current.get('branch') or '',
        'head': current.get('head') or '',
        'dirty': bool(current.get('dirty')),
        'worktree_count': worktrees.get('count') or 0,
        'visible_worktree_count': worktrees.get('visible_count') or 0,
        'omitted_worktree_count': worktrees.get('omitted_count') or 0,
        'dirty_worktree_count': _dirty_worktree_count(worktree_rows),
        'active_openspec_change_count': openspec.get('active_change_count') or 0,
        'longrun_status': longrun.get('status') or 'missing',
        'longrun_active_phase_id': longrun.get('active_phase_id') or '',
        'storage_preservation_size_bytes': storage.get('preservation_size_bytes') or 0,
        'storage_var_size_bytes': storage.get('var_size_bytes') or 0,
        'storage_sibling_residue_count': storage.get('sibling_residue_count') or 0,
        'bounded_history_status': bounded_history.get('status') or '',
        'bounded_history_archive_refs': list(_sequence(bounded_history.get('archive_refs'))),
        'attention_state': attention.get('state') or 'clear',
        'attention_reason': attention.get('reason') or '',
        'attention_next_action': attention.get('next_action') or '',
    }


def _readiness_ref(payload: Mapping[str, object]) -> Mapping[str, object]:
    selected = _mapping(payload.get('selected_slice'))
    current_state = _mapping(payload.get('current_state'))
    next_action = _mapping(payload.get('next_action'))
    return {
        'schema_version': payload.get('schema_version') or '',
        'status': payload.get('status') or 'unknown',
        'slice_id': selected.get('slice_id') or '',
        'rail': selected.get('rail') or '',
        'summary': selected.get('summary') or '',
        'implementation_status': selected.get('implementation_status') or '',
        'requires': list(_sequence(selected.get('requires'))),
        'promotes': list(_sequence(selected.get('promotes'))),
        'evidence_refs': list(_sequence(selected.get('evidence_refs'))),
        'blocker_refs': list(_sequence(selected.get('blocker_refs'))),
        'pack_count': current_state.get('pack_count') or 0,
        'mutation_supported': bool(current_state.get('mutation_supported')),
        'provider_execution_supported': bool(current_state.get('provider_execution_supported')),
        'next_action': next_action.get('summary') or '',
    }


def _design_prep_ref(payload: Mapping[str, object]) -> Mapping[str, object]:
    slices = [_slice_ref(row) for row in _sequence(payload.get('slices'))]
    active_batch = _active_absorption_batch(
        slices=slices,
        recommended_slice_ids=_sequence(payload.get('recommended_slice_ids')),
    )
    return {
        'schema_version': payload.get('schema_version') or '',
        'design_prep_branch': payload.get('design_prep_branch') or '',
        'terminal_accounted_entry_count': payload.get('terminal_accounted_entry_count') or 0,
        'entry_count': payload.get('entry_count') or 0,
        'slice_count': payload.get('slice_count') or 0,
        'visible_slice_count': payload.get('visible_slice_count') or 0,
        'omitted_slice_count': payload.get('omitted_slice_count') or 0,
        'disposition_counts': dict(_mapping(payload.get('disposition_counts'))),
        'deferred_post_lts_count': _deferred_post_lts_count(payload),
        'current_lts_actionable_count': payload.get('current_lts_actionable_count') or 0,
        'current_lts_terminal': _current_lts_terminal(payload),
        'recommended_slice_ids': list(_sequence(payload.get('recommended_slice_ids'))),
        'visible_slices': slices,
        'active_absorption_batch': active_batch,
        'ready_for_deletion': False,
        'policy': dict(_mapping(payload.get('policy'))),
    }


def _slice_ref(value: object) -> Mapping[str, object]:
    row = _mapping(value)
    return {
        'slice_id': row.get('slice_id') or '',
        'disposition': row.get('disposition') or '',
        'top_level': row.get('top_level') or '',
        'requires_openspec': bool(row.get('requires_openspec')),
        'count': row.get('count') or 0,
        'action': row.get('action') or '',
        'current_lts_actionable': bool(row.get('current_lts_actionable')),
        'path_preview': list(_sequence(row.get('path_preview'))),
        'omitted_path_count': row.get('omitted_path_count') or 0,
        'absorption_batch': dict(_mapping(row.get('absorption_batch'))),
    }


def _python312_epoch_ref(payload: Mapping[str, object]) -> Mapping[str, object]:
    target = _mapping(payload.get('target_epoch'))
    root_policy = _mapping(payload.get('root_python_policy'))
    floors = _mapping(payload.get('package_python_floors'))
    design_prep = _mapping(payload.get('design_prep'))
    blockers = _sequence(payload.get('activation_blockers'))
    return {
        'schema_version': payload.get('schema_version') or '',
        'state': target.get('status') or 'unknown',
        'target_epoch': target.get('id') or 'python-312',
        'minimum_python': target.get('minimum_python') or '3.12',
        'current_lts_floor': target.get('current_lts_floor') or 'python-312',
        'root_default': root_policy.get('default') or '',
        'root_minimum_python': root_policy.get('min') or '',
        'packages_below_target_count': floors.get('packages_below_target_count') or 0,
        'packages_at_target_count': floors.get('packages_at_target_count') or 0,
        'deferred_post_lts_count': design_prep.get('deferred_post_lts_count') or 0,
        'deferred_pack_count': design_prep.get('deferred_pack_count') or 0,
        'recommended_pack_id': design_prep.get('recommended_pack_id') or '',
        'recommended_transition_candidate_id': (
            design_prep.get('recommended_transition_candidate_id') or ''
        ),
        'recommended_task_branch': design_prep.get('recommended_task_branch') or '',
        'recommended_prerequisite_refs': list(
            _sequence(design_prep.get('recommended_prerequisite_refs'))
        ),
        'recommended_evidence_refs': list(_sequence(design_prep.get('recommended_evidence_refs'))),
        'blocking_gate_count': len(blockers),
        'blocking_gates': [str(_mapping(row).get('gate') or '') for row in blockers],
        'next_action': _mapping(payload.get('next_action')),
        'validation_commands': list(_sequence(payload.get('validation_commands'))),
    }


def _promotion_readiness_ref(
    payload: Mapping[str, object],
    *,
    latest_proof: Mapping[str, object],
) -> Mapping[str, object]:
    host_env = _host_env_ref(_mapping(payload.get('host_env')))
    local_setup = _local_setup_ref(_mapping(payload.get('local_setup')))
    iteration_preflight = _iteration_preflight_ref(
        payload,
        latest_proof=latest_proof,
        host_env=host_env,
        local_setup=local_setup,
    )
    effective_blocking_gates = list(_sequence(iteration_preflight.get('unresolved_blocking_gates')))
    effective_promotion_ready = bool(iteration_preflight.get('strict_push_ready'))
    return {
        'schema_version': payload.get('schema_version') or '',
        'status': payload.get('status') or 'blocked',
        'stage': payload.get('stage') or 'publication',
        'promotion_ready': bool(payload.get('promotion_ready')),
        'effective_promotion_ready': effective_promotion_ready,
        'effective_state': iteration_preflight.get('readiness_state') or 'blocked',
        'blocking_gate_count': len(_sequence(payload.get('blocking_gates'))),
        'blocking_gates': list(_sequence(payload.get('blocking_gates'))),
        'effective_blocking_gate_count': len(effective_blocking_gates),
        'effective_blocking_gates': effective_blocking_gates,
        'required_actions': list(_sequence(payload.get('required_actions'))),
        'artifact_graph_entry_count': len(_sequence(payload.get('artifact_graph'))),
        'evidence_refs': list(_sequence(payload.get('evidence_refs'))),
        'host_env': host_env,
        'failure_summary': dict(_mapping(payload.get('failure_summary'))),
        'local_artifact_sinks': dict(_mapping(payload.get('local_artifact_sinks'))),
        'local_setup': local_setup,
        'latest_proof': dict(latest_proof),
        'iteration_preflight': iteration_preflight,
        'policy': dict(_mapping(payload.get('policy'))),
    }


def _iteration_preflight_ref(
    payload: Mapping[str, object],
    *,
    latest_proof: Mapping[str, object],
    host_env: Mapping[str, object],
    local_setup: Mapping[str, object],
) -> Mapping[str, object]:
    blockers = [str(row) for row in _sequence(payload.get('blocking_gates')) if str(row)]
    unresolved_blockers = [
        blocker for blocker in blockers if blocker != 'strict-readiness-checks-not-run'
    ]
    fresh_proof_ready = bool(
        latest_proof.get('status') == 'passed'
        and latest_proof.get('fresh')
        and latest_proof.get('promotion_ready')
    )
    payload_ready = bool(payload.get('promotion_ready'))
    strict_push_ready = bool(payload_ready or (fresh_proof_ready and not unresolved_blockers))
    if strict_push_ready and fresh_proof_ready and not payload_ready:
        status = 'ready-with-fresh-proof'
    elif strict_push_ready:
        status = 'ready'
    else:
        status = 'blocked'
    readiness_state = _effective_readiness_state(
        payload_ready=payload_ready,
        strict_push_ready=strict_push_ready,
        latest_proof=latest_proof,
        unresolved_blockers=unresolved_blockers,
        blockers=blockers,
    )
    evidence_refs = (
        _sequence(latest_proof.get('evidence_refs'))
        if fresh_proof_ready
        else _sequence(payload.get('evidence_refs'))
    )
    return {
        'status': status,
        'readiness_state': readiness_state,
        'strict_push_ready': strict_push_ready,
        'fresh_proof_ready': fresh_proof_ready,
        'proof_status': latest_proof.get('status') or 'missing',
        'proof_reason': latest_proof.get('reason') or '',
        'host_env_ready': bool(host_env.get('ready')),
        'host_env_issue_count': host_env.get('issue_count') or 0,
        'unresolved_blocking_gate_count': len(unresolved_blockers),
        'unresolved_blocking_gates': unresolved_blockers,
        'local_setup_status': local_setup.get('status') or 'unknown',
        'local_setup_advisory_count': local_setup.get('advisory_issue_count') or 0,
        'local_setup_repair_commands': list(_sequence(local_setup.get('repair_commands')))[:4],
        'next_action': _iteration_preflight_next_action(
            strict_push_ready=strict_push_ready,
            required_actions=_sequence(payload.get('required_actions')),
        ),
        'evidence_refs': [str(row) for row in evidence_refs],
        'policy': {
            'derived_from_promotion_readiness': True,
            'executes_proofs': False,
            'writes_artifacts': False,
            'mutates_branches': False,
            'mutates_openspec': False,
            'treats_stale_proof_as_ready': False,
        },
    }


def _effective_readiness_state(
    *,
    payload_ready: bool,
    strict_push_ready: bool,
    latest_proof: Mapping[str, object],
    unresolved_blockers: Sequence[str],
    blockers: Sequence[str],
) -> str:
    if strict_push_ready:
        return 'fresh-ready'
    if bool(latest_proof.get('fresh')):
        return 'fresh-blocked'
    proof_status = str(latest_proof.get('status') or 'missing').strip()
    if proof_status not in ('', 'missing'):
        return 'stale-proof'
    if not payload_ready and blockers == ['strict-readiness-checks-not-run']:
        return 'not-run'
    if unresolved_blockers:
        return 'blocked'
    return 'not-run'


def _iteration_preflight_next_action(
    *,
    strict_push_ready: bool,
    required_actions: Sequence[object],
) -> str:
    if strict_push_ready:
        return "DI_EFFECT_HOOKS='push=strict/branch' git push origin dev"
    for action in required_actions:
        action_text = str(action or '').strip()
        if (
            action_text
            and action_text != 'di-effect repo autonomy promotion-readiness --run-checks --strict'
        ):
            return action_text
    return 'di-effect repo autonomy promotion-readiness --run-checks --record-proof --strict'


def _host_env_ref(payload: Mapping[str, object]) -> Mapping[str, object]:
    issues = [str(row) for row in _sequence(payload.get('issues')) if str(row)]
    ready = bool(payload.get('ready'))
    return {
        'ready': ready,
        'command_ready': bool(payload.get('command_ready')),
        'requirements_synced': bool(payload.get('requirements_synced')),
        'doctor_exit_code': payload.get('doctor_exit_code'),
        'issue_count': len(issues),
        'non_blocking_issues': issues[:3] if ready else [],
        'blocking_issues': [] if ready else issues[:3],
    }


def _local_setup_ref(payload: Mapping[str, object]) -> Mapping[str, object]:
    return {
        'status': payload.get('status') or 'unknown',
        'blocking_issue_count': payload.get('blocking_issue_count') or 0,
        'advisory_issue_count': payload.get('advisory_issue_count') or 0,
        'repair_commands': list(_sequence(payload.get('repair_commands')))[:6],
        'surfaces': [
            {
                'surface_id': _mapping(row).get('surface_id') or '',
                'status': _mapping(row).get('status') or '',
                'blocking': bool(_mapping(row).get('blocking')),
                'advisory': bool(_mapping(row).get('advisory')),
                'issue_count': _mapping(row).get('issue_count') or 0,
            }
            for row in _sequence(payload.get('surfaces'))[:6]
        ],
    }


def _active_absorption_batch(
    *,
    slices: Sequence[Mapping[str, object]],
    recommended_slice_ids: Sequence[object],
) -> Mapping[str, object]:
    recommended = tuple(str(item or '') for item in recommended_slice_ids if str(item or ''))
    for slice_id in recommended:
        for row in slices:
            if row.get('slice_id') == slice_id:
                return dict(_mapping(row.get('absorption_batch')))
    for row in slices:
        if bool(row.get('current_lts_actionable')):
            return dict(_mapping(row.get('absorption_batch')))
    return {}


def _next_action(
    *,
    coordination: Mapping[str, object],
    governance_readiness: Mapping[str, object],
    capability_readiness: Mapping[str, object],
    design_prep_queue: Mapping[str, object],
    design_prep_deferred_packs: Mapping[str, object],
) -> Mapping[str, object]:
    coordination_ref = _coordination_ref(coordination)
    if coordination_ref.get('attention_state') == 'attention-required':
        return {
            'kind': 'resolve-coordination-preflight',
            'summary': coordination_ref.get('attention_next_action') or 'resolve coordination',
            'authority': 'coordination-status',
            'autocontinue_allowed': False,
            'requires_human': True,
            'selected_slice_id': '',
        }
    governance_ref = _readiness_ref(governance_readiness)
    if (
        governance_ref.get('status') == 'ready'
        and governance_ref.get('slice_id')
        and not _readiness_slice_landed(governance_ref)
    ):
        return {
            'kind': 'implement-governance-readiness-slice',
            'summary': governance_ref.get('next_action')
            or governance_ref.get('summary')
            or 'implement governance readiness slice',
            'authority': 'transition-readiness',
            'autocontinue_allowed': True,
            'requires_human': False,
            'selected_slice_id': governance_ref.get('slice_id') or '',
        }
    capability_ref = _readiness_ref(capability_readiness)
    if (
        capability_ref.get('status') == 'ready'
        and capability_ref.get('slice_id')
        and not _readiness_slice_landed(capability_ref)
    ):
        return {
            'kind': 'implement-capability-readiness-slice',
            'summary': capability_ref.get('next_action')
            or capability_ref.get('summary')
            or 'implement capability readiness slice',
            'authority': 'transition-readiness',
            'autocontinue_allowed': True,
            'requires_human': False,
            'selected_slice_id': capability_ref.get('slice_id') or '',
        }
    if _int_token(design_prep_queue.get('current_lts_actionable_count')) > 0:
        recommended = _sequence(design_prep_queue.get('recommended_slice_ids'))
        active_batch = _mapping(_design_prep_ref(design_prep_queue).get('active_absorption_batch'))
        return {
            'kind': 'open-design-prep-slice',
            'summary': 'open bounded design-prep slice {} (entries={})'.format(
                recommended[0] if recommended else 'from queue',
                active_batch.get('entry_count') or 0,
            ),
            'authority': 'design-prep-terminal-slices',
            'autocontinue_allowed': True,
            'requires_human': False,
            'selected_slice_id': recommended[0] if recommended else '',
            'absorption_batch': active_batch,
        }
    design_prep_ref = _design_prep_ref(design_prep_queue)
    if bool(design_prep_ref.get('current_lts_terminal')):
        deferred_count = _int_token(design_prep_ref.get('deferred_post_lts_count'))
        deferred_ref = build_deferred_pack_capsule_ref(design_prep_deferred_packs)
        recommended_pack = _mapping(deferred_ref.get('recommended_pack'))
        selected_pack_id = str(recommended_pack.get('pack_id') or '').strip()
        transition_candidate_id = str(recommended_pack.get('transition_candidate_id') or '').strip()
        suggested_task_branch = str(recommended_pack.get('suggested_task_branch') or '').strip()
        if deferred_count == 0 and not selected_pack_id:
            return {
                'kind': 'switch-python312-epoch',
                'summary': (
                    'current-LTS design-prep queue closed with no deferred post-LTS entries; '
                    'run the governed Python 3.12 epoch switch'
                ),
                'authority': 'python312-epoch-readiness',
                'autocontinue_allowed': True,
                'requires_human': False,
                'selected_slice_id': '',
                'selected_pack_id': '',
                'transition_candidate_id': '',
                'suggested_task_branch': '',
                'prerequisite_refs': [],
                'evidence_refs': [],
                'deferred_post_lts_count': 0,
            }
        return {
            'kind': 'open-python312-epoch-transition',
            'summary': (
                'current-LTS design-prep queue closed; open Python 3.12 epoch transition '
                'pack {} for {} deferred post-LTS entries'.format(
                    selected_pack_id or 'from deferred ledger',
                    deferred_count,
                )
            ),
            'authority': 'python312-epoch-readiness',
            'autocontinue_allowed': True,
            'requires_human': False,
            'selected_slice_id': '',
            'selected_pack_id': selected_pack_id,
            'transition_candidate_id': transition_candidate_id,
            'suggested_task_branch': suggested_task_branch,
            'prerequisite_refs': list(_sequence(recommended_pack.get('prerequisite_refs'))),
            'evidence_refs': list(_sequence(recommended_pack.get('evidence_refs'))),
            'deferred_post_lts_count': deferred_count,
        }
    return {
        'kind': 'inspect-global-state',
        'summary': 'inspect coordination, readiness, and design-prep queue',
        'authority': 'execution-capsule',
        'autocontinue_allowed': False,
        'requires_human': True,
        'selected_slice_id': '',
    }


def _validation_commands() -> tuple[str, ...]:
    return (
        './di-effect repo autonomy execution-capsule --output summary',
        './di-effect repo autonomy execution-capsule --output json',
        './di-effect repo epoch python312-readiness --output summary',
        './di-effect repo autonomy promotion-readiness --run-checks --record-proof --strict',
        './di-effect test run --fast tests/unit/di_effect_tooling/repo/autonomy/test_execution_capsule.py',
        './di-effect test run --fast tests/unit/di_effect_governance/test_python312_epoch.py',
        './di-effect test run --fast tests/unit/di_effect_tooling/repo/autonomy/test_tao_convergence.py',
    )


def _readiness_slice_landed(readiness_ref: Mapping[str, object]) -> bool:
    status = str(readiness_ref.get('implementation_status') or '').strip()
    return status.startswith('landed-current-lts')


def _current_lts_terminal(payload: Mapping[str, object]) -> bool:
    if 'current_lts_terminal' in payload:
        return bool(payload.get('current_lts_terminal'))
    if _int_token(payload.get('current_lts_actionable_count')) > 0:
        return False
    if _int_token(payload.get('entry_count')) == 0 and str(payload.get('design_prep_root') or ''):
        return True
    disposition_counts = _mapping(payload.get('disposition_counts'))
    if not disposition_counts:
        return False
    non_deferred = [
        key
        for key, value in disposition_counts.items()
        if str(key) != 'deferred_post_lts' and _int_token(value) > 0
    ]
    return not non_deferred


def _deferred_post_lts_count(payload: Mapping[str, object]) -> int:
    return _int_token(_mapping(payload.get('disposition_counts')).get('deferred_post_lts'))


def _dirty_worktree_count(rows: Sequence[object]) -> int:
    return len([row for row in rows if bool(_mapping(row).get('dirty'))])


def _mapping(value: object) -> Mapping[str, object]:
    if isinstance(value, Mapping):
        return cast(Mapping[str, object], value)
    return {}


def _sequence(value: object) -> Sequence[object]:
    if isinstance(value, (list, tuple)):
        return value
    return ()


def _int_token(value: object) -> int:
    if isinstance(value, int):
        return value
    if isinstance(value, float):
        return int(value)
    if isinstance(value, str):
        try:
            return int(value)
        except ValueError:
            return 0
    return 0
