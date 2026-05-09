"""DocOS governed-document creation CLI binding."""

# ============================================================================
# Imports
# ============================================================================

from typing import Optional

from di_effect_compat.typing.dynamic import DynamicValue
from di_effect_tooling.cli.reporting.output import emit_line
from di_effect_tooling.cli.runtime_support.command import run_local_prepared_command
from di_effect_tooling.cli.runtime_support.config import CONFIG_OPTION
from di_effect_tooling.cli.runtime_support.config import CONFIG_SECTION_OPTION
from di_effect_tooling.cli.runtime_support.config import LOG_JSON_OPTION
from di_effect_tooling.cli.runtime_support.contracts.surface import dry_run_option
from di_effect_tooling.cli.runtime_support.entrypoint import typer
from di_effect_tooling.cli.runtime_support.entrypoint import typer_app_main
from di_effect_tooling.docs.docos.registry.models import RegistryScaffoldRequest
from di_effect_tooling.docs.docos.registry.scaffold import scaffold_registry_document
from di_effect_tooling.docs.docos.registry.sync import DEFAULT_REGISTRY
from di_effect_tooling.docs.docos.registry.sync import DEFAULT_SSOT_ROOT
from di_effect_tooling.docs.docos.registry.sync import DEFAULT_TAXONOMY
from di_effect_tooling.repo.runtime.paths.root import repo_root

# ============================================================================
# CLI
# ============================================================================

app = typer.Typer(help='Create and register a governed DocOS document.', add_completion=False)


@app.command(name='run', help='Create and register a governed DocOS document.')
def command(
    ctx: typer.Context,
    title: str = typer.Option(..., '--title', help='Document title.'),
    domain: str = typer.Option('GUIDE', '--domain', help='Taxonomy domain code.'),
    doc_type: Optional[str] = typer.Option(None, '--doc-type', help='Document type.'),
    owner: Optional[str] = typer.Option(None, '--owner', help='Document owner.'),
    status: str = typer.Option('Draft', '--status', help='Initial document status.'),
    rel_path: Optional[str] = typer.Option(None, '--path', help='Repo-relative target path.'),
    ssot_root: str = typer.Option(DEFAULT_SSOT_ROOT, '--ssot-root', help='Docs root.'),
    taxonomy: str = typer.Option(DEFAULT_TAXONOMY, '--taxonomy', help='Taxonomy TOML path.'),
    registry: str = typer.Option(DEFAULT_REGISTRY, '--registry', help='Registry TOML path.'),
    dry_run: bool = dry_run_option(help_text='Preview without writing.'),
    force: bool = typer.Option(False, '--force', help='Overwrite an existing target.'),
    config_path: Optional[str] = CONFIG_OPTION,
    config_section: Optional[str] = CONFIG_SECTION_OPTION,
    log_json: bool = LOG_JSON_OPTION,
) -> int:
    """Dispatch document creation through the local command runtime."""
    return run_local_prepared_command(
        locals(),
        runner=run,
    )


# ============================================================================
# Public API
# ============================================================================


def run(args: DynamicValue) -> int:
    """Run governed-document scaffolding from prepared CLI args."""
    summary = scaffold_registry_document(
        repo_root(),
        request=RegistryScaffoldRequest(
            title=args.title,
            domain=args.domain,
            doc_type=args.doc_type,
            owner=args.owner,
            status=args.status,
            rel_path=args.rel_path,
            ssot_root=args.ssot_root,
            taxonomy=args.taxonomy,
            registry=args.registry,
            dry_run=bool(args.dry_run),
            force=bool(args.force),
        ),
    )
    emit_line('DocOS document: {}'.format(summary['repo_path']))
    return 0


# ============================================================================
# Main
# ============================================================================

main = typer_app_main(app)
