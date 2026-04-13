"""Stdlib CLI wrapper for the canonical host development environment manager.

Responsibility: expose one bootstrap-safe CLI shell over package-owned host-env logic.
Usage: run before IDE/MCP/bootstrap commands so every worktree shares one host baseline.
Boundary: argument parsing and compatibility flags only.
"""

# ============================================================================
# Imports
# ============================================================================

import argparse
import sys
from pathlib import Path
from typing import Optional
from typing import Sequence

from di_effect_tooling.repo.env_contract import resolve_repo_root
from di_effect_tooling.repo.env_management import apply_host_env
from di_effect_tooling.repo.env_management import doctor_host_env
from di_effect_tooling.repo.env_management import emit_host_env_status
from di_effect_tooling.repo.env_management import ensure_host_env_python

# ============================================================================
# CLI
# ============================================================================


def apply_cli(
    ctx: object = None,
    repo_root: str = '',
    manager: str = '',
    config_path: Optional[str] = None,
    config_section: Optional[str] = None,
    log_json: bool = False,
) -> int:
    """Create or reconcile the canonical host environment."""
    del ctx, config_path, config_section, log_json
    status = apply_host_env(_cli_root(repo_root), manager_override=manager)
    return emit_host_env_status(status)


def doctor_cli(
    ctx: object = None,
    repo_root: str = '',
    manager: str = '',
    config_path: Optional[str] = None,
    config_section: Optional[str] = None,
    log_json: bool = False,
) -> int:
    """Check the canonical host environment without mutating it."""
    del ctx, config_path, config_section, log_json
    status = doctor_host_env(_cli_root(repo_root), manager_override=manager)
    return emit_host_env_status(status)


def python_cli(
    ctx: object = None,
    repo_root: str = '',
    manager: str = '',
    ensure: bool = False,
    config_path: Optional[str] = None,
    config_section: Optional[str] = None,
    log_json: bool = False,
) -> int:
    """Print the canonical host-environment Python path."""
    del ctx, config_path, config_section, log_json
    root = _cli_root(repo_root)
    status = (
        ensure_host_env_python(root, manager_override=manager)
        if ensure
        else doctor_host_env(root, manager_override=manager)
    )
    if not status.ready:
        return emit_host_env_status(status)
    sys.stdout.write('{0}\n'.format(status.python_path))
    return 0


# ============================================================================
# Helpers
# ============================================================================


def _build_parser() -> argparse.ArgumentParser:
    """Build the stdlib CLI parser for host-env management."""
    parser = argparse.ArgumentParser(
        description='Manage the canonical host development environment.'
    )
    subparsers = parser.add_subparsers(dest='command', required=True)
    for name in ('apply', 'doctor'):
        subparser = subparsers.add_parser(name)
        subparser.add_argument('--repo-root', default='', help='Repository root override.')
        subparser.add_argument('--manager', default='', help='Explicit host env manager override.')
        subparser.add_argument('--config', default=None, help=argparse.SUPPRESS)
        subparser.add_argument('--config-section', default=None, help=argparse.SUPPRESS)
        subparser.add_argument(
            '--log-json',
            action='store_true',
            default=False,
            help=argparse.SUPPRESS,
        )
    python_parser = subparsers.add_parser('python')
    python_parser.add_argument('--repo-root', default='', help='Repository root override.')
    python_parser.add_argument('--manager', default='', help='Explicit host env manager override.')
    python_parser.add_argument(
        '--ensure',
        action='store_true',
        default=False,
        help='Ensure the canonical env interpreter exists before printing the path.',
    )
    python_parser.add_argument('--config', default=None, help=argparse.SUPPRESS)
    python_parser.add_argument('--config-section', default=None, help=argparse.SUPPRESS)
    python_parser.add_argument(
        '--log-json',
        action='store_true',
        default=False,
        help=argparse.SUPPRESS,
    )
    return parser


def _cli_root(repo_root: str) -> Path:
    """Resolve the effective CLI repo root."""
    if repo_root:
        return resolve_repo_root(Path(repo_root).expanduser())
    return resolve_repo_root()


# ============================================================================
# Main
# ============================================================================


def main(argv: Optional[Sequence[str]] = None) -> int:
    """CLI entrypoint."""
    args = _build_parser().parse_args(list(argv) if argv is not None else None)
    try:
        if args.command == 'apply':
            return apply_cli(
                repo_root=args.repo_root,
                manager=args.manager,
                config_path=args.config,
                config_section=args.config_section,
                log_json=args.log_json,
            )
        if args.command == 'doctor':
            return doctor_cli(
                repo_root=args.repo_root,
                manager=args.manager,
                config_path=args.config,
                config_section=args.config_section,
                log_json=args.log_json,
            )
        if args.command == 'python':
            return python_cli(
                repo_root=args.repo_root,
                manager=args.manager,
                ensure=args.ensure,
                config_path=args.config,
                config_section=args.config_section,
                log_json=args.log_json,
            )
        message = 'Unknown command: {0}'.format(args.command)
        raise RuntimeError(message)
    except KeyboardInterrupt:
        return 130
    except Exception as exc:
        sys.stderr.write(str(exc) + '\n')
        return 1


if __name__ == '__main__':
    raise SystemExit(main())
