"""Derived cross-worktree intent projection for convergence surfaces.

Responsibility: summarize registered worktrees, dirty ownership evidence, active OpenSpec proposals,
and directive drift into one read-only coordination payload.
Usage: call build_worktree_intent_payload() from convergence snapshot assembly.
Boundary: read-only git/filesystem inspection only; no mutation, persistence, or standalone truth source.
"""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import Any
from typing import Dict
from typing import Iterable
from typing import List
from typing import Mapping
from typing import Optional
from typing import Sequence

from di_effect_cli.control_plane.git.run import git_run
from di_effect_core.normalize.tokens.numbers import int_token
from di_effect_core.normalize.tokens.paths import path_token
from di_effect_core.normalize.tokens.text import text_token
from di_effect_stdlib.config.loaders.formats.json.load import load_json_mapping
from di_effect_stdlib.io.paths import format_path
from di_effect_stdlib.io.text import open_text
from di_effect_tooling.process.commands.results.access import command_ok
from di_effect_tooling.process.commands.results.access import command_stdout
from di_effect_tooling.repo.control_plane.checkout import same_worktree_root
from di_effect_tooling.repo.paths.state.tools import resolve_tools_state_subdir
from di_effect_tooling.repo.task_worktree.post_create.control_plane import (
    control_plane_init_command_text,
)
from di_effect_tooling.repo.task_worktree.primary.status import list_git_worktrees

# ============================================================================
# Types and Constants
# ============================================================================

_ACTIVE_CHANGE_LIMIT = 8
_DIRTY_PATH_LIMIT = 12
_OPEN_SPEC_CHANGE_PATH_PARTS = 3
_GIT_STATUS_PATH_OFFSET = 3
_PREFIX_LIMIT = 8
_WORKTREE_PREVIEW_LIMIT = 6
_DIRECTIVE_REL = Path('docs/_meta/agent_directives/command_plane_convergence.json')
_RUNTIME_DIRECTIVE_RELS = (
    Path('var/tools/control_plane/directive.json'),
    Path('var/tools/agents/directive.json'),
)
_MUTATION_DISABLED_MARKER_REL = Path('var/tools/control_plane/MUTATION_DISABLED.json')
_OPEN_SPEC_CHANGES_REL = Path('openspec/changes')
_OPEN_SPEC_CHANGE_FILES = ('proposal.md', 'design.md', 'tasks.md')
_CONTROL_PLANE_INIT_COMMAND = control_plane_init_command_text()

# ============================================================================
# Public API
# ============================================================================


def build_worktree_intent_payload(
    *,
    paths: object,
    current_checkout: Mapping[str, Any],
) -> Dict[str, Any]:
    """Return the derived multi-worktree coordination intent payload."""
    repo_root = _repo_root(paths, current_checkout)
    if repo_root is None:
        return _empty_payload(available=False)
    runtime_dir = _runtime_dir(paths)
    try:
        worktrees = list_git_worktrees(repo_root)
    except RuntimeError:
        return _empty_payload(available=False)
    current_root = text_token(current_checkout.get('checkout_root'))
    rows = [
        _worktree_row(
            worktree,
            current_root=current_root,
            primary_root=text_token(current_checkout.get('primary_root')),
            runtime_dir=runtime_dir,
        )
        for worktree in worktrees
    ]
    rows = [row for row in rows if row]
    dirty_rows = [row for row in rows if bool(row.get('dirty'))]
    drift_rows = [row for row in rows if bool(row.get('directive_drift'))]
    current_drift_rows = [row for row in drift_rows if bool(row.get('current'))]
    mutation_disabled_rows = [row for row in rows if bool(row.get('mutation_disabled'))]
    current_mutation_disabled_rows = [
        row for row in mutation_disabled_rows if bool(row.get('current'))
    ]
    active_change_count = sum(int_token(row.get('active_openspec_change_count')) for row in rows)
    warnings = _warnings(
        dirty_rows=dirty_rows,
        drift_rows=drift_rows,
        mutation_disabled_rows=mutation_disabled_rows,
        current_root=current_root,
    )
    return {
        'available': True,
        'summary': {
            'tracked_worktrees': len(rows),
            'dirty_worktrees': len(dirty_rows),
            'active_openspec_changes': active_change_count,
            'directive_drift_worktrees': len(drift_rows),
            'current_directive_drift_worktrees': len(current_drift_rows),
            'peer_directive_drift_worktrees': len(drift_rows) - len(current_drift_rows),
            'mutation_disabled_worktrees': len(mutation_disabled_rows),
            'current_mutation_disabled_worktrees': len(current_mutation_disabled_rows),
        },
        'worktrees': rows,
        'warnings': warnings,
    }


