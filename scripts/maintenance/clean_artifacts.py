"""Clean legacy artifacts from the repository root."""

# ============================================================================
# Imports
# ============================================================================

import shutil
import sys
from pathlib import Path
from types import SimpleNamespace
from typing import Iterable
from typing import List
from typing import Optional

# ============================================================================
# Bootstrap
# ============================================================================

SCRIPT_ROOT = Path(__file__).resolve().parents[2]
if str(SCRIPT_ROOT) not in sys.path:
    sys.path.insert(0, str(SCRIPT_ROOT))

from scripts._shared._bootstrap import configure_pycache_prefix  # noqa: E402

configure_pycache_prefix(SCRIPT_ROOT)

# ============================================================================
# Local Imports
# ============================================================================

from scripts._shared._artifact_policy import TOOLS_CACHE_PATTERNS  # noqa: E402
from scripts._shared._artifact_policy import TOOLS_STATE_PATTERNS  # noqa: E402
from scripts._shared._config import CONFIG_OPTION  # noqa: E402
from scripts._shared._config import CONFIG_SECTION_OPTION  # noqa: E402
from scripts._shared._config import LOG_JSON_OPTION  # noqa: E402
from scripts._shared._config import apply_cli_options  # noqa: E402
from scripts._shared._script_utils import repo_root  # noqa: E402
from scripts._shared._typer import run_app  # noqa: E402
from scripts._shared._typer import typer  # noqa: E402

# ============================================================================
# Constants
# ============================================================================

LEGACY_PATTERNS = [
    '.benchmarks',
    '.coverage',
    '.coverage.*',
    'coverage.xml',
    'junit.xml',
    '.hypothesis',
    '.mypy_cache',
    '.pytest_cache',
    '.ruff_cache',
    '.tox',
    '.venv',
    'venv',
    '__pycache__',
    'benchmarks/**/__pycache__',
    'examples/**/__pycache__',
    'packages/**/__pycache__',
    'scripts/**/__pycache__',
    'tests/**/__pycache__',
    'htmlcov',
    'test-reports',
    'allure-results',
    'allure-report',
]

TOOLS_PATTERNS = ['var/tools', *TOOLS_STATE_PATTERNS]

VAR_PATTERNS = [
    'var/artifacts',
    'var/benchmarks',
    'var/cache',
    'var/data',
    'var/evidence',
    'var/reports',
    'var/tools',
    'var/tmp',
    'var/venvs',
]

VAR_LEGACY_PATTERNS = [
    'var/.tox',
    'var/airflow',
    'var/airflow-artifacts',
    'var/e2e-artifacts*',
    'var/pip-wheels',
    'var/reports/benchmarks',
    'var/test-reports',
    'var/*.duckdb',
    'var/*.html',
    'var/*.js',
]

# ============================================================================
# Helpers
# ============================================================================


def _expand_patterns(root: Path, patterns: Iterable[str]) -> List[Path]:
    targets: List[Path] = []
    seen = set()
    for pattern in patterns:
        if any(char in pattern for char in '*?['):
            matches = list(root.glob(pattern))
        else:
            candidate = root / pattern
            matches = [candidate] if candidate.exists() else []
        for path in matches:
            if path == root or not path.exists():
                continue
            if path in seen:
                continue
            seen.add(path)
            targets.append(path)
    return targets


def _remove_path(path: Path) -> None:
    if path.is_dir():
        shutil.rmtree(path)
    else:
        path.unlink()


# ============================================================================
# CLI
# ============================================================================


app = typer.Typer(help='Clean legacy artifacts.', add_completion=False)


@app.command()
def run(
    ctx: typer.Context,
    apply: bool = typer.Option(False, '--apply', help='Remove files instead of dry-run.'),
    include_var: bool = typer.Option(False, '--include-var', help='Include var/ artifacts.'),
    include_tools: bool = typer.Option(False, '--include-tools', help='Include tools/ artifacts.'),
    config_path: Optional[str] = CONFIG_OPTION,
    config_section: Optional[str] = CONFIG_SECTION_OPTION,
    log_json: bool = LOG_JSON_OPTION,
) -> int:
    args = SimpleNamespace(apply=apply, include_var=include_var, include_tools=include_tools)
    apply_cli_options(
        ctx,
        args,
        config_path=config_path,
        config_section=config_section,
        log_json=log_json,
        script_path=Path(__file__),
    )
    root = repo_root()
    patterns = list(LEGACY_PATTERNS)
    patterns.extend(TOOLS_CACHE_PATTERNS)
    if args.include_tools:
        patterns.extend(TOOLS_PATTERNS)
    if args.include_var:
        patterns.extend(VAR_PATTERNS)
        patterns.extend(VAR_LEGACY_PATTERNS)
    targets = _expand_patterns(root, patterns)

    if not targets:
        print('No artifacts found.')
        return 0

    if not args.apply:
        print('Dry-run (use --apply to remove):')
        for path in targets:
            print(f'- {path.relative_to(root)}')
        return 0

    for path in targets:
        _remove_path(path)
        print(f'Removed {path.relative_to(root)}')
    return 0


# ============================================================================
# Main
# ============================================================================


def main() -> int:
    return run_app(app)


if __name__ == '__main__':
    raise SystemExit(main())
