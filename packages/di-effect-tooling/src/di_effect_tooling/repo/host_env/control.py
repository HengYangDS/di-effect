"""Bootstrap-safe host-env command control.

Responsibility: parse minimal host-env CLI arguments and dispatch canonical host-env operations.
Usage: bootstrap shells should project this kernel through the canonical `di-effect env` plane;
prepared-env package entrypoints may reuse the same command behavior.
Boundary: CLI parsing and reporting only; host-env state logic stays in sibling runtime modules.
"""

# ============================================================================
# Imports
# ============================================================================

import argparse
import sys
from collections.abc import Callable
from collections.abc import Sequence
from pathlib import Path

from di_effect_tooling.repo.host_env.contract import resolve_repo_root
from di_effect_tooling.repo.host_env.runtime.reconciliation import apply_host_env
from di_effect_tooling.repo.host_env.runtime.reconciliation import doctor_host_env
from di_effect_tooling.repo.host_env.runtime.reconciliation import ensure_host_env_python
from di_effect_tooling.repo.host_env.runtime.status import HostEnvStatus
from di_effect_tooling.repo.host_env.runtime.status import emit_host_env_status
from di_effect_tooling.repo.runtime.command_plane_registry.execution.commands import (
    build_command_plane_group_text,
)

# ============================================================================
# Types and Constants
# ============================================================================

_DESCRIPTION = 'Manage the canonical host development environment.'
_COMPAT_OPTION_HELP = 'Compatibility no-op retained for stable invocation surfaces.'

# ============================================================================
# Definition Support
# ============================================================================

_PROG = build_command_plane_group_text('env')

# ============================================================================
# Public API
# ============================================================================


def build_parser(
    *,
    prog: str = _PROG,
) -> argparse.ArgumentParser:
    """Build the bootstrap-safe host-env argument parser."""
    parser = argparse.ArgumentParser(prog=prog, description=_DESCRIPTION)
    subparsers = parser.add_subparsers(dest='command')

    apply_parser = subparsers.add_parser(
        'apply', help='Create or reconcile the canonical host env.'
    )
    _add_common_options(apply_parser)
    apply_parser.set_defaults(handler=run_apply_command)

    doctor_parser = subparsers.add_parser('doctor', help='Check the canonical host env.')
    _add_common_options(doctor_parser)
    doctor_parser.set_defaults(handler=run_doctor_command)

    python_parser = subparsers.add_parser(
        'python',
        help='Print the canonical host-environment Python path.',
    )
    _add_common_options(python_parser)
    python_parser.add_argument(
        '--ensure',
        action='store_true',
        help='Ensure the canonical env interpreter and locked requirements before printing the path.',
    )
    python_parser.set_defaults(handler=run_python_command)
    return parser


def run_apply_command(args: object) -> int:
    """Execute the host-env apply command."""
    return _run_status_command(args, apply_host_env)


def run_doctor_command(args: object) -> int:
    """Execute the host-env doctor command."""
    return _run_status_command(args, doctor_host_env)


def run_python_command(args: object) -> int:
    """Execute the host-env python command."""
    root = _resolve_cli_root(str(getattr(args, 'repo_root', '') or ''))
    manager = str(getattr(args, 'manager', '') or '')
    ensure = bool(getattr(args, 'ensure', False))
    status = (
        ensure_host_env_python(root, manager_override=manager)
        if ensure
        else doctor_host_env(root, manager_override=manager)
    )
    if not status.ready:
        return emit_host_env_status(status)
    sys.stdout.write(f'{status.python_path}\n')
    return 0


# ============================================================================
# Private Helpers
# ============================================================================


def _add_common_options(parser: argparse.ArgumentParser) -> None:
    parser.add_argument('--repo-root', default='', help='Repository root override.')
    parser.add_argument('--manager', default='', help='Explicit host env manager override.')
    parser.add_argument('--config', dest='config_path', default='', help=_COMPAT_OPTION_HELP)
    parser.add_argument('--config-section', default='', help=_COMPAT_OPTION_HELP)
    parser.add_argument('--log-json', action='store_true', help=_COMPAT_OPTION_HELP)


def _resolve_cli_root(raw_value: str) -> Path:
    if raw_value:
        return resolve_repo_root(Path(raw_value).expanduser())
    return resolve_repo_root(Path(__file__))


def _run_status_command(args: object, status_loader: Callable[..., HostEnvStatus]) -> int:
    status = status_loader(
        _resolve_cli_root(str(getattr(args, 'repo_root', '') or '')),
        manager_override=str(getattr(args, 'manager', '') or ''),
    )
    return emit_host_env_status(status)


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
    """Run the bootstrap-safe host-env control surface."""
    parser = build_parser(prog=prog or _PROG)
    try:
        args = parser.parse_args(list(argv) if argv is not None else None)
    except SystemExit as exc:
        return _normalize_exit_code(exc.code)
    handler = getattr(args, 'handler', None)
    if handler is None:
        parser.print_help()
        return 2
    return int(handler(args))
