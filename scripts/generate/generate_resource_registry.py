"""Generate resource registry and lock data from resource packs."""

# ============================================================================
# Imports
# ============================================================================

import hashlib
import json
import os
from pathlib import Path
from types import SimpleNamespace
from typing import Dict
from typing import Iterable
from typing import List
from typing import Optional
from typing import Tuple

from di_effect_cli.output import emit_line
from di_effect_cli.runtime import run_app
from di_effect_cli.runtime import typer
from di_effect_stdlib.config.loaders.files import load_json_file
from di_effect_stdlib.config.loaders.files import load_toml_file
from di_effect_stdlib.io.text import read_text_optional
from di_effect_stdlib.io.text import write_text
from di_effect_stdlib.logging.formatting import utc_now
from di_effect_stdlib.resources.paths import DDB_EXTENSION
from di_effect_stdlib.resources.paths import DDB_RESOURCE_TYPE
from di_effect_stdlib.resources.paths import DEFAULT_SQL_DIALECT
from di_effect_stdlib.resources.paths import SQL_EXTENSION
from di_effect_stdlib.resources.paths import SQL_RESOURCE_TYPE
from di_effect_stdlib.resources.paths import build_resource_relpath_from_uri
from di_effect_stdlib.resources.resolver import parse_resource_uri
from scripts._shared._bootstrap import bootstrap_script
from scripts._shared._config import CONFIG_OPTION
from scripts._shared._config import CONFIG_SECTION_OPTION
from scripts._shared._config import LOG_JSON_OPTION
from scripts._shared._config import apply_cli_options
from scripts._shared._script_utils import repo_root

# ============================================================================
# Config
# ============================================================================

SCRIPT_ROOT = bootstrap_script(Path(__file__))

DEFAULT_PACKS_ROOT = Path('resources/packs')
DEFAULT_REGISTRY_PATH = Path('resources/registry/resources.json')
DEFAULT_LOCK_PATH = Path('resources/locks/release.lock.json')
DEFAULT_RELEASE = 'local'
DEFAULT_SCHEMA_VERSION = 1
DEFAULT_RESOURCE_VERSION = 'v1'
SQL_MIN_SEGMENTS = 4
DDB_MIN_SEGMENTS = 3
GENERIC_MIN_SEGMENTS = 3
MANIFEST_TOML = 'manifest.toml'
MANIFEST_JSON = 'manifest.json'
METADATA_TOML = 'metadata.toml'
METADATA_JSON = 'metadata.json'

# ============================================================================
# CLI
# ============================================================================

app = typer.Typer(
    help='Generate resource registry and lock files from resource packs.',
    add_completion=False,
)


@app.command()
def run(
    ctx: typer.Context,
    packs_root: str = typer.Option(
        str(DEFAULT_PACKS_ROOT),
        '--packs-root',
        help='Root directory containing resource packs.',
    ),
    registry: str = typer.Option(
        str(DEFAULT_REGISTRY_PATH),
        '--registry',
        help='Output registry JSON path.',
    ),
    lock: str = typer.Option(
        str(DEFAULT_LOCK_PATH),
        '--lock',
        help='Output lock JSON path.',
    ),
    release: str = typer.Option(
        DEFAULT_RELEASE,
        '--release',
        help='Release name for the lock payload.',
    ),
    check: bool = typer.Option(False, '--check', help='Check whether outputs are up to date.'),
    config_path: Optional[str] = CONFIG_OPTION,
    config_section: Optional[str] = CONFIG_SECTION_OPTION,
    log_json: bool = LOG_JSON_OPTION,
) -> int:
    """Generate resource registry and lock files.

    Args:
        ctx (typer.Context): Typer context.
        packs_root (str): Root directory containing resource packs.
        registry (str): Output registry JSON path.
        lock (str): Output lock JSON path.
        release (str): Release name for the lock payload.
        check (bool): Whether to run in check-only mode.
        config_path (Optional[str]): Optional config path override.
        config_section (Optional[str]): Optional config section override.
        log_json (bool): Whether to emit JSON logs.

    Returns:
        int: Exit code.
    """
    args = SimpleNamespace(
        packs_root=packs_root,
        registry=registry,
        lock=lock,
        release=release,
        check=check,
    )
    apply_cli_options(
        ctx,
        args,
        config_path=config_path,
        config_section=config_section,
        log_json=log_json,
        script_path=Path(__file__),
    )
    return _run(args)


