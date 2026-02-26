"""Resource resolution helpers.

Responsibility: Resolve resource URIs or logical paths to real files.
Usage: Used by SQL/DDB loaders and CLI tools.
Boundary: Read-only IO for resolution and verification.
"""

# ============================================================================
# Imports
# ============================================================================

import hashlib
import json
import os
from contextlib import suppress
from pathlib import Path
from typing import Optional
from typing import Sequence
from typing import Tuple
from urllib.parse import urlparse
from urllib.request import url2pathname

from di_effect_compat import attrs
from di_effect_core.normalize.strings import normalize_non_empty_str
from di_effect_stdlib.config.loaders.files import load_json_file
from di_effect_stdlib.config.loaders.files import load_toml_file
from di_effect_stdlib.logging.formatting import utc_now
from di_effect_stdlib.resources.paths import DDB_RESOURCE_TYPE
from di_effect_stdlib.resources.paths import DEFAULT_SQL_DIALECT
from di_effect_stdlib.resources.paths import SCRIPTS_DIR
from di_effect_stdlib.resources.paths import SQL_RESOURCE_TYPE
from di_effect_stdlib.resources.paths import build_resource_relpath_from_uri
from di_effect_stdlib.resources.registry import ResourceRegistry
from di_effect_stdlib.resources.types import ResourceRecord
from di_effect_stdlib.resources.types import ResourceUri

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'ResourceResolverConfig',
    'ResolvedResource',
    'ResourceResolver',
    'is_cid',
    'is_resource_uri',
    'parse_resource_uri',
    'resolve_resource_path',
]

# ============================================================================
# Types and Constants
# ============================================================================

_RESOURCE_URI_SCHEMES = ('res', 'resource')
_RESOURCE_URI_PREFIXES = ('res://', 'resource://')
_CID_PREFIXES = ('cid:', 'sha256:')
_MIN_URI_PARTS = 3
_MIN_SQL_SEGMENTS = 3
_MIN_GENERIC_SEGMENTS = 2

# ============================================================================
# Public API
# ============================================================================


@attrs.frozen
class ResourceResolverConfig:
    """Runtime configuration for resource resolution.

    Attributes:
        packs_root (Optional[Path]): Root directory containing resource packs.
        registry_path (Optional[Path]): Path to the resource registry JSON.
        lock_path (Optional[Path]): Path to an optional resource lock file.
        extra_packs_roots (Tuple[Path, ...]): Additional resource pack roots.
        roots (Tuple[Path, ...]): Additional search roots for relative lookups.
        strict (bool): Whether to enforce registry presence for URIs.
        verify (bool): Whether to verify content hashes when resolving registry entries.
        allow_legacy (bool): Whether to allow legacy pack-relative resolution.
    """

    packs_root: Optional[Path] = None
    registry_path: Optional[Path] = None
    lock_path: Optional[Path] = None
    extra_packs_roots: Tuple[Path, ...] = ()
    roots: Tuple[Path, ...] = ()
    strict: bool = False
    verify: bool = True
    allow_legacy: bool = False

    @classmethod
    def from_env(cls) -> 'ResourceResolverConfig':
        """Build config from environment variables.

        Returns:
            ResourceResolverConfig: Config resolved from environment variables.
        """
        packs_root = _env_path('DI_EFFECT_PACKS_ROOT') or _find_packs_root(Path.cwd())
        registry_path = _env_path('DI_EFFECT_RESOURCE_REGISTRY')
        lock_path = _env_path('DI_EFFECT_RESOURCE_LOCK')
        extra_packs_roots = _env_paths('DI_EFFECT_PACKS_ROOTS')
        sources_file = _env_path('DI_EFFECT_PACK_SOURCES_FILE')
        if sources_file is None and packs_root is not None:
            candidate = packs_root.parent / 'pack-sources.toml'
            if candidate.exists():
                sources_file = candidate
        if sources_file:
            extra_packs_roots = extra_packs_roots + _load_pack_sources_file(sources_file)
        roots = _env_paths('DI_EFFECT_RESOURCE_ROOTS')
        if not roots:
            roots = _env_paths('DI_EFFECT_SCRIPTS_ROOTS')
        strict_raw = os.getenv('DI_EFFECT_RESOURCE_STRICT')
        strict = True if strict_raw is None else _env_flag('DI_EFFECT_RESOURCE_STRICT')
        verify = not _env_flag('DI_EFFECT_RESOURCE_NO_VERIFY')
        allow_legacy = _env_flag('DI_EFFECT_RESOURCE_LEGACY')
        return cls(
            packs_root=packs_root,
            registry_path=registry_path,
            lock_path=lock_path,
            extra_packs_roots=extra_packs_roots,
            roots=roots,
            strict=strict,
            verify=verify,
            allow_legacy=allow_legacy,
        )


