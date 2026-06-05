"""Autonomy coordination status projection.

Responsibility: summarize repository coordination facts for long-running agentic batches.
Usage: invoke through ``di-effect repo autonomy coordination-status`` before continuing work.
Boundary: read-only projection over git worktrees, OpenSpec change directories, and long-run
artifacts; no control-plane mutation, branch operation, proof execution, provider execution, or IO
other than reading local files and git status.
"""

# ============================================================================
# Imports
# ============================================================================

import argparse
import json
import sys
from collections.abc import Iterable
from collections.abc import Mapping
from collections.abc import Sequence
from pathlib import Path
from typing import TypeVar
from typing import cast

from di_effect_stdlib.config.loaders.formats.json.load import load_optional_json_mapping
from di_effect_tooling.process.commands.execution.run import run_command
from di_effect_tooling.process.commands.results.access import command_exit_code
from di_effect_tooling.process.commands.results.access import command_stdout
from di_effect_tooling.repo.autonomy.artifacts.longrun import (
    AUTONOMY_LONGRUN_LATEST_CHECKPOINT_JSON,
)
from di_effect_tooling.repo.runtime.command_plane_registry.execution.commands import (
    build_command_plane_tool_text,
)
from di_effect_tooling.repo.runtime.paths.root import repo_root
from di_effect_tooling.repo.runtime.paths.root import resolve_primary_checkout_root
from di_effect_tooling.repo.task_branch.preservation import default_preservation_root
from di_effect_tooling.repo.task_branch.preservation import directory_size_bytes
from di_effect_tooling.repo.task_branch.preservation import inspect_preservation_gc

# ============================================================================
# Types and Constants
# ============================================================================

AUTONOMY_COORDINATION_STATUS_SCHEMA_VERSION = 'di-effect.autonomy-coordination-status.v1'

_DEFAULT_CHANGE_LIMIT = 12
_DEFAULT_PATH_PREVIEW_LIMIT = 8
_GIT_STATUS_PATH_OFFSET = 3
_T = TypeVar('_T')

# ============================================================================
# Definition Support
# ============================================================================

_DEFAULT_COMMAND_NAME = build_command_plane_tool_text('repo.autonomy.coordination-status')
_DEFAULT_WORKTREE_LIMIT = 8

# ============================================================================
# Public API
# ============================================================================


def build_autonomy_coordination_status(
    *,
    root: Path | None = None,
    checkpoint_path: str = AUTONOMY_LONGRUN_LATEST_CHECKPOINT_JSON,
    max_worktrees: int = _DEFAULT_WORKTREE_LIMIT,
) -> Mapping[str, object]:
    """Return one bounded read-only coordination status payload."""
    effective_root = root or repo_root()
    all_worktrees = _worktree_rows(effective_root)
    worktrees = _bounded(
        all_worktrees,
        max(0, int(max_worktrees)),
    )
    active_changes = _active_openspec_changes(effective_root)
    longrun = _longrun_checkpoint_summary(effective_root / checkpoint_path)
    attention = _attention_payload(worktrees, active_changes, longrun)
    return {
        'schema_version': AUTONOMY_COORDINATION_STATUS_SCHEMA_VERSION,
        'scope': 'agentic-coordination-readonly-status',
        'root': effective_root.as_posix(),
        'current': _current_git_payload(effective_root),
        'worktrees': {
            'count': len(all_worktrees),
            'visible_count': len(worktrees),
            'omitted_count': max(0, len(all_worktrees) - len(worktrees)),
            'rows': worktrees,
        },
        'openspec': {
            'active_change_count': len(active_changes),
            'visible_change_ids': active_changes[:_DEFAULT_CHANGE_LIMIT],
            'omitted_change_count': max(0, len(active_changes) - _DEFAULT_CHANGE_LIMIT),
        },
        'longrun': longrun,
        'storage': _storage_health_payload(effective_root, all_worktrees),
        'bounded_history': _bounded_history_payload(
            active_changes=active_changes,
            worktree_count=len(all_worktrees),
        ),
        'attention': attention,
        'policy': {
            'read_only': True,
            'mutates_control_plane': False,
            'mutates_repository': False,
            'executes_proofs': False,
            'executes_providers': False,
            'performs_branch_operations': False,
        },
    }


