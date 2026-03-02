"""Run documentation checks (repo-wide Markdown + SSOT + Sphinx linkcheck)."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from types import SimpleNamespace
from typing import List
from typing import Optional

from di_effect_tooling.cli.config import CONFIG_OPTION
from di_effect_tooling.cli.config import CONFIG_SECTION_OPTION
from di_effect_tooling.cli.config import LOG_JSON_OPTION
from di_effect_tooling.cli.config import apply_cli_options
from di_effect_tooling.cli.output import emit_line
from di_effect_tooling.cli.runtime import run_app
from di_effect_tooling.cli.runtime import typer
from di_effect_tooling.docs.paths import partition_docs
from di_effect_tooling.docs.paths import rel_paths
from di_effect_tooling.docs.paths import resolve_doc_paths
from di_effect_tooling.evidence.session import EvidenceSession
from di_effect_tooling.evidence.session import validate_evidence_options
from di_effect_tooling.repo.bootstrap import bootstrap_script
from di_effect_tooling.repo.paths.formatting import normalize_path
from di_effect_tooling.repo.pythonpath import apply_pythonpath
from di_effect_tooling.repo.root import repo_root
from scripts._internal.doc_checks import _build_doc_check_steps

# ============================================================================
# Config
# ============================================================================

SCRIPT_ROOT = bootstrap_script(Path(__file__))


_DEFAULTS = SimpleNamespace(
    markdown_root='.',
    skip_ssot=False,
    skip_docs_linkcheck=False,
    docs_linkcheck_output='var/artifacts/docs/linkcheck',
    verbose_output=False,
    mermaid_jobs=None,
    mermaid_cache=None,
    mermaid_config=None,
    doc_jobs=None,
    evidence_dir=None,
    evidence_tag=None,
)

# ============================================================================
# CLI
# ============================================================================

app = typer.Typer(help='Run repository documentation checks.', add_completion=False)

PATHS_ARGUMENT = typer.Argument(
    None,
    help='Files or directories to scan (defaults to repo markdown scan).',
)


@app.command()
def run(  # noqa: PLR0913
    ctx: typer.Context,
    markdown_root: str = typer.Option(
        _DEFAULTS.markdown_root,
        '--markdown-root',
        help='Root directory for markdown link checks.',
    ),
    mermaid_jobs: Optional[int] = typer.Option(
        _DEFAULTS.mermaid_jobs,
        '--mermaid-jobs',
        help='Override Mermaid render parallelism.',
    ),
    mermaid_cache: Optional[bool] = typer.Option(
        _DEFAULTS.mermaid_cache,
        '--mermaid-cache/--no-mermaid-cache',
        help='Enable/disable Mermaid render cache.',
    ),
    mermaid_config: Optional[str] = typer.Option(
        _DEFAULTS.mermaid_config,
        '--mermaid-config',
        help='Mermaid CLI config file path override.',
    ),
    doc_jobs: Optional[int] = typer.Option(
        _DEFAULTS.doc_jobs,
        '--doc-jobs',
        help='Override doc check parallelism where supported.',
    ),
    skip_ssot: bool = typer.Option(
        _DEFAULTS.skip_ssot,
        '--skip-ssot',
        help='Skip SSOT-specific checks.',
    ),
    skip_docs_linkcheck: bool = typer.Option(
        _DEFAULTS.skip_docs_linkcheck,
        '--skip-docs-linkcheck',
        help='Skip Sphinx linkcheck step.',
    ),
    docs_linkcheck_output: str = typer.Option(
        _DEFAULTS.docs_linkcheck_output,
        '--docs-linkcheck-output',
        help='Output directory for Sphinx linkcheck.',
    ),
    verbose_output: bool = typer.Option(
        _DEFAULTS.verbose_output,
        '--verbose-output',
        help='Emit verbose output.',
    ),
    paths: List[Path] = PATHS_ARGUMENT,
    evidence_dir: Optional[str] = typer.Option(
        _DEFAULTS.evidence_dir,
        '--evidence-dir',
        help='Evidence directory override.',
    ),
    evidence_tag: Optional[str] = typer.Option(
        _DEFAULTS.evidence_tag,
        '--evidence-tag',
        help='Evidence tag override.',
    ),
    config_path: Optional[str] = CONFIG_OPTION,
    config_section: Optional[str] = CONFIG_SECTION_OPTION,
    log_json: bool = LOG_JSON_OPTION,
) -> int:
    """Run the command."""
    args = SimpleNamespace(
        markdown_root=markdown_root,
        mermaid_jobs=mermaid_jobs,
        mermaid_cache=mermaid_cache,
        mermaid_config=mermaid_config,
        doc_jobs=doc_jobs,
        skip_ssot=skip_ssot,
        skip_docs_linkcheck=skip_docs_linkcheck,
        docs_linkcheck_output=docs_linkcheck_output,
        verbose_output=verbose_output,
        paths=paths,
        evidence_dir=evidence_dir,
        evidence_tag=evidence_tag,
    )
    apply_cli_options(
        ctx,
        args,
        config_path=config_path,
        config_section=config_section,
        log_json=log_json,
        script_path=Path(__file__),
    )
    validate_evidence_options(args.evidence_dir, args.evidence_tag)
    root = repo_root()
    if args.paths:
        md_paths = resolve_doc_paths(root, paths=args.paths, repo_root=root)
        if not md_paths:
            emit_line('No markdown files to check.')
            return 0
        args._markdown_paths = md_paths
    args.markdown_root = str(normalize_path(Path(args.markdown_root), root))
    args.docs_linkcheck_output = str(normalize_path(Path(args.docs_linkcheck_output), root))
    env = apply_pythonpath()
    evidence = EvidenceSession.from_args(
        root=root,
        args=args,
        log_name='doc-checks.log',
        metadata={'tool': 'run_doc_checks'},
    )
    exit_code = 0
    try:
        steps = _build_steps(args)
        for step in steps:
            evidence.emit(f'{step["label"]}...')
            exit_code = _run_command(step['command'], env=env, cwd=root, evidence=evidence)
            if exit_code != 0:
                evidence.emit(f'Failed: {step["label"]}')
                break
        if exit_code == 0:
            evidence.emit('Doc checks completed successfully.')
        return exit_code
    finally:
        status = 'success' if exit_code == 0 else 'failed'
        evidence.record_latest(
            'doc_checks',
            extra={'status': status, 'exit_code': exit_code},
        )
        evidence.close(status=status, exit_code=exit_code)


# ============================================================================
# Helpers
# ============================================================================


def _run_command(command: List[str], env: dict, cwd: Path, evidence: EvidenceSession) -> int:
    """Run command."""
    return evidence.run_command(command, env=env, cwd=cwd)


def _resolve_markdown_targets(args: SimpleNamespace, root: Path) -> tuple:
    """Resolve markdown targets."""
    if not args.paths:
        return None, None, None
    md_paths = getattr(args, '_markdown_paths', None)
    if md_paths is None:
        md_paths = resolve_doc_paths(root, paths=args.paths, repo_root=root)
    if not md_paths:
        return [], [], []
    docs_paths, ssot_paths = partition_docs(root, md_paths)
    return md_paths, docs_paths, ssot_paths


def _build_steps(args: SimpleNamespace) -> List[dict]:
    """Build doc check steps."""
    root = repo_root()
    md_paths, docs_paths, ssot_paths = _resolve_markdown_targets(args, root)
    rel_all = rel_paths(root, md_paths) if md_paths is not None else []
    rel_docs = rel_paths(root, docs_paths) if docs_paths is not None else []
    rel_ssot = rel_paths(root, ssot_paths) if ssot_paths is not None else []
    return _build_doc_check_steps(
        rel_all=rel_all,
        rel_docs=rel_docs,
        rel_ssot=rel_ssot,
        doc_jobs=args.doc_jobs,
        mermaid_jobs=args.mermaid_jobs,
        mermaid_cache=args.mermaid_cache,
        mermaid_config=args.mermaid_config,
        markdown_root=args.markdown_root,
        docs_linkcheck_output=args.docs_linkcheck_output,
        include_ssot=not args.skip_ssot,
        include_linkcheck=not args.skip_docs_linkcheck,
        path_limited=md_paths is not None,
        ssot_mode='full',
    )


# ============================================================================
# Main
# ============================================================================


def main() -> int:
    """CLI entrypoint."""
    return run_app(app)


if __name__ == '__main__':
    raise SystemExit(main())