@attrs.frozen
class ResolvedResource:
    """Resolved resource metadata.

    Attributes:
        value (str): Raw value passed to the resolver.
        path (Path): Filesystem path to the resolved resource.
        source (str): Resolution source (registry/derived/relative/file/absolute).
        uri (Optional[str]): Optional resource URI.
        cid (Optional[str]): Optional content identifier hash.
        pack (Optional[str]): Optional resource pack identifier.
        type (Optional[str]): Optional resource type.
        version (Optional[str]): Optional resource version.
        dialect (Optional[str]): Optional dialect segment.
    """

    value: str
    path: Path
    source: str
    uri: Optional[str] = None
    cid: Optional[str] = None
    pack: Optional[str] = None
    type: Optional[str] = None
    version: Optional[str] = None
    dialect: Optional[str] = None


def is_resource_uri(value: str) -> bool:
    """Return whether the value is a resource URI.

    Args:
        value (str): Value to inspect.

    Returns:
        bool: True if the value uses a resource URI scheme.
    """
    return isinstance(value, str) and value.startswith(_RESOURCE_URI_PREFIXES)


def is_cid(value: str) -> bool:
    """Return whether the value is a content identifier.

    Args:
        value (str): Value to inspect.

    Returns:
        bool: True if the value looks like a content identifier.
    """
    return isinstance(value, str) and value.startswith(_CID_PREFIXES)


