"""Resource pack helper tooling."""

# ============================================================================
# Imports
# ============================================================================

import json
import os
import subprocess
import sys
from collections import Counter
from pathlib import Path
from types import SimpleNamespace
from typing import Iterable
from typing import List
from typing import Optional
from typing import Tuple

from di_effect_cli.output import emit_line
from di_effect_cli.runtime import run_app
from di_effect_cli.runtime import typer
from di_effect_stdlib.config.loaders.files import load_json_file
from di_effect_stdlib.config.loaders.files import load_toml_file
from di_effect_stdlib.io.text import write_text
from di_effect_stdlib.resources.paths import DDB_RESOURCE_TYPE
from di_effect_stdlib.resources.paths import DEFAULT_SQL_DIALECT
from di_effect_stdlib.resources.paths import SQL_RESOURCE_TYPE
from di_effect_stdlib.resources.paths import build_ddb_relpath
from di_effect_stdlib.resources.paths import build_generic_relpath
from di_effect_stdlib.resources.paths import build_sql_relpath
from scripts._shared._bootstrap import bootstrap_script
from scripts._shared._config import CONFIG_OPTION
from scripts._shared._config import CONFIG_SECTION_OPTION
from scripts._shared._config import LOG_JSON_OPTION
from scripts._shared._config import apply_cli_options
from scripts._shared._script_utils import repo_root
from scripts.generate import generate_resource_registry as registry_tool

# ============================================================================
# Config
# ============================================================================

bootstrap_script(Path(__file__))

MANIFEST_TOML = 'manifest.toml'
MANIFEST_JSON = 'manifest.json'
METADATA_TOML = 'metadata.toml'
METADATA_JSON = 'metadata.json'
PACK_SOURCES_DEFAULT = Path('resources/pack-sources.toml')
METADATA_SCHEMA_VERSION = 1
PACK_SOURCES_SCHEMA_VERSION = 1

# ============================================================================
# CLI
# ============================================================================

app = typer.Typer(help='Resource pack helper tooling.', add_completion=False)


@app.command()
def lock(
    ctx: typer.Context,
    packs_root: str = typer.Option(
        str(registry_tool.DEFAULT_PACKS_ROOT),
        '--packs-root',
        help='Root directory containing resource packs.',
    ),
    registry: str = typer.Option(
        str(registry_tool.DEFAULT_REGISTRY_PATH),
        '--registry',
        help='Output registry JSON path.',
    ),
    lock_path: str = typer.Option(
        str(registry_tool.DEFAULT_LOCK_PATH),
        '--lock',
        help='Output lock JSON path.',
    ),
    release: str = typer.Option(
        registry_tool.DEFAULT_RELEASE,
        '--release',
        help='Release name for the lock payload.',
    ),
    config_path: Optional[str] = CONFIG_OPTION,
    config_section: Optional[str] = CONFIG_SECTION_OPTION,
    log_json: bool = LOG_JSON_OPTION,
) -> int:
    args = SimpleNamespace(
        packs_root=packs_root,
        registry=registry,
        lock=lock_path,
        release=release,
        check=False,
    )
    apply_cli_options(
        ctx,
        args,
        config_path=config_path,
        config_section=config_section,
        log_json=log_json,
        script_path=Path(__file__),
    )
    return registry_tool._run(args)


@app.command()
def check(
    ctx: typer.Context,
    packs_root: str = typer.Option(
        str(registry_tool.DEFAULT_PACKS_ROOT),
        '--packs-root',
        help='Root directory containing resource packs.',
    ),
    registry: str = typer.Option(
        str(registry_tool.DEFAULT_REGISTRY_PATH),
        '--registry',
        help='Output registry JSON path.',
    ),
    lock_path: str = typer.Option(
        str(registry_tool.DEFAULT_LOCK_PATH),
        '--lock',
        help='Output lock JSON path.',
    ),
    release: str = typer.Option(
        registry_tool.DEFAULT_RELEASE,
        '--release',
        help='Release name for the lock payload.',
    ),
    config_path: Optional[str] = CONFIG_OPTION,
    config_section: Optional[str] = CONFIG_SECTION_OPTION,
    log_json: bool = LOG_JSON_OPTION,
) -> int:
    args = SimpleNamespace(
        packs_root=packs_root,
        registry=registry,
        lock=lock_path,
        release=release,
        check=True,
    )
    apply_cli_options(
        ctx,
        args,
        config_path=config_path,
        config_section=config_section,
        log_json=log_json,
        script_path=Path(__file__),
    )
    return registry_tool._run(args)


