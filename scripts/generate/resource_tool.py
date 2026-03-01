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

SCRIPT_ROOT = bootstrap_script(Path(__file__))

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
ADD_FILENAME_OPTION = typer.Option(
    None,
    '--filename',
    help='Explicit filename for non-sql/ddb resource types.',
)
ADD_CONTENT_OPTION = typer.Option(
    None,
    '--content',
    help='File content to write (defaults to a minimal stub).',
)
ADD_OVERWRITE_OPTION = typer.Option(False, '--overwrite', help='Overwrite existing file.')
ADD_NO_LOCK_OPTION = typer.Option(False, '--no-lock', help='Skip registry/lock refresh.')

INIT_NAME_OPTION = typer.Option(..., '--name', help='Pack name (directory name).')
INIT_ORG_OPTION = typer.Option('di-effect', '--org', help='Organization segment.')
INIT_VERSION_OPTION = typer.Option('0.1.0', '--version', help='Pack version.')
INIT_DESCRIPTION_OPTION = typer.Option('Resource pack.', '--description', help='Pack description.')
INIT_SCRIPTS_ROOT_OPTION = typer.Option('scripts', '--scripts-root', help='Scripts root directory.')
INIT_TYPES_OPTION = typer.Option(None, '--type', help='Resource type (repeat for multiple).')
INIT_OWNERS_OPTION = typer.Option(None, '--owner', help='Owner value (repeat for multiple).')
INIT_TAGS_OPTION = typer.Option(None, '--tag', help='Tag value (repeat for multiple).')
INIT_REGISTRY_OPTION = typer.Option(
    str(registry_tool.DEFAULT_REGISTRY_PATH),
    '--registry',
    help='Registry path to embed in manifest.',
)
INIT_WITH_METADATA_OPTION = typer.Option(
    True,
    '--with-metadata/--no-metadata',
    help='Create metadata stub.',
)
INIT_OVERWRITE_OPTION = typer.Option(False, '--overwrite', help='Overwrite existing pack files.')

METADATA_URI_OPTION = typer.Option(..., '--uri', help='Resource URI to override.')
METADATA_PACK_OPTION = typer.Option('examples', '--pack', help='Target pack name.')
METADATA_PATH_OPTION = typer.Option(None, '--path', help='Metadata file override path.')
METADATA_OWNER_OPTION = typer.Option(None, '--owner', help='Owner override.')
METADATA_TAGS_OPTION = typer.Option(None, '--tag', help='Replace tags (repeat for multiple).')
METADATA_ADD_TAGS_OPTION = typer.Option(
    None, '--add-tag', help='Append tags (repeat for multiple).'
)
METADATA_DEPRECATED_OPTION = typer.Option(
    None,
    '--deprecated/--no-deprecated',
    help='Set deprecated flag.',
)

SOURCES_PATH_OPTION = typer.Option(None, '--path', help='Pack sources file path.')
SOURCES_ROOT_OPTION = typer.Option(..., '--root', help='Pack root path to add.')
SOURCES_NAME_OPTION = typer.Option(None, '--name', help='Optional source name.')
SOURCES_MODE_OPTION = typer.Option(None, '--mode', help='Optional source mode.')
SOURCES_TRUST_OPTION = typer.Option(None, '--trust', help='Optional trust label.')
SOURCES_READONLY_OPTION = typer.Option(
    None,
    '--readonly/--writable',
    help='Mark source as read-only.',
)
SOURCES_NOTES_OPTION = typer.Option(None, '--notes', help='Optional notes.')

AUDIT_PATH_OPTION = typer.Option(None, '--path', help='Audit JSONL path override.')
AUDIT_GROUP_BY_OPTION = typer.Option(
    'uri',
    '--group-by',
    help='Group by field (uri/source/pack/type).',
)
AUDIT_TOP_OPTION = typer.Option(20, '--top', help='Max rows to display.')