def parse_resource_uri(value: str) -> ResourceUri:
    """Parse a resource URI into a structured object.

    Args:
        value (str): Resource URI string.

    Returns:
        ResourceUri: Parsed resource URI metadata.

    Raises:
        ValueError: If the URI is malformed.
    """
    value = normalize_non_empty_str(value, field='resource.uri')
    parsed = urlparse(value)
    if parsed.scheme not in _RESOURCE_URI_SCHEMES:
        raise ValueError('resource uri must start with res:// or resource://')
    org = parsed.netloc
    parts = [segment for segment in parsed.path.split('/') if segment]
    if len(parts) < _MIN_URI_PARTS:
        raise ValueError('resource uri must include pack/type/path segments')
    pack = parts[0]
    resource_type = _normalize_type(parts[1])
    remainder = parts[2:]
    name, version = _split_name_version(remainder[-1])
    if resource_type == SQL_RESOURCE_TYPE:
        if len(remainder) < _MIN_SQL_SEGMENTS:
            raise ValueError('sql resource uri must include dialect/scope/name')
        dialect = remainder[0]
        scope = remainder[1]
        domain = tuple(remainder[2:-1])
    else:
        if len(remainder) < _MIN_GENERIC_SEGMENTS:
            raise ValueError('resource uri must include scope/name')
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
        config: Optional[ResourceResolverConfig] = None,
        registry: Optional[ResourceRegistry] = None,
    ) -> None:
        """Initialize the resolver.

        Args:
            config (Optional[ResourceResolverConfig]): Resolver configuration.
            registry (Optional[ResourceRegistry]): Registry override.
        """
        self.config = config or ResourceResolverConfig.from_env()
        self._registry = registry

    @property
    def registry(self) -> Optional[ResourceRegistry]:
        """Return the registry, loading it lazily if present."""
        if self._registry is not None:
            return self._registry
        path = self._registry_path()
        if path is None or not path.exists():
            return None
        self._registry = ResourceRegistry.load_json(str(path))
        return self._registry

    def resolve(self, value: str, *, resource_type: Optional[str] = None) -> ResolvedResource:
        """Resolve a resource identifier to a local file.

        Args:
            value (str): Resource URI, content ID, or path.
            resource_type (Optional[str]): Type hint for relative resolution.

        Returns:
            ResolvedResource: Resolved resource metadata.

        Raises:
            FileNotFoundError: If a resource cannot be resolved.
        """
        value = normalize_non_empty_str(value, field='resource')
        if is_resource_uri(value):
            uri = parse_resource_uri(value)
            record = self.registry.get(uri.raw) if self.registry else None
            if record is not None:
                return self._audit(self._resolve_record(record))
            if self.config.strict:
                raise FileNotFoundError(f'resource not registered: {value}')
            path = self._resolve_uri_fallback(uri)
            return self._audit(
                ResolvedResource(
                    value=value,
                    path=path,
                    source='derived',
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
                raise FileNotFoundError(f'resource cid not found: {value}')
            return self._audit(self._resolve_record(record))
        if value.startswith('file://'):
            return self._audit(self._resolve_file_uri(value))
        if _is_absolute_path(value):
            return self._audit(
                ResolvedResource(
                    value=value,
                    path=Path(value),
                    source='absolute',
                )
            )
        candidate = self._resolve_relative(value)
        if candidate is not None:
            return self._audit(ResolvedResource(value=value, path=candidate, source='relative'))
        hint = f' ({resource_type})' if resource_type else ''
        raise FileNotFoundError(f'resource not found{hint}: {value}')

    def _resolve_record(self, record: ResourceRecord) -> ResolvedResource:
        root = self._pack_root(record.pack)
        if root is None:
            raise FileNotFoundError(f'pack root not found: {record.pack}')
        rel = record.path
        if not rel:
            rel = _resource_uri_relative_path(parse_resource_uri(record.uri))
        else:
            expected = _resource_uri_relative_path(parse_resource_uri(record.uri))
            if rel != expected:
                raise ValueError(f'resource path mismatch for {record.uri}')
        path = root / rel
        if self.config.verify:
            _verify_hash(path, record.cid)
        return ResolvedResource(
            value=record.uri,
            path=path,
            source='registry',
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
            raise FileNotFoundError(f'pack root not found: {uri.pack}')
        rel = _resource_uri_relative_path(uri)
        path = root / rel
        if not path.exists():
            raise FileNotFoundError(f'resource path not found: {path}')
        return path

    def _resolve_relative(self, value: str) -> Optional[Path]:
        normalized = _normalize_rel_path(value)
        for root in self._candidate_roots():
            for prefix in ('', SCRIPTS_DIR):
                candidate = root / prefix / normalized
                if candidate.exists():
                    return candidate
            if self.config.allow_legacy:
                legacy_candidate = self._resolve_pack_legacy(root, normalized)
                if legacy_candidate is not None:
                    return legacy_candidate
        candidate = Path(value)
        if candidate.exists():
            return candidate
        return None

    def _resolve_pack_legacy(self, root: Path, value: str) -> Optional[Path]:
        pack_name = self._pack_name_for_root(root)
        if pack_name is None:
            return None
        parts = [part for part in value.split('/') if part]
        if len(parts) < _MIN_GENERIC_SEGMENTS:
            return None
        resource_type, *rest = parts
        if resource_type == DDB_RESOURCE_TYPE:
            return _resolve_legacy_ddb(root, pack_name, rest)
        if resource_type == SQL_RESOURCE_TYPE:
            return _resolve_legacy_sql(root, pack_name, rest)
        return None

    def _pack_name_for_root(self, root: Path) -> Optional[str]:
        packs_root = self.config.packs_root
        if packs_root is None:
            return None
        if root.parent != packs_root:
            return None
        return root.name

    def _resolve_file_uri(self, value: str) -> ResolvedResource:
        parsed = urlparse(value)
        path_value = url2pathname(parsed.path)
        if parsed.netloc:
            path_value = f'//{parsed.netloc}{path_value}'
        path = Path(path_value)
        return ResolvedResource(value=value, path=path, source='file')

    def _registry_path(self) -> Optional[Path]:
        if self.config.registry_path is not None:
            return self.config.registry_path
        packs_root = self.config.packs_root
        if packs_root is None:
            return None
        return packs_root.parent / 'registry' / 'resources.json'

    def _pack_root(self, pack: str) -> Optional[Path]:
        packs_root = self.config.packs_root
        candidates = []
        if packs_root is not None:
            candidates.append(packs_root)
        candidates.extend(self.config.extra_packs_roots)
        for root in candidates:
            candidate = root / pack
            if candidate.exists():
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
        path = os.environ.get('DI_EFFECT_RESOURCE_AUDIT_PATH')
        if not path:
            return resolved
        payload = {
            'timestamp': utc_now(),
            'value': resolved.value,
            'path': str(resolved.path),
            'source': resolved.source,
            'uri': resolved.uri,
            'cid': resolved.cid,
            'pack': resolved.pack,
            'type': resolved.type,
            'version': resolved.version,
            'dialect': resolved.dialect,
        }
        try:
            with open(path, 'a', encoding='utf-8', newline='\n') as handle:
                handle.write(json.dumps(payload, sort_keys=True) + '\n')
        except OSError:
            return resolved
        return resolved


def resolve_resource_path(
    value: str,
    *,
    resource_type: Optional[str] = None,
    config: Optional[ResourceResolverConfig] = None,
    registry: Optional[ResourceRegistry] = None,
) -> Path:
    """Resolve a resource identifier to a filesystem path.

    Args:
        value (str): Resource URI, content ID, or relative path.
        resource_type (Optional[str]): Type hint for relative resolution.
        config (Optional[ResourceResolverConfig]): Resolver configuration.
        registry (Optional[ResourceRegistry]): Registry override.

    Returns:
        Path: Filesystem path to the resolved resource.
    """
    resolver = ResourceResolver(config=config, registry=registry)
    return resolver.resolve(value, resource_type=resource_type).path


# ============================================================================
# Private Helpers
# ============================================================================


def _normalize_type(value: str) -> str:
    value = normalize_non_empty_str(value, field='type', lower=True)
    if value == 'dos':
        return DDB_RESOURCE_TYPE
    return value


def _split_name_version(raw: str) -> Tuple[str, Optional[str]]:
    if '@' not in raw:
        return raw, None
    name, version = raw.split('@', 1)
    return name, version or None


def _resource_uri_relative_path(uri: ResourceUri) -> str:
    return build_resource_relpath_from_uri(uri)


def _env_flag(name: str) -> bool:
    raw = os.getenv(name)
    if raw is None:
        return False
    return str(raw).strip().lower() in ('1', 'true', 'yes', 'on')


def _env_path(name: str) -> Optional[Path]:
    paths = _env_paths(name)
    return paths[0] if paths else None


def _env_paths(name: str) -> Tuple[Path, ...]:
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


def _load_pack_sources_payload(path: Path) -> Optional[dict]:
    try:
        payload = load_json_file(str(path)) if path.suffix == '.json' else load_toml_file(str(path))
    except (OSError, TypeError, ValueError):
        return None
    return payload


def _extract_pack_source_roots(payload: dict) -> Tuple[str, ...]:
    roots = []
    raw_roots = payload.get('roots')
    if isinstance(raw_roots, list):
        roots.extend(item for item in raw_roots if isinstance(item, str) and item.strip())
    raw_sources = payload.get('sources')
    if isinstance(raw_sources, list):
        for entry in raw_sources:
            if not isinstance(entry, dict):
                continue
            root = entry.get('root')
            if isinstance(root, str) and root.strip():
                roots.append(root.strip())
    return tuple(roots)


def _resolve_pack_source_paths(roots: Sequence[str], base: Path) -> Tuple[Path, ...]:
    resolved = []
    for item in roots:
        value = Path(item).expanduser()
        if not value.is_absolute():
            value = base / value
        with suppress(OSError):
            value = value.resolve()
        resolved.append(value)
    return tuple(resolved)


def _load_pack_sources_file(path: Path) -> Tuple[Path, ...]:
    payload = _load_pack_sources_payload(path)
    if payload is None:
        return ()
    roots = _extract_pack_source_roots(payload)
    if not roots:
        return ()
    return _resolve_pack_source_paths(roots, path.parent)


def _find_packs_root(start: Path) -> Optional[Path]:
    for parent in (start, *start.parents):
        candidate = parent / 'resources' / 'packs'
        if candidate.exists():
            return candidate
    return None


def _iter_pack_roots(packs_root: Path) -> Sequence[Path]:
    if not packs_root.exists() or not packs_root.is_dir():
        return ()
    roots = []
    for entry in sorted(packs_root.iterdir()):
        if entry.is_dir():
            roots.append(entry)
    return tuple(roots)


def _is_absolute_path(value: str) -> bool:
    try:
        return Path(value).is_absolute()
    except RuntimeError:
        return False


def _normalize_rel_path(value: str) -> str:
    normalized = normalize_non_empty_str(value, field='resource')
    normalized = normalized.replace('\\', '/')
    return normalized.lstrip('/')


def _verify_hash(path: Path, cid: str) -> None:
    if not path.exists():
        raise FileNotFoundError(f'resource file not found: {path}')
    expected = _normalize_cid(cid)
    actual = _compute_cid_path(path)
    if expected != actual:
        raise ValueError(f'resource hash mismatch: {path}')


def _normalize_cid(value: str) -> str:
    normalized = normalize_non_empty_str(value, field='cid')
    if normalized.startswith('cid:'):
        normalized = normalized[len('cid:') :]
    if not normalized.startswith('sha256:'):
        normalized = f'sha256:{normalized}'
    return normalized


def _compute_cid_path(path: Path) -> str:
    digest = hashlib.sha256(path.read_bytes()).hexdigest()
    return f'sha256:{digest}'


def _resolve_legacy_ddb(root: Path, pack_name: str, rest: Sequence[str]) -> Optional[Path]:
    pack_root = root / SCRIPTS_DIR / DDB_RESOURCE_TYPE / pack_name
    candidate = pack_root / Path(*rest)
    if candidate.exists():
        return candidate
    if len(rest) == 1:
        return _find_legacy_leaf(pack_root, rest[0])
    return None


def _resolve_legacy_sql(root: Path, pack_name: str, rest: Sequence[str]) -> Optional[Path]:
    sql_root = root / SCRIPTS_DIR / SQL_RESOURCE_TYPE
    pack_root = sql_root / DEFAULT_SQL_DIALECT / pack_name
    candidate = pack_root / Path(*rest)
    if candidate.exists():
        return candidate
    dialect_candidate = _resolve_legacy_sql_dialect(sql_root, pack_name, rest)
    if dialect_candidate is not None:
        return dialect_candidate
    if len(rest) == 1:
        legacy_candidate = _find_legacy_leaf(pack_root, rest[0])
        if legacy_candidate is not None:
            return legacy_candidate
        return _find_legacy_sql_leaf(sql_root, pack_name, rest[0])
    return None


def _resolve_legacy_sql_dialect(
    sql_root: Path, pack_name: str, rest: Sequence[str]
) -> Optional[Path]:
    if not rest:
        return None
    dialect_dir = sql_root / rest[0]
    if not dialect_dir.is_dir():
        return None
    candidate = dialect_dir / pack_name / Path(*rest[1:])
    if candidate.exists():
        return candidate
    return None


def _find_legacy_leaf(root: Path, filename: str) -> Optional[Path]:
    if not root.exists() or not root.is_dir():
        return None
    candidate = root / filename
    if candidate.exists():
        return candidate
    for entry in sorted(root.iterdir()):
        if entry.is_dir():
            candidate = entry / filename
            if candidate.exists():
                return candidate
    return None


def _find_legacy_sql_leaf(sql_root: Path, pack_name: str, filename: str) -> Optional[Path]:
    if not sql_root.exists() or not sql_root.is_dir():
        return None
    for dialect_dir in sorted(sql_root.iterdir()):
        if not dialect_dir.is_dir():
            continue
        candidate = _find_legacy_leaf(dialect_dir / pack_name, filename)
        if candidate is not None:
            return candidate
    return None
