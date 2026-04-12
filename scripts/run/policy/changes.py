"""Resolve changed-file scope and changed-only fallbacks."""

# ============================================================================
# Imports
# ============================================================================

import os
import time
from pathlib import Path
from types import SimpleNamespace
from typing import TYPE_CHECKING
from typing import Callable
from typing import Dict
from typing import List
from typing import Optional

from di_effect_tooling.evidence.session import EvidenceSession
from di_effect_tooling.evidence.session import record_assumption
from di_effect_tooling.git.commands import git_changed_files
from di_effect_tooling.git.commands import resolve_diff_base
from scripts.run.policy import change_flags as policy_change_flags

# ============================================================================
# Type Checking
# ============================================================================

if TYPE_CHECKING:
    from typing import Any

    configure_changed_scope_env: Any
    handle_changed_only: Any
    resolve_changed: Any
    resolve_docs_scoped_files: Any

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'configure_changed_scope_env',
    'handle_changed_only',
    'resolve_changed',
    'resolve_docs_scoped_files',
]

# ============================================================================
# Helpers
# ============================================================================

_CHANGED_FILES_MANIFEST_ENV = 'DI_EFFECT_CHANGED_FILES_MANIFEST'
_POLICY_CHANGED_FILES_MANIFEST_DIR = Path('var') / 'tmp' / 'policy'


def _configure_changed_scope_env(
    env: Dict[str, str],
    *,
    root: Path,
    changed_only: bool,
    changed_files: Optional[List[str]],
    evidence_dir: Optional[Path],
) -> Optional[Path]:
    """Apply or clear changed-scope manifest env for downstream policy steps."""
    env.pop(_CHANGED_FILES_MANIFEST_ENV, None)
    if not changed_only or changed_files is None:
        return None
    manifest_path = _write_changed_scope_manifest(
        root,
        changed_files,
        evidence_dir=evidence_dir,
    )
    env[_CHANGED_FILES_MANIFEST_ENV] = str(manifest_path)
    return manifest_path


def _write_changed_scope_manifest(
    root: Path,
    changed_files: List[str],
    *,
    evidence_dir: Optional[Path],
) -> Path:
    """Write one normalized changed-files manifest for downstream checks."""
    base_dir = (
        evidence_dir if evidence_dir is not None else root / _POLICY_CHANGED_FILES_MANIFEST_DIR
    )
    base_dir.mkdir(parents=True, exist_ok=True)
    filename = 'changed-files-{0}-{1}.txt'.format(os.getpid(), int(time.time() * 1000000))
    manifest_path = base_dir / filename
    items = _normalize_changed_files(changed_files)
    payload = '\n'.join(items)
    if payload:
        payload += '\n'
    with manifest_path.open('w', encoding='utf-8', newline='\n') as handle:
        handle.write(payload)
    return manifest_path


def _normalize_changed_files(changed_files: List[str]) -> List[str]:
    """Return ordered unique repo-relative changed paths for manifest emission."""
    items: List[str] = []
    seen = set()
    for raw in changed_files:
        normalized = str(raw or '').strip().replace('\\', '/')
        if not normalized or normalized in seen:
            continue
        seen.add(normalized)
        items.append(normalized)
    return items


def _resolve_changed(root, args: SimpleNamespace) -> tuple:
    """Resolve changed files and derived flags for scoped runs."""
    changed_files: Optional[List[str]] = None
    change_flags: Dict[str, bool] = {}
    if args.changed_only or args.docs_changed_only or args.mypy_changed_only:
        changed_files = git_changed_files(root, args.base, args.head)
        if changed_files is not None:
            change_flags = policy_change_flags.build_change_flags(changed_files)
            change_flags.update(policy_change_flags.resolve_cli_change_flags(root, changed_files))
    return changed_files, change_flags


def _resolve_docs_scoped_files(root, args: SimpleNamespace, changed_files: Optional[List[str]]):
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
    assumption_recorder: Callable[..., None] = record_assumption,
) -> tuple:
    """Fallback from changed-only to full mode when diff is unavailable."""
    if not args.changed_only:
        return changed_files, change_flags, docs_scoped_files, steps
    if changed_files is None:
        evidence.emit('Unable to compute changed files; running full policy gates.')
        assumption_recorder(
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


def __getattr__(name: str):
    """Expose stable change-scope helpers without public alias shims."""
    if name in {
        'configure_changed_scope_env',
        'handle_changed_only',
        'resolve_changed',
        'resolve_docs_scoped_files',
    }:
        return globals()['_' + name]
    raise AttributeError(name)


# ============================================================================
# Module State
# ============================================================================

globals()['configure_changed_scope_env'] = _configure_changed_scope_env
globals()['handle_changed_only'] = _handle_changed_only
globals()['resolve_changed'] = _resolve_changed
globals()['resolve_docs_scoped_files'] = _resolve_docs_scoped_files
