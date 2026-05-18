"""Autonomy long-run checkpoint CLI.

Responsibility: materialize compact long-run checkpoint/event artifacts and read-only resume cards.
Usage: ``di-effect repo autonomy longrun --goal "finish current task"``.
Boundary: checkpoint/event writes only; no subprocess, provider, proof, mutation, or rollback
execution.
"""

# ============================================================================
# Imports
# ============================================================================

import argparse
import json
import sys
from pathlib import Path
from typing import Mapping
from typing import Optional
from typing import Sequence

from di_effect_stdlib.config.loaders.formats.json.load import load_json_mapping
from di_effect_stdlib.config.loaders.formats.json.write import write_json_document
from di_effect_stdlib.config.loaders.formats.jsonl.append import append_jsonl_mapping
from di_effect_tooling.repo.autonomy.artifacts.longrun import AUTONOMY_LONGRUN_EVENTS_JSONL
from di_effect_tooling.repo.autonomy.artifacts.longrun import (
    AUTONOMY_LONGRUN_LATEST_CHECKPOINT_JSON,
)
from di_effect_tooling.repo.autonomy.longrun.checkpoint import build_longrun_checkpoint
from di_effect_tooling.repo.autonomy.longrun.checkpoint import build_longrun_event
from di_effect_tooling.repo.autonomy.longrun.checkpoint import longrun_checkpoint_summary_lines
from di_effect_tooling.repo.autonomy.longrun.views import longrun_capsule_summary_lines
from di_effect_tooling.repo.autonomy.longrun.views import longrun_context_capsule
from di_effect_tooling.repo.autonomy.longrun.views import longrun_next_action_card
from di_effect_tooling.repo.autonomy.longrun.views import longrun_next_action_summary_lines
from di_effect_tooling.repo.autonomy.longrun.views import longrun_status_payload
from di_effect_tooling.repo.autonomy.longrun.views import longrun_status_summary_lines
from di_effect_tooling.repo.runtime.command_plane_registry.execution.commands import (
    build_command_plane_tool_text,
)
from di_effect_tooling.repo.runtime.paths.root import repo_root

# ============================================================================
# Types and Constants
# ============================================================================

_DEFAULT_COMMAND_NAME = build_command_plane_tool_text('repo.autonomy.longrun')

# ============================================================================
# Public API
# ============================================================================


def main(
    args: Optional[Sequence[str]] = None,
    *,
    command_name: str = _DEFAULT_COMMAND_NAME,
) -> int:
    """Run the autonomy long-run checkpoint command."""
    namespace = _parser(command_name).parse_args(list(args or ()))
    root = repo_root()
    if namespace.resume_from:
        checkpoint_path = _repo_path(root, namespace.resume_from)
        try:
            payload = _load_checkpoint(checkpoint_path)
        except (OSError, TypeError, ValueError) as exc:
            _emit_error('longrun resume invalid', exc)
            return 2
        _emit_payload(
            payload,
            output=namespace.output,
            checkpoint_path=checkpoint_path,
            view=_view_from_namespace(namespace),
        )
        return 0
    payload = build_longrun_checkpoint(
        goal=namespace.goal,
        profile=namespace.profile,
        role=namespace.role,
        owner_surface=namespace.owner_surface,
        phase_specs=tuple(namespace.phase or ()),
        completed_phase_ids=tuple(namespace.complete_phase or ()),
        active_phase_id=namespace.active_phase,
        evidence_refs=tuple(namespace.evidence_ref or ()),
        workcell_refs=tuple(namespace.workcell_ref or ()),
        required_evidence_refs=tuple(namespace.required_evidence_ref or ()),
        touched_paths=tuple(namespace.touched_path or ()),
        allowed_paths=tuple(namespace.allowed_path or ()),
        validation_commands=tuple(namespace.validation_command or ()),
        proof_commands=tuple(namespace.proof_command or ()),
        closeout_commands=tuple(namespace.closeout_command or ()),
        blockers=tuple(namespace.blocker or ()),
        assumptions=tuple(namespace.assumption or ()),
        rollback_notes=tuple(namespace.rollback_note or ()),
        branch_ref=namespace.branch_ref,
        commit_ref=namespace.commit_ref,
        worktree_ref=namespace.worktree_ref,
        next_action=namespace.next_action,
        allow_autocontinue=not bool(namespace.no_autocontinue),
    )
    checkpoint_path = _repo_path(root, namespace.report_path)
    events_path = _repo_path(root, namespace.events_log_path)
    _write_checkpoint(checkpoint_path, payload)
    _append_event(events_path, payload)
    _emit_payload(
        payload,
        output=namespace.output,
        checkpoint_path=checkpoint_path,
        events_path=events_path,
        view=_view_from_namespace(namespace),
    )
    return 0


# ============================================================================
# Private Helpers
# ============================================================================


