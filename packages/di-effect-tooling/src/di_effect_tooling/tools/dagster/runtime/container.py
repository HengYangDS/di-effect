"""Dagster container exec runtime command.

Responsibility: project repo package paths into Dagster provider commands without a shell entrypoint.
Usage: invoke through ``di-effect tools dagster exec -- <dagster command>``.
Boundary: Dagster container environment projection only; repository stack lifecycle stays in tool stacks.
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

# ============================================================================
# Private Helpers
# ============================================================================


def _normalize_command(tokens: Sequence[str]) -> Tuple[str, ...]:
    if tokens and tokens[0] == '--':
        return tuple(tokens[1:])
    return tuple(tokens)


def _resolve_repo_root_from_env() -> Path:
    raw = os.environ.get('DI_EFFECT_REPO') or os.environ.get('DI_EFFECT_REPO_ROOT') or ''
    if raw:
        return Path(raw).resolve()
    return Path.cwd().resolve()


def _prepend_repo_pythonpath(root: Path, env: MutableMapping[str, str]) -> None:
    entries = [str(root), *(str(path) for path in package_src_paths(root))]
    current = str(env.get('PYTHONPATH', '') or '')
    if current:
        entries.append(current)
    env['PYTHONPATH'] = ':'.join(collect_text_tokens(entries))


# ============================================================================
# Main
# ============================================================================


def main(
    argv: Optional[Sequence[str]] = None,
    *,
    command_name: str = build_command_plane_tool_text('tools.dagster.exec'),
) -> int:
    """Exec a Dagster provider command after configuring repo package paths."""
    tokens = tuple(sys.argv[1:] if argv is None else argv)
    if any(token in {'-h', '--help'} for token in tokens):
        emit_line(f'Usage: {command_name} -- <dagster command>')
        return 0
    command = _normalize_command(tokens)
    if not command:
        emit_line('Dagster exec requires a command.', file=sys.stderr)
        return 2
    root = _resolve_repo_root_from_env()
    _prepend_repo_pythonpath(root, os.environ)
    os.execvpe(command[0], command, dict(os.environ))  # noqa: S606 - container exec contract.
    return 127