# ============================================================================
# Private Helpers
# ============================================================================


def _empty_payload(*, available: bool) -> Dict[str, Any]:
    return {
        'available': available,
        'summary': {
            'tracked_worktrees': 0,
            'dirty_worktrees': 0,
            'active_openspec_changes': 0,
            'directive_drift_worktrees': 0,
            'current_directive_drift_worktrees': 0,
            'peer_directive_drift_worktrees': 0,
            'mutation_disabled_worktrees': 0,
            'current_mutation_disabled_worktrees': 0,
        },
        'worktrees': [],
        'warnings': [],
    }


def _repo_root(paths: object, current_checkout: Mapping[str, Any]) -> Optional[Path]:
    for candidate in (
        current_checkout.get('primary_root'),
        getattr(paths, 'state_root', None),
        getattr(paths, 'root', None),
        getattr(paths, 'checkout_root', None),
        current_checkout.get('checkout_root'),
    ):
        token = path_token(candidate, resolve=True)
        if token:
            return Path(token)
    return None


def _runtime_dir(paths: object) -> Optional[Path]:
    base_dir = path_token(getattr(paths, 'base_dir', None), resolve=True)
    if base_dir:
        return Path(base_dir)
    state_root = path_token(getattr(paths, 'state_root', None), resolve=True)
    if state_root:
        return resolve_tools_state_subdir(Path(state_root), 'control_plane')
    return None


def _worktree_row(
    worktree: object,
    *,
    current_root: str,
    primary_root: str,
    runtime_dir: Optional[Path],
) -> Dict[str, Any]:
    root = Path(getattr(worktree, 'path', '')).resolve()
    branch = text_token(getattr(worktree, 'branch', ''))
    head_sha = text_token(getattr(worktree, 'head', ''))
    dirty_paths = _dirty_paths(root)
    active_changes = _active_openspec_changes(root, dirty_paths=dirty_paths)
    tracked_directive = _tracked_directive(root)
    runtime_directive = _runtime_directive(root, runtime_dir=runtime_dir)
    mutation_disabled = _mutation_disabled_payload(root)
    directive_drift = _directive_drift(tracked_directive, runtime_directive)
    dirty_prefixes = _path_prefixes(dirty_paths)
    role = _role(
        root=root,
        branch=branch,
        current_root=current_root,
        primary_root=primary_root,
        active_changes=active_changes,
    )
    return {
        'name': root.name,
        'path': root.as_posix(),
        'branch': branch,
        'head_sha': head_sha,
        'role': role,
        'current': same_worktree_root(root, current_root),
        'primary': bool(getattr(worktree, 'is_primary', False))
        or same_worktree_root(root, primary_root),
        'dirty': bool(dirty_paths),
        'dirty_path_count': len(dirty_paths),
        'dirty_paths_preview': dirty_paths[:_DIRTY_PATH_LIMIT],
        'owned_path_prefixes': dirty_prefixes,
        'active_openspec_change_count': len(active_changes),
        'active_openspec_changes': active_changes[:_ACTIVE_CHANGE_LIMIT],
        'active_openspec_change_ids': [
            text_token(change.get('id')) for change in active_changes[:_ACTIVE_CHANGE_LIMIT]
        ],
        'intent_label': _intent_label(branch=branch, role=role, active_changes=active_changes),
        'intent_sources': _intent_sources(
            active_changes=active_changes, dirty_prefixes=dirty_prefixes
        ),
        'tracked_directive': tracked_directive,
        'runtime_directive': runtime_directive,
        'directive_drift': directive_drift,
        'mutation_disabled': bool(mutation_disabled),
        'mutation_disabled_reason': text_token(mutation_disabled.get('reason')),
        'mutation_disabled_marker': text_token(mutation_disabled.get('path')),
        'mutation_disabled_recovery_command': text_token(mutation_disabled.get('recovery_command')),
    }