# ============================================================================
# Helpers
# ============================================================================


def _resolve_path(root: Path, value: str) -> Path:
    """Resolve a path value relative to the repo root.

    Args:
        root (Path): Repo root.
        value (str): Path value to resolve.

    Returns:
        Path: Absolute resolved path.
    """
    candidate = Path(value)
    if candidate.is_absolute():
        return candidate
    return (root / candidate).resolve()


def _relpath(root: Path, value: Path) -> str:
    """Render a path relative to the repo root when possible.

    Args:
        root (Path): Repo root.
        value (Path): Path to render.

    Returns:
        str: Relative or absolute POSIX path.
    """
    try:
        return value.relative_to(root).as_posix()
    except ValueError:
        return value.as_posix()


def _require_str(value: object, field: str) -> str:
    """Require a non-empty string value.

    Args:
        value (object): Value to validate.
        field (str): Field name for error messages.

    Returns:
        str: Normalized string value.

    Raises:
        TypeError: When the value is missing or not a non-empty string.
    """
    if not isinstance(value, str):
        raise TypeError(f'{field} must be a string')
    normalized = value.strip()
    if not normalized:
        raise TypeError(f'{field} must be non-empty')
    return normalized


def _require_str_list(value: object, field: str, *, optional: bool = False) -> List[str]:
    """Require a list of strings with optional empty allowance.

    Args:
        value (object): Value to validate.
        field (str): Field name for error messages.
        optional (bool): Whether None yields an empty list.

    Returns:
        List[str]: Normalized list of strings.

    Raises:
        TypeError: When the value is not a list of strings.
    """
    if value is None and optional:
        return []
    if not isinstance(value, list) or not all(isinstance(item, str) for item in value):
        raise TypeError(f'{field} must be a list of strings')
    return [item.strip() for item in value if item and item.strip()]


def _load_manifest(pack_dir: Path) -> Tuple[dict, Path]:
    """Load a pack manifest from TOML or JSON.

    Args:
        pack_dir (Path): Pack directory.

    Returns:
        Tuple[dict, Path]: Manifest payload and source path.

    Raises:
        FileNotFoundError: When no manifest file is found.
    """
    toml_path = pack_dir / MANIFEST_TOML
    if toml_path.exists():
        return load_toml_file(str(toml_path)), toml_path
    json_path = pack_dir / MANIFEST_JSON
    if json_path.exists():
        return load_json_file(str(json_path)), json_path
    raise FileNotFoundError(f'manifest not found in {pack_dir}')


def _load_metadata(pack_dir: Path) -> dict:
    """Load pack metadata overrides if present.

    Args:
        pack_dir (Path): Pack directory.

    Returns:
        dict: Metadata payload or empty mapping.
    """
    toml_path = pack_dir / METADATA_TOML
    if toml_path.exists():
        return load_toml_file(str(toml_path))
    json_path = pack_dir / METADATA_JSON
    if json_path.exists():
        return load_json_file(str(json_path))
    return {}


def _normalize_override(payload: object, *, uri: str) -> Tuple[dict, Optional[str]]:
    """Normalize a metadata override payload.

    Args:
        payload (object): Raw override payload.
        uri (str): Resource URI for error context.

    Returns:
        Tuple[dict, Optional[str]]: Normalized override and optional error.
    """
    if payload is None:
        return {}, None
    if not isinstance(payload, dict):
        return {}, f'override for {uri} must be a mapping'
    return dict(payload), None