@app.command()
def lock(
    ctx: typer.Context,
    packs_root: str = PACKS_ROOT_OPTION,
    registry: str = REGISTRY_OPTION,
    lock_path: str = LOCK_OPTION,
    release: str = RELEASE_OPTION,
    config_path: Optional[str] = CONFIG_OPTION,
    config_section: Optional[str] = CONFIG_SECTION_OPTION,
    log_json: bool = LOG_JSON_OPTION,
) -> int:
    """Generate a resource lock file from packs.

    Args:
        ctx (typer.Context): Typer context.
        packs_root (str): Root directory containing resource packs.
        registry (str): Output registry JSON path.
        lock_path (str): Output lock JSON path.
        release (str): Release label for the lock payload.
        config_path (Optional[str]): Optional config path override.
        config_section (Optional[str]): Optional config section override.
        log_json (bool): Whether to emit JSON logs.

    Returns:
        int: Exit code.
    """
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
    packs_root: str = PACKS_ROOT_OPTION,
    registry: str = REGISTRY_OPTION,
    lock_path: str = LOCK_OPTION,
    release: str = RELEASE_OPTION,
    config_path: Optional[str] = CONFIG_OPTION,
    config_section: Optional[str] = CONFIG_SECTION_OPTION,
    log_json: bool = LOG_JSON_OPTION,
) -> int:
    """Validate registry and lock inputs for resource packs.

    Args:
        ctx (typer.Context): Typer context.
        packs_root (str): Root directory containing resource packs.
        registry (str): Output registry JSON path.
        lock_path (str): Output lock JSON path.
        release (str): Release label for the lock payload.
        config_path (Optional[str]): Optional config path override.
        config_section (Optional[str]): Optional config section override.
        log_json (bool): Whether to emit JSON logs.

    Returns:
        int: Exit code.
    """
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
    """Add a resource file to a pack and refresh registry/lock state.

    Args:
        ctx (typer.Context): Typer context.
        name (str): Resource base name without extension.
        resource_type (str): Resource type identifier (sql/ddb/other).
        pack (str): Target pack name.
        scope (str): Scope segment for the resource path.
        domain (List[str]): Domain path segments.
        dialect (Optional[str]): SQL dialect segment.
        version (str): Resource version suffix.
        filename (Optional[str]): Explicit filename for non-sql/ddb resources.
        content (Optional[str]): File content override for the new resource.
        overwrite (bool): Whether to overwrite an existing resource file.
        no_lock (bool): Whether to skip registry/lock refresh.
        packs_root (str): Root directory containing resource packs.
        registry (str): Output registry JSON path.
        lock_path (str): Output lock JSON path.
        release (str): Release label for the lock payload.
        config_path (Optional[str]): Optional config path override.
        config_section (Optional[str]): Optional config section override.
        log_json (bool): Whether to emit JSON logs.

    Returns:
        int: Exit code.
    """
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
def init_pack(  # noqa: PLR0913 - CLI options surface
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
    """Scaffold a new resource pack with manifest and metadata stubs.

    Args:
        ctx (typer.Context): Typer context.
        name (str): Pack name (directory name).
        org (str): Organization identifier.
        version (str): Pack version string.
        description (str): Pack description text.
        scripts_root (str): Scripts root directory inside the pack.
        types (Optional[List[str]]): Resource type list override.
        owners (Optional[List[str]]): Owner values to record.
        tags (Optional[List[str]]): Tag values to record.
        registry (str): Registry path to embed in the manifest.
        packs_root (str): Root directory containing resource packs.
        with_metadata (bool): Whether to create a metadata stub.
        overwrite (bool): Whether to overwrite existing pack files.
        config_path (Optional[str]): Optional config path override.
        config_section (Optional[str]): Optional config section override.
        log_json (bool): Whether to emit JSON logs.

    Returns:
        int: Exit code.
    """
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
def metadata(  # noqa: PLR0913 - CLI options surface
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
    """Update metadata overrides for a resource URI.

    Args:
        ctx (typer.Context): Typer context.
        uri (str): Resource URI to override.
        pack (str): Target pack name.
        path (Optional[str]): Metadata file override path.
        owner (Optional[str]): Owner override value.
        tags (Optional[List[str]]): Replacement tag list.
        add_tags (Optional[List[str]]): Tags to append.
        deprecated (Optional[bool]): Deprecated flag override.
        packs_root (str): Root directory containing resource packs.
        config_path (Optional[str]): Optional config path override.
        config_section (Optional[str]): Optional config section override.
        log_json (bool): Whether to emit JSON logs.

    Returns:
        int: Exit code.
    """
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
    path: Optional[str] = SOURCES_PATH_OPTION,
    config_path: Optional[str] = CONFIG_OPTION,
    config_section: Optional[str] = CONFIG_SECTION_OPTION,
    log_json: bool = LOG_JSON_OPTION,
) -> int:
    """List configured pack sources.

    Args:
        ctx (typer.Context): Typer context.
        path (Optional[str]): Pack sources file override path.
        config_path (Optional[str]): Optional config path override.
        config_section (Optional[str]): Optional config section override.
        log_json (bool): Whether to emit JSON logs.

    Returns:
        int: Exit code.
    """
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
def sources_add(  # noqa: PLR0913 - CLI options surface
    ctx: typer.Context,
    root: str = SOURCES_ROOT_OPTION,
    name: Optional[str] = SOURCES_NAME_OPTION,
    mode: Optional[str] = SOURCES_MODE_OPTION,
    trust: Optional[str] = SOURCES_TRUST_OPTION,
    readonly: Optional[bool] = SOURCES_READONLY_OPTION,
    notes: Optional[str] = SOURCES_NOTES_OPTION,
    path: Optional[str] = SOURCES_PATH_OPTION,
    config_path: Optional[str] = CONFIG_OPTION,
    config_section: Optional[str] = CONFIG_SECTION_OPTION,
    log_json: bool = LOG_JSON_OPTION,
) -> int:
    """Add a pack source entry to the sources file.

    Args:
        ctx (typer.Context): Typer context.
        root (str): Pack root path to add.
        name (Optional[str]): Optional source name.
        mode (Optional[str]): Optional source mode.
        trust (Optional[str]): Optional trust label.
        readonly (Optional[bool]): Whether the source is read-only.
        notes (Optional[str]): Optional notes.
        path (Optional[str]): Pack sources file override path.
        config_path (Optional[str]): Optional config path override.
        config_section (Optional[str]): Optional config section override.
        log_json (bool): Whether to emit JSON logs.

    Returns:
        int: Exit code.
    """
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
    path: Optional[str] = AUDIT_PATH_OPTION,
    group_by: str = AUDIT_GROUP_BY_OPTION,
    top: int = AUDIT_TOP_OPTION,
    config_path: Optional[str] = CONFIG_OPTION,
    config_section: Optional[str] = CONFIG_SECTION_OPTION,
    log_json: bool = LOG_JSON_OPTION,
) -> int:
    """Summarize a resource audit JSONL file.

    Args:
        ctx (typer.Context): Typer context.
        path (Optional[str]): Audit JSONL path override.
        group_by (str): Field to group by (uri/source/pack/type).
        top (int): Max rows to display.
        config_path (Optional[str]): Optional config path override.
        config_section (Optional[str]): Optional config section override.
        log_json (bool): Whether to emit JSON logs.

    Returns:
        int: Exit code.
    """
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
    """Run resource pack health checks.

    Args:
        ctx (typer.Context): Typer context.
        config_path (Optional[str]): Optional config path override.
        config_section (Optional[str]): Optional config section override.
        log_json (bool): Whether to emit JSON logs.

    Returns:
        int: Exit code.
    """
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
    """Resolve a path value relative to the repo root.

    Args:
        root (Path): Base path to resolve against.
        value (str): Path value to resolve.

    Returns:
        Path: Absolute path for the value.
    """
    candidate = Path(value)
    if candidate.is_absolute():
        return candidate
    return (root / candidate).resolve()


