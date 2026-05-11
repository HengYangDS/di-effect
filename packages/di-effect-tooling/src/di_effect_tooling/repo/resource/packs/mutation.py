"""Resource-pack mutation helpers.

Responsibility: mutate tracked resource packs by adding files, initializing packs, and updating metadata.
Usage: import from resource tooling scripts for pack-write operations.
Boundary: pack file mutation only; catalog sync stays delegated to the resource catalog module.
"""

# ============================================================================
# Imports
# ============================================================================

import os
from pathlib import Path
from typing import Optional

from di_effect_stdlib.resources.paths import DDB_RESOURCE_TYPE
from di_effect_stdlib.resources.paths import DEFAULT_SQL_DIALECT
from di_effect_stdlib.resources.paths import SQL_RESOURCE_TYPE
from di_effect_stdlib.resources.paths import build_ddb_relpath
from di_effect_stdlib.resources.paths import build_generic_relpath
from di_effect_stdlib.resources.paths import build_sql_relpath
from di_effect_tooling.cli.reporting.output import emit_line
from di_effect_tooling.repo.paths.resolution import resolve_repo_path
from di_effect_tooling.repo.resource.catalog.generation.control import run_registry
from di_effect_tooling.repo.resource.catalog.generation.defaults import RETIRED_PACK_LAYOUT_ROOT
from di_effect_tooling.repo.resource.packs.payloads import MANIFEST_JSON
from di_effect_tooling.repo.resource.packs.payloads import MANIFEST_TOML
from di_effect_tooling.repo.resource.packs.payloads import METADATA_JSON
from di_effect_tooling.repo.resource.packs.payloads import METADATA_SCHEMA_VERSION
from di_effect_tooling.repo.resource.packs.payloads import METADATA_TOML
from di_effect_tooling.repo.resource.packs.payloads import load_manifest_payload
from di_effect_tooling.repo.resource.packs.payloads import load_metadata_payload
from di_effect_tooling.repo.resource.packs.payloads import write_resource_payload
from di_effect_tooling.repo.runtime.arguments.namespace import RuntimeNamespace
from di_effect_tooling.repo.runtime.artifacts.writing.text import write_text_path
from di_effect_tooling.repo.runtime.paths.root import repo_root

# ============================================================================
# Public API
# ============================================================================


def run_resource_add(args: RuntimeNamespace) -> int:
    """Execute the resource add workflow."""
    root = repo_root()
    packs_root = resolve_repo_path(root, args.packs_root)
    pack_dir = packs_root / args.pack
    if not pack_dir.exists():
        emit_line(f'Pack not found: {pack_dir}')
        return 1
    manifest, _manifest_path = load_manifest_payload(pack_dir)
    try:
        _ensure_canonical_pack_layout(pack_dir, manifest)
        relpath = _build_relpath(args)
    except ValueError as exc:
        emit_line(f'ERROR: {exc}')
        return 1
    target = pack_dir / relpath
    if target.exists() and not args.overwrite:
        emit_line(f'File already exists: {target}')
        return 1
    stub = _resolve_stub(args.resource_type.lower(), args.content)
    write_text_path(target, stub, encoding='utf-8', newline='\n')
    emit_line(f'Wrote resource: {target}')

    if args.no_lock:
        return 0

    lock_args = RuntimeNamespace(
        packs_root=args.packs_root,
        registry=args.registry,
        lock=args.lock,
        release=args.release,
        check=False,
    )
    return run_registry(lock_args)


def run_resource_init_pack(args: RuntimeNamespace) -> int:
    """Execute the pack initialization workflow."""
    root = repo_root()
    packs_root = resolve_repo_path(root, args.packs_root)
    pack_dir = packs_root / args.name
    if pack_dir.exists() and not args.overwrite:
        emit_line(f'Pack already exists: {pack_dir}')
        return 1
    pack_dir.mkdir(parents=True, exist_ok=True)
    try:
        _ensure_canonical_pack_layout(pack_dir)
    except ValueError as exc:
        emit_line(f'ERROR: {exc}')
        return 1

    types = args.types or [SQL_RESOURCE_TYPE, DDB_RESOURCE_TYPE, 'data', 'schema', 'template']
    for resource_type in types:
        (pack_dir / resource_type).mkdir(parents=True, exist_ok=True)
    registry_path = resolve_repo_path(root, args.registry)
    registry_rel = Path(os.path.relpath(registry_path, pack_dir)).as_posix()
    manifest_payload = {
        'schema_version': 1,
        'name': args.name,
        'org': args.org,
        'version': args.version,
        'root': '.',
        'description': args.description,
        'owners': args.owners or [],
        'tags': args.tags or [],
        'registry': registry_rel,
        'types': types,
    }
    manifest_toml = pack_dir / MANIFEST_TOML
    manifest_json = pack_dir / MANIFEST_JSON
    if not args.overwrite and (manifest_toml.exists() or manifest_json.exists()):
        emit_line(f'Manifest already exists in {pack_dir}')
        return 1
    write_resource_payload(manifest_toml, manifest_payload)
    write_resource_payload(manifest_json, manifest_payload)
    emit_line(f'Wrote manifest: {manifest_toml}')
    emit_line(f'Wrote manifest: {manifest_json}')

    if args.with_metadata:
        metadata_payload = {
            'schema_version': METADATA_SCHEMA_VERSION,
            'pack': args.name,
            'resources': {},
        }
        metadata_toml = pack_dir / METADATA_TOML
        metadata_json = pack_dir / METADATA_JSON
        write_resource_payload(metadata_toml, metadata_payload)
        write_resource_payload(metadata_json, metadata_payload)
        emit_line(f'Wrote metadata: {metadata_toml}')
        emit_line(f'Wrote metadata: {metadata_json}')

    return 0


