"""Resource pack management logic.

Responsibility: implement resource pack creation, metadata management, and synchronization.
Usage: import from resource_tool script or other resource-aware tooling.
Boundary: logic implementation only (CLI options and entrypoints stay in scripts).
"""

# ============================================================================
# Imports
# ============================================================================

import json
import os
from collections import Counter
from pathlib import Path
from types import SimpleNamespace
from typing import Callable
from typing import Optional

from di_effect_stdlib.config.loaders.files import load_json_mapping
from di_effect_stdlib.config.loaders.files import load_toml_mapping
from di_effect_stdlib.config.loaders.files import write_json_document
from di_effect_stdlib.config.loaders.files import write_toml_mapping
from di_effect_stdlib.io.text import open_text
from di_effect_stdlib.io.text import write_text
from di_effect_stdlib.resources.paths import DDB_RESOURCE_TYPE
from di_effect_stdlib.resources.paths import DEFAULT_SQL_DIALECT
from di_effect_stdlib.resources.paths import SQL_RESOURCE_TYPE
from di_effect_stdlib.resources.paths import build_ddb_relpath
from di_effect_stdlib.resources.paths import build_generic_relpath
from di_effect_stdlib.resources.paths import build_sql_relpath
from di_effect_tooling.cli.output import emit_line
from di_effect_tooling.repo.paths.resolution import resolve_repo_path
from di_effect_tooling.repo.root import repo_root
from scripts.generate import generate_resource_registry as registry_tool

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'run_resource_add',
    'run_resource_audit',
    'run_resource_health',
    'run_resource_init_pack',
    'run_resource_metadata',
    'run_resource_sources_add',
    'run_resource_sources_list',
]

# ============================================================================
# Types and Constants
# ============================================================================

MANIFEST_TOML = 'manifest.toml'
MANIFEST_JSON = 'manifest.json'
METADATA_TOML = 'metadata.toml'
METADATA_JSON = 'metadata.json'
PACK_SOURCES_DEFAULT = Path('resources/pack-sources.toml')
METADATA_SCHEMA_VERSION = 1
PACK_SOURCES_SCHEMA_VERSION = 1
PACKS_ROOT_DEFAULT = Path('resources/packs')

# ============================================================================
# Public API
# ============================================================================


def run_resource_add(args: SimpleNamespace) -> int:
    """Execute the resource add workflow."""
    root = repo_root()
    packs_root = resolve_repo_path(root, args.packs_root)
    pack_dir = packs_root / args.pack
    if not pack_dir.exists():
        emit_line(f'Pack not found: {pack_dir}')
        return 1
    manifest = _load_manifest(pack_dir)
    scripts_root = str(manifest.get('scripts_root') or 'scripts').strip() or 'scripts'
    try:
        relpath = _build_relpath(args, scripts_root)
    except ValueError as exc:
        emit_line(f'ERROR: {exc}')
        return 1
    target = pack_dir / relpath
    if target.exists() and not args.overwrite:
        emit_line(f'File already exists: {target}')
        return 1
    target.parent.mkdir(parents=True, exist_ok=True)
    stub = _resolve_stub(args.resource_type.lower(), args.content)
    write_text(target, stub, encoding='utf-8', newline='\n')
    emit_line(f'Wrote resource: {target}')

    if args.no_lock:
        return 0

    lock_args = SimpleNamespace(
        packs_root=args.packs_root,
        registry=args.registry,
        lock=args.lock,
        release=args.release,
        check=False,
    )
    return registry_tool._run(lock_args)


