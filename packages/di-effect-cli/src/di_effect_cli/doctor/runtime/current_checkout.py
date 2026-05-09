"""Current-checkout routing helpers for doctor CLI entrypoints.

Responsibility: detect checkout drift and re-exec doctor CLI entrypoints from the active repo.
Usage: import from doctor CLI entrypoint surfaces that must route execution to the current checkout.
Boundary: subprocess re-exec plus repo-root detection only; command registration stays elsewhere.
"""

# ============================================================================
# Imports
# ============================================================================

import os
import sys
from pathlib import Path
from typing import Optional

from di_effect_tooling.process.commands.argv import build_repo_local_di_effect_command
from di_effect_tooling.process.commands.execution.run import run_command
from di_effect_tooling.process.commands.results.access import command_exit_code
from di_effect_tooling.repo.runtime.paths.pythonpath import apply_pythonpath
from di_effect_tooling.repo.runtime.paths.root import resolve_repo_root

# ============================================================================
# Types and Constants
# ============================================================================

ACTIVE_ROOT_ENV = 'DI_EFFECT_DOCTOR_ACTIVE_ROOT'

# ============================================================================
# Public API
# ============================================================================


def resolve_current_module_root(module_file: Path) -> Path:
    """Return the repo root that owns one imported doctor entrypoint module."""
    return resolve_repo_root(module_file)


def resolve_entrypoint_repo_root(module_root: Path) -> Path:
    """Resolve the checkout that should own the current doctor invocation."""
    candidate = resolve_repo_root(Path.cwd())
    if looks_like_checkout_root(candidate):
        return candidate
    return module_root


def looks_like_checkout_root(path: Path) -> bool:
    """Return whether one path looks like a repository checkout root."""
    return (
        path.is_dir()
        and (path / '.git').exists()
        and (path / 'pyproject.toml').is_file()
        and (path / 'packages').is_dir()
        and (path / '.config' / 'tooling').is_dir()
    )


def run_current_checkout_module(
    repo_root: Path,
    *,
    module_name: str = 'di_effect_cli.doctor',
) -> int:
    """Re-exec the public root CLI with repo-local PYTHONPATH."""
    _ = module_name
    env = apply_pythonpath(root=repo_root)
    env[ACTIVE_ROOT_ENV] = str(repo_root)
    command = build_repo_local_di_effect_command(repo_root, *sys.argv[1:])
    return command_exit_code(run_command(command, env=env, cwd=Path.cwd()))


def route_current_checkout(
    repo_root: Path,
    module_root: Path,
    *,
    module_name: str = 'di_effect_cli.doctor',
) -> Optional[int]:
    """Route execution to the current checkout when the imported module came from elsewhere."""
    if repo_root == module_root:
        return None
    active_root = os.environ.get(ACTIVE_ROOT_ENV, '')
    if active_root == str(repo_root):
        message = (
            f'Unable to activate current checkout for module entrypoint `{module_name}`: expected '
            f'{repo_root}, but module loaded from {module_root}.'
        )
        raise SystemExit(message)
    return run_current_checkout_module(repo_root, module_name=module_name)


def route_callback_current_checkout(
    module_file: Path,
    *,
    module_name: str = 'di_effect_cli.doctor',
) -> None:
    """Route one imported Typer app callback onto the active checkout when needed."""
    module_root = resolve_current_module_root(module_file)
    repo_root = resolve_entrypoint_repo_root(module_root)
    reroute_exit = route_current_checkout(
        repo_root,
        module_root,
        module_name=module_name,
    )
    if reroute_exit is not None:
        raise SystemExit(reroute_exit)
