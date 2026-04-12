"""Run fast doc checks on changed Markdown files."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from types import SimpleNamespace
from typing import List
from typing import Mapping
from typing import Optional
from typing import Sequence

from di_effect_stdlib.io.path_scan import DEFAULT_SKIP_PARTS
from di_effect_tooling.cli.config import CONFIG_OPTION
from di_effect_tooling.cli.config import CONFIG_SECTION_OPTION
from di_effect_tooling.cli.config import LOG_JSON_OPTION
from di_effect_tooling.cli.config import prepare_cli_args
from di_effect_tooling.cli.output import emit_line
from di_effect_tooling.cli.runtime import run_app
from di_effect_tooling.cli.runtime import typer
from di_effect_tooling.docs.paths import is_translation_backup
from di_effect_tooling.docs.paths import partition_docs
from di_effect_tooling.docs.paths import rel_paths
from di_effect_tooling.docs.paths import resolve_doc_paths
from di_effect_tooling.git.commands import git_changed_files
from di_effect_tooling.process.commands import build_module_command
from di_effect_tooling.repo.pythonpath import apply_pythonpath
from di_effect_tooling.repo.root import repo_root
from di_effect_tooling.workflow.steps import run_labeled_command
from di_effect_tooling.workflow.steps import run_labeled_steps_partitioned
from scripts.run.doc_checks_plan import build_doc_check_steps

# ============================================================================
# Config
# ============================================================================

EXCLUDE_PARTS = DEFAULT_SKIP_PARTS
PRIMARY_DOC_CHECK_LABEL_PREFIXES = (
    'Check doc filename casing',
    'Check markdown line breaks',
    'Check markdown EOF',
)
DOC_REGISTRY_SYNC_LABEL = 'Check doc registry sync'
DOC_REGISTRY_SYNC_MODULE = 'scripts.docs.generate_ssot_views'
DOCOS_ARTIFACTS_LABEL = 'Check DocOS artifacts'
DOCOS_ARTIFACTS_MODULE = 'scripts.docs.generate_docos_artifacts'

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

AUTO_OPTIMIZE_OPTION = typer.Option(
    False,
    '--auto-optimize/--no-auto-optimize',
    help='Run docs opportunity scan (detect-only) before fast checks.',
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
    auto_optimize: bool = AUTO_OPTIMIZE_OPTION,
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
        auto_optimize: Run docs opportunity scan (detect-only) before checks.
        config_path: Optional configuration file path.
        config_section: Optional configuration section name.
        log_json: When True, emit log output as JSON.

    Returns:
        Process exit code, where 0 is success.
    """
    args = prepare_cli_args(
        ctx,
        config_path=config_path,
        config_section=config_section,
        log_json=log_json,
        script_path=Path(__file__),
        paths=paths,
        base=base,
        head=head,
        doc_jobs=doc_jobs,
        jobs=jobs,
        mermaid_jobs=mermaid_jobs,
        mermaid_cache=mermaid_cache,
        mermaid_config=mermaid_config,
        auto_optimize=auto_optimize,
    )
    return _run(args)