@app.command()
def add(  # noqa: PLR0913 - CLI options surface
    ctx: typer.Context,
    name: str = typer.Option(..., '--name', help='Resource base name without extension.'),
    resource_type: str = typer.Option(
        SQL_RESOURCE_TYPE,
        '--type',
        help='Resource type (sql/ddb/other).',
    ),
    pack: str = typer.Option('examples', '--pack', help='Target resource pack name.'),
    scope: str = typer.Option('examples', '--scope', help='Scope segment.'),
    domain: List[str] = typer.Option(  # noqa: B008
        None,
        '--domain',
        help='Domain segment (repeat for multiple).',
    ),
    dialect: Optional[str] = typer.Option(None, '--dialect', help='SQL dialect segment.'),
    version: str = typer.Option('v1', '--version', help='Resource version (v1, v2, ...).'),
    filename: Optional[str] = typer.Option(
        None,
        '--filename',
        help='Explicit filename for non-sql/ddb resource types.',
    ),
    content: Optional[str] = typer.Option(
        None,
        '--content',
        help='File content to write (defaults to a minimal stub).',
    ),
    overwrite: bool = typer.Option(False, '--overwrite', help='Overwrite existing file.'),
    no_lock: bool = typer.Option(False, '--no-lock', help='Skip registry/lock refresh.'),
    packs_root: str = typer.Option(
        str(registry_tool.DEFAULT_PACKS_ROOT),
        '--packs-root',
        help='Root directory containing resource packs.',
    ),
    registry: str = typer.Option(
        str(registry_tool.DEFAULT_REGISTRY_PATH),
        '--registry',
        help='Output registry JSON path.',
    ),
    lock_path: str = typer.Option(
        str(registry_tool.DEFAULT_LOCK_PATH),
        '--lock',
        help='Output lock JSON path.',
    ),
    release: str = typer.Option(
        registry_tool.DEFAULT_RELEASE,
        '--release',
        help='Release name for the lock payload.',
    ),
    config_path: Optional[str] = CONFIG_OPTION,
    config_section: Optional[str] = CONFIG_SECTION_OPTION,
    log_json: bool = LOG_JSON_OPTION,
) -> int:
    args = SimpleNamespace(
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
    )
    apply_cli_options(
        ctx,
        args,
        config_path=config_path,
        config_section=config_section,
        log_json=log_json,
        script_path=Path(__file__),
    )
    return _run_add(args)


