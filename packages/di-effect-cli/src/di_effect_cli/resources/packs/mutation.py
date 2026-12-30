"""Resource-pack mutation helpers.

Responsibility: mutate tracked resource packs by adding files, initializing packs, and updating
metadata.
Usage: import from resource commands for pack-write operations.
Boundary: pack file mutation only; catalog sync stays delegated to the resource catalog module.
"""

# ============================================================================
# Imports
# ============================================================================

import os
from collections.abc import Sequence
from pathlib import Path

from attrs import frozen

from di_effect_cli.resources.catalog.generation.control import RegistryRequest
from di_effect_cli.resources.catalog.generation.control import run_registry
from di_effect_cli.resources.catalog.generation.defaults import RETIRED_PACK_LAYOUT_ROOT
from di_effect_cli.resources.packs.payloads import MANIFEST_JSON
from di_effect_cli.resources.packs.payloads import MANIFEST_TOML
from di_effect_cli.resources.packs.payloads import METADATA_JSON
from di_effect_cli.resources.packs.payloads import METADATA_SCHEMA_VERSION
from di_effect_cli.resources.packs.payloads import METADATA_TOML
from di_effect_cli.resources.packs.payloads import load_manifest_payload
from di_effect_cli.resources.packs.payloads import load_metadata_payload
from di_effect_cli.resources.packs.payloads import write_resource_payload
from di_effect_cli.resources.reporting import emit_line
from di_effect_cli.resources.roots import resolve_under_root
from di_effect_stdlib.io.text import write_text
from di_effect_stdlib.resources.paths import DDB_RESOURCE_TYPE
from di_effect_stdlib.resources.paths import DEFAULT_SQL_DIALECT
from di_effect_stdlib.resources.paths import SQL_RESOURCE_TYPE
from di_effect_stdlib.resources.paths import build_ddb_relpath
from di_effect_stdlib.resources.paths import build_generic_relpath
from di_effect_stdlib.resources.paths import build_sql_relpath

# ============================================================================
# Types and Constants
# ============================================================================


@frozen(slots=True, kw_only=True)
class ResourceAddRequest:
    """Inputs of one resource file addition; ``catalog`` names the pack root and refresh."""

    name: str
    resource_type: str
    pack: str
    scope: str | None
    domain: Sequence[str]
    dialect: str | None
    version: str
    filename: str | None
    content: str | None
    overwrite: bool
    no_lock: bool
    catalog: RegistryRequest


@frozen(slots=True, kw_only=True)
class PackInitRequest:
    """Inputs of one resource pack initialization."""

    name: str
    org: str
    version: str
    description: str
    types: Sequence[str]
    owners: Sequence[str]
    tags: Sequence[str]
    registry: str
    packs_root: str
    with_metadata: bool
    overwrite: bool


@frozen(slots=True, kw_only=True)
class MetadataRequest:
    """Inputs of one resource metadata override."""

    uri: str
    pack: str
    path: str | None
    owner: str | None
    tags: Sequence[str] | None
    add_tags: Sequence[str] | None
    deprecated: bool | None
    packs_root: str


# ============================================================================
# Public API
# ============================================================================


def run_resource_add(root: Path, request: ResourceAddRequest) -> int:
    """Add one resource file to a pack under the root, then refresh the catalog."""
    pack_dir = _pack_dir_or_error(root, request.catalog.packs_root, request.pack)
    if pack_dir is None:
        return 1
    if not pack_dir.exists():
        emit_line(f"Pack not found: {pack_dir}")
        return 1
    manifest, _manifest_path = load_manifest_payload(pack_dir)
    try:
        _ensure_canonical_pack_layout(pack_dir, manifest)
        relpath = _build_relpath(request)
        target = _resolve_pack_target(pack_dir, relpath)
    except ValueError as exc:
        emit_line(f"ERROR: {exc}")
        return 1
    if target.exists() and not request.overwrite:
        emit_line(f"File already exists: {target}")
        return 1
    stub = _resolve_stub(request.resource_type.lower(), request.content)
    write_text(target.resolve(), stub, encoding="utf-8", newline="\n", ensure_parent=True)
    emit_line(f"Wrote resource: {target}")

    if request.no_lock:
        return 0
    return run_registry(root, request.catalog)


