"""Fail if non-canonical artifacts exist at repo root."""

# ============================================================================
# Imports
# ============================================================================

import os
from pathlib import Path
from typing import List
from typing import Tuple

from di_effect_stdlib.io.path_scan import iter_paths_by_root_glob
from di_effect_tooling.cli.check_reporting import emit_check_failure_report
from di_effect_tooling.cli.check_reporting import emit_check_notice
from di_effect_tooling.cli.check_reporting import emit_check_success
from di_effect_tooling.repo.bootstrap import bootstrap_script
from di_effect_tooling.repo.root import repo_root
from di_effect_tooling.repo.root_artifacts_policy import ROOT_ARTIFACTS
from di_effect_tooling.repo.root_artifacts_policy import ROOT_GLOBS
from di_effect_tooling.repo.root_artifacts_policy import ROOT_MEMORY_PLACEHOLDER_GLOBS
from di_effect_tooling.repo.root_artifacts_policy import ROOT_PRESERVE_FIRST_ARTIFACTS
from di_effect_tooling.repo.root_artifacts_policy import ROOT_SQLITE_GLOBS

# ============================================================================
# Config
# ============================================================================

SCRIPT_ROOT = bootstrap_script(Path(__file__))
_TRANSIENT_ROOT_PYCACHE_DIR = '__pycache__'
_TRANSIENT_ROOT_PYCACHE_PREFIX = 'sitecustomize.'
_TRANSIENT_ROOT_PYCACHE_SUFFIX = '.pyc'
_PRESERVE_FIRST_ROOT_ARTIFACTS = frozenset(ROOT_PRESERVE_FIRST_ARTIFACTS)

# ============================================================================
# Helpers
# ============================================================================


def _collect_root_artifacts(root: Path) -> List[Path]:
    """Collect root artifacts and root-level state-file pollution."""
    patterns = (
        list(ROOT_ARTIFACTS)
        + list(ROOT_GLOBS)
        + list(ROOT_SQLITE_GLOBS)
        + list(ROOT_MEMORY_PLACEHOLDER_GLOBS)
        + list(ROOT_PRESERVE_FIRST_ARTIFACTS)
    )
    return iter_paths_by_root_glob(root, patterns)


def _is_locked_memory_placeholder(path: Path) -> bool:
    """Return True when a MEMORY_DB_PATH root artifact is actively locked."""
    if 'MEMORY_DB_PATH' not in path.name:
        return False
    if os.name != 'nt':
        return False
    try:
        with path.open('rb+'):
            return False
    except PermissionError:
        return True
    except OSError:
        return False


def _is_transient_root_pycache(path: Path) -> bool:
    """Return True when a root ``__pycache__`` only contains ``sitecustomize`` bytecode."""
    if path.name != _TRANSIENT_ROOT_PYCACHE_DIR or not path.is_dir():
        return False
    try:
        children = sorted(path.iterdir())
    except OSError:
        return False
    if not children:
        return True
    for child in children:
        if not child.is_file():
            return False
        if not child.name.startswith(_TRANSIENT_ROOT_PYCACHE_PREFIX):
            return False
        if not child.name.endswith(_TRANSIENT_ROOT_PYCACHE_SUFFIX):
            return False
    return True


def _cleanup_transient_root_pycache(path: Path) -> bool:
    """Remove one transient root ``__pycache__`` when it only holds startup bytecode."""
    if not _is_transient_root_pycache(path):
        return False
    try:
        children = sorted(path.iterdir())
    except OSError:
        return False
    for child in children:
        try:
            child.unlink()
        except OSError:
            return False
    try:
        path.rmdir()
    except OSError:
        return False
    return True


def _split_offenders(offenders: List[Path]) -> Tuple[List[Path], List[Path]]:
    """Split root offenders into hard failures and deferred transient/locked items."""
    hard_fail: List[Path] = []
    deferred: List[Path] = []
    for path in offenders:
        if _is_locked_memory_placeholder(path):
            deferred.append(path)
            continue
        if _is_transient_root_pycache(path):
            if _cleanup_transient_root_pycache(path):
                continue
            deferred.append(path)
            continue
        hard_fail.append(path)
    return hard_fail, deferred


def _deferred_notice(paths: List[Path], root: Path) -> str:
    """Return one compact deferred-artifact notice."""
    labels = [path.relative_to(root).as_posix() for path in paths]
    preview = ', '.join(labels[:3])
    if len(labels) > 3:
        preview = '{0}, +{1} more'.format(preview, len(labels) - 3)
    return (
        'deferred {0} transient or locked root artifact(s): {1}; '
        'rerun after startup or lock holder exits'
    ).format(len(labels), preview)


def _failure_hint(paths: List[Path], root: Path) -> str:
    """Return the remediation hint for one failing root-artifact set."""
    preserve_first = sorted(
        {
            path.relative_to(root).as_posix()
            for path in paths
            if path.relative_to(root).as_posix() in _PRESERVE_FIRST_ROOT_ARTIFACTS
        }
    )
    if preserve_first:
        preview = ', '.join(preserve_first)
        return (
            'preserve hidden IDE state first: run '
            '`python -m scripts.git.recover_ide_shelf` to archive/apply {0} into the '
            'correct task worktree, then delete it explicitly; RUN-51 skips preserve-first '
            'artifacts'
        ).format(preview)
    return 'use var/ and RUN-51 to clean root artifacts'


# ============================================================================
# Main
# ============================================================================


def main() -> int:
    """CLI entrypoint."""
    root = repo_root()
    offenders = _collect_root_artifacts(root)
    hard_fail, deferred = _split_offenders(offenders)
    if hard_fail:
        emit_check_failure_report(
            'Root artifact check',
            issues=[path.relative_to(root).as_posix() for path in hard_fail],
            hint=_failure_hint(hard_fail, root),
        )
        return 1
    if deferred:
        emit_check_notice('Root artifact check', notice=_deferred_notice(deferred, root))
        return 0
    emit_check_success('Root artifact check')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