@app.command('init-pack')
def init_pack(
    ctx: typer.Context,
    name: str = typer.Option(..., '--name', help='Pack name (directory name).'),
    org: str = typer.Option('di-effect', '--org', help='Organization segment.'),
    version: str = typer.Option('0.1.0', '--version', help='Pack version.'),
    description: str = typer.Option('Resource pack.', '--description', help='Pack description.'),
    scripts_root: str = typer.Option('scripts', '--scripts-root', help='Scripts root directory.'),
    types: Optional[List[str]] = typer.Option(
        None,
        '--type',
        help='Resource type (repeat for multiple).',
    ),
    owners: Optional[List[str]] = typer.Option(
        None,
        '--owner',
        help='Owner value (repeat for multiple).',
    ),
    tags: Optional[List[str]] = typer.Option(
        None,
        '--tag',
        help='Tag value (repeat for multiple).',
    ),
    registry: str = typer.Option(
        str(registry_tool.DEFAULT_REGISTRY_PATH),
        '--registry',
        help='Registry path to embed in manifest.',
    ),
    packs_root: str = typer.Option(
        str(registry_tool.DEFAULT_PACKS_ROOT),
        '--packs-root',
        help='Root directory containing resource packs.',
    ),
    with_metadata: bool = typer.Option(
        True,
        '--with-metadata/--no-metadata',
        help='Create metadata stub.',
    ),
    overwrite: bool = typer.Option(False, '--overwrite', help='Overwrite existing pack files.'),
    config_path: Optional[str] = CONFIG_OPTION,
    config_section: Optional[str] = CONFIG_SECTION_OPTION,
    log_json: bool = LOG_JSON_OPTION,
) -> int:
    args = SimpleNamespace(
        name=name,
        org=org,
        version=version,
        description=description,
        scripts_root=scripts_root,
        types=types,
        owners=owners,
        tags=tags,
        registry=registry,
        packs_root=packs_root,
        with_metadata=with_metadata,
        overwrite=overwrite,
    )
    apply_cli_options(
        ctx,
        args,
        config_path=config_path,
        config_section=config_section,
        log_json=log_json,
        script_path=Path(__file__),
    )
    return _run_init_pack(args)


@app.command('metadata')
def metadata(
    ctx: typer.Context,
    uri: str = typer.Option(..., '--uri', help='Resource URI to override.'),
    pack: str = typer.Option('examples', '--pack', help='Target pack name.'),
    path: Optional[str] = typer.Option(None, '--path', help='Metadata file override path.'),
    owner: Optional[str] = typer.Option(None, '--owner', help='Owner override.'),
    tags: Optional[List[str]] = typer.Option(
        None,
        '--tag',
        help='Replace tags (repeat for multiple).',
    ),
    add_tags: Optional[List[str]] = typer.Option(
        None,
        '--add-tag',
        help='Append tags (repeat for multiple).',
    ),
    deprecated: Optional[bool] = typer.Option(
        None,
        '--deprecated/--no-deprecated',
        help='Set deprecated flag.',
    ),
    packs_root: str = typer.Option(
        str(registry_tool.DEFAULT_PACKS_ROOT),
        '--packs-root',
        help='Root directory containing resource packs.',
    ),
    config_path: Optional[str] = CONFIG_OPTION,
    config_section: Optional[str] = CONFIG_SECTION_OPTION,
    log_json: bool = LOG_JSON_OPTION,
) -> int:
    args = SimpleNamespace(
        uri=uri,
        pack=pack,
        path=path,
        owner=owner,
        tags=tags,
        add_tags=add_tags,
        deprecated=deprecated,
        packs_root=packs_root,
    )
    apply_cli_options(
        ctx,
        args,
        config_path=config_path,
        config_section=config_section,
        log_json=log_json,
        script_path=Path(__file__),
    )
    return _run_metadata(args)


@app.command('sources-list')
def sources_list(
    ctx: typer.Context,
    path: Optional[str] = typer.Option(None, '--path', help='Pack sources file path.'),
    config_path: Optional[str] = CONFIG_OPTION,
    config_section: Optional[str] = CONFIG_SECTION_OPTION,
    log_json: bool = LOG_JSON_OPTION,
) -> int:
    args = SimpleNamespace(path=path)
    apply_cli_options(
        ctx,
        args,
        config_path=config_path,
        config_section=config_section,
        log_json=log_json,
        script_path=Path(__file__),
    )
    return _run_sources_list(args)


@app.command('sources-add')
def sources_add(
    ctx: typer.Context,
    root: str = typer.Option(..., '--root', help='Pack root path to add.'),
    name: Optional[str] = typer.Option(None, '--name', help='Optional source name.'),
    mode: Optional[str] = typer.Option(None, '--mode', help='Optional source mode.'),
    trust: Optional[str] = typer.Option(None, '--trust', help='Optional trust label.'),
    readonly: Optional[bool] = typer.Option(
        None,
        '--readonly/--writable',
        help='Mark source as read-only.',
    ),
    notes: Optional[str] = typer.Option(None, '--notes', help='Optional notes.'),
    path: Optional[str] = typer.Option(None, '--path', help='Pack sources file path.'),
    config_path: Optional[str] = CONFIG_OPTION,
    config_section: Optional[str] = CONFIG_SECTION_OPTION,
    log_json: bool = LOG_JSON_OPTION,
) -> int:
    args = SimpleNamespace(
        root=root,
        name=name,
        mode=mode,
        trust=trust,
        readonly=readonly,
        notes=notes,
        path=path,
    )
    apply_cli_options(
        ctx,
        args,
        config_path=config_path,
        config_section=config_section,
        log_json=log_json,
        script_path=Path(__file__),
    )
    return _run_sources_add(args)


