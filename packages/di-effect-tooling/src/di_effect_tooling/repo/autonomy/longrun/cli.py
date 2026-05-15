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
from di_effect_tooling.repo.runtime.paths.root import repo_root

# ============================================================================
# Types and Constants
# ============================================================================

_DEFAULT_COMMAND_NAME = 'di-effect repo autonomy longrun'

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
        _emit_payload(payload, output=namespace.output, checkpoint_path=checkpoint_path)
        return 0
    payload = build_longrun_checkpoint(
        goal=namespace.goal,
        profile=namespace.profile,
        phase_specs=tuple(namespace.phase or ()),
        completed_phase_ids=tuple(namespace.complete_phase or ()),
        active_phase_id=namespace.active_phase,
        evidence_refs=tuple(namespace.evidence_ref or ()),
        workcell_refs=tuple(namespace.workcell_ref or ()),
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
) -> None:
    if output == 'json':
        sys.stdout.write(json.dumps(payload, indent=2, sort_keys=True))
        sys.stdout.write('\n')
        return
    for line in longrun_checkpoint_summary_lines(payload):
        sys.stdout.write(line)
        sys.stdout.write('\n')
    sys.stdout.write('checkpoint: {}\n'.format(checkpoint_path))
    if events_path is not None:
        sys.stdout.write('events: {}\n'.format(events_path))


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
