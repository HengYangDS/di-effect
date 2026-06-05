"""Task completion-claim projections.

Responsibility: derive typed completion claims from existing closeout evidence.
Usage: import from agent-facing task read-models that must distinguish local closeout from stronger
publication completion.
Boundary: read-only projection only; no proof execution, publication checks, or lifecycle mutation.
"""

# ============================================================================
# Imports
# ============================================================================

import subprocess
from collections.abc import Mapping
from collections.abc import Sequence
from pathlib import Path

from di_effect_core.normalize.tokens.sequences.lists import list_tokens
from di_effect_core.normalize.tokens.text import text_token
from di_effect_stdlib.config.loaders.formats.jsonl.load import load_jsonl_mappings
from di_effect_tooling.git.commands.graph import git_is_ancestor
from di_effect_tooling.git.commands.refs import git_is_dirty
from di_effect_tooling.git.commands.refs import git_ref_exists
from di_effect_tooling.process.commands.execution.run import run_command
from di_effect_tooling.process.commands.results.access import command_ok
from di_effect_tooling.process.commands.results.access import command_stdout
from di_effect_tooling.repo.chronicle.loading import load_transition_chronicle_rows
from di_effect_tooling.repo.chronicle.paths import CHRONICLE_JSONL_REL
from di_effect_tooling.repo.chronicle.reference_compaction import CHRONICLE_REF_PREVIEW_LIMIT
from di_effect_tooling.repo.opportunity.evidence.remote_ci import (
    remote_ci_public_ref_success_gap_detail_from_rows,
)

# ============================================================================
# Types and Constants
# ============================================================================

_PUBLICATION_PUBLIC_REFS = {
    'dev': 'origin/dev',
    'master': 'origin/master',
}
_REMOTE_CI_EVIDENCE_REF = 'var/evidence/ci/remote-pipelines.events.jsonl'
_CHRONICLE_EVIDENCE_REF = CHRONICLE_JSONL_REL.as_posix()

# ============================================================================
# Public API
# ============================================================================


def completion_claims_from_closeout_plan(
    closeout_plan: dict[str, object] | None,
    *,
    root: Path | None = None,
    task_branch: str = '',
    evidence_context: Mapping[str, object] | None = None,
) -> dict[str, object]:
    """Return typed completion claims derived from one closeout-plan-like payload."""
    plan = closeout_plan if isinstance(closeout_plan, dict) else {}
    local_ready = bool(plan.get('closeout_ready'))
    context = _completion_claim_context(root=root, evidence_context=evidence_context)
    task_id, resolved_task_branch = _completion_task_identity(plan, task_branch=task_branch)
    chronicle_refs = _chronicle_refs_for_task(
        context,
        task_id=task_id,
        task_branch=resolved_task_branch,
    )
    local_blocking_gaps = [] if local_ready else _local_completion_blocking_gaps(plan)
    if local_ready and not chronicle_refs:
        local_blocking_gaps.append('chronicle_evidence')
    local_ready = local_ready and not local_blocking_gaps
    publication_claim = _publication_completion_claim(
        plan,
        context=context,
        task_branch=task_branch,
        chronicle_refs=chronicle_refs,
    )
    publication_ready = bool(publication_claim.get('ready'))
    local_proof_refs = list_tokens(plan.get('proof_commands'))
    local_evidence_refs = _unique_tokens(chronicle_refs)
    return {
        'local_task_complete': {
            'claim_type': 'local_task_complete',
            'ready': local_ready,
            'proof_refs': local_proof_refs,
            'chronicle_refs': chronicle_refs,
            'evidence_refs': local_evidence_refs,
            'blocking_gaps': _unique_tokens(local_blocking_gaps),
            'stronger_claims_not_satisfied': (
                ['publication_complete'] if local_ready and not publication_ready else []
            ),
        },
        'publication_complete': publication_claim,
    }


def resolve_completion_claim_context(root: Path | None) -> dict[str, object]:
    """Return reusable read-only evidence context for completion-claim projection."""
    if root is None:
        return {'root': None}
    repo_root = Path(root)
    chronicle_rows = _chronicle_rows(repo_root)
    if not _repo_is_git_checkout(repo_root):
        return {
            'root': repo_root,
            'repo_is_git_checkout': False,
            'chronicle_rows': chronicle_rows,
        }
    public_ref_shas = _current_public_ref_shas(repo_root)
    return {
        'root': repo_root,
        'repo_is_git_checkout': True,
        'workspace_dirty': _git_worktree_dirty(repo_root),
        'chronicle_rows': chronicle_rows,
        'public_ref_shas': public_ref_shas,
        'remote_ci_public_ref_success_gap': _remote_ci_public_ref_success_gap(
            repo_root,
            expected_ref_shas=public_ref_shas,
        ),
    }


