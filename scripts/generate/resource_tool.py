"""Resource pack helper tooling."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import List
from typing import Optional

from di_effect_stdlib.resources.paths import SQL_RESOURCE_TYPE
from di_effect_tooling.cli.config import CONFIG_OPTION
from di_effect_tooling.cli.config import CONFIG_SECTION_OPTION
from di_effect_tooling.cli.config import LOG_JSON_OPTION
from di_effect_tooling.cli.config import prepare_cli_args
from di_effect_tooling.cli.runtime import run_app
from di_effect_tooling.cli.runtime import typer
from di_effect_tooling.repo.resource_management import run_resource_add
from di_effect_tooling.repo.resource_management import run_resource_audit
from di_effect_tooling.repo.resource_management import run_resource_health
from di_effect_tooling.repo.resource_management import run_resource_init_pack
from di_effect_tooling.repo.resource_management import run_resource_metadata
from di_effect_tooling.repo.resource_management import run_resource_sources_add
from di_effect_tooling.repo.resource_management import run_resource_sources_list
from scripts.generate import generate_resource_registry as registry_tool

# ============================================================================
# Config
# ============================================================================

PACKS_ROOT_OPTION = typer.Option(
    str(registry_tool.DEFAULT_PACKS_ROOT),
    '--packs-root',
    help='Root directory containing resource packs.',
)

REGISTRY_OPTION = typer.Option(
    str(registry_tool.DEFAULT_REGISTRY_PATH),
    '--registry',
    help='Output registry JSON path.',
)

LOCK_OPTION = typer.Option(
    str(registry_tool.DEFAULT_LOCK_PATH),
    '--lock',
    help='Output lock JSON path.',
)

RELEASE_OPTION = typer.Option(
    registry_tool.DEFAULT_RELEASE,
    '--release',
    help='Release name for the lock payload.',
)

ADD_NAME_OPTION = typer.Option(..., '--name', help='Resource base name without extension.')
ADD_TYPE_OPTION = typer.Option(SQL_RESOURCE_TYPE, '--type', help='Resource type (sql/ddb/other).')
ADD_PACK_OPTION = typer.Option('examples', '--pack', help='Target resource pack name.')
ADD_SCOPE_OPTION = typer.Option('examples', '--scope', help='Scope segment.')
ADD_DOMAIN_OPTION = typer.Option(None, '--domain', help='Domain segment (repeat for multiple).')
ADD_DIALECT_OPTION = typer.Option(None, '--dialect', help='SQL dialect segment.')
ADD_VERSION_OPTION = typer.Option('v1', '--version', help='Resource version (v1, v2, ...).')
ADD_FILENAME_OPTION = typer.Option(None, '--filename', help='Explicit filename.')
ADD_CONTENT_OPTION = typer.Option(None, '--content', help='File content override.')
ADD_OVERWRITE_OPTION = typer.Option(False, '--overwrite', help='Overwrite existing file.')
ADD_NO_LOCK_OPTION = typer.Option(False, '--no-lock', help='Skip registry/lock refresh.')

INIT_NAME_OPTION = typer.Option(..., '--name', help='Pack name.')
INIT_ORG_OPTION = typer.Option('di-effect', '--org', help='Organization identifier.')
INIT_VERSION_OPTION = typer.Option('1.0.0', '--version', help='Pack version.')
INIT_DESCRIPTION_OPTION = typer.Option('New resource pack.', '--description', help='Description.')
INIT_SCRIPTS_ROOT_OPTION = typer.Option('scripts', '--scripts-root', help='Scripts directory.')
INIT_TYPES_OPTION = typer.Option(None, '--type', help='Resource types.')
INIT_OWNERS_OPTION = typer.Option(None, '--owner', help='Owner values.')
INIT_TAGS_OPTION = typer.Option(None, '--tag', help='Tag values.')
INIT_REGISTRY_OPTION = typer.Option(
    str(registry_tool.DEFAULT_REGISTRY_PATH), '--registry', help='Registry path.'
)
INIT_WITH_METADATA_OPTION = typer.Option(
    True, '--with-metadata/--no-metadata', help='Create metadata.'
)
INIT_OVERWRITE_OPTION = typer.Option(False, '--overwrite', help='Overwrite existing files.')

METADATA_URI_OPTION = typer.Option(..., '--uri', help='Resource URI.')
METADATA_PACK_OPTION = typer.Option('examples', '--pack', help='Target pack name.')
METADATA_PATH_OPTION = typer.Option(None, '--path', help='Metadata file path.')
METADATA_OWNER_OPTION = typer.Option(None, '--owner', help='Owner override.')
METADATA_TAGS_OPTION = typer.Option(None, '--tag', help='Replace tags.')
METADATA_ADD_TAGS_OPTION = typer.Option(None, '--add-tag', help='Append tags.')
METADATA_DEPRECATED_OPTION = typer.Option(
    None, '--deprecated/--no-deprecated', help='Set deprecated flag.'
)

SOURCES_PATH_OPTION = typer.Option(None, '--path', help='Pack sources file path.')
SOURCES_ROOT_OPTION = typer.Option(..., '--root', help='Pack root path to add.')
SOURCES_NAME_OPTION = typer.Option(None, '--name', help='Optional source name.')
SOURCES_MODE_OPTION = typer.Option(None, '--mode', help='Optional source mode.')
SOURCES_TRUST_OPTION = typer.Option(None, '--trust', help='Optional trust label.')
SOURCES_READONLY_OPTION = typer.Option(
    None, '--readonly/--writable', help='Mark source as read-only.'
)
SOURCES_NOTES_OPTION = typer.Option(None, '--notes', help='Optional notes.')

AUDIT_PATH_OPTION = typer.Option(None, '--path', help='Audit path override.')
AUDIT_GROUP_BY_OPTION = typer.Option('uri', '--group-by', help='Group by field.')
AUDIT_TOP_OPTION = typer.Option(20, '--top', help='Max rows to display.')

# ============================================================================
# CLI
# ============================================================================

app = typer.Typer(help='Resource pack helper tooling.', add_completion=False)


@app.command(name='lock')
def _lock(
    ctx: typer.Context,
    packs_root: str = PACKS_ROOT_OPTION,
    registry: str = REGISTRY_OPTION,
    lock_path: str = LOCK_OPTION,
    release: str = RELEASE_OPTION,
    config_path: Optional[str] = CONFIG_OPTION,
    config_section: Optional[str] = CONFIG_SECTION_OPTION,
    log_json: bool = LOG_JSON_OPTION,
) -> int:
    """Generate a resource lock file from packs."""
    args = prepare_cli_args(
        ctx,
        packs_root=packs_root,
        registry=registry,
        lock=lock_path,
        release=release,
        check=False,
        config_path=config_path,
        config_section=config_section,
        log_json=log_json,
        script_path=Path(__file__),
    )
    return registry_tool._run(args)


@app.command(name='check')
def _check(
    ctx: typer.Context,
    packs_root: str = PACKS_ROOT_OPTION,
    registry: str = REGISTRY_OPTION,
    lock_path: str = LOCK_OPTION,
    release: str = RELEASE_OPTION,
    config_path: Optional[str] = CONFIG_OPTION,
    config_section: Optional[str] = CONFIG_SECTION_OPTION,
    log_json: bool = LOG_JSON_OPTION,
) -> int:
    """Validate registry and lock inputs for resource packs."""
    args = prepare_cli_args(
        ctx,
        packs_root=packs_root,
        registry=registry,
        lock=lock_path,
        release=release,
        check=True,
        config_path=config_path,
        config_section=config_section,
        log_json=log_json,
        script_path=Path(__file__),
    )
    return registry_tool._run(args)


@app.command()
def add(  # noqa: PLR0913
    ctx: typer.Context,
    name: str = ADD_NAME_OPTION,
    resource_type: str = ADD_TYPE_OPTION,
    pack: str = ADD_PACK_OPTION,
    scope: str = ADD_SCOPE_OPTION,
    domain: List[str] = ADD_DOMAIN_OPTION,
    dialect: Optional[str] = ADD_DIALECT_OPTION,
    version: str = ADD_VERSION_OPTION,
    filename: Optional[str] = ADD_FILENAME_OPTION,
    content: Optional[str] = ADD_CONTENT_OPTION,
    overwrite: bool = ADD_OVERWRITE_OPTION,
    no_lock: bool = ADD_NO_LOCK_OPTION,
    packs_root: str = PACKS_ROOT_OPTION,
    registry: str = REGISTRY_OPTION,
    lock_path: str = LOCK_OPTION,
    release: str = RELEASE_OPTION,
    config_path: Optional[str] = CONFIG_OPTION,
    config_section: Optional[str] = CONFIG_SECTION_OPTION,
    log_json: bool = LOG_JSON_OPTION,
) -> int:
    """Add a resource file to a pack and refresh registry/lock state."""
    args = prepare_cli_args(
        ctx,
        name=name,
        resource_type=resource_type,
        pack=pack,
        scope=scope,
        domain=domain or [],
        dialect=dialect,
        version=version,
        filename=filename,
        content=content,
        overwrite=overwrite,
        no_lock=no_lock,
        packs_root=packs_root,
        registry=registry,
        lock=lock_path,
        release=release,
        config_path=config_path,
        config_section=config_section,
        log_json=log_json,
        script_path=Path(__file__),
    )
    return run_resource_add(args)


@app.command('init-pack')
def init_pack(  # noqa: PLR0913
    ctx: typer.Context,
    name: str = INIT_NAME_OPTION,
    org: str = INIT_ORG_OPTION,
    version: str = INIT_VERSION_OPTION,
    description: str = INIT_DESCRIPTION_OPTION,
    scripts_root: str = INIT_SCRIPTS_ROOT_OPTION,
    types: Optional[List[str]] = INIT_TYPES_OPTION,
    owners: Optional[List[str]] = INIT_OWNERS_OPTION,
    tags: Optional[List[str]] = INIT_TAGS_OPTION,
    registry: str = INIT_REGISTRY_OPTION,
    packs_root: str = PACKS_ROOT_OPTION,
    with_metadata: bool = INIT_WITH_METADATA_OPTION,
    overwrite: bool = INIT_OVERWRITE_OPTION,
    config_path: Optional[str] = CONFIG_OPTION,
    config_section: Optional[str] = CONFIG_SECTION_OPTION,
    log_json: bool = LOG_JSON_OPTION,
) -> int:
    """Scaffold a new resource pack with manifest and metadata stubs."""
    args = prepare_cli_args(
        ctx,
        name=name,
        org=org,
        version=version,
        description=description,
        scripts_root=scripts_root,
        types=types or [],
        owners=owners or [],
        tags=tags or [],
        registry=registry,
        packs_root=packs_root,
        with_metadata=with_metadata,
        overwrite=overwrite,
        config_path=config_path,
        config_section=config_section,
        log_json=log_json,
        script_path=Path(__file__),
    )
    return run_resource_init_pack(args)


@app.command()
def metadata(  # noqa: PLR0913
    ctx: typer.Context,
    uri: str = METADATA_URI_OPTION,
    pack: str = METADATA_PACK_OPTION,
    path: Optional[str] = METADATA_PATH_OPTION,
    owner: Optional[str] = METADATA_OWNER_OPTION,
    tags: Optional[List[str]] = METADATA_TAGS_OPTION,
    add_tags: Optional[List[str]] = METADATA_ADD_TAGS_OPTION,
    deprecated: Optional[bool] = METADATA_DEPRECATED_OPTION,
    packs_root: str = PACKS_ROOT_OPTION,
    config_path: Optional[str] = CONFIG_OPTION,
    config_section: Optional[str] = CONFIG_SECTION_OPTION,
    log_json: bool = LOG_JSON_OPTION,
) -> int:
    """Override metadata attributes for one resource in a pack."""
    args = prepare_cli_args(
        ctx,
        uri=uri,
        pack=pack,
        path=path,
        owner=owner,
        tags=tags,
        add_tags=add_tags,
        deprecated=deprecated,
        packs_root=packs_root,
        config_path=config_path,
        config_section=config_section,
        log_json=log_json,
        script_path=Path(__file__),
    )
    return run_resource_metadata(args)


@app.command('sources-list')
def sources_list(
    ctx: typer.Context,
    path: Optional[str] = SOURCES_PATH_OPTION,
    config_path: Optional[str] = CONFIG_OPTION,
    config_section: Optional[str] = CONFIG_SECTION_OPTION,
    log_json: bool = LOG_JSON_OPTION,
) -> int:
    """List all configured pack sources."""
    args = prepare_cli_args(
        ctx,
        path=path,
        config_path=config_path,
        config_section=config_section,
        log_json=log_json,
        script_path=Path(__file__),
    )
    return run_resource_sources_list(args)


@app.command('sources-add')
def sources_add(  # noqa: PLR0913
    ctx: typer.Context,
    root: str = SOURCES_ROOT_OPTION,
    name: Optional[str] = SOURCES_NAME_OPTION,
    path: Optional[str] = SOURCES_PATH_OPTION,
    mode: Optional[str] = SOURCES_MODE_OPTION,
    trust: Optional[str] = SOURCES_TRUST_OPTION,
    readonly: Optional[bool] = SOURCES_READONLY_OPTION,
    notes: Optional[str] = SOURCES_NOTES_OPTION,
    config_path: Optional[str] = CONFIG_OPTION,
    config_section: Optional[str] = CONFIG_SECTION_OPTION,
    log_json: bool = LOG_JSON_OPTION,
) -> int:
    """Add a new pack source to the sources configuration."""
    args = prepare_cli_args(
        ctx,
        root=root,
        name=name,
        path=path,
        mode=mode,
        trust=trust,
        readonly=readonly,
        notes=notes,
        config_path=config_path,
        config_section=config_section,
        log_json=log_json,
        script_path=Path(__file__),
    )
    return run_resource_sources_add(args)


@app.command()
def audit(
    ctx: typer.Context,
    path: Optional[str] = AUDIT_PATH_OPTION,
    group_by: str = AUDIT_GROUP_BY_OPTION,
    top: int = AUDIT_TOP_OPTION,
    config_path: Optional[str] = CONFIG_OPTION,
    config_section: Optional[str] = CONFIG_SECTION_OPTION,
    log_json: bool = LOG_JSON_OPTION,
) -> int:
    """Summarize resource inventory from audit records."""
    args = prepare_cli_args(
        ctx,
        path=path,
        group_by=group_by,
        top=top,
        config_path=config_path,
        config_section=config_section,
        log_json=log_json,
        script_path=Path(__file__),
    )
    return run_resource_audit(args)


@app.command()
def health(
    ctx: typer.Context,
    packs_root: str = PACKS_ROOT_OPTION,
    config_path: Optional[str] = CONFIG_OPTION,
    config_section: Optional[str] = CONFIG_SECTION_OPTION,
    log_json: bool = LOG_JSON_OPTION,
) -> int:
    """Perform health checks on resource packs."""
    args = prepare_cli_args(
        ctx,
        packs_root=packs_root,
        config_path=config_path,
        config_section=config_section,
        log_json=log_json,
        script_path=Path(__file__),
    )
    return run_resource_health(args)


def main() -> int:
    """CLI entrypoint."""
    return run_app(app)


if __name__ == '__main__':
    exit(main())