def _run(args: SimpleNamespace) -> int:
    """Execute fast documentation checks."""
    root = repo_root()
    md_paths = _resolve_markdown_paths(args, root)
    changed_markdown_rel_paths = _resolve_changed_markdown_rel_paths(args, root, md_paths)
    if md_paths is None or changed_markdown_rel_paths is None:
        emit_line('Unable to resolve git diff; run scripts.run.run_doc_checks for full scan.')
        return 1
    env = apply_pythonpath(root=root)
    requires_registry_sync = _requires_doc_registry_sync_check(changed_markdown_rel_paths)
    if requires_registry_sync:
        sync_exit = _run_doc_registry_sync_check(
            root,
            env=env,
            changed_markdown_rel_paths=changed_markdown_rel_paths,
        )
        if sync_exit != 0:
            return sync_exit
        docos_exit = _run_docos_artifacts_check(root, env=env)
        if docos_exit != 0:
            return docos_exit

    if not md_paths:
        emit_line('No markdown files to check.')
        emit_line('Fast doc checks completed successfully.')
        return 0

    rel_md_paths = rel_paths(root, md_paths)
    if args.auto_optimize:
        optimize_exit = run_labeled_command(
            'Docs opportunity scan',
            _build_auto_optimize_command(rel_md_paths),
            cwd=root,
            env=env,
        )
        if optimize_exit != 0:
            return optimize_exit

    docs_paths, ssot_paths = partition_docs(root, md_paths)
    steps = build_doc_check_steps(
        rel_all=rel_md_paths,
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
    exit_code = run_labeled_steps_partitioned(
        steps,
        cwd=root,
        env=env,
        primary_count=_resolve_primary_step_count(steps),
        max_workers=args.jobs,
    )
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
    """Collect changed markdown files from git diff."""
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


def _collect_changed_markdown_rel_paths(
    root: Path,
    *,
    base: Optional[str],
    head: Optional[str],
) -> Optional[List[str]]:
    """Collect changed markdown paths from git diff, including deleted docs."""
    changed = git_changed_files(root, base, head)
    if changed is None:
        return None
    files: List[str] = []
    seen = set()
    for rel in changed:
        normalized = str(rel).replace('\\', '/').strip()
        if not normalized.lower().endswith('.md'):
            continue
        rel_path = Path(normalized)
        if _is_excluded(rel_path) or is_translation_backup(rel_path):
            continue
        if normalized in seen:
            continue
        seen.add(normalized)
        files.append(normalized)
    return sorted(files)


def _resolve_markdown_paths(args: SimpleNamespace, root: Path) -> Optional[List[Path]]:
    """Resolve markdown paths from explicit input or git diff."""
    raw_paths = [Path(item) for item in (args.paths or [])]
    if raw_paths:
        return sorted(resolve_doc_paths(root, paths=raw_paths, repo_root=root))
    return _collect_changed_markdown(root, base=args.base, head=args.head)


def _resolve_changed_markdown_rel_paths(
    args: SimpleNamespace,
    root: Path,
    md_paths: Optional[Sequence[Path]],
) -> Optional[List[str]]:
    """Resolve changed markdown relative paths, preserving deleted docs from git diff."""
    raw_paths = [Path(item) for item in (args.paths or [])]
    if raw_paths:
        return rel_paths(root, md_paths or [])
    return _collect_changed_markdown_rel_paths(root, base=args.base, head=args.head)


def _requires_doc_registry_sync_check(changed_markdown_rel_paths: Sequence[str]) -> bool:
    """Return whether one changed markdown path can affect DocOS registry views."""
    for rel_path in changed_markdown_rel_paths:
        normalized = str(rel_path).replace('\\', '/').strip().lstrip('./')
        if normalized.startswith('docs/'):
            return True
    return False


def _run_doc_registry_sync_check(
    root: Path,
    *,
    env: Mapping[str, str],
    changed_markdown_rel_paths: Sequence[str],
) -> int:
    """Run the generated registry sync consistency check."""
    return run_labeled_command(
        DOC_REGISTRY_SYNC_LABEL,
        _build_doc_registry_sync_command(changed_markdown_rel_paths),
        cwd=root,
        env=env,
    )


def _build_doc_registry_sync_command(changed_markdown_rel_paths: Sequence[str]) -> List[str]:
    """Build a scoped doc-registry sync command for changed docs markdown paths."""
    command = build_module_command(DOC_REGISTRY_SYNC_MODULE, '--check')
    command.extend(
        path
        for path in changed_markdown_rel_paths
        if str(path).replace('\\', '/').strip().startswith('docs/')
    )
    return command


def _run_docos_artifacts_check(
    root: Path,
    *,
    env: Mapping[str, str],
) -> int:
    """Run the DocOS artifacts consistency check."""
    return run_labeled_command(
        DOCOS_ARTIFACTS_LABEL,
        build_module_command(DOCOS_ARTIFACTS_MODULE, '--check'),
        cwd=root,
        env=env,
    )


def _build_auto_optimize_command(rel_paths_input: List[str]) -> List[str]:
    """Build docs opportunity scan command for a markdown scope."""
    command = build_module_command(
        'scripts.maintenance.auto_optimize_docs',
        '--detect-only',
        '--no-checks',
        '--fail-on-unfixed',
    )
    command.extend(rel_paths_input)
    return command


def _resolve_primary_step_count(steps: Sequence[Mapping[str, object]]) -> int:
    """Count the leading serial-only markdown steps, including Windows-safe batches."""
    count = 0
    for step in steps:
        label = str(step.get('label') or '')
        if label.startswith(PRIMARY_DOC_CHECK_LABEL_PREFIXES):
            count += 1
            continue
        if count > 0:
            return count
    return count or min(2, len(steps))


# ============================================================================
# Main
# ============================================================================


def main() -> int:
    """Run the CLI entry point."""
    return run_app(app)


if __name__ == '__main__':
    raise SystemExit(main())
