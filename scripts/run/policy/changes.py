"""Resolve changed-file scope and changed-only fallbacks."""

# ============================================================================
# Imports
# ============================================================================

from types import SimpleNamespace
from typing import Callable
from typing import Dict
from typing import List
from typing import Optional

from di_effect_tooling.evidence.session import EvidenceSession
from di_effect_tooling.evidence.session import record_assumption
from di_effect_tooling.git.commands import git_changed_files
from di_effect_tooling.git.commands import resolve_diff_base
from scripts.run.policy.change_flags import build_change_flags
from scripts.run.policy.change_flags import resolve_cli_change_flags

# ============================================================================
# Public API
# ============================================================================


def resolve_changed(root, args: SimpleNamespace) -> tuple:
    """Resolve changed files and derived flags for scoped runs."""
    return _resolve_changed(root, args)


def resolve_docs_scoped_files(root, args: SimpleNamespace, changed_files: Optional[List[str]]):
    """Resolve markdown/doc-only changed scope."""
    return _resolve_docs_scoped_files(root, args, changed_files)


def handle_changed_only(
    args: SimpleNamespace,
    changed_files: Optional[List[str]],
    change_flags: Dict[str, bool],
    docs_scoped_files: Optional[List[str]],
    root,
    steps: List[dict],
    evidence: EvidenceSession,
    build_steps: Callable[..., List[dict]],
) -> tuple:
    """Fallback from changed-only to full mode when diff is unavailable."""
    return _handle_changed_only(
        args,
        changed_files,
        change_flags,
        docs_scoped_files,
        root,
        steps,
        evidence,
        build_steps,
    )


# ============================================================================
# Helpers
# ============================================================================


def _resolve_changed(root, args: SimpleNamespace) -> tuple:
    """Resolve changed files and derived flags for scoped runs."""
    changed_files: Optional[List[str]] = None
    change_flags: Dict[str, bool] = {}
    if args.changed_only or args.docs_changed_only or args.mypy_changed_only:
        changed_files = git_changed_files(root, args.base, args.head)
        if changed_files is not None:
            change_flags = build_change_flags(changed_files)
            change_flags.update(resolve_cli_change_flags(root, changed_files))
    return changed_files, change_flags


def _resolve_docs_scoped_files(
    root, args: SimpleNamespace, changed_files: Optional[List[str]]
):
    """Resolve markdown/doc-only changed scope."""
    if not args.docs_changed_only:
        return None
    if changed_files is not None:
        return changed_files
    base = resolve_diff_base(root, args.base)
    return git_changed_files(root, base, args.head)


def _handle_changed_only(
    args: SimpleNamespace,
    changed_files: Optional[List[str]],
    change_flags: Dict[str, bool],
    docs_scoped_files: Optional[List[str]],
    root,
    steps: List[dict],
    evidence: EvidenceSession,
    build_steps: Callable[..., List[dict]],
) -> tuple:
    """Fallback from changed-only to full mode when diff is unavailable."""
    if not args.changed_only:
        return changed_files, change_flags, docs_scoped_files, steps
    if changed_files is None:
        evidence.emit('Unable to compute changed files; running full policy gates.')
        record_assumption(
            evidence.evidence_dir,
            context='changed-only requested but git diff unavailable',
            decision='run full policy gates',
            alternatives=['retry with explicit --base/--head'],
            reason='avoid skipping gates when diff is unavailable',
            revisit=True,
        )
        args.changed_only = False
        change_flags = {}
        steps = build_steps(
            args.changed_only,
            args.base,
            args.head,
            root,
            None,
            docs_scoped_files,
            args.docs_changed_only,
            args.mypy_changed_only,
            args.cli_changed_only,
            change_flags,
            args.policy_mode,
            args.mermaid_jobs,
            args.mermaid_cache,
            args.mermaid_config,
        )
        return None, change_flags, docs_scoped_files, steps
    evidence.emit(f'changed_files={len(changed_files)}')
    return changed_files, change_flags, docs_scoped_files, steps