def autonomy_coordination_status_summary_lines(payload: Mapping[str, object]) -> tuple[str, ...]:
    """Return compact human-readable coordination status lines."""
    current = _mapping(payload.get('current'))
    worktrees = _mapping(payload.get('worktrees'))
    openspec = _mapping(payload.get('openspec'))
    longrun = _mapping(payload.get('longrun'))
    storage = _mapping(payload.get('storage'))
    bounded_history = _mapping(payload.get('bounded_history'))
    attention = _mapping(payload.get('attention'))
    return (
        'schema: {}'.format(
            payload.get('schema_version') or AUTONOMY_COORDINATION_STATUS_SCHEMA_VERSION
        ),
        'scope: {}'.format(payload.get('scope') or 'agentic-coordination-readonly-status'),
        'root: {}'.format(payload.get('root') or '-'),
        'branch: {}'.format(current.get('branch') or '-'),
        'head: {}'.format(current.get('head') or '-'),
        'dirty: {}'.format(str(bool(current.get('dirty'))).lower()),
        'worktrees: {}/{} omitted={}'.format(
            worktrees.get('visible_count') or 0,
            worktrees.get('count') or 0,
            worktrees.get('omitted_count') or 0,
        ),
        'active_openspec_changes: {}'.format(openspec.get('active_change_count') or 0),
        'longrun: status={} active_phase={}'.format(
            longrun.get('status') or 'missing',
            longrun.get('active_phase_id') or '-',
        ),
        'storage: preservation={}MB var={}MB residue_dirs={}'.format(
            _bytes_to_mb(_int_token(storage.get('preservation_size_bytes'))),
            _bytes_to_mb(_int_token(storage.get('var_size_bytes'))),
            storage.get('sibling_residue_count') or 0,
        ),
        'bounded_history: status={} archive_refs={}'.format(
            bounded_history.get('status') or 'bounded',
            len(_sequence(bounded_history.get('archive_refs'))),
        ),
        'attention: {} next_action={}'.format(
            attention.get('state') or 'clear',
            attention.get('next_action') or '-',
        ),
    )


# ============================================================================
# Private Helpers
# ============================================================================


def _parser(command_name: str) -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog=command_name,
        description='Emit a bounded read-only coordination status for agentic continuation.',
    )
    parser.add_argument(
        '--checkpoint-path',
        default=AUTONOMY_LONGRUN_LATEST_CHECKPOINT_JSON,
        help='Long-run checkpoint JSON path relative to the repo root.',
    )
    parser.add_argument(
        '--max-worktrees',
        type=int,
        default=_DEFAULT_WORKTREE_LIMIT,
        help='Maximum worktree rows to include in the bounded payload.',
    )
    parser.add_argument(
        '--output',
        default='summary',
        choices=('summary', 'json'),
        help='Output format.',
    )
    return parser


def _current_git_payload(root: Path) -> Mapping[str, object]:
    status = _status_rows(root)
    return {
        'branch': _first_line(_git_command(root, ('rev-parse', '--abbrev-ref', 'HEAD'))),
        'head': _first_line(_git_command(root, ('rev-parse', '--short', 'HEAD'))),
        'dirty': bool(status),
        'changed_path_count': len(status),
        'changed_path_preview': _bounded(_changed_paths(status), _DEFAULT_PATH_PREVIEW_LIMIT),
    }


def _worktree_rows(root: Path) -> list[Mapping[str, object]]:
    parsed = _parse_worktree_porcelain(_git_command(root, ('worktree', 'list', '--porcelain')))
    if not parsed:
        parsed = [
            {
                'path': root.as_posix(),
                'branch': _first_line(_git_command(root, ('rev-parse', '--abbrev-ref', 'HEAD'))),
                'head': _first_line(_git_command(root, ('rev-parse', '--short', 'HEAD'))),
            }
        ]
    rows = []
    for item in parsed:
        path = Path(str(item.get('path') or ''))
        status = _status_rows(path)
        rows.append(
            {
                'path': path.as_posix(),
                'branch': item.get('branch') or '',
                'head': item.get('head') or '',
                'role': _worktree_role(path, str(item.get('branch') or ''), root),
                'dirty': bool(status),
                'changed_path_count': len(status),
                'changed_path_preview': _bounded(
                    _changed_paths(status),
                    _DEFAULT_PATH_PREVIEW_LIMIT,
                ),
            }
        )
    return rows


def _parse_worktree_porcelain(output: str) -> list[dict[str, object]]:
    rows: list[dict[str, object]] = []
    current: dict[str, object] = {}
    for raw_line in str(output or '').splitlines():
        line = raw_line.strip()
        if not line:
            if current:
                rows.append(current)
                current = {}
            continue
        if line.startswith('worktree '):
            if current:
                rows.append(current)
            current = {'path': line[len('worktree ') :].strip()}
        elif line.startswith('HEAD '):
            current['head'] = line[len('HEAD ') :].strip()[:12]
        elif line.startswith('branch '):
            current['branch'] = _short_branch(line[len('branch ') :].strip())
    if current:
        rows.append(current)
    return rows


def _status_rows(root: Path) -> list[str]:
    if not root:
        return []
    output = _git_command(root, ('status', '--short'))
    return [line for line in output.splitlines() if line.strip()]