def run_resource_init_pack(root: Path, request: PackInitRequest) -> int:
    """Create one resource pack with its type roots, manifest and optional metadata."""
    pack_dir = _pack_dir_or_error(root, request.packs_root, request.name)
    if pack_dir is None:
        return 1
    if pack_dir.exists() and not request.overwrite:
        emit_line(f"Pack already exists: {pack_dir}")
        return 1
    pack_dir.mkdir(parents=True, exist_ok=True)
    try:
        _ensure_canonical_pack_layout(pack_dir)
    except ValueError as exc:
        emit_line(f"ERROR: {exc}")
        return 1

    types = list(request.types) or [
        SQL_RESOURCE_TYPE,
        DDB_RESOURCE_TYPE,
        "data",
        "schema",
        "template",
    ]
    for resource_type in types:
        if resource_type in (".", "..") or any(sep in resource_type for sep in ("/", "\\")):
            emit_line(f"ERROR: resource type must be one path component: {resource_type!r}")
            return 1
    for resource_type in types:
        (pack_dir / resource_type).mkdir(parents=True, exist_ok=True)
    registry_path = resolve_under_root(root, request.registry)
    registry_rel = Path(os.path.relpath(registry_path, pack_dir)).as_posix()
    manifest_payload = {
        "schema_version": 1,
        "name": request.name,
        "org": request.org,
        "version": request.version,
        "root": ".",
        "description": request.description,
        "owners": list(request.owners),
        "tags": list(request.tags),
        "registry": registry_rel,
        "types": types,
    }
    manifest_toml = pack_dir / MANIFEST_TOML
    manifest_json = pack_dir / MANIFEST_JSON
    if not request.overwrite and (manifest_toml.exists() or manifest_json.exists()):
        emit_line(f"Manifest already exists in {pack_dir}")
        return 1
    write_resource_payload(manifest_toml, manifest_payload)
    write_resource_payload(manifest_json, manifest_payload)
    emit_line(f"Wrote manifest: {manifest_toml}")
    emit_line(f"Wrote manifest: {manifest_json}")

    if request.with_metadata:
        metadata_payload = {
            "schema_version": METADATA_SCHEMA_VERSION,
            "pack": request.name,
            "resources": {},
        }
        metadata_toml = pack_dir / METADATA_TOML
        metadata_json = pack_dir / METADATA_JSON
        write_resource_payload(metadata_toml, metadata_payload)
        write_resource_payload(metadata_json, metadata_payload)
        emit_line(f"Wrote metadata: {metadata_toml}")
        emit_line(f"Wrote metadata: {metadata_json}")

    return 0


def run_resource_metadata(root: Path, request: MetadataRequest) -> int:
    """Override the metadata of one resource URI in a pack under the root."""
    pack_dir = _pack_dir_or_error(root, request.packs_root, request.pack)
    if pack_dir is None:
        return 1
    if not pack_dir.exists():
        emit_line(f"Pack not found: {pack_dir}")
        return 1
    metadata_path = (
        resolve_under_root(root, request.path) if request.path else pack_dir / METADATA_TOML
    )
    payload = load_metadata_payload(metadata_path, schema_default=True)
    resources = payload.get("resources", {})
    uri = request.uri
    resource_meta = _apply_metadata_updates(dict(resources.get(uri, {})), request)
    resources[uri] = resource_meta
    payload["resources"] = resources
    write_resource_payload(metadata_path, payload)
    emit_line(f"Updated metadata: {metadata_path} ({uri})")

    if metadata_path.name == METADATA_TOML:
        json_path = metadata_path.with_suffix(".json")
        if json_path.exists() or metadata_path.parent == pack_dir:
            write_resource_payload(json_path, payload)
            emit_line(f"Mirrored metadata: {json_path}")

    return 0


# ============================================================================
# Private Helpers
# ============================================================================