def _dirty_paths(root: Path) -> List[str]:
    result = git_run(['status', '--short'], cwd=root)
    if result is None or not command_ok(result):
        return []
    paths: List[str] = []
    for raw_line in command_stdout(result).splitlines():
        path = _status_path(raw_line)
        if path:
            paths.append(path)
    return paths


def _status_path(line: str) -> str:
    text = str(line or '').rstrip()
    if not text:
        return ''
    candidate = text[_GIT_STATUS_PATH_OFFSET:] if len(text) > _GIT_STATUS_PATH_OFFSET else ''
    if ' -> ' in candidate:
        candidate = candidate.split(' -> ', 1)[1]
    return candidate.strip()


def _active_openspec_changes(root: Path, *, dirty_paths: Sequence[str]) -> List[Dict[str, Any]]:
    dirty_change_ids = _dirty_openspec_change_ids(dirty_paths)
    if not dirty_change_ids:
        return []
    changes_root = root / _OPEN_SPEC_CHANGES_REL
    if not changes_root.is_dir():
        return []
    changes: List[Dict[str, Any]] = []
    for child in sorted(changes_root.iterdir(), key=lambda item: item.name):
        if not child.is_dir() or child.name == 'archive':
            continue
        if child.name not in dirty_change_ids:
            continue
        files = [name for name in _OPEN_SPEC_CHANGE_FILES if (child / name).is_file()]
        if not files:
            continue
        changes.append(
            {
                'id': child.name,
                'path': format_path(child, root),
                'title': _change_title(child, files),
                'files': [format_path(child / name, root) for name in files],
            }
        )
    return changes


def _dirty_openspec_change_ids(paths: Sequence[str]) -> List[str]:
    change_ids: List[str] = []
    seen = set()
    for path in paths:
        parts = [part for part in str(path or '').split('/') if part]
        if (
            len(parts) < _OPEN_SPEC_CHANGE_PATH_PARTS
            or parts[0] != 'openspec'
            or parts[1] != 'changes'
        ):
            continue
        change_id = parts[2]
        if change_id == 'archive' or change_id in seen:
            continue
        change_ids.append(change_id)
        seen.add(change_id)
    return change_ids


def _change_title(change_root: Path, files: Sequence[str]) -> str:
    for name in files:
        title = _first_markdown_heading(change_root / name)
        if title:
            return title
    return change_root.name.replace('-', ' ')


def _first_markdown_heading(path: Path) -> str:
    try:
        with open_text(path, encoding='utf-8') as handle:
            for line in handle:
                stripped = line.strip()
                if stripped.startswith('#'):
                    return stripped.lstrip('#').strip()
    except (OSError, UnicodeDecodeError):
        return ''
    return ''


def _tracked_directive(root: Path) -> Dict[str, Any]:
    return _directive_payload(root / _DIRECTIVE_REL, root=root)


def _runtime_directive(root: Path, *, runtime_dir: Optional[Path]) -> Dict[str, Any]:
    if runtime_dir is not None:
        payload = _directive_payload(runtime_dir / 'directive.json', root=root)
        if payload:
            return payload
    for rel_path in _RUNTIME_DIRECTIVE_RELS:
        payload = _directive_payload(root / rel_path, root=root)
        if payload:
            return payload
    return {}


def _directive_payload(path: Path, *, root: Path) -> Dict[str, Any]:
    if not path.is_file():
        return {}
    try:
        raw = load_json_mapping(path)
    except (OSError, TypeError, UnicodeDecodeError, ValueError):
        return {}
    directive_id = text_token(raw.get('directive_id'))
    revision = int_token(raw.get('revision'))
    if not directive_id and not revision:
        return {}
    return {
        'path': format_path(path, root),
        'directive_id': directive_id,
        'revision': revision,
        'status': text_token(raw.get('status')),
        'title': text_token(raw.get('title')),
    }


def _mutation_disabled_payload(root: Path) -> Dict[str, Any]:
    path = root / _MUTATION_DISABLED_MARKER_REL
    if not path.is_file():
        return {}
    try:
        raw = load_json_mapping(path)
    except (OSError, TypeError, UnicodeDecodeError, ValueError):
        return {
            'path': format_path(path, root),
            'reason': 'mutation disabled marker is unreadable',
            'recovery_command': _CONTROL_PLANE_INIT_COMMAND,
        }
    if not bool(raw.get('mutation_disabled')):
        return {}
    return {
        'path': format_path(path, root),
        'reason': text_token(raw.get('reason')),
        'recovery_command': text_token(raw.get('recovery_command')) or _CONTROL_PLANE_INIT_COMMAND,
    }


