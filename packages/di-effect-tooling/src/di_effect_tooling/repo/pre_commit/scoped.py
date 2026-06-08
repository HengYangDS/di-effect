"""Package-owned runtime for scoped pre-commit execution.

Responsibility: resolve scoped pre-commit file inputs, patch diff probes to scope-local snapshots, and execute pre-commit with repo-standard defaults.
Usage: call `run(args)` from stable script wrappers or package workflows.
Boundary: file-scoped pre-commit execution only; stable public entrypoint stays in the command plane.
"""

# ============================================================================
# Imports
# ============================================================================

import contextlib
import os
import sys
from collections.abc import Iterator
from collections.abc import Sequence
from pathlib import Path
from typing import TYPE_CHECKING
from typing import Any
from typing import cast

from di_effect_core.runtime.fingerprints.content import digest_bytes
from di_effect_core.runtime.fingerprints.content import digest_chunks
from di_effect_tooling.cli.reporting.output import emit_line
from di_effect_tooling.repo.runtime.arguments.namespace import RuntimeNamespace
from di_effect_tooling.repo.runtime.changed_scope.scope_materialization import (
    require_frontloaded_changed_scope_paths,
)
from di_effect_tooling.repo.runtime.paths.root import repo_root

if TYPE_CHECKING:
    from argparse import Namespace

# ============================================================================
# Types and Constants
# ============================================================================

DEFAULT_CONFIG_RELATIVE = Path('.pre-commit-fast.yaml')
pre_commit_run: Any = None
Store: Any = None
try:
    from pre_commit.commands import run as _pre_commit_run_module
    from pre_commit.store import Store as _PreCommitStore
except ImportError:
    pre_commit_run = None
    Store = None
else:
    pre_commit_run = _pre_commit_run_module
    Store = _PreCommitStore

# ============================================================================
# Public API
# ============================================================================


def run(args: RuntimeNamespace) -> int:
    """Execute the scoped pre-commit flow."""
    root = repo_root()
    os.chdir(root)
    scope_files = _resolve_scope_files(root, args.files)
    if scope_files is None:
        emit_line('Scoped pre-commit failed: unable to resolve file scope.')
        return 2
    if not scope_files:
        emit_line('Scoped pre-commit skipped: no files in scope.')
        return 0
    config_file = _resolve_config_path(root, args.config)
    run_args = _build_run_args(args, scope_files)
    return _run_scoped_pre_commit(
        root=root,
        config_file=config_file,
        run_args=run_args,
        scope_files=scope_files,
    )


# ============================================================================
# Private Helpers
# ============================================================================


def _normalize_scope_files(paths: Sequence[str]) -> list[str]:
    normalized: list[str] = []
    seen = set()
    for raw in paths:
        token = str(raw or '').strip().replace('\\', '/')
        if not token or token in seen:
            continue
        seen.add(token)
        normalized.append(token)
    return normalized


def _resolve_scope_files(root: Path, explicit_files: Sequence[str]) -> list[str] | None:
    normalized = _normalize_scope_files(explicit_files)
    if normalized:
        return normalized
    try:
        changed = require_frontloaded_changed_scope_paths(root)
    except RuntimeError:
        return None
    if not changed:
        return []
    return _normalize_scope_files(list(changed))


def _resolve_config_path(root: Path, raw: str) -> str:
    candidate = Path(raw)
    if not candidate.is_absolute():
        candidate = root / candidate
    return str(candidate.resolve())


def _scope_entry_bytes(path: Path) -> bytes:
    if not os.path.lexists(path):
        return b'missing\0'
    if path.is_symlink():
        target = Path(path).readlink()
        return f'symlink\0{target}\0'.encode('utf-8', errors='surrogateescape')
    if path.is_dir():
        return b'directory\0'
    data = path.read_bytes()
    stat_result = path.stat()
    payload = f'{stat_result.st_mode:o}\0{stat_result.st_size}\0{digest_bytes(data)}\0'
    return payload.encode('utf-8', errors='surrogateescape')


def _build_scope_snapshot(root: Path, scope_files: Sequence[str]) -> bytes:
    return bytes.fromhex(digest_chunks(_iter_scope_snapshot_chunks(root, scope_files)))


def _iter_scope_snapshot_chunks(root: Path, scope_files: Sequence[str]) -> Iterator[bytes]:
    for rel_path in _normalize_scope_files(scope_files):
        yield rel_path.encode('utf-8', errors='surrogateescape')
        yield b'\0'
        yield _scope_entry_bytes(root / rel_path)


@contextlib.contextmanager
def _patch_scope_diff(
    pre_commit_run_module: object,
    root: Path,
    scope_files: Sequence[str],
) -> Iterator[None]:
    pre_commit_dynamic = cast('Any', pre_commit_run_module)
    original = pre_commit_dynamic._get_diff

    def _scoped_diff() -> bytes:
        return _build_scope_snapshot(root, scope_files)

    pre_commit_dynamic._get_diff = _scoped_diff
    try:
        yield
    finally:
        pre_commit_dynamic._get_diff = original


def _build_run_args(parsed: RuntimeNamespace, scope_files: Sequence[str]) -> RuntimeNamespace:
    return RuntimeNamespace(
        all_files=False,
        checkout_type=None,
        color=bool(parsed.color),
        commit_msg_filename=None,
        commit_object_name=None,
        fail_fast=bool(parsed.fail_fast),
        files=list(scope_files),
        from_ref=None,
        hook=parsed.hook,
        hook_stage=str(parsed.hook_stage),
        is_squash_merge=None,
        local_branch=None,
        pre_rebase_branch=None,
        pre_rebase_upstream=None,
        prepare_commit_message_source=None,
        remote_branch=None,
        remote_name=None,
        remote_url=None,
        rewrite_command=None,
        show_diff_on_failure=bool(parsed.show_diff_on_failure),
        to_ref=None,
        verbose=bool(parsed.verbose),
    )


def _run_scoped_pre_commit(
    *,
    root: Path,
    config_file: str,
    run_args: RuntimeNamespace,
    scope_files: Sequence[str],
) -> int:
    runtime = _pre_commit_runtime()
    if runtime is None:
        emit_line(_missing_pre_commit_dependency_message())
        return 2
    pre_commit_run_module, store_factory = runtime
    with _patch_scope_diff(pre_commit_run_module, root, scope_files):
        return int(
            pre_commit_run_module.run(
                config_file,
                store_factory(),
                cast('Namespace', run_args),
                environ=os.environ,
            )
        )


def _pre_commit_runtime() -> tuple[Any, Any] | None:
    if pre_commit_run is None or Store is None:
        return None
    return cast('Any', pre_commit_run), Store


def _missing_pre_commit_dependency_message() -> str:
    return (
        'Pre-commit command failed: missing optional dependency pre_commit '
        f'(python={sys.executable}); use a Python lane with pre-commit installed.'
    )