def run_resource_init_pack(args: SimpleNamespace) -> int:
    """Execute the pack initialization workflow."""
    root = repo_root()
    packs_root = resolve_repo_path(root, args.packs_root)
    pack_dir = packs_root / args.name
    if pack_dir.exists() and not args.overwrite:
        emit_line(f'Pack already exists: {pack_dir}')
        return 1
    pack_dir.mkdir(parents=True, exist_ok=True)
    scripts_root = args.scripts_root.strip() or 'scripts'
    (pack_dir / scripts_root).mkdir(parents=True, exist_ok=True)

    types = args.types or [SQL_RESOURCE_TYPE, DDB_RESOURCE_TYPE, 'data', 'schema', 'template']
    registry_path = resolve_repo_path(root, args.registry)
    registry_rel = Path(os.path.relpath(registry_path, pack_dir)).as_posix()
    manifest_payload = {
        'schema_version': 1,
        'name': args.name,
        'org': args.org,
        'version': args.version,
        'root': '.',
        'description': args.description,
        'scripts_root': scripts_root,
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
    _write_payload(manifest_toml, manifest_payload, kind='manifest')
    _write_payload(manifest_json, manifest_payload, kind='manifest')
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
        _write_payload(metadata_toml, metadata_payload, kind='metadata')
        _write_payload(metadata_json, metadata_payload, kind='metadata')
        emit_line(f'Wrote metadata: {metadata_toml}')
        emit_line(f'Wrote metadata: {metadata_json}')

    return 0


def run_resource_metadata(args: SimpleNamespace) -> int:
    """Execute the resource metadata override workflow."""
    root = repo_root()
    packs_root = resolve_repo_path(root, args.packs_root)
    pack_dir = packs_root / args.pack
    if not pack_dir.exists():
        emit_line(f'Pack not found: {pack_dir}')
        return 1
    metadata_path = resolve_repo_path(root, args.path) if args.path else pack_dir / METADATA_TOML
    payload = _load_metadata(metadata_path)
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
    _write_payload(metadata_path, payload, kind='metadata')
    emit_line(f'Updated metadata: {metadata_path} ({uri})')

    # Mirror to JSON if it exists or if we are in the pack root
    if metadata_path.name == METADATA_TOML:
        json_path = metadata_path.with_suffix('.json')
        if json_path.exists() or metadata_path.parent == pack_dir:
            _write_payload(json_path, payload, kind='metadata')
            emit_line(f'Mirrored metadata: {json_path}')

    return 0


def run_resource_sources_list(args: SimpleNamespace) -> int:
    """Execute the pack sources listing workflow."""
    root = repo_root()
    sources_path = resolve_repo_path(
        root, str(args.path or PACKS_ROOT_DEFAULT / 'pack-sources.toml')
    )
    if not sources_path.exists():
        emit_line(f'Pack sources file not found: {sources_path}')
        return 1
    payload = load_toml_mapping(sources_path)
    sources = payload.get('sources', [])
    if not sources:
        emit_line('No pack sources defined.')
        return 0
    emit_line(f'Pack sources ({len(sources)}):')
    for source in sources:
        name = source.get('name', '-')
        root_path = source.get('root', '-')
        mode = source.get('mode', 'local')
        trust = source.get('trust', 'unknown')
        readonly = ' (readonly)' if source.get('readonly') else ''
        emit_line(f'  - {name}: {root_path} [mode={mode}, trust={trust}]{readonly}')
    return 0


def run_resource_sources_add(args: SimpleNamespace) -> int:
    """Execute the pack sources addition workflow."""
    root = repo_root()
    sources_path = resolve_repo_path(
        root, str(args.path or PACKS_ROOT_DEFAULT / 'pack-sources.toml')
    )
    payload = (
        load_toml_mapping(sources_path)
        if sources_path.exists()
        else {'schema_version': PACK_SOURCES_SCHEMA_VERSION, 'sources': []}
    )
    sources = payload.get('sources', [])
    if not isinstance(sources, list):
        sources = []
    name = args.name or Path(args.root).name
    # Check for existing
    for source in sources:
        if source.get('name') == name or source.get('root') == args.root:
            emit_line(f'Source already exists: {name} ({args.root})')
            return 1
    new_source = {
        'name': name,
        'root': args.root,
    }
    if args.mode:
        new_source['mode'] = args.mode
    if args.trust:
        new_source['trust'] = args.trust
    if args.readonly is not None:
        new_source['readonly'] = bool(args.readonly)
    if args.notes:
        new_source['notes'] = args.notes

    sources.append(new_source)
    payload['sources'] = sources
    _write_payload(sources_path, payload, kind='sources')
    emit_line(f'Added pack source: {name} -> {args.root}')
    return 0


def run_resource_audit(args: SimpleNamespace) -> int:
    """Execute the resource audit workflow."""
    root = repo_root()
    audit_path = resolve_repo_path(root, args.path or 'var/artifacts/resources/audit.jsonl')
    if not audit_path.exists():
        emit_line(f'Audit file not found: {audit_path}')
        return 1
    rows = []
    with open_text(audit_path, mode='r') as f:
        for line in f:
            if line.strip():
                rows.append(json.loads(line))
    if not rows:
        emit_line('Audit file is empty.')
        return 0

    group_by = args.group_by.lower()
    counts = Counter(row.get(group_by, 'unknown') for row in rows)
    emit_line(f'Resource Audit (total={len(rows)}, group_by={group_by}):')
    for value, count in counts.most_common(args.top):
        emit_line(f'  {value:<40} : {count}')
    return 0


def run_resource_health(_args: SimpleNamespace) -> int:
    """Execute the resource health summary workflow."""
    import sys

    from di_effect_tooling.cli.output import emit_line

    return _run_resource_health_logic(python_executable=sys.executable, emit=emit_line)


def _run_resource_health_logic(*, python_executable: str, emit: Callable[[str], None]) -> int:
    """Execute the health check logic."""
    from scripts.generate.resource_tool_health import _run_health_checks

    _run_health_checks(python_executable=python_executable, emit=emit)
    return 0


# ============================================================================
# Private Helpers
# ============================================================================


def _load_manifest(pack_dir: Path) -> dict:
    """Load the pack manifest from TOML or JSON."""
    toml_path = pack_dir / MANIFEST_TOML
    if toml_path.exists():
        return load_toml_mapping(toml_path)
    json_path = pack_dir / MANIFEST_JSON
    if json_path.exists():
        return load_json_mapping(json_path)
    return {}


def _load_metadata(path: Path) -> dict:
    """Load resource metadata from TOML or JSON."""
    if not path.exists():
        return {'schema_version': METADATA_SCHEMA_VERSION, 'resources': {}}
    if path.suffix == '.json':
        return load_json_mapping(path)
    return load_toml_mapping(path)


def _write_payload(path: Path, payload: dict, *, kind: str = '') -> None:
    """Write a payload to disk as TOML or JSON."""
    _ = kind
    path.parent.mkdir(parents=True, exist_ok=True)
    if path.suffix == '.json':
        write_json_document(path, payload, indent=2, sort_keys=True)
    else:
        write_toml_mapping(path, payload)


def _resolve_stub(resource_type: str, content: Optional[str]) -> str:
    """Resolve the initial content for a new resource."""
    if content is not None:
        return content
    if resource_type == SQL_RESOURCE_TYPE:
        return '-- SQL Resource Stub\n'
    if resource_type == DDB_RESOURCE_TYPE:
        return '/* DDB Resource Stub */\n'
    return '# Resource Stub\n'


def _apply_version_to_filename(name: str, version: str) -> str:
    """Append version suffix to a filename if not already present."""
    if not version or version == 'v1':
        return name
    base, ext = os.path.splitext(name)
    if base.endswith((f'_{version}', f'-{version}')):
        return name
    return f'{base}_{version}{ext}'


def _build_relpath(args: SimpleNamespace, scripts_root: str) -> str:
    """Build the resource path relative to the pack root."""
    resource_type = args.resource_type.lower()
    if resource_type == SQL_RESOURCE_TYPE:
        dialect = args.dialect or DEFAULT_SQL_DIALECT
        name = _apply_version_to_filename(args.name, args.version)
        relpath = build_sql_relpath(
            name=name,
            dialect=dialect,
            scope=args.scope,
            domain=args.domain,
            include_scripts_root=True,
        )
    elif resource_type == DDB_RESOURCE_TYPE:
        name = _apply_version_to_filename(args.name, args.version)
        relpath = build_ddb_relpath(
            name=name,
            scope=args.scope,
            domain=args.domain,
            include_scripts_root=True,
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
            include_scripts_root=True,
        )
    if not relpath.startswith(f'{scripts_root}/'):
        relpath = f'{scripts_root}/{relpath}'
    return relpath
