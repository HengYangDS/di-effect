"""Resource catalog entry collection.

Responsibility: scan validated packs and build resource registry entries.
Usage: import from catalog generation control when aggregating pack entries.
Boundary: per-pack resource entry semantics only; multi-pack duplicate/version checks live in control.
"""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import Dict
from typing import Iterable
from typing import List
from typing import Optional
from typing import Tuple

from di_effect_core.runtime.fingerprints.filesystem import file_content_digest
from di_effect_stdlib.resources.paths import DDB_EXTENSION
from di_effect_stdlib.resources.paths import DDB_RESOURCE_TYPE
from di_effect_stdlib.resources.paths import DEFAULT_SQL_DIALECT
from di_effect_stdlib.resources.paths import SQL_EXTENSION
from di_effect_stdlib.resources.paths import SQL_RESOURCE_TYPE
from di_effect_stdlib.resources.paths import build_resource_relpath_from_uri
from di_effect_stdlib.resources.resolver import parse_resource_uri
from di_effect_tooling.repo.resource.catalog.entry_metadata import apply_catalog_metadata_override
from di_effect_tooling.repo.resource.catalog.entry_metadata import build_catalog_entry_tags
from di_effect_tooling.repo.resource.catalog.entry_metadata import (
    extract_catalog_metadata_overrides,
)
from di_effect_tooling.repo.resource.catalog.generation.defaults import DDB_MIN_SEGMENTS
from di_effect_tooling.repo.resource.catalog.generation.defaults import DEFAULT_RESOURCE_VERSION
from di_effect_tooling.repo.resource.catalog.generation.defaults import GENERIC_MIN_SEGMENTS
from di_effect_tooling.repo.resource.catalog.generation.defaults import RETIRED_PACK_LAYOUT_ROOT
from di_effect_tooling.repo.resource.catalog.generation.defaults import SQL_MIN_SEGMENTS
from di_effect_tooling.repo.resource.catalog.generation.packs import PackSpec
from di_effect_tooling.repo.resource.packs.payloads import load_pack_metadata_payload

# ============================================================================
# Public API
# ============================================================================


def collect_pack_entries(pack: PackSpec) -> Tuple[List[dict], List[str]]:
    """Collect registry entries for one pack."""
    entries: List[dict] = []
    errors: List[str] = []
    metadata = load_pack_metadata_payload(pack.root_path)
    overrides, override_errors = extract_catalog_metadata_overrides(metadata)
    errors.extend(f'{pack.name}: {message}' for message in override_errors)
    applied_overrides = set()
    resource_paths, path_errors = _iter_pack_resource_paths(pack)
    errors.extend(path_errors)
    if path_errors:
        return entries, errors
    for path in resource_paths:
        try:
            entry = _build_resource_entry(pack, path)
            override = overrides.get(entry['uri'])
            if override:
                error = apply_catalog_metadata_override(entry, override)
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


# ============================================================================
# Private Helpers
# ============================================================================


def _compute_cid(path: Path) -> str:
    digest = file_content_digest(path)
    if digest is None:
        raise OSError(f'failed to read resource content: {path}')
    return f'sha256:{digest}'


def _split_name_version(raw: str) -> Tuple[str, Optional[str]]:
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
    segments = [pack, resource_type]
    if resource_type == SQL_RESOURCE_TYPE:
        segments.append(dialect or DEFAULT_SQL_DIALECT)
    segments.append(scope)
    segments.extend(domain)
    segments.append(name)
    suffix = f'@{version}' if version else ''
    return f'res://{org}/' + '/'.join(segments) + suffix


def _resolve_resource_segments(rel: str) -> List[str]:
    parts = [part for part in rel.split('/') if part]
    if not parts:
        raise ValueError(f'invalid resource path: {rel}')
    return parts