def _apply_override(entry: dict, override: dict) -> Optional[str]:  # noqa: C901
    """Apply a metadata override to an entry.

    Args:
        entry (dict): Registry entry to mutate.
        override (dict): Override payload.

    Returns:
        Optional[str]: Error message on invalid input, otherwise None.
    """
    if not override:
        return None
    updates: dict = {}
    owner = override.get('owner')
    if owner is not None:
        if not isinstance(owner, str) or not owner.strip():
            return f'override owner must be a non-empty string for {entry["uri"]}'
        updates['owner'] = owner.strip()
    tags_base = None
    tags = override.get('tags')
    if tags is not None:
        if not isinstance(tags, list) or not all(isinstance(item, str) for item in tags):
            return f'override tags must be a list of strings for {entry["uri"]}'
        tags_base = [item.strip() for item in tags if item and item.strip()]
    add_tags = override.get('add_tags')
    if add_tags is not None:
        if not isinstance(add_tags, list) or not all(isinstance(item, str) for item in add_tags):
            return f'override add_tags must be a list of strings for {entry["uri"]}'
        if tags_base is None:
            tags_base = list(entry.get('tags') or [])
        tags_base.extend(item.strip() for item in add_tags if item and item.strip())
    if override.get('deprecated') is True:
        if tags_base is None:
            tags_base = list(entry.get('tags') or [])
        tags_base.append('deprecated')
    if tags_base is not None:
        updates['tags'] = _dedupe_tags(tags_base)
    entry.update(updates)
    return None


def _extract_overrides(metadata: dict) -> Tuple[Dict[str, dict], List[str]]:
    """Extract metadata overrides from a payload.

    Args:
        metadata (dict): Metadata payload.

    Returns:
        Tuple[Dict[str, dict], List[str]]: Overrides mapping and error list.
    """
    if not metadata:
        return {}, []
    errors: List[str] = []
    overrides_payload = None
    for key in ('resources', 'overrides'):
        if key in metadata:
            overrides_payload = metadata.get(key)
            break
    if overrides_payload is None:
        return {}, errors
    if not isinstance(overrides_payload, dict):
        return {}, ['metadata overrides must be a mapping']
    overrides: Dict[str, dict] = {}
    for uri, payload in overrides_payload.items():
        if not isinstance(uri, str) or not uri.strip():
            errors.append('metadata override keys must be non-empty strings')
            continue
        normalized_uri = uri.strip()
        override, error = _normalize_override(payload, uri=normalized_uri)
        if error:
            errors.append(error)
            continue
        overrides[normalized_uri] = override
    return overrides, errors


def _load_pack_specs(packs_root: Path) -> Tuple[List[SimpleNamespace], List[str]]:
    """Load pack specifications from the packs root.

    Args:
        packs_root (Path): Packs root directory.

    Returns:
        Tuple[List[SimpleNamespace], List[str]]: Pack specs and error list.
    """
    specs: List[SimpleNamespace] = []
    errors: List[str] = []
    if not packs_root.exists() or not packs_root.is_dir():
        return specs, [f'packs root not found: {packs_root}']
    for pack_dir in sorted(entry for entry in packs_root.iterdir() if entry.is_dir()):
        try:
            manifest, manifest_path = _load_manifest(pack_dir)
            spec = _parse_manifest(pack_dir, manifest, manifest_path)
            specs.append(spec)
        except (OSError, TypeError, ValueError) as exc:
            errors.append(f'{pack_dir.name}: {exc}')
    return specs, errors


def _parse_manifest(pack_dir: Path, manifest: dict, manifest_path: Path) -> SimpleNamespace:
    """Parse and validate a pack manifest.

    Args:
        pack_dir (Path): Pack directory.
        manifest (dict): Manifest payload.
        manifest_path (Path): Manifest file path.

    Returns:
        SimpleNamespace: Parsed pack specification.

    Raises:
        TypeError: When required manifest fields are invalid.
        ValueError: When manifest constraints are violated.
    """
    if not isinstance(manifest, dict):
        raise TypeError(f'manifest at {manifest_path} must be a mapping')
    name = _require_str(manifest.get('name'), 'manifest.name')
    org = _require_str(manifest.get('org'), 'manifest.org')
    version = _require_str(manifest.get('version'), 'manifest.version')
    root = _require_str(manifest.get('root', '.'), 'manifest.root')
    if root != '.':
        raise ValueError('manifest.root must be "." to align with resolver pack roots')
    scripts_root = _require_str(manifest.get('scripts_root', 'scripts'), 'manifest.scripts_root')
    types = _require_str_list(manifest.get('types'), 'manifest.types')
    owners = _require_str_list(manifest.get('owners'), 'manifest.owners', optional=True)
    tags = _require_str_list(manifest.get('tags'), 'manifest.tags', optional=True)
    registry = manifest.get('registry')
    registry_path = _require_str(registry, 'manifest.registry') if registry is not None else None
    if pack_dir.name != name:
        raise ValueError(f'pack directory "{pack_dir.name}" must match manifest.name "{name}"')
    root_path = pack_dir.resolve()
    return SimpleNamespace(
        name=name,
        org=org,
        version=version,
        root_path=root_path,
        scripts_root=scripts_root,
        types=types,
        owners=owners,
        tags=tags,
        registry=registry_path,
        manifest_path=manifest_path,
    )


