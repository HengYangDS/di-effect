"""Clean non-canonical artifacts from the repository root."""

# ============================================================================
# Imports
# ============================================================================

import shutil
from pathlib import Path
from types import SimpleNamespace
from typing import Optional

from di_effect_stdlib.io.path_scan import iter_paths_by_root_glob
from di_effect_tooling.artifacts.policy import TOOLS_CACHE_PATTERNS
from di_effect_tooling.artifacts.policy import TOOLS_STATE_PATTERNS
from di_effect_tooling.cli.config import CONFIG_OPTION
from di_effect_tooling.cli.config import CONFIG_SECTION_OPTION
from di_effect_tooling.cli.config import LOG_JSON_OPTION
from di_effect_tooling.cli.config import apply_cli_options
from di_effect_tooling.cli.output import emit_line
from di_effect_tooling.cli.runtime import run_app
from di_effect_tooling.cli.runtime import typer
from di_effect_tooling.repo.bootstrap import bootstrap_script
from di_effect_tooling.repo.layout import DOCS_DIRNAME
from di_effect_tooling.repo.layout import EXAMPLES_DIRNAME
from di_effect_tooling.repo.layout import PACKAGES_DIRNAME
from di_effect_tooling.repo.layout import SCRIPTS_DIRNAME
from di_effect_tooling.repo.layout import TESTS_DIRNAME
from di_effect_tooling.repo.root import repo_root

# ============================================================================
# Config
# ============================================================================

SCRIPT_ROOT = bootstrap_script(Path(__file__))


ROOT_ARTIFACT_PATTERNS = [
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
    'artifacts',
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

VAR_NONCANONICAL_PATTERNS = [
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

app = typer.Typer(help='Clean non-canonical artifacts.', add_completion=False)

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
    """Run the command."""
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
    patterns = list(ROOT_ARTIFACT_PATTERNS)
    patterns.extend(TOOLS_CACHE_PATTERNS)
    if args.include_tools:
        patterns.extend(TOOLS_PATTERNS)
    if args.include_var:
        patterns.extend(VAR_PATTERNS)
        patterns.extend(VAR_NONCANONICAL_PATTERNS)
    targets = iter_paths_by_root_glob(root, patterns)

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
    """CLI entrypoint."""
    return run_app(app)


if __name__ == '__main__':
    raise SystemExit(main())
