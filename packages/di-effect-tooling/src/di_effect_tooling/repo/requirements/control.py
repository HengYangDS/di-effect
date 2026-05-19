"""Bootstrap-safe requirements command control.

Responsibility: parse minimal requirements CLI arguments and dispatch canonical requirements operations.
Usage: bootstrap shells should project this kernel through the canonical `di-effect env install`
surface; prepared-env package entrypoints may reuse the same command behavior.
Boundary: CLI parsing and reporting only; requirements resolution and installation stay in sibling runtime modules.
"""

# ============================================================================
# Imports
# ============================================================================

import argparse
import sys
from collections.abc import Sequence
from pathlib import Path

from di_effect_tooling.repo.host_env.contract import resolve_repo_root
from di_effect_tooling.repo.requirements.runtime.installation import install_requirements_group
from di_effect_tooling.repo.requirements.runtime.installation import resolve_requirements_path
from di_effect_tooling.repo.runtime.command_plane_registry.execution.commands import (
    build_command_plane_tool_text,
)

# ============================================================================
# Types and Constants
# ============================================================================

_DESCRIPTION = 'Resolve and install repo requirements groups.'
_COMPAT_OPTION_HELP = 'Compatibility no-op retained for stable invocation surfaces.'

# ============================================================================
# Definition Support
# ============================================================================

_PROG = build_command_plane_tool_text('env.install')

# ============================================================================
# Public API
# ============================================================================


def build_parser(
    *,
    prog: str = _PROG,
) -> argparse.ArgumentParser:
    """Build the bootstrap-safe requirements argument parser."""
    parser = argparse.ArgumentParser(prog=prog, description=_DESCRIPTION)
    parser.add_argument('--group', default='dev', help='Requirements group to resolve/install.')
    parser.add_argument(
        '--repo-root',
        default='',
        help='Repository root override. Defaults to the current script checkout root.',
    )
    parser.add_argument(
        '--python',
        dest='python_cmd',
        default=sys.executable,
        help='Python executable used for pip installs or uv target selection.',
    )
    parser.add_argument('--installer', default='pip', help='Installer backend to use.')
    parser.add_argument(
        '--require-lock',
        action='store_true',
        help='Fail unless the matching .lock file exists.',
    )
    parser.add_argument(
        '--prefer-txt',
        action='store_true',
        help='Prefer the .txt manifest even when a lockfile exists.',
    )
    parser.add_argument(
        '--upgrade-pip',
        action='store_true',
        help='Upgrade pip before installing requirements.',
    )
    parser.add_argument(
        '--print-path',
        action='store_true',
        help='Print the resolved requirements path before any install commands run.',
    )
    parser.add_argument(
        '--dry-run',
        action='store_true',
        help='Print the commands that would run without executing them.',
    )
    parser.add_argument('--config', dest='config_path', default='', help=_COMPAT_OPTION_HELP)
    parser.add_argument('--config-section', default='', help=_COMPAT_OPTION_HELP)
    parser.add_argument('--log-json', action='store_true', help=_COMPAT_OPTION_HELP)
    return parser


def run_command(args: object) -> int:
    """Execute one prepared requirements-installation command."""
    root = _resolve_repo_root(str(getattr(args, 'repo_root', '') or ''))
    try:
        requirements_path = resolve_requirements_path(
            root=root,
            group=str(getattr(args, 'group', 'dev')),
            require_lock=bool(getattr(args, 'require_lock', False)),
            prefer_lock=not bool(getattr(args, 'prefer_txt', False)),
        )
    except (FileNotFoundError, KeyError, ValueError) as exc:
        sys.stderr.write(str(exc) + '\n')
        return 1

    if bool(getattr(args, 'print_path', False)):
        sys.stdout.write(str(requirements_path) + '\n')
        return 0

    return install_requirements_group(
        root=root,
        group=str(getattr(args, 'group', 'dev')),
        python_cmd=str(getattr(args, 'python_cmd', sys.executable)),
        installer=str(getattr(args, 'installer', 'pip')),
        require_lock=bool(getattr(args, 'require_lock', False)),
        prefer_txt=bool(getattr(args, 'prefer_txt', False)),
        upgrade_pip=bool(getattr(args, 'upgrade_pip', False)),
        dry_run=bool(getattr(args, 'dry_run', False)),
    )


# ============================================================================
# Private Helpers
# ============================================================================


def _resolve_repo_root(raw_value: str) -> Path:
    if raw_value:
        return Path(raw_value).expanduser().resolve()
    return resolve_repo_root(Path(__file__))


def _normalize_exit_code(value: object) -> int:
    if value is None:
        return 0
    if isinstance(value, int):
        return value
    return 1


# ============================================================================
# Main
# ============================================================================


def main(
    argv: Sequence[str] | None = None,
    *,
    prog: str | None = None,
) -> int:
    """Run the bootstrap-safe requirements control surface."""
    parser = build_parser(prog=prog or _PROG)
    try:
        args = parser.parse_args(list(argv) if argv is not None else None)
    except SystemExit as exc:
        return _normalize_exit_code(exc.code)
    return run_command(args)
