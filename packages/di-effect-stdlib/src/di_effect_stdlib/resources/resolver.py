"""Resource resolution helpers.

Responsibility: Resolve resource URIs or logical paths to real files.
Usage: Used by SQL/DDB loaders and CLI tools.
Boundary: Read-only IO for resolution and verification.
"""

# ============================================================================
# Imports
# ============================================================================

import hashlib
import os
import tomllib
from collections.abc import Sequence
from contextlib import suppress
from pathlib import Path
from urllib.parse import urlparse
from urllib.request import url2pathname

import attrs

from di_effect_core.exceptions.configuration.config import ConfigError
from di_effect_core.normalize.strings import normalize_non_empty_str
from di_effect_stdlib.config.loaders.formats.json.load import load_json_mapping
from di_effect_stdlib.config.loaders.formats.jsonl.append import append_jsonl_mapping
from di_effect_stdlib.resources.index import ResourceRegistry
from di_effect_stdlib.resources.model.record import ResourceRecord
from di_effect_stdlib.resources.model.uri import ResourceUri
from di_effect_stdlib.resources.paths import SQL_RESOURCE_TYPE
from di_effect_stdlib.resources.paths import build_resource_relpath_from_uri
from di_effect_stdlib.resources.resolved import ResolvedResource
from di_effect_stdlib.runtime.time import utc_now

# ============================================================================
# Types and Constants
# ============================================================================

_RESOURCE_URI_SCHEMES = ("res",)
_RESOURCE_URI_PREFIXES = ("res://",)
_CID_PREFIXES = ("sha256:",)
_MIN_URI_PARTS = 3
_MIN_SQL_SEGMENTS = 3
_MIN_GENERIC_SEGMENTS = 2

# ============================================================================
# Public API
# ============================================================================


@attrs.frozen
class ResourceResolverConfig:
    """Runtime configuration for resource resolution."""

    packs_root: Path | None = None
    registry_path: Path | None = None
    lock_path: Path | None = None
    extra_packs_roots: tuple[Path, ...] = ()
    roots: tuple[Path, ...] = ()
    strict: bool = False
    verify: bool = True

    @classmethod
    def from_env(cls) -> ResourceResolverConfig:
        """Build config from environment variables."""
        packs_root = _env_path("DI_EFFECT_PACKS_ROOT") or _find_packs_root(Path.cwd())
        registry_path = _env_path("DI_EFFECT_RESOURCE_REGISTRY")
        lock_path = _env_path("DI_EFFECT_RESOURCE_LOCK")
        extra_packs_roots = _env_paths("DI_EFFECT_PACKS_ROOTS")
        sources_file = _env_path("DI_EFFECT_PACK_SOURCES_FILE")
        if sources_file is None and packs_root is not None:
            candidate = packs_root.parent / "pack-sources.toml"
            if candidate.exists():
                sources_file = candidate
        if sources_file:
            extra_packs_roots = extra_packs_roots + _load_pack_sources_file(sources_file)
        roots = _env_paths("DI_EFFECT_RESOURCE_ROOTS")
        strict_raw = os.getenv("DI_EFFECT_RESOURCE_STRICT")
        strict = True if strict_raw is None else _env_flag("DI_EFFECT_RESOURCE_STRICT")
        verify = not _env_flag("DI_EFFECT_RESOURCE_NO_VERIFY")
        return cls(
            packs_root=packs_root,
            registry_path=registry_path,
            lock_path=lock_path,
            extra_packs_roots=extra_packs_roots,
            roots=roots,
            strict=strict,
            verify=verify,
        )


def is_resource_uri(value: str) -> bool:
    """Return whether the value is a resource URI."""
    return isinstance(value, str) and value.startswith(_RESOURCE_URI_PREFIXES)


def is_cid(value: str) -> bool:
    """Return whether the value is a content identifier."""
    return isinstance(value, str) and value.startswith(_CID_PREFIXES)