def _changed_paths(status_rows: Iterable[str]) -> list[str]:
    paths = []
    for row in status_rows:
        text = str(row or '').rstrip()
        if not text.strip():
            continue
        paths.append(
            text[_GIT_STATUS_PATH_OFFSET:] if len(text) > _GIT_STATUS_PATH_OFFSET else text.strip()
        )
    return paths


def _active_openspec_changes(root: Path) -> list[str]:
    changes_root = root / 'openspec' / 'changes'
    if not changes_root.is_dir():
        return []
    rows = []
    for path in sorted(changes_root.iterdir()):
        if not path.is_dir():
            continue
        if path.name == 'archive' or path.name.startswith('.'):
            continue
        rows.append(path.name)
    return rows


def _longrun_checkpoint_summary(path: Path) -> Mapping[str, object]:
    payload = _mapping(load_optional_json_mapping(path))
    if not payload:
        return {
            'present': False,
            'path': path.as_posix(),
            'status': 'missing',
        }
    next_action = _mapping(payload.get('next_action'))
    evidence_gate = _mapping(payload.get('evidence_gate'))
    return {
        'present': True,
        'path': path.as_posix(),
        'checkpoint_id': payload.get('checkpoint_id') or '',
        'status': payload.get('status') or 'unknown',
        'profile': payload.get('profile') or '',
        'role': payload.get('role') or '',
        'active_phase_id': payload.get('active_phase_id') or '',
        'completed_phase_count': payload.get('completed_phase_count') or 0,
        'phase_count': payload.get('phase_count') or 0,
        'next_action_summary': next_action.get('summary') or '',
        'autocontinue_allowed': bool(next_action.get('autocontinue_allowed')),
        'evidence_gate_status': evidence_gate.get('status') or 'unknown',
        'evidence_ref_count': len(_sequence(payload.get('evidence_refs'))),
        'workcell_ref_count': len(_sequence(payload.get('transition_workcell_refs'))),
    }


def _storage_health_payload(
    root: Path,
    worktrees: Sequence[Mapping[str, object]],
) -> Mapping[str, object]:
    primary_root = _storage_primary_root(root)
    registered_paths = {
        _safe_resolve(Path(str(row.get('path') or ''))).as_posix()
        for row in worktrees
        if str(row.get('path') or '').strip()
    }
    preservation = inspect_preservation_gc(primary_root)
    sibling_residue = _sibling_di_effect_residue(primary_root, registered_paths=registered_paths)
    var_path = primary_root / 'var'
    cache_path = var_path / 'cache'
    return {
        'primary_root': primary_root.as_posix(),
        'var_size_bytes': directory_size_bytes(var_path),
        'cache_size_bytes': directory_size_bytes(cache_path),
        'preservation_root': preservation.preservation_root.as_posix(),
        'preservation_present': bool(preservation.present),
        'preservation_size_bytes': int(preservation.total_size_bytes),
        'preservation_batch_count': int(preservation.batch_count),
        'preservation_task_entry_count': int(preservation.task_entry_count),
        'preservation_duplicate_entry_count': int(preservation.duplicate_task_entry_count),
        'preservation_reclaimable_duplicate_bytes': int(preservation.reclaimable_duplicate_bytes),
        'sibling_residue_count': len(sibling_residue),
        'sibling_residue_preview': _bounded(sibling_residue, _DEFAULT_PATH_PREVIEW_LIMIT),
        'disposable_cache_refs': (
            'var/cache/pycache',
            '.gitlab-ci-local/artifacts',
            '.gitlab-ci-local/builds',
            '.gitlab-ci-local/cache',
            '.gitlab-ci-local/output',
        ),
    }


def _bounded_history_payload(
    *,
    active_changes: Sequence[str],
    worktree_count: int,
) -> Mapping[str, object]:
    return {
        'schema_version': 'di-effect.autonomy-coordination-bounded-history.v1',
        'status': 'bounded',
        'worktree_row_limit': _DEFAULT_WORKTREE_LIMIT,
        'change_row_limit': _DEFAULT_CHANGE_LIMIT,
        'path_preview_limit': _DEFAULT_PATH_PREVIEW_LIMIT,
        'worktree_count': worktree_count,
        'active_change_count': len(active_changes),
        'archive_refs': [
            'openspec/changes/archive',
            'var/artifacts/coordination',
            AUTONOMY_LONGRUN_LATEST_CHECKPOINT_JSON,
        ],
        'summary_strategy': 'count-and-reference',
        'deep_context_commands': [
            build_command_plane_tool_text('repo.autonomy.coordination-status', '--output', 'json'),
            build_command_plane_tool_text('repo.openspec.official', 'list'),
        ],
        'policy': {
            'read_only': True,
            'embeds_full_history': False,
            'deletes_history': False,
            'archives_before_cleanup': True,
        },
    }