@app.command('audit')
def audit(
    ctx: typer.Context,
    path: Optional[str] = typer.Option(None, '--path', help='Audit JSONL path override.'),
    group_by: str = typer.Option(
        'uri',
        '--group-by',
        help='Group by field (uri/source/pack/type).',
    ),
    top: int = typer.Option(20, '--top', help='Max rows to display.'),
    config_path: Optional[str] = CONFIG_OPTION,
    config_section: Optional[str] = CONFIG_SECTION_OPTION,
    log_json: bool = LOG_JSON_OPTION,
) -> int:
    args = SimpleNamespace(path=path, group_by=group_by, top=top)
    apply_cli_options(
        ctx,
        args,
        config_path=config_path,
        config_section=config_section,
        log_json=log_json,
        script_path=Path(__file__),
    )
    return _run_audit(args)


@app.command('health')
def health(
    ctx: typer.Context,
    config_path: Optional[str] = CONFIG_OPTION,
    config_section: Optional[str] = CONFIG_SECTION_OPTION,
    log_json: bool = LOG_JSON_OPTION,
) -> int:
    args = SimpleNamespace()
    apply_cli_options(
        ctx,
        args,
        config_path=config_path,
        config_section=config_section,
        log_json=log_json,
        script_path=Path(__file__),
    )
    return _run_health()


# ============================================================================
# Helpers
# ============================================================================


def _resolve_path(root: Path, value: str) -> Path:
    candidate = Path(value)
    if candidate.is_absolute():
        return candidate
    return (root / candidate).resolve()


def _load_manifest(pack_dir: Path) -> dict:
    toml_path = pack_dir / MANIFEST_TOML
    if toml_path.exists():
        return load_toml_file(str(toml_path))
    json_path = pack_dir / MANIFEST_JSON
    if json_path.exists():
        return load_json_file(str(json_path))
    raise FileNotFoundError(f'manifest not found in {pack_dir}')


def _toml_quote(value: str) -> str:
    return json.dumps(value, ensure_ascii=True)


def _toml_value(value: object) -> str:
    if isinstance(value, bool):
        return 'true' if value else 'false'
    if isinstance(value, (int, float)):
        return str(value)
    if isinstance(value, list):
        return '[' + ', '.join(_toml_value(item) for item in value) + ']'
    return _toml_quote(str(value))


def _toml_list(values: Iterable[str]) -> str:
    return '[' + ', '.join(_toml_quote(item) for item in values) + ']'


def _render_manifest_toml(payload: dict) -> str:
    types = list(payload.get('types') or [])
    owners = list(payload.get('owners') or [])
    tags = list(payload.get('tags') or [])
    lines = [
        'schema_version = {0}'.format(payload.get('schema_version', 1)),
        'name = {0}'.format(_toml_quote(str(payload.get('name', '')))),
        'org = {0}'.format(_toml_quote(str(payload.get('org', '')))),
        'version = {0}'.format(_toml_quote(str(payload.get('version', '')))),
        'root = {0}'.format(_toml_quote(str(payload.get('root', '.')))),
        'description = {0}'.format(_toml_quote(str(payload.get('description', '')))),
    ]
    scripts_root = payload.get('scripts_root')
    if scripts_root:
        lines.append('scripts_root = {0}'.format(_toml_quote(str(scripts_root))))
    if owners:
        lines.append('owners = {0}'.format(_toml_list(owners)))
    if tags:
        lines.append('tags = {0}'.format(_toml_list(tags)))
    registry = payload.get('registry')
    if registry:
        lines.append('registry = {0}'.format(_toml_quote(str(registry))))
    lines.append('')
    lines.append('types = [')
    for item in types:
        lines.append('  {0},'.format(_toml_quote(str(item))))
    lines.append(']')
    return '\n'.join(lines) + '\n'


