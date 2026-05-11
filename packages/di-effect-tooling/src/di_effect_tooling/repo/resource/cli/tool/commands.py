"""Resource tool command declarations.

Responsibility: declare resource helper command callbacks, options, and prepared-command dispatch.
Usage: imported by the resource tool control surface to register commands on a Typer group.
Boundary: command binding only; resource behavior lives in catalog, pack, source, and inspection runtimes.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import List
from typing import Optional

import di_effect_tooling.repo.resource.catalog.generation.defaults as defaults
from di_effect_stdlib.resources.paths import SQL_RESOURCE_TYPE
from di_effect_tooling.cli.runtime_support.command import run_local_prepared_command
from di_effect_tooling.cli.runtime_support.config import CONFIG_OPTION
from di_effect_tooling.cli.runtime_support.config import CONFIG_SECTION_OPTION
from di_effect_tooling.cli.runtime_support.config import LOG_JSON_OPTION
from di_effect_tooling.cli.runtime_support.entrypoint import typer
from di_effect_tooling.repo.resource.catalog.generation.control import run_registry
from di_effect_tooling.repo.resource.inspection import run_resource_audit
from di_effect_tooling.repo.resource.inspection import run_resource_health
from di_effect_tooling.repo.resource.packs.mutation import run_resource_add
from di_effect_tooling.repo.resource.packs.mutation import run_resource_init_pack
from di_effect_tooling.repo.resource.packs.mutation import run_resource_metadata
from di_effect_tooling.repo.resource.packs.sources import run_resource_sources_add
from di_effect_tooling.repo.resource.packs.sources import run_resource_sources_list

# ============================================================================
# CLI
# ============================================================================

PACKS_ROOT_OPTION = typer.Option(
    str(defaults.DEFAULT_PACKS_ROOT),
    '--packs-root',
    help='Root directory containing resource packs.',
)
REGISTRY_OPTION = typer.Option(
    str(defaults.DEFAULT_REGISTRY_PATH), '--registry', help='Output registry JSON path.'
)
LOCK_OPTION = typer.Option(str(defaults.DEFAULT_LOCK_PATH), '--lock', help='Output lock JSON path.')
RELEASE_OPTION = typer.Option(
    defaults.DEFAULT_RELEASE, '--release', help='Release name for the lock payload.'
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
INIT_TYPES_OPTION = typer.Option(None, '--type', help='Resource types.')
INIT_OWNERS_OPTION = typer.Option(None, '--owner', help='Owner values.')
INIT_TAGS_OPTION = typer.Option(None, '--tag', help='Tag values.')
INIT_REGISTRY_OPTION = typer.Option(
    str(defaults.DEFAULT_REGISTRY_PATH), '--registry', help='Registry path.'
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
# Public API
# ============================================================================


def register_commands(resources: typer.Typer) -> None:
    """Register resource-tool callbacks on a Typer resource group."""
    for name, callback in (
        ('lock', _lock),
        ('check', _check),
        ('add', _add),
        ('init-pack', _init_pack),
        ('metadata', _metadata),
        ('sources-list', _sources_list),
        ('sources-add', _sources_add),
        ('audit', _audit),
        ('health', _health),
    ):
        resources.command(name)(callback)


# ============================================================================
# Private Helpers
# ============================================================================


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
    return run_local_prepared_command(
        locals(), runner=run_registry, rename={'lock_path': 'lock'}, overrides={'check': False}
    )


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
    return run_local_prepared_command(
        locals(), runner=run_registry, rename={'lock_path': 'lock'}, overrides={'check': True}
    )


def _add(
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
    return run_local_prepared_command(
        locals(),
        runner=run_resource_add,
        rename={'lock_path': 'lock'},
        overrides={'domain': domain or []},
    )


def _init_pack(
    ctx: typer.Context,
    name: str = INIT_NAME_OPTION,
    org: str = INIT_ORG_OPTION,
    version: str = INIT_VERSION_OPTION,
    description: str = INIT_DESCRIPTION_OPTION,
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
    return run_local_prepared_command(
        locals(),
        runner=run_resource_init_pack,
        overrides={'types': types or [], 'owners': owners or [], 'tags': tags or []},
    )


def _metadata(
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
    return run_local_prepared_command(locals(), runner=run_resource_metadata)


def _sources_list(
    ctx: typer.Context,
    path: Optional[str] = SOURCES_PATH_OPTION,
    config_path: Optional[str] = CONFIG_OPTION,
    config_section: Optional[str] = CONFIG_SECTION_OPTION,
    log_json: bool = LOG_JSON_OPTION,
) -> int:
    return run_local_prepared_command(locals(), runner=run_resource_sources_list)


def _sources_add(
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
    return run_local_prepared_command(locals(), runner=run_resource_sources_add)


def _audit(
    ctx: typer.Context,
    path: Optional[str] = AUDIT_PATH_OPTION,
    group_by: str = AUDIT_GROUP_BY_OPTION,
    top: int = AUDIT_TOP_OPTION,
    config_path: Optional[str] = CONFIG_OPTION,
    config_section: Optional[str] = CONFIG_SECTION_OPTION,
    log_json: bool = LOG_JSON_OPTION,
) -> int:
    return run_local_prepared_command(locals(), runner=run_resource_audit)


def _health(
    ctx: typer.Context,
    packs_root: str = PACKS_ROOT_OPTION,
    config_path: Optional[str] = CONFIG_OPTION,
    config_section: Optional[str] = CONFIG_SECTION_OPTION,
    log_json: bool = LOG_JSON_OPTION,
) -> int:
    return run_local_prepared_command(locals(), runner=run_resource_health)