def _apply_metadata_updates(
    resource_meta: dict[str, object], request: MetadataRequest
) -> dict[str, object]:
    """Apply the requested metadata overrides to one resource entry."""
    if request.owner is not None:
        resource_meta["owner"] = request.owner
    if request.tags is not None:
        resource_meta["tags"] = list(request.tags)
    if request.add_tags:
        existing = resource_meta.get("tags")
        tags: list[object] = list(existing) if isinstance(existing, list | tuple) else []
        for tag in request.add_tags:
            if tag not in tags:
                tags.append(tag)
        resource_meta["tags"] = tags
    if request.deprecated is not None:
        resource_meta["deprecated"] = bool(request.deprecated)
    return resource_meta


def _pack_dir_or_error(root: Path, packs_root: str | Path, pack: str) -> Path | None:
    """Resolve a pack directory, emitting an error and returning None when refused."""
    try:
        return _resolve_pack_dir(root, packs_root, pack)
    except ValueError as exc:
        emit_line(f"ERROR: {exc}")
        return None


def _resolve_pack_dir(root: Path, packs_root: str | Path, pack: str) -> Path:
    """Resolve a pack directory confined to the project root."""
    pack_name = str(pack)
    if not pack_name or pack_name in (".", "..") or "/" in pack_name or "\\" in pack_name:
        raise ValueError(f"pack name must be a single path component: {pack_name}")
    packs_dir = resolve_under_root(root, packs_root).resolve()
    pack_dir = packs_dir / pack_name
    resolved = pack_dir.resolve()
    if not resolved.is_relative_to(root.resolve()) or not resolved.is_relative_to(packs_dir):
        raise ValueError(f"pack directory escapes the project root: {pack_name}")
    return pack_dir


def _resolve_pack_target(pack_dir: Path, relpath: str) -> Path:
    """Resolve one resource target confined to the pack directory."""
    target = pack_dir / relpath
    if not target.resolve().is_relative_to(pack_dir.resolve()):
        raise ValueError(f"resource path escapes the pack directory: {relpath}")
    return target


def _resolve_stub(resource_type: str, content: str | None) -> str:
    if content is not None:
        return content
    if resource_type == SQL_RESOURCE_TYPE:
        return "-- SQL Resource Stub\n"
    if resource_type == DDB_RESOURCE_TYPE:
        return "/* DDB Resource Stub */\n"
    return "# Resource Stub\n"


def _apply_version_to_filename(name: str, version: str) -> str:
    if not version or version == "v1":
        return name
    name_path = Path(name)
    base = name_path.stem
    ext = name_path.suffix
    if base.endswith((f"_{version}", f"-{version}")):
        return name
    return f"{base}_{version}{ext}"


def _ensure_canonical_pack_layout(pack_dir: Path, manifest: dict | None = None) -> None:
    if isinstance(manifest, dict) and "scripts_root" in manifest:
        raise ValueError(
            "manifest.scripts_root is retired; place resources directly under type roots"
        )
    retired_root = pack_dir / RETIRED_PACK_LAYOUT_ROOT
    if retired_root.exists():
        raise ValueError(f"retired scripts root present: {retired_root}")


def _build_relpath(request: ResourceAddRequest) -> str:
    """Return the pack-relative path of the requested resource file."""
    resource_type = request.resource_type.lower()
    if resource_type == SQL_RESOURCE_TYPE:
        dialect = request.dialect or DEFAULT_SQL_DIALECT
        name = _apply_version_to_filename(request.name, request.version)
        relpath = build_sql_relpath(
            name=name,
            dialect=dialect,
            scope=request.scope,
            domain=request.domain,
        )
    elif resource_type == DDB_RESOURCE_TYPE:
        name = _apply_version_to_filename(request.name, request.version)
        relpath = build_ddb_relpath(
            name=name,
            scope=request.scope,
            domain=request.domain,
        )
    else:
        if not request.filename:
            raise ValueError("filename is required for non-sql/ddb resources")
        name = _apply_version_to_filename(request.filename, request.version)
        relpath = build_generic_relpath(
            resource_type=resource_type,
            name=name,
            scope=request.scope,
            domain=request.domain,
        )
    return relpath