def _compute_cid(path: Path) -> str:
    """Compute a content identifier for a file.

    Args:
        path (Path): File path.

    Returns:
        str: CID string.
    """
    digest = hashlib.sha256(path.read_bytes()).hexdigest()
    return f'sha256:{digest}'


def _split_name_version(raw: str) -> Tuple[str, Optional[str]]:
    """Split a name and optional version suffix.

    Args:
        raw (str): Raw name string.

    Returns:
        Tuple[str, Optional[str]]: Name and version, if present.

    Raises:
        ValueError: When the version suffix is malformed.
    """
    if '@' not in raw:
        return raw, None
    name, version = raw.rsplit('@', 1)
    if not name or not version:
        raise ValueError(f'invalid version suffix in "{raw}"')
    return name, version


def _build_uri(
    *,
    org: str,
    pack: str,
    resource_type: str,
    scope: str,
    name: str,
    domain: Iterable[str] = (),
    dialect: Optional[str] = None,
    version: Optional[str] = None,
) -> str:
    """Build a resource URI from segments.

    Args:
        org (str): Organization identifier.
        pack (str): Pack name.
        resource_type (str): Resource type.
        scope (str): Scope segment.
        name (str): Resource name.
        domain (Iterable[str]): Domain segments.
        dialect (Optional[str]): SQL dialect segment.
        version (Optional[str]): Version suffix.

    Returns:
        str: Resource URI.
    """
    segments = [pack, resource_type]
    if resource_type == SQL_RESOURCE_TYPE:
        segments.append(dialect or DEFAULT_SQL_DIALECT)
    segments.append(scope)
    segments.extend(domain)
    segments.append(name)
    suffix = f'@{version}' if version else ''
    return f'res://{org}/' + '/'.join(segments) + suffix


def _dedupe_tags(tags: Iterable[str]) -> List[str]:
    """Remove duplicate tags while preserving order.

    Args:
        tags (Iterable[str]): Tags to deduplicate.

    Returns:
        List[str]: Deduplicated tag list.
    """
    seen = set()
    ordered: List[str] = []
    for tag in tags:
        if tag in seen:
            continue
        seen.add(tag)
        ordered.append(tag)
    return ordered


def _build_tags(
    pack_tags: Iterable[str],
    resource_type: str,
    domain: Iterable[str],
    dialect: Optional[str],
) -> List[str]:
    """Build tags for a resource entry.

    Args:
        pack_tags (Iterable[str]): Base pack tags.
        resource_type (str): Resource type.
        domain (Iterable[str]): Domain segments.
        dialect (Optional[str]): SQL dialect segment.

    Returns:
        List[str]: Tag list.
    """
    tags: List[str] = []
    tags.extend(pack_tags)
    tags.append(resource_type)
    tags.extend(domain)
    if dialect and dialect != DEFAULT_SQL_DIALECT:
        tags.append(dialect)
    return _dedupe_tags(tags)