def _render_metadata_toml(payload: dict) -> str:
    lines = ['schema_version = {0}'.format(payload.get('schema_version', METADATA_SCHEMA_VERSION))]
    resources = payload.get('resources') or payload.get('overrides') or {}
    for uri in sorted(resources):
        override = resources.get(uri)
        if not isinstance(override, dict):
            continue
        lines.append('')
        lines.append('[resources.{0}]'.format(_toml_quote(uri)))
        for key in ('owner', 'tags', 'add_tags', 'deprecated'):
            if key in override:
                lines.append('{0} = {1}'.format(key, _toml_value(override[key])))
    return '\n'.join(lines) + '\n'


def _render_pack_sources_toml(payload: dict) -> str:
    lines = [
        'schema_version = {0}'.format(
            payload.get('schema_version', PACK_SOURCES_SCHEMA_VERSION)
        ),
    ]
    roots = payload.get('roots') or []
    if roots:
        lines.append('roots = {0}'.format(_toml_list(roots)))
    sources = payload.get('sources') or []
    sorted_sources = sorted(
        (item for item in sources if isinstance(item, dict) and item.get('root')),
        key=lambda item: str(item.get('root')),
    )
    for source in sorted_sources:
        lines.append('')
        lines.append('[[sources]]')
        lines.append('root = {0}'.format(_toml_quote(str(source.get('root')))))
        for key in ('name', 'mode', 'trust', 'readonly', 'notes'):
            if key in source:
                lines.append('{0} = {1}'.format(key, _toml_value(source[key])))
    return '\n'.join(lines) + '\n'


def _load_payload(path: Path) -> Optional[dict]:
    try:
        if path.suffix == '.toml':
            payload = load_toml_file(str(path))
        else:
            payload = load_json_file(str(path))
    except (OSError, TypeError, ValueError) as exc:
        emit_line(f'ERROR: Failed to load {path}: {exc}')
        return None
    if not isinstance(payload, dict):
        emit_line(f'ERROR: Payload must be a mapping: {path}')
        return None
    return payload


def _write_payload(path: Path, payload: dict, *, kind: str) -> None:
    if path.suffix == '.json':
        text = json.dumps(payload, indent=2, sort_keys=True) + '\n'
    elif kind == 'manifest':
        text = _render_manifest_toml(payload)
    elif kind == 'metadata':
        text = _render_metadata_toml(payload)
    elif kind == 'pack_sources':
        text = _render_pack_sources_toml(payload)
    else:
        raise ValueError('unknown payload kind')
    write_text(path, text, encoding='utf-8', newline='\n', ensure_parent=True)


def _resolve_pack_sources_path(root: Path, value: Optional[str]) -> Path:
    if value:
        return _resolve_path(root, value)
    return (root / PACK_SOURCES_DEFAULT).resolve()


def _apply_version_to_filename(filename: str, version: str) -> str:
    if not version or version == 'v1':
        return filename
    if '@' in filename:
        raise ValueError('filename already contains a version suffix')
    stem, ext = os.path.splitext(filename)
    if ext:
        return f'{stem}@{version}{ext}'
    return f'{filename}@{version}'


def _resolve_stub(resource_type: str, content: Optional[str]) -> str:
    if content is not None:
        return content
    if resource_type == SQL_RESOURCE_TYPE:
        return '-- TODO\n'
    if resource_type == DDB_RESOURCE_TYPE:
        return '// TODO\n'
    return ''


def _build_relpath(args: SimpleNamespace, scripts_root: str) -> str:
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


def _run_add(args: SimpleNamespace) -> int:
    root = repo_root()
    packs_root = _resolve_path(root, args.packs_root)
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


