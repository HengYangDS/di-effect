"""Resource catalog pack loading.

Responsibility: load and validate resource-pack manifest specifications for catalog generation.
Usage: import from generation control when discovering resource packs.
Boundary: pack manifest validation only; entry scanning and artifact rendering live elsewhere.
"""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import List
from typing import Optional
from typing import Tuple

from di_effect_compat.runtime.attrs import frozen
from di_effect_tooling.repo.resource.packs.payloads import load_manifest_payload

# ============================================================================
# Public API
# ============================================================================


@frozen
class PackSpec:
    """Validated resource-pack manifest data used by catalog generation."""

    name: str
    org: str
    version: str
    root_path: Path
    types: List[str]
    owners: List[str]
    tags: List[str]
    registry: Optional[str]
    manifest_path: Path


def require_str(value: object, field: str) -> str:
    """Require a non-empty string value."""
    if not isinstance(value, str):
        raise TypeError(f'{field} must be a string')
    normalized = value.strip()
    if not normalized:
        raise TypeError(f'{field} must be non-empty')
    return normalized


def require_str_list(value: object, field: str, *, optional: bool = False) -> List[str]:
    """Require a list of strings with optional empty allowance."""
    if value is None and optional:
        return []
    if not isinstance(value, list):
        raise TypeError(f'{field} must be a list of strings')
    items: List[str] = []
    for item in value:
        if not isinstance(item, str):
            raise TypeError(f'{field} must be a list of strings')
        token = item.strip()
        if token:
            items.append(token)
    return items


def load_pack_specs(packs_root: Path) -> Tuple[List[PackSpec], List[str]]:
    """Load pack specifications from the packs root."""
    specs: List[PackSpec] = []
    errors: List[str] = []
    if not packs_root.exists() or not packs_root.is_dir():
        return specs, [f'packs root not found: {packs_root}']
    for pack_dir in sorted(entry for entry in packs_root.iterdir() if entry.is_dir()):
        try:
            manifest, manifest_path = load_manifest_payload(pack_dir)
            if manifest_path is None:
                raise FileNotFoundError(f'manifest not found in {pack_dir}')
            specs.append(parse_manifest(pack_dir, manifest, manifest_path))
        except (OSError, TypeError, ValueError) as exc:
            errors.append(f'{pack_dir.name}: {exc}')
    return specs, errors


def parse_manifest(pack_dir: Path, manifest: dict, manifest_path: Path) -> PackSpec:
    """Parse and validate a pack manifest."""
    if not isinstance(manifest, dict):
        raise TypeError(f'manifest at {manifest_path} must be a mapping')
    name = require_str(manifest.get('name'), 'manifest.name')
    org = require_str(manifest.get('org'), 'manifest.org')
    version = require_str(manifest.get('version'), 'manifest.version')
    root = require_str(manifest.get('root', '.'), 'manifest.root')
    if root != '.':
        raise ValueError('manifest.root must be "." to align with resolver pack roots')
    if 'scripts_root' in manifest:
        raise ValueError(
            'manifest.scripts_root is retired; place resources directly under type roots'
        )
    types = require_str_list(manifest.get('types'), 'manifest.types')
    owners = require_str_list(manifest.get('owners'), 'manifest.owners', optional=True)
    tags = require_str_list(manifest.get('tags'), 'manifest.tags', optional=True)
    registry = manifest.get('registry')
    registry_path = require_str(registry, 'manifest.registry') if registry is not None else None
    if pack_dir.name != name:
        raise ValueError(f'pack directory "{pack_dir.name}" must match manifest.name "{name}"')
    return PackSpec(
        name=name,
        org=org,
        version=version,
        root_path=pack_dir.resolve(),
        types=types,
        owners=owners,
        tags=tags,
        registry=registry_path,
        manifest_path=manifest_path,
    )