def _directive_drift(tracked: Mapping[str, Any], runtime: Mapping[str, Any]) -> bool:
    if not tracked:
        return False
    if not runtime:
        return True
    return text_token(tracked.get('directive_id')) != text_token(
        runtime.get('directive_id')
    ) or int_token(tracked.get('revision')) != int_token(runtime.get('revision'))


def _role(
    *,
    root: Path,
    branch: str,
    current_root: str,
    primary_root: str,
    active_changes: Sequence[Mapping[str, Any]],
) -> str:
    if same_worktree_root(root, current_root):
        return 'current'
    if same_worktree_root(root, primary_root):
        return 'coordination-root'
    if active_changes:
        return 'design-or-spec-worktree'
    if branch.startswith('task/'):
        return 'task-worktree'
    if branch.startswith('integration/'):
        return 'integration-worktree'
    return 'registered-worktree'


def _intent_label(
    *,
    branch: str,
    role: str,
    active_changes: Sequence[Mapping[str, Any]],
) -> str:
    change_ids = [text_token(change.get('id')) for change in active_changes if change.get('id')]
    if change_ids:
        return 'openspec:{}'.format(','.join(change_ids[:2]))
    if role == 'coordination-root':
        return 'coordination-root'
    if role == 'current':
        return 'current-worktree'
    if branch:
        return branch
    return role


def _intent_sources(
    *,
    active_changes: Sequence[Mapping[str, Any]],
    dirty_prefixes: Sequence[str],
) -> List[str]:
    sources: List[str] = []
    for change in active_changes[:_ACTIVE_CHANGE_LIMIT]:
        change_id = text_token(change.get('id'))
        if change_id:
            sources.append(f'openspec:{change_id}')
    for prefix in dirty_prefixes[:_PREFIX_LIMIT]:
        sources.append(f'paths:{prefix}')
    return sources


def _path_prefixes(paths: Iterable[str]) -> List[str]:
    prefixes: List[str] = []
    seen = set()
    for item in paths:
        prefix = _path_prefix(item)
        if not prefix or prefix in seen:
            continue
        prefixes.append(prefix)
        seen.add(prefix)
        if len(prefixes) >= _PREFIX_LIMIT:
            break
    return prefixes


def _path_prefix(path: str) -> str:
    parts = [part for part in str(path or '').split('/') if part]
    if not parts:
        return ''
    if len(parts) == 1:
        return parts[0]
    if parts[0] in {'packages', 'docs', 'openspec', 'tools', 'scripts', 'tests'}:
        return '/'.join(parts[:2])
    return parts[0]


def _warnings(
    *,
    dirty_rows: Sequence[Mapping[str, Any]],
    drift_rows: Sequence[Mapping[str, Any]],
    mutation_disabled_rows: Sequence[Mapping[str, Any]],
    current_root: str,
) -> List[str]:
    warnings: List[str] = []
    peer_dirty_rows = [
        row for row in dirty_rows if not same_worktree_root(row.get('path'), current_root)
    ]
    if peer_dirty_rows:
        warnings.append(
            f'Peer worktree dirty intent present: {_row_preview(peer_dirty_rows)}. Inspect worktree intent before cross-branch closeout.'
        )
    if drift_rows:
        warnings.append(
            f'Worktree runtime directive drift present: {_row_preview(drift_rows)}. Re-project runtime directive before relying on agent memory.'
        )
    if mutation_disabled_rows:
        warnings.append(
            f'Mutation-disabled worktree present: {_row_preview(mutation_disabled_rows)}. Reinitialize control-plane runtime before mutation.'
        )
    return warnings


def _row_preview(rows: Sequence[Mapping[str, Any]]) -> str:
    labels = []
    for row in rows[:_WORKTREE_PREVIEW_LIMIT]:
        name = text_token(row.get('name')) or 'worktree'
        branch = text_token(row.get('branch'))
        label = f'{name}@{branch}' if branch else name
        labels.append(label)
    if len(rows) > _WORKTREE_PREVIEW_LIMIT:
        labels.append(f'+{len(rows) - _WORKTREE_PREVIEW_LIMIT} more')
    return ', '.join(labels)
