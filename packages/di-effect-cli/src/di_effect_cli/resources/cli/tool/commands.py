"""Resource tool command declarations.

Responsibility: declare the resource helper commands, their options and their dispatch.
Usage: call ``register_commands`` to add the commands to the resources group app.
Boundary: command binding only; resource behavior lives in catalog, pack, source, and inspection
runtimes.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import Annotated

from cyclopts import App
from cyclopts import Parameter

import di_effect_cli.resources.catalog.generation.defaults as defaults
from di_effect_cli.resources.catalog.generation.control import RegistryRequest
from di_effect_cli.resources.catalog.generation.control import run_registry
from di_effect_cli.resources.cli.entry import ProjectRoot
from di_effect_cli.resources.inspection import run_resource_audit
from di_effect_cli.resources.inspection import run_resource_health
from di_effect_cli.resources.packs.mutation import MetadataRequest
from di_effect_cli.resources.packs.mutation import PackInitRequest
from di_effect_cli.resources.packs.mutation import ResourceAddRequest
from di_effect_cli.resources.packs.mutation import run_resource_add
from di_effect_cli.resources.packs.mutation import run_resource_init_pack
from di_effect_cli.resources.packs.mutation import run_resource_metadata
from di_effect_cli.resources.packs.sources import SourceAddRequest
from di_effect_cli.resources.packs.sources import run_resource_sources_add
from di_effect_cli.resources.packs.sources import run_resource_sources_list
from di_effect_cli.resources.roots import resolve_root
from di_effect_stdlib.resources.paths import SQL_RESOURCE_TYPE

# ============================================================================
# CLI
# ============================================================================

PACKS_ROOT_DEFAULT = str(defaults.DEFAULT_PACKS_ROOT)
REGISTRY_DEFAULT = str(defaults.DEFAULT_REGISTRY_PATH)
LOCK_DEFAULT = str(defaults.DEFAULT_LOCK_PATH)

PacksRoot = Annotated[
    str, Parameter(name="--packs-root", help="Root directory containing resource packs.")
]
Registry = Annotated[str, Parameter(name="--registry", help="Output registry JSON path.")]
Lock = Annotated[str, Parameter(name="--lock", help="Output lock JSON path.")]
Release = Annotated[str, Parameter(name="--release", help="Release name for the lock payload.")]
SourcesPath = Annotated[str | None, Parameter(name="--path", help="Pack sources file path.")]

# ============================================================================
# Public API
# ============================================================================


def register_commands(resources: App) -> None:
    """Register the resource helper commands on the resources group app."""
    for name, callback in (
        ("lock", _lock),
        ("check", _check),
        ("add", _add),
        ("init-pack", _init_pack),
        ("metadata", _metadata),
        ("sources-list", _sources_list),
        ("sources-add", _sources_add),
        ("audit", _audit),
        ("health", _health),
    ):
        resources.command(callback, name=name)


# ============================================================================
# Private Helpers
# ============================================================================


def _lock(
    *,
    packs_root: PacksRoot = PACKS_ROOT_DEFAULT,
    registry: Registry = REGISTRY_DEFAULT,
    lock_path: Lock = LOCK_DEFAULT,
    release: Release = defaults.DEFAULT_RELEASE,
    project_root: ProjectRoot = None,
) -> int:
    """Generate the resource registry and lock files from packs."""
    request = RegistryRequest(
        packs_root=packs_root, registry=registry, lock=lock_path, release=release, check=False
    )
    return run_registry(resolve_root(project_root), request)


def _check(
    *,
    packs_root: PacksRoot = PACKS_ROOT_DEFAULT,
    registry: Registry = REGISTRY_DEFAULT,
    lock_path: Lock = LOCK_DEFAULT,
    release: Release = defaults.DEFAULT_RELEASE,
    project_root: ProjectRoot = None,
) -> int:
    """Check that the resource registry and lock files match the packs."""
    request = RegistryRequest(
        packs_root=packs_root, registry=registry, lock=lock_path, release=release, check=True
    )
    return run_registry(resolve_root(project_root), request)


def _add(
    *,
    name: Annotated[str, Parameter(name="--name", help="Resource base name without extension.")],
    resource_type: Annotated[
        str, Parameter(name="--type", help="Resource type (sql/ddb/other).")
    ] = SQL_RESOURCE_TYPE,
    pack: Annotated[str, Parameter(name="--pack", help="Target resource pack name.")] = "examples",
    scope: Annotated[str, Parameter(name="--scope", help="Scope segment.")] = "examples",
    domain: Annotated[
        list[str] | None,
        Parameter(name="--domain", negative="", help="Domain segment (repeat for multiple)."),
    ] = None,
    dialect: Annotated[str | None, Parameter(name="--dialect", help="SQL dialect segment.")] = None,
    version: Annotated[
        str, Parameter(name="--version", help="Resource version (v1, v2, ...).")
    ] = "v1",
    filename: Annotated[str | None, Parameter(name="--filename", help="Explicit filename.")] = None,
    content: Annotated[
        str | None, Parameter(name="--content", help="File content override.")
    ] = None,
    overwrite: Annotated[
        bool, Parameter(name="--overwrite", negative="", help="Overwrite existing file.")
    ] = False,
    no_lock: Annotated[
        bool, Parameter(name="--no-lock", negative="", help="Skip registry/lock refresh.")
    ] = False,
    packs_root: PacksRoot = PACKS_ROOT_DEFAULT,
    registry: Registry = REGISTRY_DEFAULT,
    lock_path: Lock = LOCK_DEFAULT,
    release: Release = defaults.DEFAULT_RELEASE,
    project_root: ProjectRoot = None,
) -> int:
    """Add a resource file to a pack and refresh registry/lock state."""
    request = ResourceAddRequest(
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
        catalog=RegistryRequest(
            packs_root=packs_root, registry=registry, lock=lock_path, release=release, check=False
        ),
    )
    return run_resource_add(resolve_root(project_root), request)


def _init_pack(
    *,
    name: Annotated[str, Parameter(name="--name", help="Pack name.")],
    org: Annotated[str, Parameter(name="--org", help="Organization identifier.")] = "di-effect",
    version: Annotated[str, Parameter(name="--version", help="Pack version.")] = "1.0.0",
    description: Annotated[
        str, Parameter(name="--description", help="Description.")
    ] = "New resource pack.",
    types: Annotated[
        list[str] | None, Parameter(name="--type", negative="", help="Resource types.")
    ] = None,
    owners: Annotated[
        list[str] | None, Parameter(name="--owner", negative="", help="Owner values.")
    ] = None,
    tags: Annotated[
        list[str] | None, Parameter(name="--tag", negative="", help="Tag values.")
    ] = None,
    registry: Annotated[
        str, Parameter(name="--registry", help="Registry path.")
    ] = REGISTRY_DEFAULT,
    packs_root: PacksRoot = PACKS_ROOT_DEFAULT,
    with_metadata: Annotated[
        bool,
        Parameter(name="--with-metadata", negative="--no-metadata", help="Create metadata."),
    ] = True,
    overwrite: Annotated[
        bool, Parameter(name="--overwrite", negative="", help="Overwrite existing files.")
    ] = False,
    project_root: ProjectRoot = None,
) -> int:
    """Scaffold a new resource pack with manifest and metadata stubs."""
    request = PackInitRequest(
        name=name,
        org=org,
        version=version,
        description=description,
        types=types or [],
        owners=owners or [],
        tags=tags or [],
        registry=registry,
        packs_root=packs_root,
        with_metadata=with_metadata,
        overwrite=overwrite,
    )
    return run_resource_init_pack(resolve_root(project_root), request)


def _metadata(
    *,
    uri: Annotated[str, Parameter(name="--uri", help="Resource URI.")],
    pack: Annotated[str, Parameter(name="--pack", help="Target pack name.")] = "examples",
    path: Annotated[str | None, Parameter(name="--path", help="Metadata file path.")] = None,
    owner: Annotated[str | None, Parameter(name="--owner", help="Owner override.")] = None,
    tags: Annotated[
        list[str] | None, Parameter(name="--tag", negative="", help="Replace tags.")
    ] = None,
    add_tags: Annotated[
        list[str] | None, Parameter(name="--add-tag", negative="", help="Append tags.")
    ] = None,
    deprecated: Annotated[
        bool | None,
        Parameter(name="--deprecated", negative="--no-deprecated", help="Set deprecated flag."),
    ] = None,
    packs_root: PacksRoot = PACKS_ROOT_DEFAULT,
    project_root: ProjectRoot = None,
) -> int:
    """Override metadata attributes for one resource in a pack."""
    request = MetadataRequest(
        uri=uri,
        pack=pack,
        path=path,
        owner=owner,
        tags=tags,
        add_tags=add_tags,
        deprecated=deprecated,
        packs_root=packs_root,
    )
    return run_resource_metadata(resolve_root(project_root), request)


def _sources_list(*, path: SourcesPath = None, project_root: ProjectRoot = None) -> int:
    """List all configured pack sources."""
    return run_resource_sources_list(resolve_root(project_root), path=path)


def _sources_add(
    *,
    source_root: Annotated[str, Parameter(name="--root", help="Pack root path to add.")],
    name: Annotated[str | None, Parameter(name="--name", help="Optional source name.")] = None,
    path: SourcesPath = None,
    mode: Annotated[str | None, Parameter(name="--mode", help="Optional source mode.")] = None,
    trust: Annotated[str | None, Parameter(name="--trust", help="Optional trust label.")] = None,
    readonly: Annotated[
        bool | None,
        Parameter(name="--readonly", negative="--writable", help="Mark source as read-only."),
    ] = None,
    notes: Annotated[str | None, Parameter(name="--notes", help="Optional notes.")] = None,
    project_root: ProjectRoot = None,
) -> int:
    """Add a new pack source to the sources configuration."""
    request = SourceAddRequest(
        source_root=source_root,
        name=name,
        path=path,
        mode=mode,
        trust=trust,
        readonly=readonly,
        notes=notes,
    )
    return run_resource_sources_add(resolve_root(project_root), request)


def _audit(
    *,
    path: Annotated[str | None, Parameter(name="--path", help="Audit path override.")] = None,
    group_by: Annotated[str, Parameter(name="--group-by", help="Group by field.")] = "uri",
    top: Annotated[int, Parameter(name="--top", help="Max rows to display.")] = 20,
    project_root: ProjectRoot = None,
) -> int:
    """Summarize the resource audit log by one field."""
    return run_resource_audit(resolve_root(project_root), path=path, group_by=group_by, top=top)


def _health(
    *,
    packs_root: PacksRoot = PACKS_ROOT_DEFAULT,
    project_root: ProjectRoot = None,
) -> int:
    """Run the registry, schema, URI and location checks in order."""
    return run_resource_health(resolve_root(project_root), packs_root=packs_root)