def _parser(command_name: str) -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog=command_name,
        description='Materialize a bounded long-run checkpoint for agentic execution.',
    )
    parser.add_argument('--goal', default='', help='Current long-run goal.')
    parser.add_argument(
        '--profile',
        default='pycharm-ai-chat',
        help='Agentic execution profile token.',
    )
    parser.add_argument('--role', default='', help='Current agent role token.')
    parser.add_argument('--owner-surface', default='', help='Current owner surface.')
    parser.add_argument(
        '--phase',
        action='append',
        default=[],
        help='Phase row as id:title[:status[:next action]]. May be repeated.',
    )
    parser.add_argument(
        '--complete-phase',
        action='append',
        default=[],
        help='Mark one phase id completed before selecting the active phase.',
    )
    parser.add_argument('--active-phase', default='', help='Explicit active phase id.')
    parser.add_argument(
        '--evidence-ref',
        action='append',
        default=[],
        help='Evidence or proof artifact reference. May be repeated.',
    )
    parser.add_argument(
        '--workcell-ref',
        action='append',
        default=[],
        help='Transition workcell artifact reference. May be repeated.',
    )
    parser.add_argument(
        '--required-evidence-ref',
        action='append',
        default=[],
        help='Evidence ref required before safe continuation. May be repeated.',
    )
    parser.add_argument(
        '--touched-path',
        action='append',
        default=[],
        help='Changed path touched by this long-running batch. May be repeated.',
    )
    parser.add_argument(
        '--allowed-path',
        action='append',
        default=[],
        help='Path boundary allowed for the next action. May be repeated.',
    )
    parser.add_argument(
        '--validation-command',
        action='append',
        default=[],
        help='Validation command for the current batch. May be repeated.',
    )
    parser.add_argument(
        '--proof-command',
        action='append',
        default=[],
        help='Proof command tied to the current role or phase. May be repeated.',
    )
    parser.add_argument(
        '--closeout-command',
        action='append',
        default=[],
        help='Closeout command to run before task closure. May be repeated.',
    )
    parser.add_argument(
        '--blocker',
        action='append',
        default=[],
        help='Current blocker that prevents automatic continuation. May be repeated.',
    )
    parser.add_argument(
        '--assumption',
        action='append',
        default=[],
        help='Bounded assumption made by the agent. May be repeated.',
    )
    parser.add_argument(
        '--rollback-note',
        action='append',
        default=[],
        help='Rollback or recovery note. May be repeated.',
    )
    parser.add_argument('--branch-ref', default='', help='Current branch ref.')
    parser.add_argument('--commit-ref', default='', help='Current commit ref.')
    parser.add_argument('--worktree-ref', default='', help='Current worktree path or ref.')
    parser.add_argument('--next-action', default='', help='Explicit next action summary.')
    parser.add_argument(
        '--resume-from',
        default='',
        help='Read one checkpoint JSON and emit resume context without writing artifacts.',
    )
    parser.add_argument(
        '--no-autocontinue',
        action='store_true',
        help='Record that the next action should not auto-continue.',
    )
    parser.add_argument(
        '--status',
        action='store_true',
        help='Emit the bounded status view instead of the full checkpoint view.',
    )
    parser.add_argument(
        '--next',
        action='store_true',
        help='Emit the bounded next-action card instead of the full checkpoint view.',
    )
    parser.add_argument(
        '--capsule',
        action='store_true',
        help='Emit the bounded agent context capsule instead of the full checkpoint view.',
    )
    parser.add_argument(
        '--report-path',
        default=AUTONOMY_LONGRUN_LATEST_CHECKPOINT_JSON,
        help='Latest checkpoint JSON path.',
    )
    parser.add_argument(
        '--events-log-path',
        default=AUTONOMY_LONGRUN_EVENTS_JSONL,
        help='Checkpoint event JSONL path.',
    )
    parser.add_argument(
        '--output',
        default='summary',
        choices=('summary', 'json'),
        help='Output format.',
    )
    return parser


def _load_checkpoint(path: Path) -> Mapping[str, object]:
    return load_json_mapping(path, encoding='utf-8')


def _emit_payload(
    payload: Mapping[str, object],
    *,
    output: str,
    checkpoint_path: Path,
    events_path: Optional[Path] = None,
    view: str = 'checkpoint',
) -> None:
    selected_payload = _selected_payload(payload, view)
    if output == 'json':
        sys.stdout.write(json.dumps(selected_payload, indent=2, sort_keys=True))
        sys.stdout.write('\n')
        return
    for line in _summary_lines(payload, view):
        sys.stdout.write(line)
        sys.stdout.write('\n')
    sys.stdout.write(f'checkpoint: {checkpoint_path}\n')
    if events_path is not None:
        sys.stdout.write(f'events: {events_path}\n')


def _view_from_namespace(namespace: argparse.Namespace) -> str:
    if namespace.capsule:
        return 'capsule'
    if namespace.next:
        return 'next'
    if namespace.status:
        return 'status'
    return 'checkpoint'


def _selected_payload(payload: Mapping[str, object], view: str) -> Mapping[str, object]:
    if view == 'capsule':
        return longrun_context_capsule(payload)
    if view == 'next':
        return longrun_next_action_card(payload)
    if view == 'status':
        return longrun_status_payload(payload)
    return payload


def _summary_lines(payload: Mapping[str, object], view: str) -> Sequence[str]:
    if view == 'capsule':
        return longrun_capsule_summary_lines(payload)
    if view == 'next':
        return longrun_next_action_summary_lines(payload)
    if view == 'status':
        return longrun_status_summary_lines(payload)
    return longrun_checkpoint_summary_lines(payload)


def _repo_path(root: Path, value: str) -> Path:
    path = Path(str(value or ''))
    return path if path.is_absolute() else root / path


def _write_checkpoint(path: Path, payload: Mapping[str, object]) -> None:
    write_json_document(
        path,
        payload,
        ensure_ascii=True,
        indent=2,
        sort_keys=True,
        ensure_parent=True,
    )


def _emit_error(reason: str, exc: BaseException) -> None:
    sys.stderr.write(
        json.dumps(
            {'status': 'failed', 'reason': reason, 'error': str(exc)},
            indent=2,
            sort_keys=True,
        )
    )
    sys.stderr.write('\n')


def _append_event(path: Path, payload: Mapping[str, object]) -> None:
    append_jsonl_mapping(
        path,
        build_longrun_event(payload),
        ensure_ascii=True,
        sort_keys=True,
        ensure_parent=True,
    )
