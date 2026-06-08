"""Experiment-lane candidate status reports.

Responsibility: discover candidate task branches, worktrees, and retained evidence for one bounded
experiment lane.
Usage: import from task-branch CLI surfaces before comparing or closing experiment candidates.
Boundary: read-only local Git and filesystem projection; no worktree, branch, OpenSpec, or
control-plane mutation.
"""

# ============================================================================
# Imports
# ============================================================================

from collections.abc import Iterable
from collections.abc import Mapping
from collections.abc import Sequence
from pathlib import Path
from typing import cast

from di_effect_tooling.process.commands.execution.timed import run_timed_command
from di_effect_tooling.process.commands.results.access import command_exit_code
from di_effect_tooling.process.commands.results.access import command_stdout
from di_effect_tooling.repo.artifact_defaults import EXPERIMENTS_ARTIFACTS_ROOT
from di_effect_tooling.repo.runtime.paths.root import resolve_primary_checkout_root

# ============================================================================
# Types and Constants
# ============================================================================

EXPERIMENT_LANE_STATUS_SCHEMA_VERSION = 'di-effect.experiment-lane-status.v1'
EXPERIMENT_EVIDENCE_ROOT = 'var/evidence/experiments'
_DEFAULT_MAX_CANDIDATES = 80
_DEFAULT_MAX_EVIDENCE_REFS = 12
_GIT_STATUS_PATH_OFFSET = 3

# ============================================================================
# Public API
# ============================================================================


def build_experiment_lane_status(
    primary_root: Path,
    *,
    experiment_slug: str = '',
    max_candidates: int = _DEFAULT_MAX_CANDIDATES,
    max_evidence_refs_per_candidate: int = _DEFAULT_MAX_EVIDENCE_REFS,
) -> Mapping[str, object]:
    """Build a read-only status report for one experiment lane."""
    root = _report_root(primary_root)
    current_branch = _first_line(_git_command(root, ('rev-parse', '--abbrev-ref', 'HEAD')))
    slug = normalize_experiment_slug(experiment_slug or _slug_from_branch(current_branch))
    prefix = _candidate_branch_prefix(slug)
    worktrees = _worktree_rows(root)
    local_refs = _local_task_branch_refs(root)
    remote_refs = _remote_task_branch_refs(root)
    candidates = _candidate_rows(
        root,
        slug=slug,
        prefix=prefix,
        worktrees=worktrees,
        local_refs=local_refs,
        remote_refs=remote_refs,
        max_evidence_refs_per_candidate=max_evidence_refs_per_candidate,
    )
    ordered_candidates = _ordered_candidates(candidates)
    limit = _limit(max_candidates)
    visible_candidates = ordered_candidates if limit is None else ordered_candidates[:limit]
    return {
        'schema_version': EXPERIMENT_LANE_STATUS_SCHEMA_VERSION,
        'primary_root': root.as_posix(),
        'experiment_slug': slug,
        'candidate_branch_prefix': prefix,
        'artifact_root': _experiment_artifact_root(slug),
        'evidence_root': _experiment_evidence_root(slug),
        'current_branch': current_branch,
        'candidate_count': len(ordered_candidates),
        'visible_candidate_count': len(visible_candidates),
        'omitted_candidate_count': max(0, len(ordered_candidates) - len(visible_candidates)),
        'candidate_status_counts': _counts(
            str(candidate.get('status') or '') for candidate in ordered_candidates
        ),
        'worktree_state_counts': _counts(
            str(candidate.get('worktree_state') or '') for candidate in ordered_candidates
        ),
        'evidence_state_counts': _counts(
            str(candidate.get('evidence_state') or '') for candidate in ordered_candidates
        ),
        'remote_publication_violation_count': sum(
            1
            for candidate in ordered_candidates
            if bool(candidate.get('remote_publication_violation'))
        ),
        'comparison_ready_count': sum(
            1 for candidate in ordered_candidates if candidate.get('status') == 'ready'
        ),
        'candidate_branches': tuple(
            str(candidate.get('branch') or '') for candidate in ordered_candidates
        ),
        'candidates': visible_candidates,
        'report_defaults': {
            'plan_json': experiment_plan_report_ref(slug),
            'status_json': experiment_status_report_ref(slug),
            'comparison_json': experiment_comparison_report_ref(slug),
            'matrix_json': experiment_matrix_report_ref(slug),
            'retrospective_json': experiment_retrospective_report_ref(slug),
            'retrospective_markdown': experiment_retrospective_markdown_ref(slug),
        },
        'policy': {
            'read_only': True,
            'mutates_worktrees': False,
            'mutates_branches': False,
            'mutates_openspec': False,
            'mutates_control_plane': False,
            'candidate_branches_local_only': True,
            'forbidden_public_branch_roles': ('poc/*', 'experiment/*', 'trial/*'),
            'remote_candidate_publication_allowed': False,
        },
    }