def run_resource_metadata(args: RuntimeNamespace) -> int:
    """Execute the resource metadata override workflow."""
    root = repo_root()
    packs_root = resolve_repo_path(root, args.packs_root)
    pack_dir = packs_root / args.pack
    if not pack_dir.exists():
        emit_line(f'Pack not found: {pack_dir}')
        return 1
    metadata_path = resolve_repo_path(root, args.path) if args.path else pack_dir / METADATA_TOML
    payload = load_metadata_payload(metadata_path, schema_default=True)
    resources = payload.get('resources', {})
    uri = args.uri
    resource_meta = resources.get(uri, {})
    if args.owner is not None:
        resource_meta['owner'] = args.owner
    if args.tags is not None:
        resource_meta['tags'] = args.tags
    if args.add_tags:
        tags = list(resource_meta.get('tags', []))
        for tag in args.add_tags:
            if tag not in tags:
                tags.append(tag)
        resource_meta['tags'] = tags
    if args.deprecated is not None:
        resource_meta['deprecated'] = bool(args.deprecated)

    resources[uri] = resource_meta
    payload['resources'] = resources
    write_resource_payload(metadata_path, payload)
    emit_line(f'Updated metadata: {metadata_path} ({uri})')

    if metadata_path.name == METADATA_TOML:
        json_path = metadata_path.with_suffix('.json')
        if json_path.exists() or metadata_path.parent == pack_dir:
            write_resource_payload(json_path, payload)
            emit_line(f'Mirrored metadata: {json_path}')

    return 0


# ============================================================================
# Private Helpers
# ============================================================================


def _resolve_stub(resource_type: str, content: Optional[str]) -> str:
    if content is not None:
        return content
    if resource_type == SQL_RESOURCE_TYPE:
        return '-- SQL Resource Stub\n'
    if resource_type == DDB_RESOURCE_TYPE:
        return '/* DDB Resource Stub */\n'
    return '# Resource Stub\n'


def _apply_version_to_filename(name: str, version: str) -> str:
    if not version or version == 'v1':
        return name
    name_path = Path(name)
    base = name_path.stem
    ext = name_path.suffix
    if base.endswith((f'_{version}', f'-{version}')):
        return name
    return f'{base}_{version}{ext}'


def _ensure_canonical_pack_layout(pack_dir: Path, manifest: Optional[dict] = None) -> None:
    if isinstance(manifest, dict) and 'scripts_root' in manifest:
        raise ValueError(
            'manifest.scripts_root is retired; place resources directly under type roots'
        )
    retired_root = pack_dir / RETIRED_PACK_LAYOUT_ROOT
    if retired_root.exists():
        raise ValueError(f'retired scripts root present: {retired_root}')


def _build_relpath(args: RuntimeNamespace) -> str:
    resource_type = args.resource_type.lower()
    if resource_type == SQL_RESOURCE_TYPE:
        dialect = args.dialect or DEFAULT_SQL_DIALECT
        name = _apply_version_to_filename(args.name, args.version)
        relpath = build_sql_relpath(
            name=name,
            dialect=dialect,
            scope=args.scope,
            domain=args.domain,
        )
    elif resource_type == DDB_RESOURCE_TYPE:
        name = _apply_version_to_filename(args.name, args.version)
        relpath = build_ddb_relpath(
            name=name,
            scope=args.scope,
            domain=args.domain,
        )
    else:
        if not args.filename:
            raise ValueError('filename is required for non-sql/ddb resources')
        name = _apply_version_to_filename(args.filename, args.version)
        relpath = build_generic_relpath(
            resource_type=resource_type,
            name=name,
            scope=args.scope,
            domain=args.domain,
        )
    return relpath
