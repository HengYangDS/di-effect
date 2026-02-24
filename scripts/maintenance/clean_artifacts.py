"""Clean legacy artifacts from the repository root."""

# ============================================================================
# Imports
# ============================================================================

import shutil
from pathlib import Path
from types import SimpleNamespace
from typing import Iterable
from typing import List
from typing import Optional

from di_effect_cli.output import emit_line
from di_effect_cli.runtime import run_app
from di_effect_cli.runtime import typer
from scripts._shared._artifact_policy import TOOLS_CACHE_PATTERNS
from scripts._shared._artifact_policy import TOOLS_STATE_PATTERNS
from scripts._shared._bootstrap import bootstrap_script
from scripts._shared._config import CONFIG_OPTION
from scripts._shared._config import CONFIG_SECTION_OPTION
from scripts._shared._config import LOG_JSON_OPTION
from scripts._shared._config import apply_cli_options
from scripts._shared._script_utils import DOCS_DIRNAME
from scripts._shared._script_utils import EXAMPLES_DIRNAME
from scripts._shared._script_utils import PACKAGES_DIRNAME
from scripts._shared._script_utils import SCRIPTS_DIRNAME
from scripts._shared._script_utils import TESTS_DIRNAME
from scripts._shared._script_utils import repo_root

# ============================================================================
# Config
# ============================================================================

SCRIPT_ROOT = bootstrap_script(Path(__file__))


LEGACY_PATTERNS = [
    '.benchmarks',
    '.coverage',
    '.coverage.*',
    'coverage.xml',
    'junit.xml',
    '.hypothesis',
    '.import_linter_cache',
    '.mypy_cache',
    '.pytest_cache',
    '.ruff_cache',
    '.tox',
    '.venv',
    'venv',
    '__pycache__',
    'benchmarks',
    f'{EXAMPLES_DIRNAME}/**/__pycache__',
    f'{PACKAGES_DIRNAME}/**/__pycache__',
    f'{SCRIPTS_DIRNAME}/**/__pycache__',
    f'{TESTS_DIRNAME}/**/__pycache__',
    f'{DOCS_DIRNAME}/_build',
    'htmlcov',
    'test-reports',
    'allure-results',
    'allure-report',
]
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
    'var/test-reports',
    'var/*.duckdb',
    'var/*.html',
    'var/*.js',
]


TOOLS_PATTERNS = ['var/tools', *TOOLS_STATE_PATTERNS]

# ============================================================================
# CLI
# ============================================================================

app = typer.Typer(help='Clean legacy artifacts.', add_completion=False)

# Helpers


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
        emit_line('No artifacts found.')
        return 0

    if not args.apply:
        emit_line('Dry-run (use --apply to remove):')
        for path in targets:
            emit_line(f'- {path.relative_to(root)}')
        return 0

    for path in targets:
        _remove_path(path)
        emit_line(f'Removed {path.relative_to(root)}')
    return 0


# ============================================================================
# Helpers
# ============================================================================


def _expand_patterns(root: Path, patterns: Iterable[str]) -> List[Path]:
    """Expand patterns."""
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
    """Return remove path."""
    if path.is_dir():
        shutil.rmtree(path)
    else:
        path.unlink()


# ============================================================================
# Main
# ============================================================================


def main() -> int:
    return run_app(app)


if __name__ == '__main__':
    raise SystemExit(main())
