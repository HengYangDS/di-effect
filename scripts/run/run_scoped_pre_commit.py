"""Run file-scoped pre-commit hooks without whole-repo git diff probes.

Responsibility: Reuse pre-commit hook environments while replacing repository-wide diff checks
with scope-local file snapshots for fast-lane runs.
Usage: python -m scripts.run.run_scoped_pre_commit --config .pre-commit-fast.yaml
Boundary: Intended for file-scoped runs where hook-applied modifications are limited to the
resolved scope files.
"""

# ============================================================================
# Imports
# ============================================================================

import argparse
import contextlib
import hashlib
import os
import sys
from pathlib import Path
from typing import Iterator
from typing import List
from typing import Optional
from typing import Sequence

from pre_commit.commands import run as pre_commit_run
from pre_commit.store import Store

from di_effect_tooling.cli.output import emit_line
from di_effect_tooling.git.commands import git_changed_files
from di_effect_tooling.repo.bootstrap import bootstrap_script
from di_effect_tooling.repo.root import repo_root

# ============================================================================
# Config
# ============================================================================

SCRIPT_ROOT = bootstrap_script(Path(__file__))
DEFAULT_CONFIG_RELATIVE = Path('.pre-commit-fast.yaml')

# ============================================================================
# Helpers
# ============================================================================


def _parse_args(argv: Sequence[str]) -> argparse.Namespace:
    """Parse CLI args for one scoped pre-commit invocation."""
    parser = argparse.ArgumentParser(
        prog='python -m scripts.run.run_scoped_pre_commit',
        description='Run pre-commit on a file-scoped manifest without repository-wide git diff probes.',
    )
    parser.add_argument(
        '--config',
        default=DEFAULT_CONFIG_RELATIVE.as_posix(),
        help='Config file path. Defaults to .pre-commit-fast.yaml.',
    )
    parser.add_argument(
        '--hook-stage',
        default='pre-commit',
        help='Hook stage passed through to pre-commit.',
    )
    parser.add_argument(
        '--hook',
        default=None,
        help='Optional specific hook id or alias.',
    )
    parser.add_argument(
        '--files',
        nargs='*',
        default=[],
        help='Explicit repo-relative files. Falls back to DI_EFFECT_CHANGED_FILES_MANIFEST scope.',
    )
    parser.add_argument(
        '--verbose',
        action='store_true',
        help='Enable verbose pre-commit hook output.',
    )
    parser.add_argument(
        '--color',
        action='store_true',
        help='Enable colorized pre-commit output.',
    )
    parser.add_argument(
        '--fail-fast',
        action='store_true',
        help='Stop after the first failing hook.',
    )
    parser.add_argument(
        '--show-diff-on-failure',
        action='store_true',
        help='Let pre-commit print the final git diff on failure.',
    )
    return parser.parse_args(list(argv))


def _normalize_scope_files(paths: Sequence[str]) -> List[str]:
    """Return ordered unique repo-relative scope files."""
    normalized: List[str] = []
    seen = set()
    for raw in paths:
        token = str(raw or '').strip().replace('\\', '/')
        if not token or token in seen:
            continue
        seen.add(token)
        normalized.append(token)
    return normalized


def _resolve_scope_files(root: Path, explicit_files: Sequence[str]) -> Optional[List[str]]:
    """Resolve the file scope from explicit args or the shared changed-files manifest."""
    normalized = _normalize_scope_files(explicit_files)
    if normalized:
        return normalized
    changed = git_changed_files(root, base=None, head=None, include_untracked=False)
    if changed is None:
        return None
    if not changed:
        return []
    return _normalize_scope_files(changed)


def _resolve_config_path(root: Path, raw: str) -> str:
    """Return an absolute config file path for pre-commit."""
    candidate = Path(raw)
    if not candidate.is_absolute():
        candidate = root / candidate
    return str(candidate.resolve())


def _scope_entry_bytes(path: Path) -> bytes:
    """Return one stable file-state payload for the scope snapshot."""
    if not os.path.lexists(path):
        return b'missing\0'
    if path.is_symlink():
        target = os.readlink(path)
        return f'symlink\0{target}\0'.encode('utf-8', errors='surrogateescape')
    if path.is_dir():
        return b'directory\0'
    data = path.read_bytes()
    stat_result = path.stat()
    payload = '{0:o}\0{1}\0{2}\0'.format(
        stat_result.st_mode,
        stat_result.st_size,
        hashlib.sha256(data).hexdigest(),
    )
    return payload.encode('utf-8', errors='surrogateescape')


def _build_scope_snapshot(root: Path, scope_files: Sequence[str]) -> bytes:
    """Return one stable scope snapshot used for hook-applied modification detection."""
    digest = hashlib.sha256()
    for rel_path in _normalize_scope_files(scope_files):
        digest.update(rel_path.encode('utf-8', errors='surrogateescape'))
        digest.update(b'\0')
        digest.update(_scope_entry_bytes(root / rel_path))
    return digest.digest()


@contextlib.contextmanager
def _patch_scope_diff(root: Path, scope_files: Sequence[str]) -> Iterator[None]:
    """Patch pre-commit diff probes to use a scope-local snapshot."""
    original = pre_commit_run._get_diff

    def _scoped_diff() -> bytes:
        return _build_scope_snapshot(root, scope_files)

    pre_commit_run._get_diff = _scoped_diff
    try:
        yield
    finally:
        pre_commit_run._get_diff = original


def _build_run_args(parsed: argparse.Namespace, scope_files: Sequence[str]) -> argparse.Namespace:
    """Build the argparse namespace expected by pre_commit.commands.run.run."""
    return argparse.Namespace(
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
    run_args: argparse.Namespace,
    scope_files: Sequence[str],
) -> int:
    """Run pre-commit with scope-local diff detection."""
    with _patch_scope_diff(root, scope_files):
        return int(pre_commit_run.run(config_file, Store(), run_args, environ=os.environ))


# ============================================================================
# Main
# ============================================================================


def main(argv: Optional[Sequence[str]] = None) -> int:
    """CLI entrypoint."""
    parsed = _parse_args(list(argv) if argv is not None else sys.argv[1:])
    root = repo_root()
    os.chdir(root)
    scope_files = _resolve_scope_files(root, parsed.files)
    if scope_files is None:
        emit_line('Scoped pre-commit failed: unable to resolve file scope.')
        return 2
    if not scope_files:
        emit_line('Scoped pre-commit skipped: no files in scope.')
        return 0
    config_file = _resolve_config_path(root, parsed.config)
    run_args = _build_run_args(parsed, scope_files)
    return _run_scoped_pre_commit(
        root=root,
        config_file=config_file,
        run_args=run_args,
        scope_files=scope_files,
    )


if __name__ == '__main__':
    raise SystemExit(main())