def _parse_extension_segments(
    rel: str,
    segments: List[str],
    *,
    min_segments: int,
    extension: str,
    resource_type: str,
    has_dialect: bool,
) -> Tuple[Optional[str], str, List[str], str, str]:
    if len(segments) < min_segments:
        expected = 'dialect/scope/name' if has_dialect else 'scope/name'
        raise ValueError(f'{resource_type} resource path missing {expected}: {rel}')
    offset = 2 if has_dialect else 1
    dialect = segments[1] if has_dialect else None
    scope = segments[offset]
    domain = segments[offset + 1 : -1]
    filename = segments[-1]
    if not filename.lower().endswith(extension):
        raise ValueError(f'{resource_type} resource must end with {extension}: {rel}')
    name, version = _split_name_version(filename[: -len(extension)])
    return dialect, scope, domain, name, version or DEFAULT_RESOURCE_VERSION


def _parse_generic_segments(rel: str, segments: List[str]) -> Tuple[None, str, List[str], str, str]:
    if len(segments) < GENERIC_MIN_SEGMENTS:
        raise ValueError(f'resource path missing scope/name: {rel}')
    scope = segments[1]
    domain = segments[2:-1]
    filename = segments[-1]
    filename_path = Path(filename)
    base = filename_path.stem
    ext = filename_path.suffix
    base_name, version = _split_name_version(base)
    return None, scope, domain, base_name + ext, version or DEFAULT_RESOURCE_VERSION


def _parse_resource_segments(
    pack: PackSpec,
    rel: str,
    segments: List[str],
) -> Tuple[str, Optional[str], str, List[str], str, str]:
    resource_type = segments[0].lower()
    if resource_type not in pack.types:
        raise ValueError(f'unknown resource type "{resource_type}" for {rel}')
    if resource_type == SQL_RESOURCE_TYPE:
        dialect, scope, domain, name, version = _parse_extension_segments(
            rel,
            segments,
            min_segments=SQL_MIN_SEGMENTS,
            extension=SQL_EXTENSION,
            resource_type=SQL_RESOURCE_TYPE,
            has_dialect=True,
        )
        return resource_type, dialect, scope, domain, name, version
    if resource_type == DDB_RESOURCE_TYPE:
        dialect, scope, domain, name, version = _parse_extension_segments(
            rel,
            segments,
            min_segments=DDB_MIN_SEGMENTS,
            extension=DDB_EXTENSION,
            resource_type=DDB_RESOURCE_TYPE,
            has_dialect=False,
        )
        return resource_type, dialect, scope, domain, name, version
    dialect, scope, domain, name, version = _parse_generic_segments(rel, segments)
    return resource_type, dialect, scope, domain, name, version


def _validate_uri_match(uri: str, rel: str) -> None:
    expected = build_resource_relpath_from_uri(parse_resource_uri(uri))
    if expected != rel:
        raise ValueError(f'uri path mismatch: {uri} -> {expected} (actual {rel})')


def _build_entry_payload(
    pack: PackSpec,
    path: Path,
    rel: str,
    resource_type: str,
    dialect: Optional[str],
    domain: List[str],
    version: str,
    uri: str,
) -> dict:
    entry: Dict[str, object] = {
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
    tags = build_catalog_entry_tags(pack.tags, resource_type, domain, dialect)
    if tags:
        entry['tags'] = tags
    return entry


def _build_resource_entry(pack: PackSpec, path: Path) -> dict:
    rel = path.relative_to(pack.root_path).as_posix()
    segments = _resolve_resource_segments(rel)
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


def _iter_pack_resource_paths(pack: PackSpec) -> Tuple[List[Path], List[str]]:
    errors: List[str] = []
    paths: List[Path] = []
    retired_root = pack.root_path / RETIRED_PACK_LAYOUT_ROOT
    if retired_root.exists():
        return [], [f'{pack.name}: retired scripts root present: {retired_root}']
    for resource_type in pack.types:
        type_root = pack.root_path / resource_type
        if not type_root.exists():
            continue
        if not type_root.is_dir():
            errors.append(f'{pack.name}: resource type root is not a directory: {type_root}')
            continue
        for path in sorted(type_root.rglob('*')):
            if not path.is_file():
                continue
            if path.name.startswith('.'):
                continue
            paths.append(path)
    return paths, errors