# ============================================================================
# Private Helpers
# ============================================================================


def _local_completion_blocking_gaps(closeout_plan: dict[str, object]) -> list[str]:
    if not closeout_plan:
        return ['closeout_plan']
    gaps = list_tokens(closeout_plan.get('closeout_gap_fields'))
    if gaps:
        return gaps
    if not bool(closeout_plan.get('handoff_ready')):
        return ['handoff_ready']
    return ['closeout_ready']


def _publication_completion_claim(
    closeout_plan: dict[str, object],
    *,
    task_branch: str,
    context: Mapping[str, object],
    chronicle_refs: Sequence[str],
) -> dict[str, object]:
    evidence = _publication_completion_evidence(
        closeout_plan,
        task_branch=task_branch,
        context=context,
        chronicle_refs=chronicle_refs,
    )
    blocking_gaps = list(evidence.get('blocking_gaps', []))
    return {
        'claim_type': 'publication_complete',
        'ready': not blocking_gaps,
        'proof_refs': list(evidence.get('proof_refs', [])),
        'chronicle_refs': list(evidence.get('chronicle_refs', [])),
        'evidence_refs': list(evidence.get('evidence_refs', [])),
        'blocking_gaps': blocking_gaps,
        'stronger_claims_not_satisfied': [],
    }


def _publication_completion_evidence(
    closeout_plan: dict[str, object],
    *,
    task_branch: str,
    context: Mapping[str, object],
    chronicle_refs: Sequence[str],
) -> dict[str, list[str]]:
    repo_root = _completion_claim_context_root(context)
    if repo_root is None:
        return {
            'proof_refs': [],
            'chronicle_refs': [],
            'evidence_refs': [],
            'blocking_gaps': ['publication_proof', 'chronicle_evidence'],
        }
    if not bool(context.get('repo_is_git_checkout')):
        return {
            'proof_refs': [],
            'chronicle_refs': list(chronicle_refs),
            'evidence_refs': _unique_tokens(chronicle_refs),
            'blocking_gaps': ['publication_proof']
            + ([] if chronicle_refs else ['chronicle_evidence']),
        }
    proof_refs, blocking_gaps = _publication_completion_preconditions(
        closeout_plan,
        context=context,
        repo_root=repo_root,
        task_branch=task_branch,
    )
    ci_gap = text_token(context.get('remote_ci_public_ref_success_gap'))
    if ci_gap:
        blocking_gaps.append(ci_gap)
    else:
        proof_refs.append(_REMOTE_CI_EVIDENCE_REF)
    if not chronicle_refs:
        blocking_gaps.append('chronicle_evidence')
    return {
        'proof_refs': _unique_tokens(proof_refs),
        'chronicle_refs': _unique_tokens(chronicle_refs),
        'evidence_refs': _unique_tokens([_REMOTE_CI_EVIDENCE_REF, *chronicle_refs]),
        'blocking_gaps': _unique_tokens(blocking_gaps),
    }


def _completion_claim_context(
    *,
    root: Path | None,
    evidence_context: Mapping[str, object] | None,
) -> Mapping[str, object]:
    if isinstance(evidence_context, Mapping):
        return evidence_context
    return resolve_completion_claim_context(root)


def _completion_claim_context_root(context: Mapping[str, object]) -> Path | None:
    repo_root = context.get('root')
    return repo_root if isinstance(repo_root, Path) else None


def _publication_completion_preconditions(
    closeout_plan: dict[str, object],
    *,
    context: Mapping[str, object],
    repo_root: Path,
    task_branch: str,
) -> tuple[list[str], list[str]]:
    blocking_gaps = _publication_base_blocking_gaps(closeout_plan, context=context)
    branch, branch_ref_exists, branch_gaps = _publication_task_branch_state(
        closeout_plan,
        repo_root=repo_root,
        task_branch=task_branch,
    )
    blocking_gaps.extend(branch_gaps)
    expected_ref_shas = _string_mapping(context.get('public_ref_shas'))
    proof_refs, public_ref_gaps = _publication_public_ref_proofs(
        repo_root,
        branch=branch,
        branch_ref_exists=branch_ref_exists,
        expected_ref_shas=expected_ref_shas,
    )
    blocking_gaps.extend(public_ref_gaps)
    return proof_refs, blocking_gaps


