"""Run fast doc checks on changed Markdown files."""

# ============================================================================
# Imports
# ============================================================================

import os
from concurrent.futures import ThreadPoolExecutor
from concurrent.futures import as_completed
from pathlib import Path
from types import SimpleNamespace
from typing import Dict
from typing import List
from typing import Optional
from typing import Sequence

from di_effect_cli.output import emit_line
from di_effect_cli.runtime import run_app
from di_effect_cli.runtime import typer
from di_effect_stdlib.io.path_scan import DEFAULT_SKIP_PARTS
from scripts._shared._config import CONFIG_OPTION
from scripts._shared._config import CONFIG_SECTION_OPTION
from scripts._shared._config import LOG_JSON_OPTION
from scripts._shared._config import apply_cli_options
from scripts._shared._doc_checks import build_doc_check_steps
from scripts._shared._doc_utils import partition_docs
from scripts._shared._doc_utils import rel_paths
from scripts._shared._doc_utils import resolve_doc_paths
from scripts._shared._git_utils import git_changed_files
from scripts._shared._script_utils import apply_pythonpath
from scripts._shared._script_utils import repo_root
from scripts._shared._tooling import run_command

# ============================================================================
# Config
# ============================================================================

EXCLUDE_PARTS = DEFAULT_SKIP_PARTS

# ============================================================================
# CLI
# ============================================================================

app = typer.Typer(help='Run fast doc checks on changed Markdown files.', add_completion=False)

PATHS_ARGUMENT = typer.Argument(
    None,
    help='Markdown files or directories to scan (defaults to git diff).',
)

BASE_OPTION = typer.Option(
    None,
    '--base',
    help='Git base ref for diff when no paths are provided.',
)

HEAD_OPTION = typer.Option(
    None,
    '--head',
    help='Git head ref for diff when no paths are provided.',
)

DOC_JOBS_OPTION = typer.Option(
    None,
    '--doc-jobs',
    help='Override doc link check parallelism.',
)

JOBS_OPTION = typer.Option(
    None,
    '--jobs',
    help='Override parallel command workers.',
)

MERMAID_JOBS_OPTION = typer.Option(
    None,
    '--mermaid-jobs',
    help='Override Mermaid render parallelism.',
)

MERMAID_CACHE_OPTION = typer.Option(
    None,
    '--mermaid-cache/--no-mermaid-cache',
    help='Enable/disable Mermaid render cache.',
)

MERMAID_CONFIG_OPTION = typer.Option(
    None,
    '--mermaid-config',
    help='Mermaid CLI config file path override.',
)


@app.command()
def run(  # noqa: PLR0913 - CLI options surface
    ctx: typer.Context,
    paths: List[Path] = PATHS_ARGUMENT,
    base: Optional[str] = BASE_OPTION,
    head: Optional[str] = HEAD_OPTION,
    doc_jobs: Optional[int] = DOC_JOBS_OPTION,
    jobs: Optional[int] = JOBS_OPTION,
    mermaid_jobs: Optional[int] = MERMAID_JOBS_OPTION,
    mermaid_cache: Optional[bool] = MERMAID_CACHE_OPTION,
    mermaid_config: Optional[str] = MERMAID_CONFIG_OPTION,
    config_path: Optional[str] = CONFIG_OPTION,
    config_section: Optional[str] = CONFIG_SECTION_OPTION,
    log_json: bool = LOG_JSON_OPTION,
) -> int:
    """Run fast doc checks on selected Markdown files.

    Args:
        ctx: Typer context.
        paths: Markdown files or directories to scan.
        base: Git base ref for diff when no paths are provided.
        head: Git head ref for diff when no paths are provided.
        doc_jobs: Override doc link check parallelism.
        jobs: Override parallel command workers.
        mermaid_jobs: Override Mermaid render parallelism.
        mermaid_cache: Toggle Mermaid render cache.
        mermaid_config: Mermaid CLI config file path override.
        config_path: Optional configuration file path.
        config_section: Optional configuration section name.
        log_json: When True, emit log output as JSON.

    Returns:
        Process exit code, where 0 is success.
    """
    args = SimpleNamespace(
        paths=paths,
        base=base,
        head=head,
        doc_jobs=doc_jobs,
        jobs=jobs,
        mermaid_jobs=mermaid_jobs,
        mermaid_cache=mermaid_cache,
        mermaid_config=mermaid_config,
    )
    apply_cli_options(
        ctx,
        args,
        config_path=config_path,
        config_section=config_section,
        log_json=log_json,
        script_path=Path(__file__),
    )
    root = repo_root()
    md_paths = _resolve_markdown_paths(args, root)
    if md_paths is None:
        emit_line('Unable to resolve git diff; run scripts.run.run_doc_checks for full scan.')
        return 1

    if not md_paths:
        emit_line('No markdown files to check.')
        return 0

    docs_paths, ssot_paths = partition_docs(root, md_paths)
    steps = build_doc_check_steps(
        rel_all=rel_paths(root, md_paths),
        rel_docs=rel_paths(root, docs_paths) if docs_paths else [],
        rel_ssot=rel_paths(root, ssot_paths) if ssot_paths else [],
        doc_jobs=args.doc_jobs,
        mermaid_jobs=args.mermaid_jobs,
        mermaid_cache=args.mermaid_cache,
        mermaid_config=args.mermaid_config,
        markdown_root=None,
        docs_linkcheck_output=None,
        include_ssot=True,
        include_linkcheck=False,
        path_limited=True,
        ssot_mode='fast',
    )
    env = apply_pythonpath(root=root)
    exit_code = _run_commands(steps, root=root, env=env, max_workers=args.jobs)
    if exit_code != 0:
        return exit_code

    emit_line('Fast doc checks completed successfully.')
    return 0