def parse_resource_uri(value: str) -> ResourceUri:
    """Parse a resource URI into a structured object."""
    value = normalize_non_empty_str(value, field="resource.uri")
    parsed = urlparse(value)
    if parsed.scheme not in _RESOURCE_URI_SCHEMES:
        raise ValueError("resource uri must start with res://")
    org = parsed.netloc
    parts = [segment for segment in parsed.path.split("/") if segment]
    if len(parts) < _MIN_URI_PARTS:
        raise ValueError("resource uri must include pack/type/path segments")
    pack = parts[0]
    if pack in (".", "..") or any(sep in pack for sep in ("/", "\\")) or org in (".", ".."):
        raise ValueError("resource uri pack and org must be single path names")
    resource_type = _normalize_type(parts[1])
    remainder = parts[2:]
    name, version = _split_name_version(remainder[-1])
    if resource_type == SQL_RESOURCE_TYPE:
        if len(remainder) < _MIN_SQL_SEGMENTS:
            raise ValueError("sql resource uri must include dialect/scope/name")
        dialect = remainder[0]
        scope = remainder[1]
        domain = tuple(remainder[2:-1])
    else:
        if len(remainder) < _MIN_GENERIC_SEGMENTS:
            raise ValueError("resource uri must include scope/name")
        dialect = None
        scope = remainder[0]
        domain = tuple(remainder[1:-1])
    return ResourceUri(
        raw=value,
        org=org,
        pack=pack,
        type=resource_type,
        scope=scope,
        name=name,
        domain=domain,
        version=version,
        dialect=dialect,
    )


