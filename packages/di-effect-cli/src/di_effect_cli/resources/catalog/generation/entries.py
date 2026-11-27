"""Resource catalog entry collection.

Responsibility: scan validated packs and build resource registry entries.
Usage: import from catalog generation control when aggregating pack entries.
Boundary: per-pack resource entry semantics only; multi-pack duplicate/version checks live in
control.
"""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

from di_effect_cli.resources.catalog.entry_metadata import apply_catalog_metadata_override
from di_effect_cli.resources.catalog.entry_metadata import build_catalog_entry_tags
from di_effect_cli.resources.catalog.entry_metadata import extract_catalog_metadata_overrides
from di_effect_cli.resources.catalog.generation.defaults import DDB_MIN_SEGMENTS
from di_effect_cli.resources.catalog.generation.defaults import DEFAULT_RESOURCE_VERSION
from di_effect_cli.resources.catalog.generation.defaults import GENERIC_MIN_SEGMENTS
from di_effect_cli.resources.catalog.generation.defaults import RETIRED_PACK_LAYOUT_ROOT
from di_effect_cli.resources.catalog.generation.defaults import SQL_MIN_SEGMENTS
from di_effect_cli.resources.catalog.generation.packs import PackSpec
from di_effect_cli.resources.packs.payloads import load_pack_metadata_payload
from di_effect_core.runtime.fingerprints.filesystem_content import file_content_digest
from di_effect_stdlib.resources.paths import DDB_EXTENSION
from di_effect_stdlib.resources.paths import DDB_RESOURCE_TYPE
from di_effect_stdlib.resources.paths import DEFAULT_SQL_DIALECT
from di_effect_stdlib.resources.paths import SQL_EXTENSION
from di_effect_stdlib.resources.paths import SQL_RESOURCE_TYPE
from di_effect_stdlib.resources.paths import build_resource_relpath_from_uri
from di_effect_stdlib.resources.resolver import parse_resource_uri

# ============================================================================
# Public API
# ============================================================================


def collect_pack_entries(pack: PackSpec) -> tuple[list[dict], list[str]]:
    """Collect registry entries for one pack."""
    entries: list[dict] = []
    errors: list[str] = []
    metadata = load_pack_metadata_payload(pack.root_path)
    overrides, override_errors = extract_catalog_metadata_overrides(metadata)
    errors.extend(f"{pack.name}: {message}" for message in override_errors)
    applied_overrides = set()
    resource_paths, path_errors = _iter_pack_resource_paths(pack)
    errors.extend(path_errors)
    if path_errors:
        return entries, errors
    for path in resource_paths:
        try:
            entry = _build_resource_entry(pack, path)
            override = overrides.get(entry["uri"])
            if override:
                error = apply_catalog_metadata_override(entry, override)
                if error:
                    errors.append(error)
                else:
                    applied_overrides.add(entry["uri"])
            entries.append(entry)
        except (OSError, ValueError) as exc:
            errors.append(str(exc))
    errors.extend(
        f"override references unknown uri: {uri}"
        for uri in sorted(overrides)
        if uri not in applied_overrides
    )
    return entries, errors


# ============================================================================
# Private Helpers
# ============================================================================


def _split_name_version(raw: str) -> tuple[str, str | None]:
    if "@" not in raw:
        return raw, None
    name, version = raw.rsplit("@", 1)
    if not name or not version:
        raise ValueError(f'invalid version suffix in "{raw}"')
    return name, version


def _parse_resource_segments(
    pack: PackSpec,
    rel: str,
    segments: list[str],
) -> tuple[str, str | None, str, list[str], str, str]:
    resource_type = segments[0].lower()
    if resource_type not in pack.types:
        raise ValueError(f'unknown resource type "{resource_type}" for {rel}')
    has_dialect = resource_type == SQL_RESOURCE_TYPE
    extension = {SQL_RESOURCE_TYPE: SQL_EXTENSION, DDB_RESOURCE_TYPE: DDB_EXTENSION}.get(
        resource_type
    )
    minimum = (
        SQL_MIN_SEGMENTS if has_dialect else DDB_MIN_SEGMENTS if extension else GENERIC_MIN_SEGMENTS
    )
    if len(segments) < minimum:
        expected = "dialect/scope/name" if has_dialect else "scope/name"
        label = resource_type if extension else ""
        raise ValueError(f"{label + ' ' if label else ''}resource path missing {expected}: {rel}")
    offset = 2 if has_dialect else 1
    dialect = segments[1] if has_dialect else None
    scope = segments[offset]
    domain = segments[offset + 1 : -1]
    filename = segments[-1]
    if extension:
        if not filename.lower().endswith(extension):
            raise ValueError(f"{resource_type} resource must end with {extension}: {rel}")
        name, version = _split_name_version(filename[: -len(extension)])
    else:
        filename_path = Path(filename)
        base_name, version = _split_name_version(filename_path.stem)
        name = base_name + filename_path.suffix
    return resource_type, dialect, scope, domain, name, version or DEFAULT_RESOURCE_VERSION


def _build_resource_entry(pack: PackSpec, path: Path) -> dict:
    rel = path.relative_to(pack.root_path).as_posix()
    segments = [part for part in rel.split("/") if part]
    if not segments:
        raise ValueError(f"invalid resource path: {rel}")
    resource_type, dialect, scope, domain, name, version = _parse_resource_segments(
        pack,
        rel,
        segments,
    )
    uri_segments = [pack.name, resource_type]
    if resource_type == SQL_RESOURCE_TYPE:
        uri_segments.append(dialect or DEFAULT_SQL_DIALECT)
    uri_segments.extend([scope, *domain, name])
    suffix = f"@{version}" if version else ""
    uri = f"res://{pack.org}/" + "/".join(uri_segments) + suffix
    expected = build_resource_relpath_from_uri(parse_resource_uri(uri))
    if expected != rel:
        raise ValueError(f"uri path mismatch: {uri} -> {expected} (actual {rel})")
    digest = file_content_digest(path)
    if digest is None:
        raise OSError(f"failed to read resource content: {path}")
    entry: dict[str, object] = {
        "uri": uri,
        "cid": f"sha256:{digest}",
        "path": rel,
        "type": resource_type,
        "pack": pack.name,
    }
    if version:
        entry["version"] = version
    if dialect:
        entry["dialect"] = dialect
    owner = pack.owners[0] if pack.owners else None
    if owner:
        entry["owner"] = owner
    tags = build_catalog_entry_tags(pack.tags, resource_type, domain, dialect)
    if tags:
        entry["tags"] = tags
    return entry


def _iter_pack_resource_paths(pack: PackSpec) -> tuple[list[Path], list[str]]:
    errors: list[str] = []
    paths: list[Path] = []
    retired_root = pack.root_path / RETIRED_PACK_LAYOUT_ROOT
    if retired_root.exists():
        return [], [f"{pack.name}: retired scripts root present: {retired_root}"]
    for resource_type in pack.types:
        type_root = pack.root_path / resource_type
        if not type_root.exists():
            continue
        if not type_root.is_dir():
            errors.append(f"{pack.name}: resource type root is not a directory: {type_root}")
            continue
        for path in sorted(type_root.rglob("*")):
            if not path.is_file():
                continue
            if path.name.startswith("."):
                continue
            paths.append(path)
    return paths, errors
