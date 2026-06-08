"""Package-owned runtime for direct pre-commit execution.

Responsibility: execute canonical pre-commit runs without script wrappers.
Usage: call ``run(args)`` from tracked CLI surfaces.
Boundary: pre-commit invocation only; explicit scoped execution stays in ``repo.pre_commit.scoped``.
"""

# ============================================================================
# Imports
# ============================================================================

import os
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