def _resolve_resource_segments(pack: SimpleNamespace, rel: str) -> List[str]:
    """Resolve resource path segments relative to a pack.

    Args:
        pack (SimpleNamespace): Pack specification.
        rel (str): Relative path within the pack.

    Returns:
        List[str]: Resource path segments.

    Raises:
        ValueError: When the path is not under the scripts root.
    """
    parts = [part for part in rel.split('/') if part]
    if not parts or parts[0] != pack.scripts_root:
        raise ValueError(f'path not under scripts root: {rel}')
    segments = parts[1:]
    if not segments:
        raise ValueError(f'invalid resource path: {rel}')
    return segments


def _parse_sql_segments(rel: str, segments: List[str]) -> Tuple[str, str, List[str], str, str]:
    """Parse SQL resource segments.

    Args:
        rel (str): Relative resource path.
        segments (List[str]): Path segments.

    Returns:
        Tuple[str, str, List[str], str, str]: Dialect, scope, domain, name, version.

    Raises:
        ValueError: When segments are invalid for SQL resources.
    """
    if len(segments) < SQL_MIN_SEGMENTS:
        raise ValueError(f'sql resource path missing dialect/scope/name: {rel}')
    dialect = segments[1]
    scope = segments[2]
    domain = segments[3:-1]
    filename = segments[-1]
    if not filename.lower().endswith(SQL_EXTENSION):
        raise ValueError(f'sql resource must end with {SQL_EXTENSION}: {rel}')
    base = filename[: -len(SQL_EXTENSION)]
    name, version = _split_name_version(base)
    return dialect, scope, domain, name, version or DEFAULT_RESOURCE_VERSION


def _parse_ddb_segments(rel: str, segments: List[str]) -> Tuple[str, List[str], str, str]:
    """Parse DDB resource segments.

    Args:
        rel (str): Relative resource path.
        segments (List[str]): Path segments.

    Returns:
        Tuple[str, List[str], str, str]: Scope, domain, name, version.

    Raises:
        ValueError: When segments are invalid for DDB resources.
    """
    if len(segments) < DDB_MIN_SEGMENTS:
        raise ValueError(f'ddb resource path missing scope/name: {rel}')
    scope = segments[1]
    domain = segments[2:-1]
    filename = segments[-1]
    if not filename.lower().endswith(DDB_EXTENSION):
        raise ValueError(f'ddb resource must end with {DDB_EXTENSION}: {rel}')
    base = filename[: -len(DDB_EXTENSION)]
    name, version = _split_name_version(base)
    return scope, domain, name, version or DEFAULT_RESOURCE_VERSION


def _parse_generic_segments(rel: str, segments: List[str]) -> Tuple[str, List[str], str, str]:
    """Parse generic resource segments.

    Args:
        rel (str): Relative resource path.
        segments (List[str]): Path segments.

    Returns:
        Tuple[str, List[str], str, str]: Scope, domain, name, version.

    Raises:
        ValueError: When segments are invalid for generic resources.
    """
    if len(segments) < GENERIC_MIN_SEGMENTS:
        raise ValueError(f'resource path missing scope/name: {rel}')
    scope = segments[1]
    domain = segments[2:-1]
    filename = segments[-1]
    base, ext = os.path.splitext(filename)
    base_name, version = _split_name_version(base)
    name = base_name + ext
    return scope, domain, name, version or DEFAULT_RESOURCE_VERSION


def _parse_resource_segments(
    pack: SimpleNamespace,
    rel: str,
    segments: List[str],
) -> Tuple[str, Optional[str], str, List[str], str, str]:
    """Parse resource segments based on type.

    Args:
        pack (SimpleNamespace): Pack specification.
        rel (str): Relative resource path.
        segments (List[str]): Path segments.

    Returns:
        Tuple[str, Optional[str], str, List[str], str, str]: Parsed resource data.

    Raises:
        ValueError: When resource type is unknown.
    """
    resource_type = segments[0].lower()
    if resource_type not in pack.types:
        raise ValueError(f'unknown resource type "{resource_type}" for {rel}')
    if resource_type == SQL_RESOURCE_TYPE:
        dialect, scope, domain, name, version = _parse_sql_segments(rel, segments)
        return resource_type, dialect, scope, domain, name, version
    if resource_type == DDB_RESOURCE_TYPE:
        scope, domain, name, version = _parse_ddb_segments(rel, segments)
        return resource_type, None, scope, domain, name, version
    scope, domain, name, version = _parse_generic_segments(rel, segments)
    return resource_type, None, scope, domain, name, version