def _load_manifest(pack_dir: Path) -> dict:
    """Load a pack manifest from TOML or JSON.

    Args:
        pack_dir (Path): Pack directory to inspect.

    Returns:
        dict: Manifest payload.

    Raises:
        FileNotFoundError: When no manifest file is found.
    """
    toml_path = pack_dir / MANIFEST_TOML
    if toml_path.exists():
        return load_toml_file(str(toml_path))
    json_path = pack_dir / MANIFEST_JSON
    if json_path.exists():
        return load_json_file(str(json_path))
    raise FileNotFoundError(f'manifest not found in {pack_dir}')


def _toml_quote(value: str) -> str:
    """Quote a TOML string using JSON escaping.

    Args:
        value (str): String to quote.

    Returns:
        str: Quoted TOML string literal.
    """
    return json.dumps(value, ensure_ascii=True)


def _toml_value(value: object) -> str:
    """Render a Python value as a TOML literal.

    Args:
        value (object): Value to render.

    Returns:
        str: TOML literal string.
    """
    if isinstance(value, bool):
        return 'true' if value else 'false'
    if isinstance(value, (int, float)):
        return str(value)
    if isinstance(value, list):
        return '[' + ', '.join(_toml_value(item) for item in value) + ']'
    return _toml_quote(str(value))