# ============================================================================
# Helpers
# ============================================================================


def _is_excluded(path: Path) -> bool:
    """Return True when a path is excluded from doc checks."""
    return any(part.lower() in EXCLUDE_PARTS for part in path.parts)


def _collect_changed_markdown(
    root: Path,
    *,
    base: Optional[str],
    head: Optional[str],
) -> Optional[List[Path]]:
    """Collect changed markdown files from git diff.

    Args:
        root: Repository root.
        base: Git base ref for diff.
        head: Git head ref for diff.

    Returns:
        List of markdown paths, or None when diff cannot be resolved.
    """
    changed = git_changed_files(root, base, head)
    if changed is None:
        return None
    files: List[Path] = []
    seen = set()
    for rel in changed:
        if not rel.lower().endswith('.md'):
            continue
        path = (root / rel).resolve()
        if not path.is_file() or _is_excluded(path):
            continue
        if path in seen:
            continue
        seen.add(path)
        files.append(path)
    return sorted(files)


def _run_command(label: str, command: List[str], *, root: Path, env: dict) -> int:
    """Run a command step and return its exit code."""
    emit_line(f'{label}...')
    result = run_command(command, cwd=root, env=env)
    if result.returncode != 0:
        emit_line(f'Failed: {label}')
    return result.returncode


def _resolve_markdown_paths(args: SimpleNamespace, root: Path) -> Optional[List[Path]]:
    """Resolve markdown paths from explicit input or git diff.

    Args:
        args: Parsed CLI arguments.
        root: Repository root.

    Returns:
        List of markdown paths, or None when diff cannot be resolved.
    """
    raw_paths = [Path(item) for item in (args.paths or [])]
    if raw_paths:
        return sorted(resolve_doc_paths(root, paths=raw_paths, repo_root=root))
    return _collect_changed_markdown(root, base=args.base, head=args.head)


def _resolve_parallelism(task_count: int, override: Optional[int]) -> int:
    """Resolve the worker count for parallel execution."""
    if override is not None:
        return max(1, override)
    if task_count <= 1:
        return 1
    cpu_count = os.cpu_count() or 4
    return min(4, cpu_count, task_count)


def _run_commands(
    steps: Sequence[Dict[str, List[str]]],
    *,
    root: Path,
    env: dict,
    max_workers: Optional[int],
) -> int:
    """Run command steps with limited parallelism.

    Args:
        steps: Command steps to execute.
        root: Repository root.
        env: Environment variables for commands.
        max_workers: Optional worker override.

    Returns:
        Process exit code, where 0 is success.
    """
    if not steps:
        return 0
    primary = list(steps[:2])
    secondary = list(steps[2:])

    for step in primary:
        exit_code = _run_command(step['label'], step['command'], root=root, env=env)
        if exit_code != 0:
            return exit_code

    if not secondary:
        return 0

    failures = False
    max_workers = _resolve_parallelism(len(secondary), max_workers)
    with ThreadPoolExecutor(max_workers=max_workers) as executor:
        future_map = {
            executor.submit(
                _run_command,
                step['label'],
                step['command'],
                root=root,
                env=env,
            ): step['label']
            for step in secondary
        }
        for future in as_completed(future_map):
            if future.result() != 0:
                failures = True
    return 1 if failures else 0


# ============================================================================
# Main
# ============================================================================


def main() -> int:
    """Run the CLI entry point."""
    return run_app(app)


if __name__ == '__main__':
    raise SystemExit(main())