def _validate_uri_match(uri: str, rel: str) -> None:
    """Validate that URI maps to the expected relative path.

    Args:
        uri (str): Resource URI.
        rel (str): Relative path.

    Raises:
        ValueError: When the URI does not match the path.
    """
    expected = build_resource_relpath_from_uri(parse_resource_uri(uri))
    if expected != rel:
        raise ValueError(f'uri path mismatch: {uri} -> {expected} (actual {rel})')


def _build_entry_payload(
    pack: SimpleNamespace,
    path: Path,
    rel: str,
    resource_type: str,
    dialect: Optional[str],
    domain: List[str],
    version: str,
    uri: str,
) -> dict:
    """Build a registry entry payload for a resource.

    Args:
        pack (SimpleNamespace): Pack specification.
        path (Path): Resource file path.
        rel (str): Relative path within the pack.
        resource_type (str): Resource type.
        dialect (Optional[str]): SQL dialect segment.
        domain (List[str]): Domain segments.
        version (str): Resource version.
        uri (str): Resource URI.

    Returns:
        dict: Registry entry payload.
    """
    entry = {
        'uri': uri,
        'cid': _compute_cid(path),
        'path': rel,
        'type': resource_type,
        'pack': pack.name,
    }
    if version:
        entry['version'] = version
    if dialect:
        entry['dialect'] = dialect
    owner = pack.owners[0] if pack.owners else None
    if owner:
        entry['owner'] = owner
    tags = _build_tags(pack.tags, resource_type, domain, dialect)
    if tags:
        entry['tags'] = tags
    return entry


def _build_resource_entry(pack: SimpleNamespace, path: Path) -> dict:
    """Build a registry entry for a pack resource.

    Args:
        pack (SimpleNamespace): Pack specification.
        path (Path): Resource file path.

    Returns:
        dict: Registry entry payload.
    """
    rel = path.relative_to(pack.root_path).as_posix()
    segments = _resolve_resource_segments(pack, rel)
    resource_type, dialect, scope, domain, name, version = _parse_resource_segments(
        pack,
        rel,
        segments,
    )
    uri = _build_uri(
        org=pack.org,
        pack=pack.name,
        resource_type=resource_type,
        scope=scope,
        name=name,
        domain=domain,
        dialect=dialect,
        version=version,
    )
    _validate_uri_match(uri, rel)
    return _build_entry_payload(
        pack,
        path,
        rel,
        resource_type,
        dialect,
        domain,
        version,
        uri,
    )


def _collect_pack_entries(pack: SimpleNamespace) -> Tuple[List[dict], List[str]]:  # noqa: C901
    """Collect registry entries for a pack.

    Args:
        pack (SimpleNamespace): Pack specification.

    Returns:
        Tuple[List[dict], List[str]]: Entry payloads and error list.
    """
    entries: List[dict] = []
    errors: List[str] = []
    metadata = _load_metadata(pack.root_path)
    overrides, override_errors = _extract_overrides(metadata)
    errors.extend('{0}: {1}'.format(pack.name, message) for message in override_errors)
    applied_overrides = set()
    scripts_root = pack.root_path / pack.scripts_root
    if not scripts_root.exists():
        for uri in sorted(overrides):
            errors.append(f'override references unknown uri: {uri}')
        return entries, errors
    for path in sorted(scripts_root.rglob('*')):
        if not path.is_file():
            continue
        if path.name.startswith('.'):
            continue
        try:
            entry = _build_resource_entry(pack, path)
            override = overrides.get(entry['uri'])
            if override:
                error = _apply_override(entry, override)
                if error:
                    errors.append(error)
                else:
                    applied_overrides.add(entry['uri'])
            entries.append(entry)
        except (OSError, ValueError) as exc:
            errors.append(str(exc))
    for uri in sorted(overrides):
        if uri not in applied_overrides:
            errors.append(f'override references unknown uri: {uri}')
    return entries, errors


