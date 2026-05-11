"""Run documentation checks (repo-wide Markdown + SSOT + Sphinx linkcheck)."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import List
from typing import Optional

from di_effect_tooling.cli.runtime_support.command import run_prepared_command
from di_effect_tooling.cli.runtime_support.config import CONFIG_OPTION
from di_effect_tooling.cli.runtime_support.config import CONFIG_SECTION_OPTION
from di_effect_tooling.cli.runtime_support.config import LOG_JSON_OPTION
from di_effect_tooling.cli.runtime_support.entrypoint import typer
from di_effect_tooling.cli.runtime_support.entrypoint import typer_app_main
from di_effect_tooling.docs.checks.control import run_doc_checks
from di_effect_tooling.evidence.location import evidence_dir_option
from di_effect_tooling.evidence.location import evidence_tag_option
from di_effect_tooling.repo.artifact_defaults import DOCS_ARTIFACTS
from di_effect_tooling.repo.runtime.arguments.namespace import RuntimeNamespace

# ============================================================================
# Types and Constants
# ============================================================================

_DEFAULTS = RuntimeNamespace(
    markdown_root='.',
    skip_ssot=False,
    skip_docs_linkcheck=False,
    docs_linkcheck_output=DOCS_ARTIFACTS.linkcheck_dir,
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
def run(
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
    evidence_dir: Optional[str] = evidence_dir_option(
        default=_DEFAULTS.evidence_dir,
        help_text='Evidence directory override.',
    ),
    evidence_tag: Optional[str] = evidence_tag_option(
        default=_DEFAULTS.evidence_tag,
        help_text='Evidence tag override.',
    ),
    config_path: Optional[str] = CONFIG_OPTION,
    config_section: Optional[str] = CONFIG_SECTION_OPTION,
    log_json: bool = LOG_JSON_OPTION,
) -> int:
    """Run the command."""
    return run_prepared_command(
        locals(),
        runner=run_doc_checks,
    )


# ============================================================================
# Main
# ============================================================================

main = typer_app_main(app)
