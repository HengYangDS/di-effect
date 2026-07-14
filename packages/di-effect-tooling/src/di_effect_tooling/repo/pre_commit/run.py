"""Package-owned runtime for direct pre-commit execution.

Responsibility: execute canonical pre-commit runs without script wrappers.
Usage: call ``run(args)`` from tracked CLI surfaces.
Boundary: pre-commit invocation only; explicit scoped execution stays in ``repo.pre_commit.scoped``.
"""

# ============================================================================
# Imports
# ============================================================================

import os
import sqlite3
import sys
from pathlib import Path
from typing import TYPE_CHECKING
from typing import Any
from typing import cast

from di_effect_tooling.cli.reporting.output import emit_line
from di_effect_tooling.repo.runtime.arguments.namespace import RuntimeNamespace
from di_effect_tooling.repo.runtime.paths.root import repo_root

if TYPE_CHECKING:
    from argparse import Namespace

# ============================================================================
# Types and Constants
# ============================================================================

DEFAULT_CONFIG_RELATIVE = Path('.pre-commit-fast.yaml')
FULL_CONFIG_RELATIVE = Path('.pre-commit-config.yaml')
pre_commit_run: Any = None
pre_commit_clientlib: Any = None
Store: Any = None
try:
    from pre_commit import clientlib as _pre_commit_clientlib
    from pre_commit.commands import run as _pre_commit_run_module
    from pre_commit.store import Store as _PreCommitStore
except ImportError:
    pre_commit_run = None
    pre_commit_clientlib = None
    Store = None
else:
    pre_commit_run = _pre_commit_run_module
    pre_commit_clientlib = _pre_commit_clientlib
    Store = _PreCommitStore

# ============================================================================
# Public API
# ============================================================================


def run(args: RuntimeNamespace) -> int:
    """Execute one direct pre-commit run."""
    root = repo_root()
    os.chdir(root)
    config_file = _resolve_config_path(root, str(args.config))
    run_args = _build_run_args(args)
    runtime = _pre_commit_runtime()
    if runtime is None:
        emit_line(_missing_pre_commit_dependency_message())
        return 2
    pre_commit_run_module, store_factory = runtime
    return int(
        pre_commit_run_module.run(
            config_file,
            store_factory(),
            cast('Namespace', run_args),
            environ=os.environ,
        )
    )


def offline_cache_preflight(config_path: Path) -> dict[str, object]:
    """Report whether every remote repository needed by a config is locally cached."""
    if pre_commit_clientlib is None or Store is None:
        return {
            'kind': 'offline_pre_commit_cache_preflight',
            'config': str(config_path),
            'state': 'offline_precommit_runtime_unavailable',
            'blocking': True,
            'missing': [],
        }
    cache_root = _pre_commit_cache_root()
    requirements = _remote_cache_requirements(config_path)
    cached_paths = _cached_repository_paths(cache_root)
    missing = [
        _cache_requirement_payload(requirement)
        for requirement in requirements
        if not _has_cached_repository(cached_paths, requirement)
    ]
    return {
        'kind': 'offline_pre_commit_cache_preflight',
        'config': str(config_path),
        'cache_root': str(cache_root),
        'state': 'offline_precommit_cache_missing' if missing else 'ready',
        'blocking': bool(missing),
        'missing': missing,
    }


# ============================================================================
# Private Helpers
# ============================================================================


def _resolve_config_path(root: Path, raw: str) -> str:
    candidate = Path(raw)
    if not candidate.is_absolute():
        candidate = root / candidate
    return str(candidate.resolve())


def _build_run_args(parsed: RuntimeNamespace) -> RuntimeNamespace:
    return RuntimeNamespace(
        all_files=bool(parsed.all_files),
        checkout_type=None,
        color=bool(parsed.color),
        commit_msg_filename=None,
        commit_object_name=None,
        fail_fast=bool(parsed.fail_fast),
        files=[],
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


def _pre_commit_runtime() -> tuple[Any, Any] | None:
    if pre_commit_run is None or Store is None:
        return None
    return cast('Any', pre_commit_run), Store


def _missing_pre_commit_dependency_message() -> str:
    return (
        'Pre-commit command failed: missing optional dependency pre_commit '
        f'(python={sys.executable}); use a Python lane with pre-commit installed.'
    )


def _pre_commit_cache_root() -> Path:
    if Store is None:
        return Path(os.environ.get('PRE_COMMIT_HOME', '~/.cache/pre-commit')).expanduser()
    return Path(Store.get_default_directory())


def _remote_cache_requirements(config_path: Path) -> list[tuple[str, str, tuple[str, ...]]]:
    if pre_commit_clientlib is None:
        return []
    config = pre_commit_clientlib.load_config(str(config_path))
    requirements: list[tuple[str, str, tuple[str, ...]]] = []
    for repo_config in config['repos']:
        repo = str(repo_config['repo'])
        if repo in {'local', 'meta'}:
            continue
        rev = str(repo_config['rev'])
        _append_requirement(requirements, repo, rev, ())
        for hook in repo_config['hooks']:
            dependencies = tuple(str(item) for item in hook.get('additional_dependencies', ()))
            _append_requirement(requirements, repo, rev, dependencies)
    return requirements


def _append_requirement(
    requirements: list[tuple[str, str, tuple[str, ...]]],
    repo: str,
    rev: str,
    dependencies: tuple[str, ...],
) -> None:
    requirement = (repo, rev, dependencies)
    if requirement not in requirements:
        requirements.append(requirement)


def _cached_repository_paths(cache_root: Path) -> dict[tuple[str, str], Path]:
    database_path = cache_root / 'db.db'
    if not database_path.is_file():
        return {}
    try:
        database_uri = f'{database_path.resolve().as_uri()}?mode=ro'
        with sqlite3.connect(database_uri, uri=True) as database:
            rows = database.execute('SELECT repo, ref, path FROM repos').fetchall()
    except sqlite3.Error:
        return {}
    return {(str(repo), str(rev)): Path(str(path)) for repo, rev, path in rows}


def _has_cached_repository(
    cached_paths: dict[tuple[str, str], Path],
    requirement: tuple[str, str, tuple[str, ...]],
) -> bool:
    repo, rev, dependencies = requirement
    if Store is None:
        return False
    cache_key = Store.db_repo_name(repo, dependencies)
    path = cached_paths.get((cache_key, rev))
    return path is not None and path.is_dir()


def _cache_requirement_payload(
    requirement: tuple[str, str, tuple[str, ...]],
) -> dict[str, object]:
    repo, rev, dependencies = requirement
    return {
        'repo': repo,
        'rev': rev,
        'additional_dependencies': list(dependencies),
    }