def _storage_primary_root(root: Path) -> Path:
    if (root / '.git').exists():
        return resolve_primary_checkout_root(root)
    return root.resolve()


def _attention_payload(
    worktrees: Sequence[Mapping[str, object]],
    active_changes: Sequence[str],
    longrun: Mapping[str, object],
) -> Mapping[str, object]:
    dirty_peers = [
        row
        for row in worktrees
        if row.get('dirty') and row.get('role') not in ('primary-current', 'current', 'design-prep')
    ]
    dirty_design_prep = [
        row for row in worktrees if row.get('dirty') and row.get('role') == 'design-prep'
    ]
    if dirty_peers:
        return {
            'state': 'attention-required',
            'next_action': 'resolve dirty peer worktree before shared-state mutation',
            'reason': 'dirty-peer-worktree',
        }
    if longrun.get('present') and not longrun.get('autocontinue_allowed'):
        return {
            'state': 'attention-required',
            'next_action': 'inspect long-run checkpoint blocker or evidence gate',
            'reason': 'longrun-not-autocontinuable',
        }
    if active_changes:
        return {
            'state': 'monitor',
            'next_action': 'keep active OpenSpec changes aligned with implementation',
            'reason': 'active-openspec-change',
        }
    if dirty_design_prep:
        return {
            'state': 'monitor',
            'next_action': 'retain design-prep worktree as future-planning quarry',
            'reason': 'retained-design-prep-worktree',
        }
    return {'state': 'clear', 'next_action': '', 'reason': ''}


def _worktree_role(path: Path, branch: str, root: Path) -> str:
    try:
        is_current_root = path.resolve() == root.resolve()
    except OSError:
        is_current_root = False
    if is_current_root:
        return 'primary-current' if branch == 'dev' else 'current'
    if branch == 'task/kernel-convergence-design-prep':
        return 'design-prep'
    if branch.startswith('task/'):
        return 'task'
    if branch.startswith('integration/'):
        return 'integration'
    if branch == 'dev':
        return 'primary'
    return 'other'


def _short_branch(value: str) -> str:
    prefix = 'refs/heads/'
    return value[len(prefix) :] if value.startswith(prefix) else value


def _sibling_di_effect_residue(
    root: Path,
    *,
    registered_paths: Iterable[str],
) -> list[str]:
    parent = root.resolve().parent
    registered = {str(item or '').strip() for item in registered_paths if str(item or '').strip()}
    rows = []
    for child in sorted(parent.glob(f'{root.name}*'), key=lambda item: item.name):
        if not child.is_dir():
            continue
        resolved = _safe_resolve(child).as_posix()
        if resolved in registered:
            continue
        if child.name == default_preservation_root(root).name:
            continue
        rows.append(resolved)
    return rows


def _safe_resolve(path: Path) -> Path:
    try:
        return path.resolve()
    except OSError:
        return path


def _bytes_to_mb(value: int) -> int:
    return round(float(value) / 1024.0 / 1024.0)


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
    if isinstance(value, bytes):
        try:
            return int(value)
        except ValueError:
            return 0
    return 0


def _bounded[T](values: Sequence[T], limit: int) -> list[T]:
    return list(values[: max(0, int(limit))])


def _mapping(value: object) -> Mapping[str, object]:
    if isinstance(value, Mapping):
        return cast(Mapping[str, object], value)
    return {}


def _sequence(value: object) -> Sequence[object]:
    if isinstance(value, (list, tuple)):
        return value
    return ()


def _git_command(root: Path, args: Sequence[str]) -> str:
    command = ['git', '-C', root.as_posix()]
    command.extend(args)
    try:
        result = run_command(
            command,
            capture_output=True,
            encoding='utf-8',
        )
    except OSError:
        return ''
    if command_exit_code(result) != 0:
        return ''
    return command_stdout(result)


def _first_line(value: str) -> str:
    for line in str(value or '').splitlines():
        text = line.strip()
        if text:
            return text
    return ''


# ============================================================================
# Main
# ============================================================================


def main(
    args: Sequence[str] | None = None,
    *,
    command_name: str = _DEFAULT_COMMAND_NAME,
) -> int:
    """Run the autonomy coordination status command."""
    namespace = _parser(command_name).parse_args(list(args or ()))
    payload = build_autonomy_coordination_status(
        checkpoint_path=namespace.checkpoint_path,
        max_worktrees=namespace.max_worktrees,
    )
    if namespace.output == 'json':
        sys.stdout.write(json.dumps(payload, indent=2, sort_keys=True))
        sys.stdout.write('\n')
    else:
        sys.stdout.write('\n'.join(autonomy_coordination_status_summary_lines(payload)))
        sys.stdout.write('\n')
    return 0