def _render_payload(payload: dict) -> str:
    """Render a payload as pretty JSON.

    Args:
        payload (dict): Payload data.

    Returns:
        str: Rendered JSON text.
    """
    return json.dumps(payload, indent=2, sort_keys=True) + '\n'


def _load_generated_at(path: Path) -> Optional[str]:
    """Load the generated_at timestamp from a JSON file.

    Args:
        path (Path): JSON file path.

    Returns:
        Optional[str]: Timestamp value or None when missing.
    """
    if not path.exists():
        return None
    try:
        data = json.loads(read_text_optional(path, encoding='utf-8-sig'))
    except json.JSONDecodeError:
        return None
    value = data.get('generated_at')
    return str(value) if value else None


def _build_registry_payload(entries: List[dict], *, generated_at: str) -> dict:
    """Build the registry payload.

    Args:
        entries (List[dict]): Registry entries.
        generated_at (str): Generation timestamp.

    Returns:
        dict: Registry payload.
    """
    return {
        'schema_version': DEFAULT_SCHEMA_VERSION,
        'generated_at': generated_at,
        'resources': sorted(entries, key=lambda item: item['uri']),
    }


def _build_lock_payload(
    entries: List[dict],
    pack_versions: Dict[str, str],
    *,
    release: str,
    generated_at: str,
) -> dict:
    """Build the lock payload.

    Args:
        entries (List[dict]): Registry entries.
        pack_versions (Dict[str, str]): Pack versions map.
        release (str): Release name.
        generated_at (str): Generation timestamp.

    Returns:
        dict: Lock payload.
    """
    resources = {
        entry['uri']: entry['cid'] for entry in sorted(entries, key=lambda item: item['uri'])
    }
    return {
        'schema_version': DEFAULT_SCHEMA_VERSION,
        'release': release,
        'generated_at': generated_at,
        'packs': dict(sorted(pack_versions.items())),
        'resources': resources,
    }


def _build_sources_payload(
    packs_root: Path,
    packs: List[SimpleNamespace],
    root: Path,
) -> dict:
    """Build the sources payload for the lock file.

    Args:
        packs_root (Path): Packs root directory.
        packs (List[SimpleNamespace]): Pack specifications.
        root (Path): Repo root.

    Returns:
        dict: Sources payload.
    """
    payload = {
        'packs_root': _relpath(root, packs_root),
    }
    entries: List[dict] = []
    for pack in packs:
        entry = {
            'pack': pack.name,
            'root': _relpath(root, pack.root_path),
            'manifest': _relpath(root, pack.manifest_path),
            'version': pack.version,
            'org': pack.org,
        }
        if pack.owners:
            entry['owners'] = list(pack.owners)
        if pack.tags:
            entry['tags'] = list(pack.tags)
        entries.append(entry)
    payload['packs'] = sorted(entries, key=lambda item: item['pack'])
    return payload


def _validate_manifest_registry(pack: SimpleNamespace, registry_path: Path) -> Optional[str]:
    """Validate manifest registry path alignment.

    Args:
        pack (SimpleNamespace): Pack specification.
        registry_path (Path): Output registry path.

    Returns:
        Optional[str]: Error message when invalid, otherwise None.
    """
    if pack.registry is None:
        return None
    declared = (pack.root_path / pack.registry).resolve()
    if declared != registry_path:
        return (
            f'{pack.name}: manifest registry {declared} does not match '
            f'output registry {registry_path}'
        )
    return None


def _register_pack_version(pack: SimpleNamespace, pack_versions: Dict[str, str]) -> Optional[str]:
    """Register a pack version in the versions map.

    Args:
        pack (SimpleNamespace): Pack specification.
        pack_versions (Dict[str, str]): Versions map to update.

    Returns:
        Optional[str]: Error message on mismatch, otherwise None.
    """
    existing = pack_versions.get(pack.name)
    if existing and existing != pack.version:
        return f'pack version mismatch for {pack.name}'
    pack_versions[pack.name] = pack.version
    return None


