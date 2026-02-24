"""Run fast doc checks on changed Markdown files."""

# ============================================================================
# Imports
# ============================================================================

import os
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from concurrent.futures import as_completed
from pathlib import Path
from types import SimpleNamespace
from typing import Iterable
from typing import List
from typing import Optional
from typing import Sequence
from typing import Set
from typing import Tuple

from di_effect_cli.output import emit_line
from di_effect_cli.runtime import run_app
from di_effect_cli.runtime import typer
from di_effect_stdlib.io.path_scan import DEFAULT_SKIP_PARTS
from di_effect_stdlib.text.paths import iter_text_paths
from scripts._shared._config import CONFIG_OPTION
from scripts._shared._config import CONFIG_SECTION_OPTION
from scripts._shared._config import LOG_JSON_OPTION
from scripts._shared._config import apply_cli_options
from scripts._shared._git_utils import git_changed_files
from scripts._shared._script_utils import apply_pythonpath
from scripts._shared._script_utils import repo_root

# ============================================================================
# Config
# ============================================================================

EXCLUDE_PARTS = DEFAULT_SKIP_PARTS

DOCS_DIR = 'docs'
SSOT_DIR = 'ssot'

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

    docs_paths, ssot_paths = _partition_docs(root, md_paths)
    commands = _build_commands(
        args,
        root,
        md_paths=md_paths,
        docs_paths=docs_paths,
        ssot_paths=ssot_paths,
    )
    env = apply_pythonpath(root=root)
    exit_code = _run_commands(commands, root=root, env=env, max_workers=args.jobs)
    if exit_code != 0:
        return exit_code

    emit_line('Fast doc checks completed successfully.')
    return 0


# ============================================================================
# Helpers
# ============================================================================


def _is_excluded(path: Path) -> bool:
    return any(part.lower() in EXCLUDE_PARTS for part in path.parts)


def _expand_paths(paths: Iterable[Path], root: Path) -> List[Path]:
    candidates = iter_text_paths(root, paths, suffixes=('.md',))
    expanded: List[Path] = []
    seen: Set[Path] = set()
    for path in candidates:
        if path in seen:
            continue
        seen.add(path)
        expanded.append(path)
    return sorted(expanded)


def _collect_changed_markdown(
    root: Path,
    *,
    base: Optional[str],
    head: Optional[str],
) -> Optional[List[Path]]:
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


def _partition_docs(root: Path, paths: Sequence[Path]) -> Tuple[List[Path], List[Path]]:
    docs_root = root / DOCS_DIR
    docs: List[Path] = []
    ssot: List[Path] = []
    for path in paths:
        try:
            rel = path.relative_to(docs_root)
        except ValueError:
            continue
        docs.append(path)
        if rel.parts and rel.parts[0] == SSOT_DIR:
            ssot.append(path)
    return docs, ssot


def _rel_paths(root: Path, paths: Sequence[Path]) -> List[str]:
    return [path.relative_to(root).as_posix() for path in paths]


def _run_command(label: str, command: List[str], *, root: Path, env: dict) -> int:
    emit_line(f'{label}...')
    result = subprocess.run(command, cwd=str(root), check=False, env=env)
    if result.returncode != 0:
        emit_line(f'Failed: {label}')
    return result.returncode


def _resolve_markdown_paths(args: SimpleNamespace, root: Path) -> Optional[List[Path]]:
    raw_paths = [Path(item) for item in (args.paths or [])]
    if raw_paths:
        return _expand_paths(raw_paths, root)
    return _collect_changed_markdown(root, base=args.base, head=args.head)