def normalize_experiment_slug(value: str) -> str:
    """Return the branch/artifact-safe experiment slug."""
    return _slug(value or 'current')


def experiment_status_report_ref(experiment_slug: str) -> str:
    """Return the default status report path for one experiment slug."""
    return f'{_experiment_artifact_root(normalize_experiment_slug(experiment_slug))}/status.json'


def experiment_plan_report_ref(experiment_slug: str) -> str:
    """Return the default plan report path for one experiment slug."""
    return f'{_experiment_artifact_root(normalize_experiment_slug(experiment_slug))}/plan.json'


def experiment_comparison_report_ref(experiment_slug: str) -> str:
    """Return the default comparison report path for one experiment slug."""
    return (
        f'{_experiment_artifact_root(normalize_experiment_slug(experiment_slug))}/comparison.json'
    )


def experiment_matrix_report_ref(experiment_slug: str) -> str:
    """Return the default matrix report path for one experiment slug."""
    return f'{_experiment_artifact_root(normalize_experiment_slug(experiment_slug))}/matrix.json'


def experiment_retrospective_report_ref(experiment_slug: str) -> str:
    """Return the default retrospective JSON path for one experiment slug."""
    slug = normalize_experiment_slug(experiment_slug)
    return f'{_experiment_artifact_root(slug)}/retrospective.json'


def experiment_retrospective_markdown_ref(experiment_slug: str) -> str:
    """Return the default retrospective Markdown path for one experiment slug."""
    slug = normalize_experiment_slug(experiment_slug)
    return f'{_experiment_artifact_root(slug)}/retrospective.md'


# ============================================================================
# Private Helpers
# ============================================================================


def _candidate_rows(
    root: Path,
    *,
    slug: str,
    prefix: str,
    worktrees: Sequence[Mapping[str, object]],
    local_refs: Mapping[str, object],
    remote_refs: Sequence[str],
    max_evidence_refs_per_candidate: int,
) -> tuple[Mapping[str, object], ...]:
    branches = {branch for branch in local_refs if _is_candidate_branch(branch, prefix=prefix)}
    branches.update(
        str(row.get('branch') or '')
        for row in worktrees
        if _is_candidate_branch(str(row.get('branch') or ''), prefix=prefix)
    )
    rows = []
    for branch in branches:
        candidate_name = branch[len(prefix) :].strip('/') or 'unknown'
        worktree = _worktree_for_branch(worktrees, branch)
        evidence_refs = _candidate_evidence_refs(
            root,
            slug=slug,
            candidate_name=candidate_name,
            max_evidence_refs_per_candidate=max_evidence_refs_per_candidate,
        )
        matched_remote_refs = _remote_refs_for_branch(remote_refs, branch)
        policy_gaps = _policy_gaps(
            remote_refs=matched_remote_refs,
            branch=branch,
            prefix=prefix,
        )
        row = {
            'candidate': candidate_name,
            'branch': branch,
            'head': str(local_refs.get(branch) or worktree.get('head') or ''),
            'local_branch_present': branch in local_refs,
            'worktree': worktree,
            'worktree_state': _worktree_state(worktree),
            'evidence_refs': evidence_refs,
            'evidence_ref_count': len(evidence_refs),
            'evidence_state': 'present' if evidence_refs else 'missing',
            'remote_refs': matched_remote_refs,
            'remote_publication_violation': bool(matched_remote_refs),
            'policy_gaps': policy_gaps,
            'status': _candidate_status(
                worktree=worktree,
                evidence_refs=evidence_refs,
                policy_gaps=policy_gaps,
            ),
            'recommended_action': _recommended_action(
                worktree=worktree,
                evidence_refs=evidence_refs,
                policy_gaps=policy_gaps,
            ),
        }
        rows.append(row)
    return tuple(rows)


def _report_root(primary_root: Path) -> Path:
    root = Path(primary_root).resolve()
    if (root / '.git').exists() or (root / 'pyproject.toml').is_file():
        return resolve_primary_checkout_root(root)
    return root


def _ordered_candidates(
    candidates: Sequence[Mapping[str, object]],
) -> tuple[Mapping[str, object], ...]:
    return tuple(
        sorted(
            candidates,
            key=lambda item: (
                _candidate_status_priority(str(item.get('status') or '')),
                str(item.get('candidate') or ''),
                str(item.get('branch') or ''),
            ),
        )
    )


def _candidate_status(
    *,
    worktree: Mapping[str, object],
    evidence_refs: Sequence[str],
    policy_gaps: Sequence[str],
) -> str:
    if policy_gaps:
        return 'policy_gap'
    if not worktree.get('present'):
        return 'needs_worktree'
    if not evidence_refs:
        return 'needs_evidence'
    if worktree.get('dirty'):
        return 'dirty_with_evidence'
    return 'ready'


