"""Build documentation with Sphinx."""

# ============================================================================
# Imports
# ============================================================================

from typing import Optional

from di_effect_compat.typing.dynamic import DynamicValue
from di_effect_tooling.cli.runtime_support.command import run_prepared_command
from di_effect_tooling.cli.runtime_support.config import CONFIG_OPTION
from di_effect_tooling.cli.runtime_support.config import CONFIG_SECTION_OPTION
from di_effect_tooling.cli.runtime_support.config import LOG_JSON_OPTION
from di_effect_tooling.cli.runtime_support.config import param_uses_default
from di_effect_tooling.cli.runtime_support.entrypoint import typer
from di_effect_tooling.cli.runtime_support.entrypoint import typer_app_main
from di_effect_tooling.docs.build.control import run_docs_build
from di_effect_tooling.evidence.location import EVIDENCE_DIR_OPTION
from di_effect_tooling.evidence.location import EVIDENCE_TAG_OPTION
from di_effect_tooling.repo.artifact_defaults import DOCS_ARTIFACTS
from di_effect_tooling.repo.runtime.arguments.namespace import RuntimeNamespace
from di_effect_tooling.repo.runtime.paths.root import repo_root

# ============================================================================
# Types and Constants
# ============================================================================

_DEFAULTS = RuntimeNamespace(
    builder='html',
    source_dir='docs',
    output_dir=DOCS_ARTIFACTS.html_dir,
    doctree_dir='var/tmp/docs/doctrees',
    copy_source=True,
    no_ssot_counts=False,
    verbose_output=False,
    evidence_dir=None,
    evidence_tag=None,
)

# ============================================================================
# CLI
# ============================================================================

app = typer.Typer(help='Build di-effect docs (Sphinx).', add_completion=False)


@app.command()
def run(
    ctx: typer.Context,
    builder: str = typer.Option(
        _DEFAULTS.builder,
        '--builder',
        help='Sphinx builder (html, dirhtml, etc).',
    ),
    source_dir: str = typer.Option(
        _DEFAULTS.source_dir,
        '--source-dir',
        help='Docs source directory.',
    ),
    output_dir: str = typer.Option(
        _DEFAULTS.output_dir,
        '--output-dir',
        help='Docs output directory.',
    ),
    doctree_dir: str = typer.Option(
        _DEFAULTS.doctree_dir,
        '--doctree-dir',
        help='Sphinx doctree output directory.',
    ),
    copy_source: bool = typer.Option(
        _DEFAULTS.copy_source,
        '--copy-source/--no-copy-source',
        help='Copy source files into HTML output (_sources).',
    ),
    no_ssot_counts: bool = typer.Option(
        _DEFAULTS.no_ssot_counts,
        '--no-ssot-counts',
        help='Skip SSOT count refresh.',
    ),
    verbose_output: bool = typer.Option(
        _DEFAULTS.verbose_output,
        '--verbose-output',
        help='Emit verbose output.',
    ),
    evidence_dir: Optional[str] = EVIDENCE_DIR_OPTION,
    evidence_tag: Optional[str] = EVIDENCE_TAG_OPTION,
    config_path: Optional[str] = CONFIG_OPTION,
    config_section: Optional[str] = CONFIG_SECTION_OPTION,
    log_json: bool = LOG_JSON_OPTION,
) -> int:
    """Build documentation with Sphinx."""
    applied_attr = 'applied_sources'
    copy_source_is_default = param_uses_default(ctx, 'copy_source')
    return run_prepared_command(
        locals(),
        post_prepare=_mark_config_copy_source_override,
        runner=run_docs_build,
        runner_kwargs={'root': repo_root()},
    )


# ============================================================================
# Private Helpers
# ============================================================================


def _mark_config_copy_source_override(args: DynamicValue) -> DynamicValue:
    if 'copy_source' in args.applied_sources:
        args.copy_source_is_default = False
    return args


# ============================================================================
# Main
# ============================================================================

main = typer_app_main(app)
