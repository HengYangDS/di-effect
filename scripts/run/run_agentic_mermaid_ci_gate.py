"""Run a fast Agentic Mermaid gate focused on changed markdown files."""

# ============================================================================
# Imports
# ============================================================================

import os
from pathlib import Path
from types import SimpleNamespace
from typing import List
from typing import Optional
from typing import Tuple

from di_effect_stdlib.io.path_scan import DEFAULT_SKIP_PARTS
from di_effect_stdlib.io.path_scan import DEFAULT_SKIP_ROOTS
from di_effect_tooling.cli.config import CONFIG_OPTION
from di_effect_tooling.cli.config import CONFIG_SECTION_OPTION
from di_effect_tooling.cli.config import LOG_JSON_OPTION
from di_effect_tooling.cli.config import apply_cli_options
from di_effect_tooling.cli.output import emit_line
from di_effect_tooling.cli.runtime import run_app
from di_effect_tooling.cli.runtime import typer
from di_effect_tooling.docs.paths import resolve_doc_paths
from di_effect_tooling.git.commands import git_changed_files
from di_effect_tooling.process.commands import build_module_command
from di_effect_tooling.repo.bootstrap import bootstrap_script
from di_effect_tooling.repo.paths.formatting import normalize_path
from di_effect_tooling.repo.root import repo_root
from di_effect_tooling.workflow.steps import run_labeled_command

# ============================================================================
# Config
# ============================================================================

SCRIPT_ROOT = bootstrap_script(Path(__file__))

_DEFAULTS = SimpleNamespace(
    compare_root='.',
    compare_cache=True,
    max_warnings=0,
    run_workflow=True,
    workflow_skip_likec4=True,
)

_FAST_SCOPE = ('docs/', 'examples/', 'README.md')

# ============================================================================
# CLI
# ============================================================================

PATHS_ARGUMENT = typer.Argument(
    None,
    help='Optional markdown files/directories to gate (defaults to git diff).',
)

app = typer.Typer(
    help='Run fast Agentic Mermaid gate on changed markdown files.',
    add_completion=False,
)


@app.command()
def run(
    ctx: typer.Context,
    compare_root: str = typer.Option(
        _DEFAULTS.compare_root,
        '--compare-root',
        help='Root directory used by Mermaid comparison rendering.',
    ),
    compare_cache: bool = typer.Option(
        _DEFAULTS.compare_cache,
        '--compare-cache/--no-compare-cache',
        help='Enable/disable Mermaid compare cache.',
    ),
    max_warnings: int = typer.Option(
        _DEFAULTS.max_warnings,
        '--max-warnings',
        min=0,
        help='Maximum apply warnings allowed before failure.',
    ),
    run_workflow: bool = typer.Option(
        _DEFAULTS.run_workflow,
        '--run-workflow/--skip-workflow',
        help='Run diagram workflow before dry-run gate.',
    ),
    workflow_skip_likec4: bool = typer.Option(
        _DEFAULTS.workflow_skip_likec4,
        '--workflow-skip-likec4/--workflow-with-likec4',
        help='Skip LikeC4 generation for faster gate execution.',
    ),
    base: Optional[str] = typer.Option(
        None,
        '--base',
        help='Git base ref (defaults to CI_MERGE_REQUEST_DIFF_BASE_SHA or CI_COMMIT_BEFORE_SHA).',
    ),
    head: Optional[str] = typer.Option(
        None,
        '--head',
        help='Git head ref (defaults to CI_COMMIT_SHA).',
    ),
    config_path: Optional[str] = CONFIG_OPTION,
    config_section: Optional[str] = CONFIG_SECTION_OPTION,
    log_json: bool = LOG_JSON_OPTION,
    paths: List[Path] = PATHS_ARGUMENT,
) -> int:
    """Run fast Mermaid gate for CI workflows."""
    args = SimpleNamespace(
        compare_root=compare_root,
        compare_cache=compare_cache,
        max_warnings=max_warnings,
        run_workflow=run_workflow,
        workflow_skip_likec4=workflow_skip_likec4,
        base=base,
        head=head,
        paths=paths,
    )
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
    """Execute fast Mermaid gate."""
    root = repo_root()
    compare_root = normalize_path(Path(args.compare_root), root)
    scope = _resolve_scope_paths(
        root=root,
        explicit_paths=args.paths or [],
        base=args.base,
        head=args.head,
    )
    if scope is None:
        emit_line('Unable to resolve changed markdown scope from git diff.')
        return 1
    if not scope:
        emit_line('No Mermaid-gated markdown changes detected; skipping fast gate.')
        return 0

    emit_line('Fast Mermaid gate scope: {0} file(s).'.format(len(scope)))
    command = _build_pipeline_command(
        compare_root=compare_root,
        compare_cache=args.compare_cache,
        max_warnings=args.max_warnings,
        run_workflow=args.run_workflow,
        workflow_skip_likec4=args.workflow_skip_likec4,
        scope=scope,
    )
    return run_labeled_command('Agentic Mermaid fast gate', command, cwd=root)