def _recommended_action(
    *,
    worktree: Mapping[str, object],
    evidence_refs: Sequence[str],
    policy_gaps: Sequence[str],
) -> str:
    if 'remote_candidate_branch_published' in policy_gaps:
        return 'remove_remote_candidate_ref_before_closeout'
    if not worktree.get('present'):
        return 'create_or_recover_candidate_worktree'
    if not evidence_refs:
        return 'run_candidate_proofs_and_store_evidence'
    if worktree.get('dirty'):
        return 'capture_or_commit_candidate_delta_before_selection'
    return 'compare_candidate'


def _candidate_status_priority(status: str) -> int:
    return {
        'policy_gap': 10,
        'needs_worktree': 20,
        'needs_evidence': 30,
        'dirty_with_evidence': 40,
        'ready': 50,
    }.get(status, 90)


def _policy_gaps(
    *,
    remote_refs: Sequence[str],
    branch: str,
    prefix: str,
) -> tuple[str, ...]:
    gaps = []
    if remote_refs:
        gaps.append('remote_candidate_branch_published')
    if not _is_candidate_branch(branch, prefix=prefix):
        gaps.append('candidate_branch_outside_experiment_prefix')
    return tuple(gaps)


def _worktree_state(worktree: Mapping[str, object]) -> str:
    if not worktree.get('present'):
        return 'missing'
    if worktree.get('dirty'):
        return 'dirty'
    return 'clean'


def _worktree_for_branch(
    worktrees: Sequence[Mapping[str, object]],
    branch: str,
) -> Mapping[str, object]:
    for row in worktrees:
        if row.get('branch') == branch:
            return row
    return {
        'present': False,
        'path': '',
        'branch': branch,
        'head': '',
        'dirty': False,
        'changed_path_count': 0,
        'changed_path_preview': (),
        'locked': False,
        'locked_reason': '',
    }


def _candidate_evidence_refs(
    root: Path,
    *,
    slug: str,
    candidate_name: str,
    max_evidence_refs_per_candidate: int,
) -> tuple[str, ...]:
    candidate_slug = _slug(candidate_name)
    candidate_roots = (
        Path(_experiment_artifact_root(slug)) / candidate_slug,
        Path(_experiment_artifact_root(slug)) / 'candidates' / candidate_slug,
        Path(_experiment_evidence_root(slug)) / candidate_slug,
        Path(_experiment_evidence_root(slug)) / 'candidates' / candidate_slug,
    )
    refs = []
    for rel_root in candidate_roots:
        path = root / rel_root
        if not path.is_dir():
            continue
        refs.extend(
            child.relative_to(root).as_posix()
            for child in sorted(item for item in path.rglob('*') if item.is_file())
        )
    unique_refs = tuple(dict.fromkeys(refs))
    limit = _limit(max_evidence_refs_per_candidate)
    return unique_refs if limit is None else unique_refs[:limit]


def _worktree_rows(root: Path) -> tuple[Mapping[str, object], ...]:
    parsed = _parse_worktree_porcelain(_git_command(root, ('worktree', 'list', '--porcelain')))
    rows = []
    for row in parsed:
        path = Path(str(row.get('path') or '')).resolve()
        status_rows = _status_rows(path)
        rows.append(
            {
                'present': True,
                'path': path.as_posix(),
                'branch': str(row.get('branch') or ''),
                'head': str(row.get('head') or ''),
                'dirty': bool(status_rows),
                'changed_path_count': len(status_rows),
                'changed_path_preview': list(_changed_paths(status_rows)[:8]),
                'locked': bool(row.get('locked')),
                'locked_reason': str(row.get('locked_reason') or ''),
            }
        )
    return tuple(rows)


def _parse_worktree_porcelain(output: str) -> tuple[Mapping[str, object], ...]:
    rows: list[dict[str, object]] = []
    current: dict[str, object] = {}
    for raw_line in str(output or '').splitlines():
        line = raw_line.strip()
        if not line:
            _append_worktree_row(rows, current)
            current = {}
            continue
        if line.startswith('worktree '):
            _append_worktree_row(rows, current)
            current = {'path': line[len('worktree ') :].strip()}
        elif line.startswith('HEAD '):
            current['head'] = line[len('HEAD ') :].strip()[:12]
        elif line.startswith('branch '):
            current['branch'] = _short_branch(line[len('branch ') :].strip())
        elif line == 'locked':
            current['locked'] = True
        elif line.startswith('locked '):
            current['locked'] = True
            current['locked_reason'] = line[len('locked ') :].strip()
    _append_worktree_row(rows, current)
    return tuple(rows)