def _run_init_pack(args: SimpleNamespace) -> int:
    root = repo_root()
    packs_root = _resolve_path(root, args.packs_root)
    pack_dir = packs_root / args.name
    if pack_dir.exists() and not args.overwrite:
        emit_line(f'Pack already exists: {pack_dir}')
        return 1
    pack_dir.mkdir(parents=True, exist_ok=True)
    scripts_root = args.scripts_root.strip() or 'scripts'
    (pack_dir / scripts_root).mkdir(parents=True, exist_ok=True)

    types = args.types or [SQL_RESOURCE_TYPE, DDB_RESOURCE_TYPE, 'data', 'schema', 'template']
    registry_path = _resolve_path(root, args.registry)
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
        metadata_path = pack_dir / METADATA_TOML
        if metadata_path.exists() and not args.overwrite:
            emit_line(f'Metadata already exists: {metadata_path}')
        else:
            metadata_payload = {'schema_version': METADATA_SCHEMA_VERSION, 'resources': {}}
            _write_payload(metadata_path, metadata_payload, kind='metadata')
            emit_line(f'Wrote metadata: {metadata_path}')
    return 0


def _run_metadata(args: SimpleNamespace) -> int:
    root = repo_root()
    packs_root = _resolve_path(root, args.packs_root)
    if args.path:
        metadata_path = _resolve_path(root, args.path)
    else:
        pack_dir = packs_root / args.pack
        if not pack_dir.exists():
            emit_line(f'Pack not found: {pack_dir}')
            return 1
        metadata_path = pack_dir / METADATA_TOML
        fallback_json = pack_dir / METADATA_JSON
        if not metadata_path.exists() and fallback_json.exists():
            metadata_path = fallback_json
    payload = None
    if metadata_path.exists():
        payload = _load_payload(metadata_path)
        if payload is None:
            return 1
    if payload is None:
        payload = {'schema_version': METADATA_SCHEMA_VERSION, 'resources': {}}
    target_key = 'resources' if 'resources' in payload or 'overrides' not in payload else 'overrides'
    overrides = payload.get(target_key)
    if overrides is None:
        overrides = {}
    if not isinstance(overrides, dict):
        emit_line(f'ERROR: metadata.{target_key} must be a mapping')
        return 1
    override = overrides.get(args.uri)
    if override is None or not isinstance(override, dict):
        override = {}

    changed = False
    if args.owner is not None:
        owner = args.owner.strip()
        if not owner:
            emit_line('ERROR: owner must be a non-empty string.')
            return 1
        override['owner'] = owner
        changed = True
    if args.tags is not None:
        override['tags'] = [item.strip() for item in args.tags if item and item.strip()]
        changed = True
    if args.add_tags is not None:
        override['add_tags'] = [item.strip() for item in args.add_tags if item and item.strip()]
        changed = True
    if args.deprecated is not None:
        override['deprecated'] = args.deprecated
        changed = True

    if not changed:
        emit_line('ERROR: No metadata fields supplied.')
        return 1

    overrides[args.uri] = override
    payload[target_key] = overrides
    payload['schema_version'] = payload.get('schema_version') or METADATA_SCHEMA_VERSION
    _write_payload(metadata_path, payload, kind='metadata')
    emit_line(f'Wrote metadata: {metadata_path}')
    return 0


def _run_sources_list(args: SimpleNamespace) -> int:
    root = repo_root()
    path = _resolve_pack_sources_path(root, args.path)
    if not path.exists():
        emit_line(f'Pack sources file not found: {path}')
        return 1
    payload = _load_payload(path)
    if payload is None:
        return 1
    roots = payload.get('roots') or []
    sources = payload.get('sources') or []
    emit_line(f'Pack sources: {path}')
    emit_line('Roots:')
    if roots:
        for item in roots:
            emit_line(f'- {item}')
    else:
        emit_line('- (none)')
    emit_line('Sources:')
    if sources:
        for source in sources:
            if not isinstance(source, dict):
                continue
            root_value = source.get('root')
            if not root_value:
                continue
            label = root_value
            name = source.get('name')
            if name:
                label = f'{label} ({name})'
            emit_line(f'- {label}')
    else:
        emit_line('- (none)')
    return 0