def _publication_base_blocking_gaps(
    closeout_plan: dict[str, object],
    *,
    context: Mapping[str, object],
) -> list[str]:
    blocking_gaps: list[str] = []
    if not bool(closeout_plan.get('closeout_ready')):
        blocking_gaps.append('local_task_complete')
    if bool(context.get('workspace_dirty')):
        blocking_gaps.append('workspace_clean')
    return blocking_gaps


def _completion_task_identity(
    closeout_plan: dict[str, object],
    *,
    task_branch: str,
) -> tuple[str, str]:
    branch = _task_branch_from_closeout_plan(closeout_plan) or _normalize_task_branch(task_branch)
    task_id = text_token(closeout_plan.get('task_id')) or text_token(
        closeout_plan.get('subject_id')
    )
    if not task_id and branch.startswith('task/'):
        task_id = branch.removeprefix('task/')
    return task_id, branch


def _chronicle_rows(root: Path) -> tuple[Mapping[str, object], ...]:
    return tuple(load_transition_chronicle_rows(root / CHRONICLE_JSONL_REL))


def _chronicle_refs_for_task(
    context: Mapping[str, object],
    *,
    task_id: str,
    task_branch: str,
) -> list[str]:
    rows = context.get('chronicle_rows')
    if not isinstance(rows, Sequence):
        return []
    refs: list[str] = []
    for row in rows:
        if not isinstance(row, Mapping):
            continue
        if not _chronicle_row_matches_task(row, task_id=task_id, task_branch=task_branch):
            continue
        refs.append(_chronicle_ref(row, task_id=task_id, task_branch=task_branch))
        if len(refs) >= CHRONICLE_REF_PREVIEW_LIMIT:
            break
    return _unique_tokens(refs)


def _chronicle_row_matches_task(
    row: Mapping[str, object],
    *,
    task_id: str,
    task_branch: str,
) -> bool:
    if task_id and task_id in {
        _chronicle_row_text(row, 'task_id'),
        _chronicle_payload_text(row, 'task_id'),
        _task_id_from_branch(_chronicle_row_text(row, 'task_branch')),
        _task_id_from_branch(_chronicle_payload_text(row, 'task_branch')),
    }:
        return True
    return bool(
        task_branch
        and task_branch
        in {
            _chronicle_row_text(row, 'task_branch'),
            _chronicle_payload_text(row, 'task_branch'),
        }
    )


def _chronicle_ref(
    row: Mapping[str, object],
    *,
    task_id: str,
    task_branch: str,
) -> str:
    event_id = _chronicle_row_text(row, 'event_id') or _chronicle_payload_text(row, 'event_id')
    if event_id:
        return f'{_CHRONICLE_EVIDENCE_REF}#event_id={event_id}'
    row_task_id = (
        task_id
        or _chronicle_row_text(row, 'task_id')
        or _chronicle_payload_text(
            row,
            'task_id',
        )
    )
    if row_task_id:
        return f'{_CHRONICLE_EVIDENCE_REF}#task={row_task_id}'
    row_task_branch = (
        task_branch
        or _chronicle_row_text(
            row,
            'task_branch',
        )
        or _chronicle_payload_text(row, 'task_branch')
    )
    if row_task_branch:
        return f'{_CHRONICLE_EVIDENCE_REF}#task_branch={row_task_branch}'
    return _CHRONICLE_EVIDENCE_REF


def _chronicle_row_text(row: Mapping[str, object], field: str) -> str:
    return text_token(row.get(field))


def _chronicle_payload_text(row: Mapping[str, object], field: str) -> str:
    payload = row.get('payload')
    if not isinstance(payload, Mapping):
        return ''
    return text_token(payload.get(field))


def _task_id_from_branch(branch: str) -> str:
    token = _normalize_task_branch(branch)
    if token.startswith('task/'):
        return token.removeprefix('task/')
    return ''


