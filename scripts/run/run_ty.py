"""Run ty type checking with repository defaults.

Responsibility: run ty as a supplemental type checker alongside mypy.
Usage: python -m scripts.run.run_ty [paths...]
Boundary: only check Python sources; skip gracefully on unsupported Python runtime.
"""

# ============================================================================
# Imports
# ============================================================================

import sys
from pathlib import Path
from types import SimpleNamespace
from typing import List
from typing import Optional

from di_effect_stdlib.io.path_scan import iter_repo_paths_by_suffix
from di_effect_tooling.cli.config import CONFIG_OPTION
from di_effect_tooling.cli.config import CONFIG_SECTION_OPTION
from di_effect_tooling.cli.config import LOG_JSON_OPTION
from di_effect_tooling.cli.config import apply_cli_options
from di_effect_tooling.cli.output import emit_line
from di_effect_tooling.cli.runtime import run_app
from di_effect_tooling.cli.runtime import typer
from di_effect_tooling.process.commands import require_executable
from di_effect_tooling.repo.bootstrap import bootstrap_script
from di_effect_tooling.repo.packages import package_src_paths
from di_effect_tooling.repo.paths.formatting import normalize_path
from di_effect_tooling.repo.pythonpath import apply_pythonpath
from di_effect_tooling.repo.root import repo_root
from di_effect_tooling.workflow.steps import run_labeled_command

# ============================================================================
# Config
# ============================================================================

SCRIPT_ROOT = bootstrap_script(Path(__file__))
_MIN_SUPPORTED_PYTHON = (3, 8)

# ============================================================================
# CLI
# ============================================================================

app = typer.Typer(help='Run ty type checks with repository defaults.', add_completion=False)

PATHS_ARGUMENT = typer.Argument(
    None,
    help='Files or directories to type-check (defaults to full project scope).',
)


@app.command()
def run(
    ctx: typer.Context,
    paths: Optional[List[Path]] = PATHS_ARGUMENT,
    config_path: Optional[str] = CONFIG_OPTION,
    config_section: Optional[str] = CONFIG_SECTION_OPTION,
    log_json: bool = LOG_JSON_OPTION,
) -> int:
    """Run the command."""
    args = SimpleNamespace(paths=paths)
    apply_cli_options(
        ctx,
        args,
        config_path=config_path,
        config_section=config_section,
        log_json=log_json,
        script_path=Path(__file__),
    )
    return _run(args)


# ============================================================================
# Helpers
# ============================================================================


def _run(args: SimpleNamespace) -> int:
    """Run ty checks."""
    if sys.version_info < _MIN_SUPPORTED_PYTHON:
        emit_line(
            'Skipping ty: current Python {0}.{1} is below required {2}.{3}.'.format(
                sys.version_info[0],
                sys.version_info[1],
                _MIN_SUPPORTED_PYTHON[0],
                _MIN_SUPPORTED_PYTHON[1],
            )
        )
        return 0

    root = repo_root()
    executable = require_executable('ty', install_hint='Install ty first (e.g. pip install ty).')
    if not executable:
        return 1

    targets = _resolve_targets(root, args.paths or [])
    command = _build_command(executable=executable, root=root, targets=targets)
    env = apply_pythonpath()
    return run_labeled_command('Running ty', command, cwd=root, env=env)


def _resolve_targets(root: Path, paths: List[Path]) -> List[str]:
    """Resolve CLI paths into ty targets."""
    if not paths:
        return []
    expanded: List[Path] = []
    seen = set()
    for path in paths:
        resolved = normalize_path(path, root)
        if resolved.is_dir():
            candidates = iter_repo_paths_by_suffix(resolved, suffixes=['.py', '.pyi'])
        elif resolved.suffix.lower() in {'.py', '.pyi'}:
            candidates = [resolved]
        else:
            continue
        for candidate in candidates:
            if candidate in seen:
                continue
            seen.add(candidate)
            expanded.append(candidate)
    targets: List[str] = []
    for candidate in expanded:
        try:
            targets.append(candidate.relative_to(root).as_posix())
        except ValueError:
            targets.append(str(candidate))
    return targets


def _build_command(*, executable: str, root: Path, targets: List[str]) -> List[str]:
    """Build the ty command with monorepo module-discovery hints."""
    command = [executable, 'check', '--project', str(root)]
    for search_path in _resolve_extra_search_paths(root):
        command.extend(['--extra-search-path', search_path])
    command.extend(targets)
    return command


def _resolve_extra_search_paths(root: Path) -> List[str]:
    """Return package src paths for ty module resolution."""
    paths: List[str] = []
    seen = set()
    for src_path in package_src_paths(root):
        normalized = str(src_path.resolve())
        if normalized in seen:
            continue
        seen.add(normalized)
        paths.append(normalized)
    return paths


# ============================================================================
# Main
# ============================================================================


def main() -> int:
    """CLI entrypoint."""
    return run_app(app)


if __name__ == '__main__':
    raise SystemExit(main())