def _toml_list(values: Iterable[str]) -> str:
    """Render a list of strings as a TOML list.

    Args:
        values (Iterable[str]): Values to render.

    Returns:
        str: TOML list literal string.
    """
    return '[' + ', '.join(_toml_quote(item) for item in values) + ']'


def _render_manifest_toml(payload: dict) -> str:
    """Render manifest payload to TOML text.

    Args:
        payload (dict): Manifest payload.

    Returns:
        str: TOML document text.
    """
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
    """Render metadata payload to TOML text.

    Args:
        payload (dict): Metadata payload.

    Returns:
        str: TOML document text.
    """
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
    """Render pack sources payload to TOML text.

    Args:
        payload (dict): Pack sources payload.

    Returns:
        str: TOML document text.
    """
    lines = [
        'schema_version = {0}'.format(payload.get('schema_version', PACK_SOURCES_SCHEMA_VERSION)),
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
    """Load a TOML or JSON payload from disk.

    Args:
        path (Path): Payload file path.

    Returns:
        Optional[dict]: Parsed payload or None on errors.
    """
    loader = load_toml_file if path.suffix == '.toml' else load_json_file
    try:
        payload = loader(str(path))
    except (OSError, TypeError, ValueError) as exc:
        emit_line(f'ERROR: Failed to load {path}: {exc}')
        return None
    if not isinstance(payload, dict):
        emit_line(f'ERROR: Payload must be a mapping: {path}')
        return None
    return payload


def _write_payload(path: Path, payload: dict, *, kind: str) -> None:
    """Write a payload to disk in TOML or JSON form.

    Args:
        path (Path): Output file path.
        payload (dict): Payload data to serialize.
        kind (str): Payload kind (manifest/metadata/pack_sources).

    Raises:
        ValueError: When kind is not a supported payload type.
    """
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
    """Resolve the pack sources file path.

    Args:
        root (Path): Repo root.
        value (Optional[str]): Optional override path.

    Returns:
        Path: Resolved pack sources path.
    """
    if value:
        return _resolve_path(root, value)
    return (root / PACK_SOURCES_DEFAULT).resolve()


def _apply_version_to_filename(filename: str, version: str) -> str:
    """Apply a version suffix to a resource filename.

    Args:
        filename (str): Base filename.
        version (str): Version suffix (v1, v2, ...).

    Returns:
        str: Versioned filename.

    Raises:
        ValueError: When the filename already has a version suffix.
    """
    if not version or version == 'v1':
        return filename
    if '@' in filename:
        raise ValueError('filename already contains a version suffix')
    stem, ext = os.path.splitext(filename)
    if ext:
        return f'{stem}@{version}{ext}'
    return f'{filename}@{version}'


def _resolve_stub(resource_type: str, content: Optional[str]) -> str:
    """Return the default stub content for a resource type.

    Args:
        resource_type (str): Resource type identifier.
        content (Optional[str]): Optional explicit content override.

    Returns:
        str: Stub content.
    """
    if content is not None:
        return content
    if resource_type == SQL_RESOURCE_TYPE:
        return '-- TODO\n'
    if resource_type == DDB_RESOURCE_TYPE:
        return '// TODO\n'
    return ''


def _build_relpath(args: SimpleNamespace, scripts_root: str) -> str:
    """Build the resource path relative to the pack root.

    Args:
        args (SimpleNamespace): Parsed CLI args for add.
        scripts_root (str): Scripts root path from the manifest.

    Returns:
        str: Relative resource path.

    Raises:
        ValueError: When required fields are missing or invalid.
    """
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
    """Execute the resource add workflow.

    Args:
        args (SimpleNamespace): Parsed CLI args.

    Returns:
        int: Exit code.
    """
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
    """Execute the pack initialization workflow.

    Args:
        args (SimpleNamespace): Parsed CLI args.

    Returns:
        int: Exit code.
    """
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


def _resolve_metadata_path(root: Path, packs_root: Path, args: SimpleNamespace) -> Optional[Path]:
    """Resolve the metadata file path for a pack.

    Args:
        root (Path): Repo root.
        packs_root (Path): Packs root directory.
        args (SimpleNamespace): Parsed CLI args.

    Returns:
        Optional[Path]: Resolved metadata path or None on errors.
    """
    if args.path:
        return _resolve_path(root, args.path)
    pack_dir = packs_root / args.pack
    if not pack_dir.exists():
        emit_line(f'Pack not found: {pack_dir}')
        return None
    metadata_path = pack_dir / METADATA_TOML
    fallback_json = pack_dir / METADATA_JSON
    if not metadata_path.exists() and fallback_json.exists():
        return fallback_json
    return metadata_path


def _load_or_init_metadata(metadata_path: Path) -> Optional[dict]:
    """Load metadata payload or return an empty one.

    Args:
        metadata_path (Path): Metadata file path.

    Returns:
        Optional[dict]: Metadata payload or None on load failure.
    """
    if metadata_path.exists():
        payload = _load_payload(metadata_path)
        if payload is None:
            return None
        return payload
    return {'schema_version': METADATA_SCHEMA_VERSION, 'resources': {}}


def _resolve_metadata_overrides(payload: dict) -> Optional[Tuple[str, dict]]:
    """Resolve the overrides map within metadata payload.

    Args:
        payload (dict): Metadata payload.

    Returns:
        Optional[Tuple[str, dict]]: Override key and mapping, or None on error.
    """
    target_key = (
        'resources' if 'resources' in payload or 'overrides' not in payload else 'overrides'
    )
    overrides = payload.get(target_key)
    if overrides is None:
        overrides = {}
    if not isinstance(overrides, dict):
        emit_line(f'ERROR: metadata.{target_key} must be a mapping')
        return None
    return target_key, overrides


def _apply_metadata_updates(override: dict, args: SimpleNamespace) -> Optional[str]:
    """Apply CLI overrides to a metadata entry.

    Args:
        override (dict): Metadata override mapping to mutate.
        args (SimpleNamespace): Parsed CLI args.

    Returns:
        Optional[str]: Error message on invalid input, otherwise None.
    """
    changed = False
    if args.owner is not None:
        owner = args.owner.strip()
        if not owner:
            return 'ERROR: owner must be a non-empty string.'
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
        return 'ERROR: No metadata fields supplied.'
    return None


def _run_metadata(args: SimpleNamespace) -> int:
    """Execute the metadata update workflow.

    Args:
        args (SimpleNamespace): Parsed CLI args.

    Returns:
        int: Exit code.
    """
    root = repo_root()
    packs_root = _resolve_path(root, args.packs_root)
    metadata_path = _resolve_metadata_path(root, packs_root, args)
    if metadata_path is None:
        return 1
    payload = _load_or_init_metadata(metadata_path)
    if payload is None:
        return 1
    overrides_result = _resolve_metadata_overrides(payload)
    if overrides_result is None:
        return 1
    target_key, overrides = overrides_result
    override = overrides.get(args.uri)
    if override is None or not isinstance(override, dict):
        override = {}
    error = _apply_metadata_updates(override, args)
    if error:
        emit_line(error)
        return 1
    overrides[args.uri] = override
    payload[target_key] = overrides
    payload['schema_version'] = payload.get('schema_version') or METADATA_SCHEMA_VERSION
    _write_payload(metadata_path, payload, kind='metadata')
    emit_line(f'Wrote metadata: {metadata_path}')
    return 0


def _run_sources_list(args: SimpleNamespace) -> int:
    """Execute the pack sources list workflow.

    Args:
        args (SimpleNamespace): Parsed CLI args.

    Returns:
        int: Exit code.
    """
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


def _load_or_init_pack_sources(path: Path) -> Optional[dict]:
    """Load pack sources payload or return an empty one.

    Args:
        path (Path): Pack sources file path.

    Returns:
        Optional[dict]: Pack sources payload or None on load failure.
    """
    if path.exists():
        payload = _load_payload(path)
        if payload is None:
            return None
        return payload
    return {
        'schema_version': PACK_SOURCES_SCHEMA_VERSION,
        'roots': [],
        'sources': [],
    }


def _pack_sources_contains_root(
    roots: Iterable[object], sources: Iterable[object], value: str
) -> str:
    """Check whether a root value is already listed.

    Args:
        roots (Iterable[object]): Roots list.
        sources (Iterable[object]): Sources list.
        value (str): Root value to check.

    Returns:
        str: Section name containing the root, or empty string.
    """
    if any(item == value for item in roots):
        return 'roots'
    if any(isinstance(item, dict) and item.get('root') == value for item in sources):
        return 'sources'
    return ''


def _build_pack_source_entry(args: SimpleNamespace, root_value: str) -> dict:
    """Build a pack sources entry from CLI args.

    Args:
        args (SimpleNamespace): Parsed CLI args.
        root_value (str): Root path value.

    Returns:
        dict: Pack sources entry payload.
    """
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
    return entry


def _run_sources_add(args: SimpleNamespace) -> int:
    """Execute the pack sources add workflow.

    Args:
        args (SimpleNamespace): Parsed CLI args.

    Returns:
        int: Exit code.
    """
    root = repo_root()
    path = _resolve_pack_sources_path(root, args.path)
    if path.suffix not in ('.toml', '.json'):
        emit_line('ERROR: Pack sources file must be .toml or .json')
        return 1
    root_value = args.root.strip()
    if not root_value:
        emit_line('ERROR: root must be a non-empty string.')
        return 1
    payload = _load_or_init_pack_sources(path)
    if payload is None:
        return 1
    roots = payload.get('roots') or []
    sources = payload.get('sources') or []
    existing = _pack_sources_contains_root(roots, sources, root_value)
    if existing:
        emit_line(f'Pack root already listed in {existing}.')
        return 0

    entry = _build_pack_source_entry(args, root_value)

    sources.append(entry)
    payload['schema_version'] = payload.get('schema_version') or PACK_SOURCES_SCHEMA_VERSION
    payload['roots'] = roots
    payload['sources'] = sources
    _write_payload(path, payload, kind='pack_sources')
    emit_line(f'Wrote pack sources: {path}')
    return 0


def _run_audit(args: SimpleNamespace) -> int:
    """Execute the audit summary workflow.

    Args:
        args (SimpleNamespace): Parsed CLI args.

    Returns:
        int: Exit code.
    """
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
        for raw_line in handle:
            line = raw_line.strip()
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
    """Execute resource health checks.

    Returns:
        int: Exit code.
    """
    commands: Tuple[Tuple[str, List[str]], ...] = (
        (
            'registry',
            [sys.executable, 'scripts/generate/generate_resource_registry.py', '--check'],
        ),
        ('schema', [sys.executable, 'scripts/checks/check_resource_schema.py']),
        ('uris', [sys.executable, 'scripts/checks/check_resource_uris.py']),
        (
            'locations',
            [sys.executable, 'scripts/checks/check_resource_script_locations.py'],
        ),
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
    """Run the resource tool CLI.

    Returns:
        int: Exit code.
    """
    return run_app(app)


if __name__ == '__main__':
    raise SystemExit(main())
