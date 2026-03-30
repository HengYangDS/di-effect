"""Clean non-canonical artifacts from the repository root."""

# ============================================================================
# Imports
# ============================================================================

import shutil
from pathlib import Path
from types import SimpleNamespace
from typing import List
from typing import Optional
from typing import Tuple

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
from di_effect_tooling.repo.root_artifacts_policy import ROOT_ARTIFACTS
from di_effect_tooling.repo.root_artifacts_policy import ROOT_GLOBS
from di_effect_tooling.repo.root_artifacts_policy import ROOT_PRESERVE_FIRST_ARTIFACTS

# ============================================================================
# Config
# ============================================================================

SCRIPT_ROOT = bootstrap_script(Path(__file__))


ROOT_ARTIFACT_PATTERNS = [
    *ROOT_ARTIFACTS,
    *ROOT_GLOBS,
    f'{EXAMPLES_DIRNAME}/**/__pycache__',
    f'{PACKAGES_DIRNAME}/**/__pycache__',
    f'{SCRIPTS_DIRNAME}/**/__pycache__',
    f'{TESTS_DIRNAME}/**/__pycache__',
    f'{DOCS_DIRNAME}/_build',
]
PRESERVE_FIRST_ARTIFACTS = frozenset(ROOT_PRESERVE_FIRST_ARTIFACTS)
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
    cleanable_targets, preserve_first_targets = _split_preserve_first_targets(root, targets)

    if preserve_first_targets:
        _emit_preserve_first_notice(root, preserve_first_targets)

    if not cleanable_targets:
        if not preserve_first_targets:
            emit_line('No artifacts found.')
        return 1 if preserve_first_targets else 0

    if not args.apply:
        emit_line('Dry-run (use --apply to remove):')
        for path in cleanable_targets:
            emit_line(f'- {path.relative_to(root).as_posix()}')
        return 1 if preserve_first_targets else 0

    for path in cleanable_targets:
        _remove_path(path)
        emit_line(f'Removed {path.relative_to(root).as_posix()}')
    return 1 if preserve_first_targets else 0


# ============================================================================
# Helpers
# ============================================================================


def _split_preserve_first_targets(root: Path, targets: List[Path]) -> Tuple[List[Path], List[Path]]:
    """Split cleanup targets into cleanable entries and preserve-first hidden state."""
    cleanable: List[Path] = []
    preserve_first: List[Path] = []
    for path in targets:
        rel_path = path.relative_to(root).as_posix()
        if rel_path in PRESERVE_FIRST_ARTIFACTS:
            preserve_first.append(path)
            continue
        cleanable.append(path)
    return cleanable, preserve_first


def _emit_preserve_first_notice(root: Path, targets: List[Path]) -> None:
    """Explain why preserve-first hidden state is not auto-deleted."""
    emit_line('Manual recovery required before cleanup:')
    for path in targets:
        emit_line(f'- {path.relative_to(root).as_posix()}')
    emit_line(
        'Run `python -m scripts.git.recover_ide_shelf` from the affected checkout; '
        'add `--drop-source` after the recovery archive succeeds.'
    )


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
