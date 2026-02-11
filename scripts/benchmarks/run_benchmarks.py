"""Run benchmarks with the repo PYTHONPATH."""

import subprocess
import sys
from pathlib import Path

SCRIPT_ROOT = Path(__file__).resolve().parents[2]
if str(SCRIPT_ROOT) not in sys.path:
    sys.path.insert(0, str(SCRIPT_ROOT))

from scripts._shared._bootstrap import configure_pycache_prefix  # noqa: E402

configure_pycache_prefix(SCRIPT_ROOT)

from scripts._shared._script_utils import apply_pythonpath  # noqa: E402
from scripts._shared._script_utils import repo_root  # noqa: E402
from scripts._shared._typer import typer  # noqa: E402


app = typer.Typer(help='Run di-effect benchmarks.', add_completion=False)


@app.command()
def run(verbose_output: bool = typer.Option(False, '--verbose-output', help='Print PYTHONPATH.')) -> int:
    root = repo_root()
    env = apply_pythonpath()

    if verbose_output:
        print(f'PYTHONPATH={env["PYTHONPATH"]}')

    benchmark_script = root / 'benchmarks' / 'run_benchmarks.py'
    if not benchmark_script.exists():
        raise FileNotFoundError(f'Benchmark script not found: {benchmark_script}')

    print('Running benchmarks...')
    return subprocess.run([sys.executable, str(benchmark_script)], check=False, env=env, cwd=str(root)).returncode


def main() -> int:
    return app()


if __name__ == '__main__':
    raise SystemExit(main())
