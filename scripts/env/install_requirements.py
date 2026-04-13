"""Resolve and install repo requirements groups with lock-first policy.

Responsibility: provide one stdlib-only entrypoint for requirements resolution.
Usage: call from justfile, CI, Docker bootstrap, or local shell.
Boundary: safe to run before repo dev dependencies are installed.
"""

# ============================================================================
# Imports
# ============================================================================

import argparse
import sys
from pathlib import Path
from types import SimpleNamespace
from typing import Optional
from typing import Sequence

from di_effect_tooling.repo.requirements_management import install_requirements_group
from di_effect_tooling.repo.requirements_management import resolve_requirements_path

# ============================================================================
# Types and Constants
# ============================================================================

_INSTALLERS = ('pip', 'uv-sync', 'uv-install')

# ============================================================================
# CLI
# ============================================================================


def run_cli(
    ctx: object = None,
    group: str = 'dev',
    repo_root: str = '',
    python_cmd: str = sys.executable,
    installer: str = 'pip',
    require_lock: bool = False,
    prefer_txt: bool = False,
    upgrade_pip: bool = False,
    print_path: bool = False,
    dry_run: bool = False,
    config_path: Optional[str] = None,
    config_section: Optional[str] = None,
    log_json: bool = False,
) -> int:
    """Resolve and install one requirements group."""
    del ctx, config_path, config_section, log_json
    args = SimpleNamespace(
        group=group,
        repo_root=repo_root,
        python_cmd=python_cmd,
        installer=installer,
        require_lock=require_lock,
        prefer_txt=prefer_txt,
        upgrade_pip=upgrade_pip,
        print_path=print_path,
        dry_run=dry_run,
    )
    return _run_cli(args)


# ============================================================================
# Helpers
# ============================================================================


def _build_parser() -> argparse.ArgumentParser:
    """Build the stdlib CLI parser for one requirements-safe entrypoint."""
    parser = argparse.ArgumentParser(
        description='Resolve and install repo requirements groups with lock-first policy.'
    )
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
    parser.add_argument(
        '--installer',
        default='pip',
        choices=_INSTALLERS,
        help='Installer backend to use.',
    )
    parser.add_argument(
        '--require-lock',
        action='store_true',
        default=False,
        help='Fail unless the matching .lock file exists.',
    )
    parser.add_argument(
        '--prefer-txt',
        action='store_true',
        default=False,
        help='Prefer the .txt manifest even when a lockfile exists.',
    )
    parser.add_argument(
        '--upgrade-pip',
        action='store_true',
        default=False,
        help='Upgrade pip before installing requirements.',
    )
    parser.add_argument(
        '--print-path',
        action='store_true',
        default=False,
        help='Print the resolved requirements path before any install commands run.',
    )
    parser.add_argument(
        '--dry-run',
        action='store_true',
        default=False,
        help='Print the commands that would run without executing them.',
    )
    parser.add_argument('--config', default=None, help=argparse.SUPPRESS)
    parser.add_argument('--config-section', default=None, help=argparse.SUPPRESS)
    parser.add_argument('--log-json', action='store_true', default=False, help=argparse.SUPPRESS)
    return parser


def _run_cli(args) -> int:
    """Run the requirements install flow."""
    root = _resolve_repo_root(str(args.repo_root or ''))
    try:
        requirements_path = resolve_requirements_path(
            root=root,
            group=str(args.group),
            require_lock=bool(args.require_lock),
            prefer_lock=not bool(args.prefer_txt),
        )
    except (FileNotFoundError, KeyError, ValueError) as exc:
        print(str(exc), file=sys.stderr)
        return 1

    if bool(args.print_path):
        print(str(requirements_path))

    return install_requirements_group(
        root=root,
        group=str(args.group),
        python_cmd=str(args.python_cmd),
        installer=str(args.installer),
        require_lock=bool(args.require_lock),
        prefer_txt=bool(args.prefer_txt),
        upgrade_pip=bool(args.upgrade_pip),
        dry_run=bool(args.dry_run),
    )


def _repo_root_from_script() -> Path:
    """Return the repository root for this script location."""
    return Path(__file__).resolve().parents[2]


def _resolve_repo_root(raw_value: str) -> Path:
    """Resolve the effective repository root."""
    if raw_value:
        return Path(raw_value).expanduser().resolve()
    return _repo_root_from_script()


# ============================================================================
# Main
# ============================================================================


def main(argv: Optional[Sequence[str]] = None) -> int:
    """CLI entrypoint."""
    args = _build_parser().parse_args(list(argv) if argv is not None else None)
    return run_cli(
        group=args.group,
        repo_root=args.repo_root,
        python_cmd=args.python_cmd,
        installer=args.installer,
        require_lock=args.require_lock,
        prefer_txt=args.prefer_txt,
        upgrade_pip=args.upgrade_pip,
        print_path=args.print_path,
        dry_run=args.dry_run,
        config_path=args.config,
        config_section=args.config_section,
        log_json=args.log_json,
    )


if __name__ == '__main__':
    raise SystemExit(main())