def _append_entries(
    pack_entries: List[dict],
    entries: List[dict],
    seen_uris: set,
    errors: List[str],
) -> None:
    """Append pack entries while checking for duplicate URIs.

    Args:
        pack_entries (List[dict]): Pack entry payloads.
        entries (List[dict]): Aggregated entries list.
        seen_uris (set): Seen URI set.
        errors (List[str]): Error list to append to.
    """
    for entry in pack_entries:
        uri = entry['uri']
        if uri in seen_uris:
            errors.append(f'duplicate resource uri: {uri}')
            continue
        seen_uris.add(uri)
        entries.append(entry)


def _collect_registry_data(
    packs: List[SimpleNamespace],
    registry_path: Path,
) -> Tuple[List[dict], Dict[str, str], List[str]]:
    """Collect registry data from packs.

    Args:
        packs (List[SimpleNamespace]): Pack specifications.
        registry_path (Path): Output registry path.

    Returns:
        Tuple[List[dict], Dict[str, str], List[str]]: Entries, versions, and errors.
    """
    errors: List[str] = []
    entries: List[dict] = []
    pack_versions: Dict[str, str] = {}
    seen_uris = set()
    for pack in packs:
        registry_error = _validate_manifest_registry(pack, registry_path)
        if registry_error:
            errors.append(registry_error)
        version_error = _register_pack_version(pack, pack_versions)
        if version_error:
            errors.append(version_error)
        pack_entries, pack_entry_errors = _collect_pack_entries(pack)
        errors.extend(pack_entry_errors)
        _append_entries(pack_entries, entries, seen_uris, errors)
    return entries, pack_versions, errors


def _run(args: SimpleNamespace) -> int:
    """Execute the registry generation workflow.

    Args:
        args (SimpleNamespace): Parsed CLI args.

    Returns:
        int: Exit code.
    """
    root = repo_root()
    packs_root = _resolve_path(root, args.packs_root)
    registry_path = _resolve_path(root, args.registry)
    lock_path = _resolve_path(root, args.lock)

    packs, pack_errors = _load_pack_specs(packs_root)
    if pack_errors:
        emit_line('Resource pack load errors:')
        for error in pack_errors:
            emit_line(f'- {error}')
        return 1

    entries, pack_versions, errors = _collect_registry_data(packs, registry_path)
    if errors:
        emit_line('Resource registry errors detected:')
        for error in errors:
            emit_line(f'- {error}')
        return 1

    registry_generated_at = utc_now()
    lock_generated_at = registry_generated_at
    if args.check:
        registry_generated_at = _load_generated_at(registry_path) or registry_generated_at
        lock_generated_at = _load_generated_at(lock_path) or lock_generated_at

    registry_payload = _build_registry_payload(entries, generated_at=registry_generated_at)
    lock_payload = _build_lock_payload(
        entries,
        pack_versions,
        release=_require_str(args.release, 'release'),
        generated_at=lock_generated_at,
    )
    lock_payload['sources'] = _build_sources_payload(packs_root, packs, root)

    registry_text = _render_payload(registry_payload)
    lock_text = _render_payload(lock_payload)

    if args.check:
        existing_registry = read_text_optional(registry_path, encoding='utf-8-sig')
        existing_lock = read_text_optional(lock_path, encoding='utf-8-sig')
        failed = False
        if existing_registry != registry_text:
            emit_line(f'Resource registry out of date: {registry_path}')
            failed = True
        if existing_lock != lock_text:
            emit_line(f'Resource lock out of date: {lock_path}')
            failed = True
        if failed:
            emit_line('Run generate_resource_registry.py to refresh registry and lock.')
            return 1
        emit_line('Resource registry check passed.')
        return 0

    write_text(registry_path, registry_text, encoding='utf-8', newline='\n', ensure_parent=True)
    write_text(lock_path, lock_text, encoding='utf-8', newline='\n', ensure_parent=True)
    emit_line(f'Wrote registry: {registry_path}')
    emit_line(f'Wrote lock: {lock_path}')
    return 0


# ============================================================================
# Main
# ============================================================================


def main() -> int:
    """Run the registry generation CLI.

    Returns:
        int: Exit code.
    """
    return run_app(app)


if __name__ == '__main__':
    raise SystemExit(main())