class ResourceResolver:
    """Resolve resource identifiers to local files."""

    def __init__(
        self,
        *,
        config: ResourceResolverConfig | None = None,
        registry: ResourceRegistry | None = None,
    ) -> None:
        """Initialize the resolver."""
        self.config = config or ResourceResolverConfig.from_env()
        self._registry = registry

    @property
    def registry(self) -> ResourceRegistry | None:
        """Return the registry, loading it lazily if present."""
        if self._registry is not None:
            return self._registry
        path = self._registry_path()
        if path is None or not path.exists():
            return None
        self._registry = ResourceRegistry.load_json(str(path))
        return self._registry

    def resolve(self, value: str, *, resource_type: str | None = None) -> ResolvedResource:
        """Resolve a resource identifier to a local file."""
        value = normalize_non_empty_str(value, field="resource")
        if is_resource_uri(value):
            uri = parse_resource_uri(value)
            record = self.registry.get(uri.raw) if self.registry else None
            if record is not None:
                return self._audit(self._resolve_record(record))
            if self.config.strict:
                raise FileNotFoundError(f"resource not registered: {value}")
            path = self._resolve_uri_fallback(uri)
            return self._audit(
                ResolvedResource(
                    value=value,
                    path=path,
                    source="derived",
                    uri=uri.raw,
                    pack=uri.pack,
                    type=uri.type,
                    version=uri.version,
                    dialect=uri.dialect,
                )
            )
        if is_cid(value):
            record = self.registry.find_by_cid(value) if self.registry else None
            if record is None:
                raise FileNotFoundError(f"resource cid not found: {value}")
            return self._audit(self._resolve_record(record))
        if value.startswith("file://"):
            return self._audit(self._resolve_file_uri(value))
        if _is_absolute_path(value):
            path = Path(value)
            if not path.exists():
                raise FileNotFoundError(f"resource not found: {value}")
            return self._audit(
                ResolvedResource(
                    value=value,
                    path=path,
                    source="absolute",
                )
            )
        candidate = self._resolve_relative(value)
        if candidate is not None:
            return self._audit(ResolvedResource(value=value, path=candidate, source="relative"))
        hint = f" ({resource_type})" if resource_type else ""
        raise FileNotFoundError(f"resource not found{hint}: {value}")

    def _resolve_record(self, record: ResourceRecord) -> ResolvedResource:
        root = self._pack_root(record.pack)
        if root is None:
            raise FileNotFoundError(f"pack root not found: {record.pack}")
        rel = record.path
        if not rel:
            rel = build_resource_relpath_from_uri(parse_resource_uri(record.uri))
        else:
            expected = build_resource_relpath_from_uri(parse_resource_uri(record.uri))
            if rel != expected:
                raise ValueError(f"resource path mismatch for {record.uri}")
        path = root / rel
        if self.config.verify:
            _verify_hash(path, record.cid)
        return ResolvedResource(
            value=record.uri,
            path=path,
            source="registry",
            uri=record.uri,
            cid=record.cid,
            pack=record.pack,
            type=record.type,
            version=record.version,
            dialect=record.dialect,
        )

    def _resolve_uri_fallback(self, uri: ResourceUri) -> Path:
        root = self._pack_root(uri.pack)
        if root is None:
            raise FileNotFoundError(f"pack root not found: {uri.pack}")
        rel = build_resource_relpath_from_uri(uri)
        path = root / rel
        if not path.exists() or not path.resolve().is_relative_to(root.resolve()):
            raise FileNotFoundError(f"resource path not found: {path}")
        return path

    def _resolve_relative(self, value: str) -> Path | None:
        normalized = _normalize_rel_path(value)
        if normalized is None:
            return None
        for root in self._candidate_roots():
            candidate = root / normalized
            if candidate.exists() and candidate.resolve().is_relative_to(root.resolve()):
                return candidate
        candidate = Path(value)
        if candidate.exists() and candidate.resolve().is_relative_to(Path.cwd().resolve()):
            return candidate
        return None

    def _resolve_file_uri(self, value: str) -> ResolvedResource:
        parsed = urlparse(value)
        path_value = url2pathname(parsed.path)
        if parsed.netloc:
            path_value = f"//{parsed.netloc}{path_value}"
        path = Path(path_value)
        if not path.exists():
            raise FileNotFoundError(f"resource path not found: {path}")
        return ResolvedResource(value=value, path=path, source="file")

    def _registry_path(self) -> Path | None:
        if self.config.registry_path is not None:
            return self.config.registry_path
        packs_root = self.config.packs_root
        if packs_root is None:
            return None
        return packs_root.parent / "registry" / "resources.json"

    def _pack_root(self, pack: str) -> Path | None:
        packs_root = self.config.packs_root
        candidates = []
        if packs_root is not None:
            candidates.append(packs_root)
        candidates.extend(self.config.extra_packs_roots)
        for root in candidates:
            candidate = root / pack
            if candidate.exists() and candidate.resolve().is_relative_to(root.resolve()):
                return candidate
        return None

    def _candidate_roots(self) -> Sequence[Path]:
        roots = list(self.config.roots)
        if self.config.packs_root is not None:
            roots.extend(_iter_pack_roots(self.config.packs_root))
        for root in self.config.extra_packs_roots:
            roots.extend(_iter_pack_roots(root))
        if not roots:
            roots.append(Path.cwd())
        return roots

    def _audit(self, resolved: ResolvedResource) -> ResolvedResource:
        path = os.environ.get("DI_EFFECT_RESOURCE_AUDIT_PATH")
        if not path:
            return resolved
        payload = {
            "timestamp": utc_now(),
            "value": resolved.value,
            "path": str(resolved.path),
            "source": resolved.source,
            "uri": resolved.uri,
            "cid": resolved.cid,
            "pack": resolved.pack,
            "type": resolved.type,
            "version": resolved.version,
            "dialect": resolved.dialect,
        }
        try:
            append_jsonl_mapping(path, payload, ensure_parent=True, sort_keys=True)
        except OSError:
            return resolved
        return resolved


def resolve_resource_path(
    value: str,
    *,
    resource_type: str | None = None,
    config: ResourceResolverConfig | None = None,
    registry: ResourceRegistry | None = None,
) -> Path:
    """Resolve a resource identifier to a filesystem path."""
    resolver = ResourceResolver(config=config, registry=registry)
    return resolver.resolve(value, resource_type=resource_type).path


# ============================================================================
# Private Helpers
# ============================================================================


