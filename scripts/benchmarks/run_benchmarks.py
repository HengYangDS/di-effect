"""Run benchmarks with the repo PYTHONPATH."""

# ============================================================================
# Imports
# ============================================================================

import subprocess
import sys
from pathlib import Path
from types import SimpleNamespace
from typing import Optional

from scripts._shared._bootstrap import configure_pycache_prefix
from scripts._shared._config import CONFIG_OPTION
from scripts._shared._config import CONFIG_SECTION_OPTION
from scripts._shared._config import LOG_JSON_OPTION
from scripts._shared._config import apply_cli_options
from scripts._shared._script_utils import apply_pythonpath
from scripts._shared._script_utils import repo_root
from scripts._shared._typer import run_app
from scripts._shared._typer import typer

app = typer.Typer(help='Run di-effect benchmarks.', add_completion=False)

# ============================================================================
# Config
# ============================================================================

SCRIPT_ROOT = Path(__file__).resolve().parents[2]
if str(SCRIPT_ROOT) not in sys.path:
    sys.path.insert(0, str(SCRIPT_ROOT))
configure_pycache_prefix(SCRIPT_ROOT)

# ============================================================================
# Helpers
# ============================================================================


@app.command()
def run(
    ctx: typer.Context,
    verbose_output: bool = typer.Option(False, '--verbose-output', help='Print PYTHONPATH.'),
    config_path: Optional[str] = CONFIG_OPTION,
    config_section: Optional[str] = CONFIG_SECTION_OPTION,
    log_json: bool = LOG_JSON_OPTION,
) -> int:
    args = SimpleNamespace(verbose_output=verbose_output)
    apply_cli_options(
        ctx,
        args,
        config_path=config_path,
        config_section=config_section,
        log_json=log_json,
        script_path=Path(__file__),
    )
    root = repo_root()
    env = apply_pythonpath()

    if args.verbose_output:
        print(f'PYTHONPATH={env["PYTHONPATH"]}')

    benchmark_script = root / 'benchmarks' / 'run_benchmarks.py'
    if not benchmark_script.exists():
        raise FileNotFoundError(f'Benchmark script not found: {benchmark_script}')

    print('Running benchmarks...')
    return subprocess.run(
        [sys.executable, str(benchmark_script)], check=False, env=env, cwd=str(root)
    ).returncode


def main() -> int:
    return run_app(app)


# ============================================================================
# Main
# ============================================================================

if __name__ == '__main__':
    raise SystemExit(main())