def _publication_task_branch_state(
    closeout_plan: dict[str, object],
    *,
    repo_root: Path,
    task_branch: str,
) -> tuple[str, bool, list[str]]:
    branch = _normalize_task_branch(task_branch) or _task_branch_from_closeout_plan(closeout_plan)
    if not branch:
        return branch, False, ['task_branch']
    if not branch.startswith('task/'):
        return branch, False, ['task_branch_role']
    if not _git_local_task_branch_exists(repo_root, branch):
        return branch, False, ['task_branch_ref']
    return branch, True, []


def _publication_public_ref_proofs(
    repo_root: Path,
    *,
    branch: str,
    branch_ref_exists: bool,
    expected_ref_shas: Mapping[str, str],
) -> tuple[list[str], list[str]]:
    proof_refs: list[str] = []
    blocking_gaps: list[str] = []
    for public_ref, git_ref in _PUBLICATION_PUBLIC_REFS.items():
        if public_ref not in expected_ref_shas:
            blocking_gaps.append(f'{public_ref}_published_ref')
            continue
        proof_refs.append(f'{git_ref}@{expected_ref_shas[public_ref][:12]}')
        if branch_ref_exists:
            if _git_is_ancestor(repo_root, older=branch, newer=git_ref):
                proof_refs.append(f'git merge-base --is-ancestor {branch} {git_ref}')
            else:
                blocking_gaps.append(f'{public_ref}_contains_task_branch')
    return proof_refs, blocking_gaps


def _repo_is_git_checkout(root: Path) -> bool:
    return (root / '.git').exists()


def _git_worktree_dirty(root: Path) -> bool:
    return git_is_dirty(root) is not False


def _git_local_task_branch_exists(root: Path, branch: str) -> bool:
    return git_ref_exists(root, f'refs/heads/{branch}')


def _git_is_ancestor(root: Path, *, older: str, newer: str) -> bool:
    try:
        return git_is_ancestor(root, older=older, newer=newer)
    except RuntimeError:
        return False


def _current_public_ref_shas(root: Path) -> dict[str, str]:
    return {
        public_ref: sha
        for public_ref, git_ref in _PUBLICATION_PUBLIC_REFS.items()
        for sha in [_git_ref_sha(root, git_ref)]
        if sha
    }


def _git_ref_sha(root: Path, ref: str) -> str:
    result = run_command(
        ['git', 'rev-parse', ref],
        cwd=root,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        encoding='utf-8',
    )
    if not command_ok(result):
        return ''
    return command_stdout(result).strip()


def _remote_ci_public_ref_success_gap(
    root: Path,
    *,
    expected_ref_shas: Mapping[str, str],
) -> str:
    if not expected_ref_shas:
        return 'remote_ci_public_ref_success'
    evidence_path = root / _REMOTE_CI_EVIDENCE_REF
    if not evidence_path.is_file():
        return 'remote_ci_evidence'
    rows = _remote_ci_rows(evidence_path)
    detail = remote_ci_public_ref_success_gap_detail_from_rows(
        rows,
        expected_ref_shas=expected_ref_shas,
    )
    return 'remote_ci_public_ref_success' if detail else ''


def _remote_ci_rows(path: Path) -> Sequence[Mapping[str, object]]:
    return load_jsonl_mappings(path, skip_invalid=True)


def _task_branch_from_closeout_plan(closeout_plan: dict[str, object]) -> str:
    rollback_boundary = text_token(closeout_plan.get('rollback_boundary'))
    if rollback_boundary.startswith('branch:'):
        return _normalize_task_branch(rollback_boundary.split(':', 1)[1].strip())
    return ''


def _normalize_task_branch(value: object) -> str:
    token = text_token(value)
    if token.startswith('refs/heads/'):
        return token.removeprefix('refs/heads/')
    return token


def _string_mapping(value: object) -> dict[str, str]:
    if not isinstance(value, Mapping):
        return {}
    result: dict[str, str] = {}
    for key, item in value.items():
        key_token = text_token(key)
        item_token = text_token(item)
        if key_token and item_token:
            result[key_token] = item_token
    return result


def _unique_tokens(values: Sequence[str]) -> list[str]:
    tokens: list[str] = []
    seen = set()
    for value in values:
        token = text_token(value)
        if not token or token in seen:
            continue
        seen.add(token)
        tokens.append(token)
    return tokens