def _normalize_type(value: str) -> str:
    value = normalize_non_empty_str(value, field="type", lower=True)
    if value == "dos":
        raise ValueError("resource uri type must use ddb (dos is not supported)")
    return value


def _split_name_version(raw: str) -> tuple[str, str | None]:
    if "@" not in raw:
        return raw, None
    name, version = raw.split("@", 1)
    return name, version or None


def _env_flag(name: str) -> bool:
    raw = os.getenv(name)
    if raw is None:
        return False
    return str(raw).strip().lower() in ("1", "true", "yes", "on")


def _env_path(name: str) -> Path | None:
    paths = _env_paths(name)
    return paths[0] if paths else None


def _env_paths(name: str) -> tuple[Path, ...]:
    raw = os.getenv(name)
    if not raw:
        return ()
    parts = [part.strip() for part in raw.split(os.pathsep) if part.strip()]
    resolved = []
    for part in parts:
        path = Path(part).expanduser()
        with suppress(OSError):
            path = path.resolve()
        resolved.append(path)
    return tuple(resolved)


def _load_pack_sources_payload(path: Path) -> dict | None:
    try:
        payload = (
            load_json_mapping(path)
            if path.suffix == ".json"
            else tomllib.loads(path.read_text(encoding="utf-8"))
        )
    except OSError, TypeError, ValueError, ConfigError:
        return None
    return payload


def _extract_pack_source_roots(payload: dict) -> tuple[str, ...]:
    roots = []
    raw_roots = payload.get("roots")
    if isinstance(raw_roots, list):
        roots.extend(item for item in raw_roots if isinstance(item, str) and item.strip())
    raw_sources = payload.get("sources")
    if isinstance(raw_sources, list):
        for entry in raw_sources:
            if not isinstance(entry, dict):
                continue
            root = entry.get("root")
            if isinstance(root, str) and root.strip():
                roots.append(root.strip())
    return tuple(roots)


def _resolve_pack_source_paths(roots: Sequence[str], base: Path) -> tuple[Path, ...]:
    resolved = []
    for item in roots:
        value = Path(item).expanduser()
        if not value.is_absolute():
            value = base / value
        with suppress(OSError):
            value = value.resolve()
        resolved.append(value)
    return tuple(resolved)


def _load_pack_sources_file(path: Path) -> tuple[Path, ...]:
    payload = _load_pack_sources_payload(path)
    if payload is None:
        return ()
    roots = _extract_pack_source_roots(payload)
    if not roots:
        return ()
    return _resolve_pack_source_paths(roots, path.parent)


def _find_packs_root(start: Path) -> Path | None:
    for parent in (start, *start.parents):
        candidate = parent / "resources" / "packs"
        if candidate.exists():
            return candidate
    return None


def _iter_pack_roots(packs_root: Path) -> Sequence[Path]:
    if not packs_root.exists() or not packs_root.is_dir():
        return ()
    roots = [entry for entry in sorted(packs_root.iterdir()) if entry.is_dir()]
    return tuple(roots)


def _is_absolute_path(value: str) -> bool:
    try:
        return Path(value).is_absolute()
    except RuntimeError:
        return False


def _normalize_rel_path(value: str) -> str | None:
    normalized = normalize_non_empty_str(value, field="resource").lstrip("/")
    segments = normalized.replace("\\", "/").split("/")
    if any(segment in ("", ".", "..") for segment in segments):
        return None
    return normalized


def _verify_hash(path: Path, cid: str) -> None:
    if not path.exists():
        raise FileNotFoundError(f"resource file not found: {path}")
    expected = _normalize_cid(cid)
    actual = _compute_cid_path(path)
    if expected != actual:
        raise ValueError(f"resource hash mismatch: {path}")


def _normalize_cid(value: str) -> str:
    normalized = normalize_non_empty_str(value, field="cid")
    if not normalized.startswith("sha256:"):
        raise ValueError("cid must start with sha256:")
    return normalized


def _compute_cid_path(path: Path) -> str:
    digest = hashlib.sha256(path.read_bytes()).hexdigest()
    return f"sha256:{digest}"