def _build_pipeline_command(
    *,
    compare_root: Path,
    compare_cache: bool,
    max_warnings: int,
    run_workflow: bool,
    workflow_skip_likec4: bool,
    scope: List[str],
) -> List[str]:
    """Build Agentic Mermaid pipeline command for fast gate."""
    command = build_module_command(
        'scripts.run.run_agentic_mermaid_pipeline',
        '--compare-root',
        str(compare_root),
        '--dry-run',
        '--fail-on-pending',
        '--max-warnings',
        str(max_warnings),
    )
    command.append('--run-workflow' if run_workflow else '--skip-workflow')
    command.append('--workflow-skip-likec4' if workflow_skip_likec4 else '--workflow-with-likec4')
    command.append('--compare-cache' if compare_cache else '--no-compare-cache')
    command.extend(scope)
    return command


def _resolve_scope_paths(
    *,
    root: Path,
    explicit_paths: List[Path],
    base: Optional[str],
    head: Optional[str],
) -> Optional[List[str]]:
    """Resolve fast-gate scope paths as repo-relative markdown files."""
    if explicit_paths:
        docs = resolve_doc_paths(
            root,
            paths=[normalize_path(path, root) for path in explicit_paths],
            repo_root=root,
            skip_roots=DEFAULT_SKIP_ROOTS,
            skip_parts=DEFAULT_SKIP_PARTS,
        )
        return _select_scope_paths(root=root, candidates=docs)

    resolved_base, resolved_head = _resolve_diff_refs(base=base, head=head)
    changed = git_changed_files(root, resolved_base, resolved_head)
    if changed is None:
        return None
    candidates = [normalize_path(Path(item), root) for item in changed]
    return _select_scope_paths(root=root, candidates=candidates)


def _resolve_diff_refs(
    *, base: Optional[str], head: Optional[str]
) -> Tuple[Optional[str], Optional[str]]:
    """Resolve diff refs from explicit values or CI environment."""
    if base is None:
        base = (
            os.environ.get('CI_MERGE_REQUEST_DIFF_BASE_SHA')
            or os.environ.get('CI_COMMIT_BEFORE_SHA')
            or None
        )
    if head is None:
        head = os.environ.get('CI_COMMIT_SHA') or None
    return base, head


def _select_scope_paths(*, root: Path, candidates: List[Path]) -> List[str]:
    """Select markdown scope under docs/examples/README for fast gate."""
    selected: List[str] = []
    seen = set()
    for path in candidates:
        if not path.is_file():
            continue
        rel = path.relative_to(root).as_posix()
        if not rel.endswith('.md'):
            continue
        if not _in_fast_scope(rel):
            continue
        if rel in seen:
            continue
        seen.add(rel)
        selected.append(rel)
    return sorted(selected)


def _in_fast_scope(rel_path: str) -> bool:
    """Return whether a relative path is in fast gate scope."""
    if rel_path == _FAST_SCOPE[2]:
        return True
    return rel_path.startswith((_FAST_SCOPE[0], _FAST_SCOPE[1]))


# ============================================================================
# Main
# ============================================================================


def main() -> int:
    """CLI entrypoint."""
    return run_app(app)


if __name__ == '__main__':
    raise SystemExit(main())
