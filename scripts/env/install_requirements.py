"""Resolve and install repo requirements groups with lock-first policy.

Responsibility: provide one stdlib-only entrypoint for requirements resolution.
Usage: call from justfile, CI, Docker bootstrap, or local shell.
Boundary: safe to run before repo dev dependencies are installed.
"""

# ============================================================================
# Imports
# ============================================================================

import shlex
import subprocess
import sys
from pathlib import Path
from types import SimpleNamespace
from typing import Optional
from typing import Sequence
from typing import Tuple

from di_effect_tooling.cli.config import CONFIG_OPTION
from di_effect_tooling.cli.config import CONFIG_SECTION_OPTION
from di_effect_tooling.cli.config import LOG_JSON_OPTION
from di_effect_tooling.cli.config import prepare_cli_args
from di_effect_tooling.cli.runtime import run_app
from di_effect_tooling.cli.runtime import typer
from di_effect_tooling.repo.requirements_management import install_requirements_group
from di_effect_tooling.repo.requirements_management import resolve_requirements_path

# ============================================================================
# Types and Constants
# ============================================================================

_GROUP_STEMS = {
    'dev': 'requirements-dev',
    'optional-pydantic1': 'requirements-optional-pydantic1',
    'optional-pydantic2': 'requirements-optional-pydantic2',
    'optional-pydantic2-orchestration': 'requirements-optional-pydantic2-orchestration',
    'optional-pydantic2-governance': 'requirements-optional-pydantic2-governance',
    'optional-pydantic2-db': 'requirements-optional-pydantic2-db',
    'optional-pydantic2-dataeng': 'requirements-optional-pydantic2-dataeng',
}
_INSTALLERS = ('pip', 'uv-sync', 'uv-install')
_REQUIREMENTS_REL = Path('.config') / 'requirements'
_LOCK_SUFFIX = '.lock'
_TXT_SUFFIX = '.txt'
_PIP24_MINIMUM = (3, 8)

# ============================================================================
# CLI
# ============================================================================

app = typer.Typer(
    help='Resolve and install repo requirements groups with lock-first policy.',
    add_completion=False,
)


@app.command()
def run_cli(
    ctx: typer.Context,
    group: str = typer.Option('dev', '--group', help='Requirements group to resolve/install.'),
    repo_root: str = typer.Option(
        '',
        '--repo-root',
        help='Repository root override. Defaults to the current script checkout root.',
    ),
    python_cmd: str = typer.Option(
        sys.executable,
        '--python',
        help='Python executable used for pip installs or uv target selection.',
    ),
    installer: str = typer.Option('pip', '--installer', help='Installer backend to use.'),
    require_lock: bool = typer.Option(
        False,
        '--require-lock',
        help='Fail unless the matching .lock file exists.',
    ),
    prefer_txt: bool = typer.Option(
        False,
        '--prefer-txt',
        help='Prefer the .txt manifest even when a lockfile exists.',
    ),
    upgrade_pip: bool = typer.Option(
        False,
        '--upgrade-pip',
        help='Upgrade pip before installing requirements.',
    ),
    print_path: bool = typer.Option(
        False,
        '--print-path',
        help='Print the resolved requirements path before any install commands run.',
    ),
    dry_run: bool = typer.Option(
        False,
        '--dry-run',
        help='Print the commands that would run without executing them.',
    ),
    config_path: Optional[str] = CONFIG_OPTION,
    config_section: Optional[str] = CONFIG_SECTION_OPTION,
    log_json: bool = LOG_JSON_OPTION,
) -> int:
    """Resolve and install one requirements group."""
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
    prepare_cli_args(
        ctx,
        config_path=config_path,
        config_section=config_section,
        log_json=log_json,
        script_path=Path(__file__),
        **vars(args),
    )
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


# ============================================================================
# Helpers
# ============================================================================


def _repo_root_from_script() -> Path:
    """Return the repository root for this script location."""
    return Path(__file__).resolve().parents[2]


def _resolve_repo_root(raw_value: str) -> Path:
    """Resolve the effective repository root."""
    if raw_value:
        return Path(raw_value).expanduser().resolve()
    return _repo_root_from_script()


def _python_version(python_cmd: str) -> Tuple[int, int]:
    """Return major/minor Python version for one executable."""
    if python_cmd == sys.executable:
        return sys.version_info[:2]
    result = subprocess.run(
        [python_cmd, '-c', "import sys; print('%s.%s' % sys.version_info[:2])"],
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        universal_newlines=True,
        check=False,
    )
    if result.returncode != 0:
        message = 'Failed to query python version: {0}'.format(python_cmd)
        raise RuntimeError(message)
    parts = str(result.stdout or '').strip().split('.')
    if len(parts) != 2:
        message = 'Unexpected python version output for {0}: {1}'.format(python_cmd, result.stdout)
        raise RuntimeError(message)
    return int(parts[0]), int(parts[1])


def _run_commands(commands: Sequence[Sequence[str]], *, dry_run: bool) -> int:
    """Run or print a sequence of commands."""
    for command in commands:
        normalized = [str(part) for part in command]
        if dry_run:
            print(_shell_join(normalized))
            continue
        try:
            subprocess.check_call(normalized)
        except subprocess.CalledProcessError as exc:
            return int(exc.returncode)
    return 0


def _shell_join(parts: Sequence[str]) -> str:
    """Return a display-safe shell command string."""
    return ' '.join(shlex.quote(str(part)) for part in parts)


# ============================================================================
# Main
# ============================================================================


def main(argv: Optional[Sequence[str]] = None) -> int:
    """CLI entrypoint."""
    if argv is None:
        return run_app(app)
    original_argv = list(sys.argv)
    sys.argv = [original_argv[0], *list(argv)]
    try:
        return run_app(app)
    finally:
        sys.argv = original_argv


if __name__ == '__main__':
    raise SystemExit(main())
