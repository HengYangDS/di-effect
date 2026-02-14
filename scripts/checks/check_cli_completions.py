"""Check that CLI completion scripts are up to date."""

import subprocess
import sys
from pathlib import Path
from types import SimpleNamespace
from typing import List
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
from scripts._shared._typer import run_app  # noqa: E402
from scripts._shared._typer import typer  # noqa: E402

app = typer.Typer(help='Check CLI completion scripts.', add_completion=False)

OUTPUT_DIR_OPT = typer.Option(
    'var/artifacts/completions',
    '--output-dir',
    help='Completion output directory.',
)
SHELLS_OPT = typer.Option(
    None,
    '--shell',
    help='Shells to generate (repeat or comma-separated).',
)


@app.command()
def run(
    ctx: typer.Context,
    output_dir: str = OUTPUT_DIR_OPT,
    shells: Optional[List[str]] = SHELLS_OPT,
    config_path: Optional[str] = CONFIG_OPTION,
    config_section: Optional[str] = CONFIG_SECTION_OPTION,
    log_json: bool = LOG_JSON_OPTION,
) -> int:
    args = SimpleNamespace(output_dir=output_dir, shells=shells)
    apply_cli_options(
        ctx,
        args,
        config_path=config_path,
        config_section=config_section,
        log_json=log_json,
        script_path=Path(__file__),
    )
    return _run(args)


def _run(args) -> int:
    root = repo_root()
    output_root = Path(args.output_dir)
    use_check = _has_outputs(output_root)
    command = [
        sys.executable,
        'scripts/generate/generate_completions.py',
        '--output-dir',
        args.output_dir,
    ]
    if use_check:
        command.append('--check')
    if args.shells:
        for shell in args.shells:
            command.extend(['--shell', shell])
    result = subprocess.run(command, cwd=str(root), check=False)
    return result.returncode


def _has_outputs(path: Path) -> bool:
    if not path.exists():
        return False
    return any(entry.is_file() for entry in path.rglob('*'))


def main() -> int:
    return run_app(app)


if __name__ == '__main__':
    raise SystemExit(main())