def _run_sources_add(args: SimpleNamespace) -> int:
    root = repo_root()
    path = _resolve_pack_sources_path(root, args.path)
    if path.suffix not in ('.toml', '.json'):
        emit_line('ERROR: Pack sources file must be .toml or .json')
        return 1
    root_value = args.root.strip()
    if not root_value:
        emit_line('ERROR: root must be a non-empty string.')
        return 1
    payload = None
    if path.exists():
        payload = _load_payload(path)
        if payload is None:
            return 1
    if payload is None:
        payload = {
            'schema_version': PACK_SOURCES_SCHEMA_VERSION,
            'roots': [],
            'sources': [],
        }
    roots = payload.get('roots') or []
    sources = payload.get('sources') or []
    if any(item == root_value for item in roots):
        emit_line('Pack root already listed in roots.')
        return 0
    if any(isinstance(item, dict) and item.get('root') == root_value for item in sources):
        emit_line('Pack root already listed in sources.')
        return 0

    entry = {'root': root_value}
    if args.name:
        entry['name'] = args.name
    if args.mode:
        entry['mode'] = args.mode
    if args.trust:
        entry['trust'] = args.trust
    if args.readonly is not None:
        entry['readonly'] = args.readonly
    if args.notes:
        entry['notes'] = args.notes

    sources.append(entry)
    payload['schema_version'] = payload.get('schema_version') or PACK_SOURCES_SCHEMA_VERSION
    payload['roots'] = roots
    payload['sources'] = sources
    _write_payload(path, payload, kind='pack_sources')
    emit_line(f'Wrote pack sources: {path}')
    return 0


def _run_audit(args: SimpleNamespace) -> int:
    root = repo_root()
    path_value = args.path or os.getenv('DI_EFFECT_RESOURCE_AUDIT_PATH')
    if not path_value:
        emit_line('ERROR: audit path not provided and DI_EFFECT_RESOURCE_AUDIT_PATH not set.')
        return 1
    path = _resolve_path(root, path_value)
    if not path.exists():
        emit_line(f'ERROR: audit file not found: {path}')
        return 1
    group_by = args.group_by.lower().strip()
    if group_by not in {'uri', 'source', 'pack', 'type'}:
        emit_line('ERROR: group-by must be uri, source, pack, or type.')
        return 1
    counter: Counter = Counter()
    total = 0
    invalid = 0
    with open(path, 'r', encoding='utf-8') as handle:
        for line in handle:
            line = line.strip()
            if not line:
                continue
            total += 1
            try:
                payload = json.loads(line)
            except json.JSONDecodeError:
                invalid += 1
                continue
            key = payload.get(group_by)
            if key is None:
                continue
            counter[str(key)] += 1
    emit_line(f'Audit file: {path}')
    emit_line(f'Total records: {total}')
    if invalid:
        emit_line(f'Invalid records: {invalid}')
    emit_line(f'Top {args.top} by {group_by}:')
    for key, count in counter.most_common(args.top):
        emit_line(f'- {key}: {count}')
    return 0


def _run_health() -> int:
    commands: Tuple[Tuple[str, List[str]], ...] = (
        (
            'registry',
            [sys.executable, 'scripts/generate/generate_resource_registry.py', '--check'],
        ),
        ('schema', [sys.executable, 'scripts/checks/check_resource_schema.py']),
        ('uris', [sys.executable, 'scripts/checks/check_resource_uris.py']),
    )
    for label, command in commands:
        emit_line(f'Running {label} check...')
        result = subprocess.run(command, check=False)
        if result.returncode != 0:
            emit_line(f'FAILED: {label} check')
            return result.returncode
    emit_line('Resource health check passed.')
    return 0


# ============================================================================
# Main
# ============================================================================


def main() -> int:
    return run_app(app)


if __name__ == '__main__':
    raise SystemExit(main())
