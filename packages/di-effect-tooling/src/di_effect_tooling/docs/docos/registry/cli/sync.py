"""DocOS registry-sync CLI binding."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import List
from typing import Optional

from di_effect_compat.typing.dynamic import DynamicValue
from di_effect_tooling.cli.reporting.output import emit_line
from di_effect_tooling.cli.runtime_support.command import run_local_prepared_command
from di_effect_tooling.cli.runtime_support.config import CONFIG_OPTION
from di_effect_tooling.cli.runtime_support.config import CONFIG_SECTION_OPTION
from di_effect_tooling.cli.runtime_support.config import LOG_JSON_OPTION
from di_effect_tooling.cli.runtime_support.contracts.surface import check_option
from di_effect_tooling.cli.runtime_support.contracts.targets import TARGETS_FILE_OPTION
from di_effect_tooling.cli.runtime_support.entrypoint import typer
from di_effect_tooling.cli.runtime_support.entrypoint import typer_app_main
from di_effect_tooling.docs.docos.registry.materialize import materialize_registry
from di_effect_tooling.docs.docos.registry.sync import DEFAULT_REDIRECTS
from di_effect_tooling.docs.docos.registry.sync import DEFAULT_REGISTRY
from di_effect_tooling.docs.docos.registry.sync import DEFAULT_REGISTRY_MD
from di_effect_tooling.docs.docos.registry.sync import DEFAULT_SOURCE
from di_effect_tooling.docs.docos.registry.sync import DEFAULT_SSOT_ROOT
from di_effect_tooling.docs.docos.registry.sync import DEFAULT_TAXONOMY
from di_effect_tooling.repo.python.target_files import apply_scoped_target_paths
from di_effect_tooling.repo.runtime.paths.root import repo_root
from di_effect_tooling.runtime.shape import string_sequence

# ============================================================================
# CLI
# ============================================================================

app = typer.Typer(help='Synchronize the DocOS registry.', add_completion=False)

PATHS_ARGUMENT = typer.Argument(None, help='Optional docs to sync.')


@app.command(name='run', help='Synchronize the DocOS registry.')
def command(
    ctx: typer.Context,
    paths: Optional[List[Path]] = PATHS_ARGUMENT,
    ssot_root: str = typer.Option(DEFAULT_SSOT_ROOT, '--ssot-root', help='Docs root.'),
    taxonomy: str = typer.Option(DEFAULT_TAXONOMY, '--taxonomy', help='Taxonomy TOML path.'),
    registry: str = typer.Option(DEFAULT_REGISTRY, '--registry', help='Registry TOML path.'),
    registry_md: str = typer.Option(
        DEFAULT_REGISTRY_MD,
        '--registry-md',
        help='Human registry guide path.',
    ),
    redirects: str = typer.Option(DEFAULT_REDIRECTS, '--redirects', help='Redirects TOML path.'),
    source: str = typer.Option(DEFAULT_SOURCE, '--source', help='Existing registry source.'),
    prune: bool = typer.Option(True, '--prune/--no-prune', help='Prune missing docs.'),
    check: bool = check_option(help_text='Check for drift without writing.'),
    targets_file: Optional[Path] = TARGETS_FILE_OPTION,
    config_path: Optional[str] = CONFIG_OPTION,
    config_section: Optional[str] = CONFIG_SECTION_OPTION,
    log_json: bool = LOG_JSON_OPTION,
) -> int:
    """CLI-callable registry sync command."""
    paths = paths or []
    return run_local_prepared_command(
        locals(),
        post_prepare=apply_scoped_target_paths,
        runner=run,
    )


# ============================================================================
# Public API
# ============================================================================


def run(args: DynamicValue) -> int:
    """Run registry synchronization from prepared CLI args."""
    summary = materialize_registry(
        repo_root(),
        ssot_root=args.ssot_root,
        taxonomy=args.taxonomy,
        registry=args.registry,
        registry_md=args.registry_md,
        redirects=args.redirects,
        source=args.source,
        prune=bool(args.prune),
        check=bool(args.check),
        paths=list(args.paths or []),
    )
    emit_line('DocOS registry documents: {}'.format(summary['document_count']))
    if summary['registry_changed'] or summary['registry_md_changed']:
        for output in string_sequence(summary.get('changed_outputs')):
            emit_line(f'Out of date: {output}')
        return 1
    return 0


# ============================================================================
# Main
# ============================================================================

main = typer_app_main(app)
