"""Smoke test CLI scripts by running --help (and --version when available)."""

import shlex
import subprocess
import sys
from pathlib import Path
from types import SimpleNamespace
from typing import List
from typing import Optional
from typing import Tuple

SCRIPT_ROOT = Path(__file__).resolve().parents[2]
if str(SCRIPT_ROOT) not in sys.path:
    sys.path.insert(0, str(SCRIPT_ROOT))

from scripts._shared._bootstrap import configure_pycache_prefix  # noqa: E402

configure_pycache_prefix(SCRIPT_ROOT)

from scripts._shared._cli_inventory import build_cli_inventory  # noqa: E402
from scripts._shared._config import CONFIG_OPTION  # noqa: E402
from scripts._shared._config import CONFIG_SECTION_OPTION  # noqa: E402
from scripts._shared._config import LOG_JSON_OPTION  # noqa: E402
from scripts._shared._config import apply_cli_options  # noqa: E402
from scripts._shared._script_utils import apply_pythonpath  # noqa: E402
from scripts._shared._script_utils import repo_root  # noqa: E402
from scripts._shared._typer import run_app  # noqa: E402
from scripts._shared._typer import typer  # noqa: E402

app = typer.Typer(help='Smoke test CLI scripts.', add_completion=False)


@app.command()
def run(
    ctx: typer.Context,
    verbose: bool = typer.Option(False, '--verbose', help='Print command output.'),
    config_path: Optional[str] = CONFIG_OPTION,
    config_section: Optional[str] = CONFIG_SECTION_OPTION,
    log_json: bool = LOG_JSON_OPTION,
) -> int:
    args = SimpleNamespace(verbose=verbose)
    apply_cli_options(
        ctx,
        args,
        config_path=config_path,
        config_section=config_section,
        log_json=log_json,
        script_path=Path(__file__),
    )
    return _run(args)


def _command_to_argv(command: str) -> Optional[List[str]]:
    stripped = command.strip()
    tokens = shlex.split(stripped)
    if not tokens:
        return None
    if tokens[0] == 'di-effect':
        return [sys.executable, '-m', 'di_effect_cli.doctor', *tokens[1:]]
    if tokens[0] == 'python':
        tokens[0] = sys.executable
    return tokens


def _run_command(argv: List[str], env: dict, root: Path) -> Tuple[int, str]:
    result = subprocess.run(
        argv,
        check=False,
        cwd=str(root),
        env=env,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        universal_newlines=True,
    )
    output = (result.stdout or '') + (result.stderr or '')
    return result.returncode, output


def _run(args) -> int:  # noqa: C901
    root = repo_root()
    env = apply_pythonpath()
    entries = build_cli_inventory(root)
    failures = []

    for entry in entries:
        argv = _command_to_argv(entry.command)
        if not argv:
            failures.append((entry.command, '--help', 'invalid command'))
            continue
        help_args = [*argv, '--help']
        code, output = _run_command(help_args, env, root)
        if args.verbose and output:
            print(output.strip())
        if code != 0:
            failures.append((entry.command, '--help', output.strip()))
            continue
        if '--version' in output:
            code, version_output = _run_command([*argv, '--version'], env, root)
            if args.verbose and version_output:
                print(version_output.strip())
            if code != 0:
                failures.append((entry.command, '--version', version_output.strip()))

    if failures:
        print('CLI smoke failures:')
        for command, flag, message in failures:
            print(f'- {command} {flag} failed')
            if message:
                print(f'  {message}')
        return 1
    print('CLI smoke checks passed.')
    return 0


def main() -> int:
    return run_app(app)


if __name__ == '__main__':
    raise SystemExit(main())
