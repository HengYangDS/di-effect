"""MCP CLI module entrypoint.

Responsibility: route `python -m di_effect_tooling.mcp` to the current checkout.
Usage: execute this module to run the MCP CLI from the active repo root.
Boundary: may re-exec once with repo-local PYTHONPATH before importing the CLI.
"""

# ============================================================================
# Imports
# ============================================================================

import os
import subprocess
import sys
from pathlib import Path
from typing import Callable
from typing import Optional
from typing import cast

from di_effect_tooling.mcp.runtime.bootstrap import apply_repo_pythonpath
from di_effect_tooling.mcp.runtime.bootstrap import build_repo_pythonpath as build_pythonpath
from di_effect_tooling.mcp.runtime.bootstrap import resolve_checkout_root as resolve_repo_root

# ============================================================================
# Config
# ============================================================================

_ACTIVE_ROOT_ENV = 'DI_EFFECT_MCP_ACTIVE_ROOT'

# ============================================================================
# Helpers
# ============================================================================


def _load_cli_main() -> Callable[..., int]:
    """Import and return the CLI main callable.

    Returns:
        Callable[..., int]: MCP CLI entrypoint callable.
    """
    from di_effect_tooling.mcp.cli import main as cli_main

    return cast(Callable[..., int], cli_main)


def _current_module_repo_root() -> Path:
    """Return the repo root that provided this module.

    Returns:
        Path: Repository root that contains the currently imported MCP module.
    """
    return resolve_repo_root(Path(__file__))


def _resolve_entrypoint_repo_root() -> Path:
    """Resolve the repo root that should own this invocation.

    Returns:
        Path: Active checkout root when the current working directory looks like a repo,
            otherwise the module's own repository root.
    """
    candidate = resolve_repo_root(Path.cwd())
    if _looks_like_checkout_root(candidate):
        return candidate
    return _current_module_repo_root()


def _looks_like_checkout_root(path: Path) -> bool:
    """Return whether one path looks like a repo checkout root.

    Args:
        path (Path): Candidate repository root path.

    Returns:
        bool: True when the path contains the minimal checkout markers expected by the module.
    """
    return (
        path.is_dir()
        and (path / '.git').exists()
        and (path / 'pyproject.toml').is_file()
        and (path / 'packages').is_dir()
        and (path / '.config' / 'tooling').is_dir()
    )


def _run_current_checkout_module(repo_root: Path) -> int:
    """Re-exec the MCP module with repo-local PYTHONPATH for one checkout.

    Args:
        repo_root (Path): Repository root whose Python path should own the current invocation.

    Returns:
        int: Exit code returned by the re-executed MCP process.
    """
    env = dict(os.environ)
    env['PYTHONPATH'] = build_pythonpath(repo_root)
    env[_ACTIVE_ROOT_ENV] = str(repo_root)
    command = [sys.executable, '-m', 'di_effect_tooling.mcp']
    command.extend(sys.argv[1:])
    return subprocess.call(command, env=env, cwd=str(Path.cwd()))  # noqa: S603


def _route_current_checkout(repo_root: Path, module_root: Path) -> Optional[int]:
    """Route execution to the current checkout when the module came from elsewhere.

    Args:
        repo_root (Path): Checkout root that should own this invocation.
        module_root (Path): Repository root that provided the imported MCP module.

    Returns:
        Optional[int]: Re-executed process exit code when rerouting occurs, otherwise None.

    Raises:
        SystemExit: Raised when rerouting would recurse back into the same active checkout.
    """
    if repo_root == module_root:
        return None
    active_root = os.environ.get(_ACTIVE_ROOT_ENV, '')
    if active_root == str(repo_root):
        message = (
            'Unable to activate current checkout for `python -m di_effect_tooling.mcp`: '
            'expected {0}, but module loaded from {1}.'.format(repo_root, module_root)
        )
        raise SystemExit(message)
    return _run_current_checkout_module(repo_root)


# ============================================================================
# Main
# ============================================================================


def main() -> int:
    """CLI entrypoint.

    Returns:
        int: Exit code.
    """
    repo_root = _resolve_entrypoint_repo_root()
    module_root = _current_module_repo_root()
    reroute_exit = _route_current_checkout(repo_root, module_root)
    if reroute_exit is not None:
        return reroute_exit
    apply_repo_pythonpath(Path(__file__))
    cli_main = _load_cli_main()
    return cli_main()


if __name__ == '__main__':
    raise SystemExit(main())
