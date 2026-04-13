"""Resolve and install repo requirements groups with lock-first policy.

Responsibility: provide logic for requirements resolution and installation.
Usage: call from CLI or other bootstrap modules.
Boundary: local subprocess execution for installers.
"""

# ============================================================================
# Imports
# ============================================================================

import shlex
import subprocess
import sys
from pathlib import Path
from typing import List
from typing import Optional
from typing import Sequence
from typing import Tuple

from di_effect_tooling.cli.config import CONFIG_OPTION
from di_effect_tooling.cli.config import CONFIG_SECTION_OPTION
from di_effect_tooling.cli.config import LOG_JSON_OPTION
from di_effect_tooling.cli.config import prepare_cli_args
from di_effect_tooling.cli.runtime import run_app
from di_effect_tooling.cli.runtime import typer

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
# Public API
# ============================================================================


def install_requirements_group(
    *,
    root: Path,
    group: str = 'dev',
    python_cmd: str = sys.executable,
    installer: str = 'pip',
    require_lock: bool = False,
    prefer_txt: bool = False,
    upgrade_pip: bool = False,
    dry_run: bool = False,
) -> int:
    """Resolve and install one requirements group."""
    try:
        requirements_path = resolve_requirements_path(
            root=root,
            group=group,
            require_lock=require_lock,
            prefer_lock=not prefer_txt,
        )
    except (FileNotFoundError, KeyError, ValueError) as exc:
        print(str(exc), file=sys.stderr)
        return 1

    commands = []
    if upgrade_pip:
        commands.append(_build_pip_upgrade_command(python_cmd))
    commands.append(
        _build_install_command(
            installer=installer,
            requirements_path=requirements_path,
            python_cmd=python_cmd,
        )
    )
    return _run_commands(commands, dry_run=dry_run)


def resolve_requirements_path(
    *,
    root: Path,
    group: str,
    require_lock: bool = False,
    prefer_lock: bool = True,
) -> Path:
    """Resolve one requirements file path for a named group."""
    stem = _GROUP_STEMS.get(group)
    if stem is None:
        message = 'Unknown requirements group: {0}'.format(group)
        raise KeyError(message)
    requirements_dir = root / _REQUIREMENTS_REL
    lock_path = requirements_dir / (stem + _LOCK_SUFFIX)
    txt_path = requirements_dir / (stem + _TXT_SUFFIX)
    if require_lock:
        if lock_path.is_file():
            return lock_path
        message = 'Required lockfile not found: {0}'.format(lock_path)
        raise FileNotFoundError(message)
    if prefer_lock and lock_path.is_file():
        return lock_path
    if txt_path.is_file():
        return txt_path
    if lock_path.is_file():
        return lock_path
    message = 'No requirements file found for group {0}: {1} or {2}'.format(
        group,
        lock_path,
        txt_path,
    )
    raise FileNotFoundError(message)


# ============================================================================
# CLI
# ============================================================================


app = typer.Typer(help='Resolve and install repo requirements groups.', add_completion=False)


@app.command()
def run(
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
    installer: str = typer.Option(
        'pip',
        '--installer',
        help='Installer backend to use.',
    ),
    require_lock: bool = typer.Option(
        False, '--require-lock', help='Fail unless the matching .lock file exists.'
    ),
    prefer_txt: bool = typer.Option(
        False, '--prefer-txt', help='Prefer the .txt manifest even when a lockfile exists.'
    ),
    upgrade_pip: bool = typer.Option(
        False, '--upgrade-pip', help='Upgrade pip before installing requirements.'
    ),
    print_path: bool = typer.Option(
        False,
        '--print-path',
        help='Print the resolved requirements path before any install commands run.',
    ),
    dry_run: bool = typer.Option(
        False, '--dry-run', help='Print the commands that would run without executing them.'
    ),
    config_path: Optional[str] = CONFIG_OPTION,
    config_section: Optional[str] = CONFIG_SECTION_OPTION,
    log_json: bool = LOG_JSON_OPTION,
) -> int:
    """Resolve and install one requirements group."""
    args = prepare_cli_args(
        ctx,
        group=group,
        repo_root=repo_root,
        python_cmd=python_cmd,
        installer=installer,
        require_lock=require_lock,
        prefer_txt=prefer_txt,
        upgrade_pip=upgrade_pip,
        print_path=print_path,
        dry_run=dry_run,
        config_path=config_path,
        config_section=config_section,
        log_json=log_json,
        script_path=Path(__file__),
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


def main() -> int:
    """CLI entrypoint."""
    return run_app(app)


# ============================================================================
# Helpers
# ============================================================================


def _repo_root_from_script() -> Path:
    """Return the repository root for this script location."""
    return Path(__file__).resolve().parents[4]


def _resolve_repo_root(raw_value: str) -> Path:
    """Resolve the effective repository root."""
    if raw_value:
        return Path(raw_value).expanduser().resolve()
    return _repo_root_from_script()


def _build_install_command(
    *,
    installer: str,
    requirements_path: Path,
    python_cmd: str,
) -> List[str]:
    """Build one install command for the selected installer backend."""
    resolved_path = str(requirements_path)
    if installer == 'pip':
        return [
            python_cmd,
            '-m',
            'pip',
            'install',
            '--disable-pip-version-check',
            '-r',
            resolved_path,
        ]
    if installer == 'uv-sync':
        return ['uv', 'pip', 'sync', '--python', python_cmd, resolved_path]
    if installer == 'uv-install':
        return ['uv', 'pip', 'install', '--python', python_cmd, '-r', resolved_path]
    message = 'Unsupported installer: {0}'.format(installer)
    raise ValueError(message)


def _build_pip_upgrade_command(python_cmd: str) -> List[str]:
    """Build the pip upgrade command respecting old-Python constraints."""
    version = _python_version(python_cmd)
    pip_spec = 'pip<24' if version < _PIP24_MINIMUM else 'pip'
    return [
        python_cmd,
        '-m',
        'pip',
        'install',
        '--disable-pip-version-check',
        '--upgrade',
        pip_spec,
    ]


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