def _build_commands(
    args: SimpleNamespace,
    root: Path,
    *,
    md_paths: Sequence[Path],
    docs_paths: Sequence[Path],
    ssot_paths: Sequence[Path],
) -> List[Tuple[str, List[str]]]:
    rel_all = _rel_paths(root, md_paths)
    rel_docs = _rel_paths(root, docs_paths) if docs_paths else []
    rel_ssot = _rel_paths(root, ssot_paths) if ssot_paths else []
    commands: List[Tuple[str, List[str]]] = []

    mdformat_command = [sys.executable, '-m', 'scripts.run.run_markdown_format', '--check']
    if rel_ssot:
        mdformat_command.append('--include-ssot')
    mdformat_command.extend(rel_all)
    commands.append(('Markdown format (mdformat)', mdformat_command))

    markdownlint_command = [
        sys.executable,
        '-m',
        'scripts.checks.check_markdown_lint',
        *rel_all,
    ]
    commands.append(('Markdown lint', markdownlint_command))

    line_break_command = [
        sys.executable,
        '-m',
        'scripts.checks.check_markdown_line_breaks',
        *rel_all,
    ]
    commands.append(('Markdown line breaks', line_break_command))

    markdown_format_command = [
        sys.executable,
        '-m',
        'scripts.checks.check_markdown_format',
        *rel_all,
    ]
    commands.append(('Markdown format', markdown_format_command))

    markdown_structure_command = [
        sys.executable,
        '-m',
        'scripts.checks.check_markdown_structure',
        *rel_all,
    ]
    commands.append(('Markdown structure', markdown_structure_command))

    doc_modules_command = [
        sys.executable,
        '-m',
        'scripts.checks.check_doc_modules',
        *rel_all,
    ]
    commands.append(('Doc module commands', doc_modules_command))

    if rel_docs:
        doc_links_command = [sys.executable, '-m', 'scripts.lint.check_doc_links']
        if args.doc_jobs is not None:
            doc_links_command.extend(['--jobs', str(args.doc_jobs)])
        doc_links_command.extend(rel_docs)
        commands.append(('Doc links', doc_links_command))

        mermaid_command = [
            sys.executable,
            '-m',
            'scripts.run.run_mermaid_render',
            '--root',
            DOCS_DIR,
        ]
        if args.mermaid_jobs is not None:
            mermaid_command.extend(['--jobs', str(args.mermaid_jobs)])
        if args.mermaid_cache is not None:
            mermaid_command.append('--cache' if args.mermaid_cache else '--no-cache')
        if args.mermaid_config:
            mermaid_command.extend(['--mermaid-config', args.mermaid_config])
        mermaid_command.extend(rel_docs)
        commands.append(('Mermaid render', mermaid_command))

    if rel_ssot:
        doc_format_command = [
            sys.executable,
            '-m',
            'scripts.checks.check_doc_format',
            '--warn-only',
            *rel_ssot,
        ]
        commands.append(('SSOT doc format (warn-only)', doc_format_command))

        doc_size_command = [
            sys.executable,
            '-m',
            'scripts.checks.check_doc_size',
            '--warn-only',
            *rel_ssot,
        ]
        commands.append(('SSOT doc size (warn-only)', doc_size_command))

    return commands


def _resolve_parallelism(task_count: int, override: Optional[int]) -> int:
    if override is not None:
        return max(1, override)
    if task_count <= 1:
        return 1
    cpu_count = os.cpu_count() or 4
    return min(4, cpu_count, task_count)


def _run_commands(
    commands: Sequence[Tuple[str, List[str]]],
    *,
    root: Path,
    env: dict,
    max_workers: Optional[int],
) -> int:
    if not commands:
        return 0
    primary = list(commands[:2])
    secondary = list(commands[2:])

    for label, command in primary:
        exit_code = _run_command(label, command, root=root, env=env)
        if exit_code != 0:
            return exit_code

    if not secondary:
        return 0

    failures = False
    max_workers = _resolve_parallelism(len(secondary), max_workers)
    with ThreadPoolExecutor(max_workers=max_workers) as executor:
        future_map = {
            executor.submit(_run_command, label, command, root=root, env=env): label
            for label, command in secondary
        }
        for future in as_completed(future_map):
            if future.result() != 0:
                failures = True
    return 1 if failures else 0


# ============================================================================
# Main
# ============================================================================


def main() -> int:
    return run_app(app)


if __name__ == '__main__':
    raise SystemExit(main())
