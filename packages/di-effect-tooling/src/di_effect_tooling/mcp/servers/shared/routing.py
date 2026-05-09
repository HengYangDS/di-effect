"""MCP server checkout routing.

Responsibility: re-exec server modules into the currently selected checkout when needed.
Usage: server module entrypoints call route_module_current_checkout() before app dispatch.
Boundary: process routing only; callback runtime and checkout drift checks live elsewhere.
"""

# ============================================================================
# Imports
# ============================================================================

import os
import sys
from pathlib import Path
from typing import Optional
from typing import Sequence

from di_effect_tooling.process.commands.execution.run import run_command
from di_effect_tooling.process.commands.results.access import command_exit_code
from di_effect_tooling.repo.runtime.paths.pythonpath import apply_pythonpath
from di_effect_tooling.repo.runtime.paths.root import resolve_repo_root

# ============================================================================
# Public API
# ============================================================================


def parse_repo_root_option(argv: Sequence[str]) -> Optional[str]:
    """Return the explicit ``--root`` value from one argv payload when present."""
    args = [str(item or '').strip() for item in argv]
    for index, arg in enumerate(args):
        if not arg:
            continue
        if arg == '--root':
            if index + 1 >= len(args):
                return None
            value = args[index + 1]
            return value or None
        if arg.startswith('--root='):
            value = arg[len('--root=') :].strip()
            return value or None
    return None


def route_module_current_checkout(
    module_name: str,
    module_file: Path,
    *,
    active_root_env: str,
    explicit_root: Optional[str] = None,
    argv: Optional[Sequence[str]] = None,
    cwd: Optional[Path] = None,
) -> Optional[int]:
    """Route one server-module invocation onto the correct checkout when needed."""
    module_root = resolve_repo_root(module_file)
    repo_root = _resolve_module_entrypoint_repo_root(
        module_root,
        explicit_root=explicit_root,
        cwd=cwd,
    )
    if repo_root == module_root:
        return None
    active_root = os.environ.get(active_root_env, '')
    if active_root == str(repo_root):
        message = (
            f'Unable to activate current checkout for module entrypoint `{module_name}`: expected '
            f'{repo_root}, but module loaded from {module_root}.'
        )
        raise SystemExit(message)
    return _run_current_checkout_module(
        module_name,
        repo_root,
        active_root_env=active_root_env,
        argv=argv,
        cwd=cwd,
    )


def route_callback_current_checkout(
    module_name: str,
    module_file: Path,
    *,
    active_root_env: str,
    explicit_root: Optional[str] = None,
    argv: Optional[Sequence[str]] = None,
    cwd: Optional[Path] = None,
) -> None:
    """Re-exec one imported server app onto the target checkout before callback dispatch."""
    reroute_exit = route_module_current_checkout(
        module_name,
        module_file,
        active_root_env=active_root_env,
        explicit_root=explicit_root,
        argv=argv,
        cwd=cwd,
    )
    if reroute_exit is not None:
        raise SystemExit(reroute_exit)


# ============================================================================
# Private Helpers
# ============================================================================


def _resolve_module_entrypoint_repo_root(
    module_root: Path,
    *,
    explicit_root: Optional[str] = None,
    cwd: Optional[Path] = None,
) -> Path:
    if explicit_root:
        candidate = resolve_repo_root(Path(explicit_root))
        if _looks_like_checkout_root(candidate):
            return candidate
    cwd_candidate = resolve_repo_root(cwd or Path.cwd())
    if _looks_like_checkout_root(cwd_candidate):
        return cwd_candidate
    return resolve_repo_root(module_root)


def _run_current_checkout_module(
    module_name: str,
    repo_root: Path,
    *,
    active_root_env: str,
    argv: Optional[Sequence[str]] = None,
    cwd: Optional[Path] = None,
) -> int:
    env = apply_pythonpath(root=repo_root)
    env[active_root_env] = str(repo_root)
    command = [sys.executable, '-m', module_name]
    command.extend(argv if argv is not None else sys.argv[1:])
    return command_exit_code(run_command(command, env=env, cwd=cwd or Path.cwd()))


def _looks_like_checkout_root(path: Path) -> bool:
    candidate = Path(path)
    return (
        candidate.is_dir()
        and (candidate / '.git').exists()
        and (candidate / 'pyproject.toml').is_file()
        and (candidate / 'packages').is_dir()
        and (candidate / '.config' / 'tooling').is_dir()
    )
