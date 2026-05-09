"""Autonomy container bootstrap command.

Responsibility: expose one public command that prepares repo-local Python paths inside Docker gate
containers before execing the requested process.
Usage: ``di-effect repo autonomy container bootstrap -- di-effect policy run``.
Boundary: environment bootstrap and process replacement only; no lifecycle orchestration.
"""

# ============================================================================
# Imports
# ============================================================================

import os
import sys
from pathlib import Path
from typing import MutableMapping
from typing import Optional
from typing import Sequence
from typing import Tuple

from di_effect_core.normalize.tokens.sequences.text import collect_text_tokens
from di_effect_tooling.cli.reporting.output import emit_line
from di_effect_tooling.repo.paths.packages import package_src_paths
from di_effect_tooling.repo.runtime.command_plane_registry.execution.commands import (
    build_command_plane_tool_text,
)
from di_effect_tooling.repo.runtime.paths.root import repo_root

# ============================================================================
# Types and Constants
# ============================================================================

_HELP_TOKENS = frozenset({'-h', '--help'})

# ============================================================================
# Public API
# ============================================================================


def run_bootstrap(
    argv: Sequence[str],
    *,
    env: Optional[MutableMapping[str, str]] = None,
) -> int:
    """Prepare the container environment and exec the requested command."""
    active_env = os.environ if env is None else env
    root = repo_root()
    _prepend_repo_pythonpath(root, active_env)
    command = _normalize_command(argv, active_env)
    if env is not None:
        return 0
    try:
        os.execvpe(command[0], list(command), dict(active_env))  # noqa: S606
    except OSError as exc:
        emit_line(
            f'Autonomy container bootstrap failed: {exc}',
            file=sys.stderr,
            level='error',
        )
        return 127
    return 127


# ============================================================================
# Private Helpers
# ============================================================================


def _prepend_repo_pythonpath(root: Path, env: MutableMapping[str, str]) -> None:
    entries = [str(root), *(str(path) for path in package_src_paths(root))]
    current = str(env.get('PYTHONPATH', '') or '')
    if current:
        entries.append(current)
    env['PYTHONPATH'] = os.pathsep.join(collect_text_tokens(entries))


def _normalize_command(argv: Sequence[str], env: MutableMapping[str, str]) -> Tuple[str, ...]:
    tokens = [str(token) for token in argv if str(token)]
    if tokens[:1] == ['--']:
        tokens = tokens[1:]
    if tokens:
        return tuple(tokens)
    shell = str(env.get('SHELL') or '/bin/bash')
    return (shell,)


# ============================================================================
# Main
# ============================================================================


def main(
    argv: Optional[Sequence[str]] = None,
    *,
    command_name: str = build_command_plane_tool_text('repo.autonomy.container.bootstrap'),
) -> int:
    """Run the container bootstrap command."""
    args = tuple(sys.argv[1:] if argv is None else argv)
    if any(arg in _HELP_TOKENS for arg in args):
        emit_line(f'Usage: {command_name} -- <command> [args...]')
        emit_line('')
        emit_line('Prepare repo-local Python import paths, then exec the requested command.')
        return 0
    return run_bootstrap(args)


# ============================================================================
# Entrypoint
# ============================================================================

if __name__ == '__main__':
    raise SystemExit(main())
