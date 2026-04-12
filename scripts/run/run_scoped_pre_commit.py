"""Run file-scoped pre-commit hooks without whole-repo git diff probes.

Responsibility: Reuse pre-commit hook environments while replacing repository-wide diff checks
with scope-local file snapshots for fast-lane runs.
Usage: python -m scripts.run.run_scoped_pre_commit --pre-commit-config .pre-commit-fast.yaml
Boundary: Intended for file-scoped runs where hook-applied modifications are limited to the
resolved scope files.
"""

# ============================================================================
# Imports
# ============================================================================

import contextlib
import hashlib
import os
from pathlib import Path
from types import SimpleNamespace
from typing import Iterator
from typing import List
from typing import Optional
from typing import Sequence

try:
    from pre_commit.commands import run as pre_commit_run
    from pre_commit.store import Store
except ImportError:

    class _PreCommitRunStub(object):
        """Minimal pre-commit runtime stub for tests without the dependency."""

        @staticmethod
        def _get_diff() -> bytes:
            return b''

        @staticmethod
        def run(*_args, **_kwargs) -> int:
            raise ImportError('pre-commit is required to run scoped pre-commit hooks')

    pre_commit_run = _PreCommitRunStub()
    Store = None

from di_effect_tooling.cli.config import CONFIG_OPTION
from di_effect_tooling.cli.config import CONFIG_SECTION_OPTION
from di_effect_tooling.cli.config import LOG_JSON_OPTION
from di_effect_tooling.cli.config import apply_cli_options
from di_effect_tooling.cli.output import emit_line
from di_effect_tooling.cli.runtime import run_app
from di_effect_tooling.cli.runtime import typer
from di_effect_tooling.git.commands import git_changed_files
from di_effect_tooling.repo.bootstrap import bootstrap_script
from di_effect_tooling.repo.root import repo_root

# ============================================================================
# Config
# ============================================================================

SCRIPT_ROOT = bootstrap_script(Path(__file__))
DEFAULT_CONFIG_RELATIVE = Path('.pre-commit-fast.yaml')

# ============================================================================
# CLI
# ============================================================================

app = typer.Typer(
    help='Run pre-commit on a file-scoped manifest without repository-wide git diff probes.',
    add_completion=False,
    context_settings={'allow_extra_args': True},
)

PRE_COMMIT_CONFIG_OPTION = typer.Option(
    DEFAULT_CONFIG_RELATIVE.as_posix(),
    '--pre-commit-config',
    help='Pre-commit config file path. Defaults to .pre-commit-fast.yaml.',
)

HOOK_STAGE_OPTION = typer.Option(
    'pre-commit',
    '--hook-stage',
    help='Hook stage passed through to pre-commit.',
)

HOOK_OPTION = typer.Option(
    None,
    '--hook',
    help='Optional specific hook id or alias.',
)

FILES_OPTION = typer.Option(
    None,
    '--files',
    help='Explicit repo-relative file. Repeat the option to pass multiple files.',
)

VERBOSE_OPTION = typer.Option(
    False,
    '--verbose',
    help='Enable verbose pre-commit hook output.',
)

COLOR_OPTION = typer.Option(
    False,
    '--color',
    help='Enable colorized pre-commit output.',
)

FAIL_FAST_OPTION = typer.Option(
    False,
    '--fail-fast',
    help='Stop after the first failing hook.',
)

SHOW_DIFF_ON_FAILURE_OPTION = typer.Option(
    False,
    '--show-diff-on-failure',
    help='Let pre-commit print the final git diff on failure.',
)


@app.command()
def run(
    ctx: typer.Context,
    pre_commit_config: str = PRE_COMMIT_CONFIG_OPTION,
    hook_stage: str = HOOK_STAGE_OPTION,
    hook: Optional[str] = HOOK_OPTION,
    files: Optional[List[str]] = FILES_OPTION,
    verbose: bool = VERBOSE_OPTION,
    color: bool = COLOR_OPTION,
    fail_fast: bool = FAIL_FAST_OPTION,
    show_diff_on_failure: bool = SHOW_DIFF_ON_FAILURE_OPTION,
    config_path: Optional[str] = CONFIG_OPTION,
    config_section: Optional[str] = CONFIG_SECTION_OPTION,
    log_json: bool = LOG_JSON_OPTION,
) -> int:
    """Run one scoped pre-commit invocation."""
    args = SimpleNamespace(
        config=pre_commit_config,
        hook_stage=hook_stage,
        hook=hook,
        files=_resolve_cli_files(ctx, files),
        verbose=verbose,
        color=color,
        fail_fast=fail_fast,
        show_diff_on_failure=show_diff_on_failure,
    )
    apply_cli_options(
        ctx,
        args,
        config_path=config_path,
        config_section=config_section,
        log_json=log_json,
        script_path=Path(__file__),
    )
    return _run(args)


# ============================================================================
# Helpers
# ============================================================================


def _resolve_cli_files(ctx: typer.Context, files: Optional[List[str]]) -> List[str]:
    """Resolve explicit files from Typer options and legacy trailing tokens."""
    explicit = list(files or [])
    trailing = [str(token) for token in list(ctx.args or []) if str(token)]
    if not trailing:
        return explicit
    unsupported = [token for token in trailing if token.startswith('-')]
    if unsupported:
        message = 'Unexpected extra option(s): {0}. Use repeated --files entries for explicit scope.'.format(
            ' '.join(unsupported)
        )
        raise ValueError(message)
    if not explicit:
        raise ValueError(
            'Unexpected positional arguments. Use --files to pass explicit scope files.'
        )
    return [*explicit, *trailing]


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
    pre_commit_runtime, _ = _require_pre_commit_runtime()
    original = pre_commit_runtime._get_diff

    def _scoped_diff() -> bytes:
        return _build_scope_snapshot(root, scope_files)

    pre_commit_runtime._get_diff = _scoped_diff
    try:
        yield
    finally:
        pre_commit_runtime._get_diff = original


def _build_run_args(parsed: SimpleNamespace, scope_files: Sequence[str]) -> SimpleNamespace:
    """Build the namespace expected by pre_commit.commands.run.run."""
    return SimpleNamespace(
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
    run_args: SimpleNamespace,
    scope_files: Sequence[str],
) -> int:
    """Run pre-commit with scope-local diff detection."""
    pre_commit_runtime, store_factory = _require_pre_commit_runtime()
    with _patch_scope_diff(root, scope_files):
        return int(
            pre_commit_runtime.run(config_file, store_factory(), run_args, environ=os.environ)
        )


def _require_pre_commit_runtime():
    """Return pre-commit runtime objects or raise an explicit ImportError."""
    if pre_commit_run is None or Store is None:
        raise ImportError('pre-commit is required to run scoped pre-commit hooks')
    return pre_commit_run, Store


def _run(parsed: SimpleNamespace) -> int:
    """Execute the scoped pre-commit flow."""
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
    try:
        return _run_scoped_pre_commit(
            root=root,
            config_file=config_file,
            run_args=run_args,
            scope_files=scope_files,
        )
    except ImportError as exc:
        emit_line('Scoped pre-commit failed: {0}.'.format(exc))
        return 2


# ============================================================================
# Main
# ============================================================================


def main(argv: Optional[List[str]] = None) -> int:
    """CLI entrypoint."""
    if argv is not None:
        import sys

        sys.argv = [sys.argv[0], *list(argv)]
    return run_app(app)


if __name__ == '__main__':
    raise SystemExit(main())