def _append_worktree_row(rows: list[dict[str, object]], current: Mapping[str, object]) -> None:
    if not str(current.get('path') or '').strip():
        return
    rows.append(dict(current))


def _local_task_branch_refs(root: Path) -> Mapping[str, object]:
    rows = _git_command(
        root,
        ('for-each-ref', '--format=%(refname:short) %(objectname:short)', 'refs/heads/task'),
    )
    return _parse_ref_rows(rows)


def _remote_task_branch_refs(root: Path) -> tuple[str, ...]:
    rows = _git_command(root, ('for-each-ref', '--format=%(refname:short)', 'refs/remotes'))
    return tuple(line.strip() for line in rows.splitlines() if line.strip())


def _parse_ref_rows(output: str) -> Mapping[str, object]:
    refs: dict[str, str] = {}
    for raw_line in str(output or '').splitlines():
        line = raw_line.strip()
        if not line:
            continue
        if ' ' in line:
            name, head = line.split(' ', 1)
            refs[name.strip()] = head.strip()
        else:
            refs[line] = ''
    return {key: refs[key] for key in sorted(refs)}


def _remote_refs_for_branch(remote_refs: Sequence[str], branch: str) -> tuple[str, ...]:
    matched = [ref for ref in remote_refs if _remote_branch_name(ref) == branch]
    return tuple(matched)


def _remote_branch_name(remote_ref: str) -> str:
    if '/' not in remote_ref:
        return remote_ref
    return remote_ref.split('/', 1)[1]


def _status_rows(root: Path) -> tuple[str, ...]:
    if not root:
        return ()
    output = _git_command(root, ('status', '--short'))
    return tuple(line for line in output.splitlines() if line.strip())


def _changed_paths(status_rows: Sequence[str]) -> tuple[str, ...]:
    paths = []
    for row in status_rows:
        text = str(row or '').rstrip()
        if not text.strip():
            continue
        paths.append(
            text[_GIT_STATUS_PATH_OFFSET:] if len(text) > _GIT_STATUS_PATH_OFFSET else text.strip()
        )
    return tuple(paths)


def _slug_from_branch(branch: str) -> str:
    task_prefix = 'task/'
    candidate_marker = '/candidate/'
    if branch.startswith(task_prefix) and candidate_marker in branch:
        text = branch[len(task_prefix) :].split(candidate_marker, 1)[0]
        return text or 'current'
    if branch.startswith(task_prefix):
        text = branch[len(task_prefix) :]
        return text or 'current'
    return 'current'


def _candidate_branch_prefix(slug: str) -> str:
    return f'task/{slug}/candidate/'


def _is_candidate_branch(branch: str, *, prefix: str) -> bool:
    text = str(branch or '')
    return text.startswith(prefix) and len(text) > len(prefix)


def _experiment_artifact_root(slug: str) -> str:
    return f'{EXPERIMENTS_ARTIFACTS_ROOT}/{normalize_experiment_slug(slug)}'


def _experiment_evidence_root(slug: str) -> str:
    return f'{EXPERIMENT_EVIDENCE_ROOT}/{normalize_experiment_slug(slug)}'


def _slug(value: str) -> str:
    chars = []
    for char in str(value or '').strip().lower():
        if char.isalnum():
            chars.append(char)
        elif char in ('-', '_', '.', '/'):
            chars.append('-')
        else:
            chars.append('-')
    text = ''.join(chars).strip('-')
    while '--' in text:
        text = text.replace('--', '-')
    return text or 'unknown'


def _limit(value: int | None) -> int | None:
    if value is None:
        return None
    parsed = int(value)
    if parsed < 0:
        return None
    return parsed


def _counts(values: Iterable[str]) -> Mapping[str, int]:
    counts: dict[str, int] = {}
    for value in values:
        key = value or 'unknown'
        counts[key] = counts.get(key, 0) + 1
    return {key: counts[key] for key in sorted(counts)}


def _sequence(value: object) -> Sequence[object]:
    if isinstance(value, (list, tuple)):
        return value
    return ()


def _mapping(value: object) -> Mapping[str, object]:
    if isinstance(value, Mapping):
        return cast('Mapping[str, object]', value)
    return {}


def _short_branch(value: str) -> str:
    prefix = 'refs/heads/'
    return value.removeprefix(prefix)


def _git_command(root: Path, args: Sequence[str]) -> str:
    command = ['git', '-C', root.as_posix()]
    command.extend(args)
    result = run_timed_command(command, timeout=10, encoding='utf-8')
    if command_exit_code(result) != 0 or result.timed_out:
        return ''
    return command_stdout(result)


def _first_line(value: str) -> str:
    for line in str(value or '').splitlines():
        text = line.strip()
        if text:
            return text
    return ''
