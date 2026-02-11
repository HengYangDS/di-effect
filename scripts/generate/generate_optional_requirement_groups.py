"""Generate grouped optional requirement files."""

import os
import subprocess
import sys
from pathlib import Path
from types import SimpleNamespace
from typing import Optional

SCRIPT_ROOT = Path(__file__).resolve().parents[2]
if str(SCRIPT_ROOT) not in sys.path:
    sys.path.insert(0, str(SCRIPT_ROOT))

from scripts._shared._bootstrap import configure_pycache_prefix  # noqa: E402

configure_pycache_prefix(SCRIPT_ROOT)

from scripts._shared._config import CONFIG_OPTION  # noqa: E402
from scripts._shared._config import CONFIG_SECTION_OPTION  # noqa: E402
from scripts._shared._config import LOG_JSON_OPTION  # noqa: E402
from scripts._shared._config import apply_cli_options  # noqa: E402
from scripts._shared._script_utils import repo_root  # noqa: E402
from scripts._shared._typer import run_app, typer  # noqa: E402


app = typer.Typer(help='Generate grouped optional requirements.', add_completion=False)


@app.command()
def run(
    ctx: typer.Context,
    check: bool = typer.Option(False, '--check', help='Check whether outputs are up to date.'),
    config_path: Optional[str] = CONFIG_OPTION,
    config_section: Optional[str] = CONFIG_SECTION_OPTION,
    log_json: bool = LOG_JSON_OPTION,
) -> int:
    args = SimpleNamespace(check=check)
    apply_cli_options(
        ctx,
        args,
        config_path=config_path,
        config_section=config_section,
        log_json=log_json,
        script_path=Path(__file__),
    )
    return _run(args)


def _run_command(command: list, root: Path, env: dict) -> None:
    subprocess.run(command, check=True, cwd=str(root), env=env)


def _run(args) -> int:
    root = repo_root()
    env = dict(os.environ)
    env.setdefault('PYTHONDONTWRITEBYTECODE', '1')
    pydantic2_requirements = 'apache-airflow,langchain,openai,llama-index,mcp'
    base_excludes = f'{pydantic2_requirements},openlineage-client'
    base_command = [
        sys.executable,
        'scripts/generate/generate_optional_requirements.py',
        '--output',
        'requirements-optional-pydantic1.txt',
        '--exclude-requirements',
        base_excludes,
    ]
    ai_command = [
        sys.executable,
        'scripts/generate/generate_optional_requirements.py',
        '--output',
        'requirements-optional-pydantic2.txt',
        '--include-requirements',
        pydantic2_requirements,
    ]
    if args.check:
        base_command.append('--check')
        ai_command.append('--check')

    _run_command(base_command, root, env)
    _run_command(ai_command, root, env)
    return 0


def main() -> int:
    return run_app(app)


if __name__ == '__main__':
    raise SystemExit(main())
