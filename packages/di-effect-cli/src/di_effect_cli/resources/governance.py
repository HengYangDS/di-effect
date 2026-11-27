"""Resource rule loading.

Responsibility: load the resource location and URI rules that apply to one project root.
Usage: call ``load_resource_rules(root)`` from resource checks that need the rules.
Boundary: strict parsing of one settings table; no scanning or reporting.
"""

# ============================================================================
# Imports
# ============================================================================

import os
import tomllib
from collections.abc import Mapping
from pathlib import Path

from attrs import frozen

# ============================================================================
# Types and Constants
# ============================================================================

RESOURCE_RULES_ENV = "DI_EFFECT_RESOURCE_RULES_POLICY_PATH"
RESOURCE_RULES_PATH = Path("resources/rules.toml")


@frozen(slots=True)
class LocationRules:
    """Rules that decide where resource files may live."""

    suffixes: tuple[str, ...]
    packs_root: Path
    registry_path: Path
    allowed_non_pack_prefixes: tuple[str, ...]
    min_pack_parts: int


@frozen(slots=True)
class UriRules:
    """Rules that decide which files a URI scan reads and which URIs it accepts."""

    scan_suffixes: tuple[str, ...]
    allowed_test_orgs: tuple[str, ...]
    registry_path: Path


@frozen(slots=True)
class ResourceRules:
    """The resource rules of one project root."""

    locations: LocationRules
    uris: UriRules


# ============================================================================
# Public API
# ============================================================================


def load_resource_rules(root: Path) -> ResourceRules:
    """Load the rules for one project root; raise ``ValueError`` when they are unusable."""
    override = os.environ.get(RESOURCE_RULES_ENV, "").strip()
    path = Path(override).expanduser() if override else root / RESOURCE_RULES_PATH
    try:
        payload = tomllib.loads(path.read_text(encoding="utf-8"))
        locations = _table(payload, "locations")
        uris = _table(payload, "uris")
        return ResourceRules(
            locations=LocationRules(
                suffixes=_strings(locations, "locations", "suffixes"),
                packs_root=_path(locations, "locations", "packs_root"),
                registry_path=_path(locations, "locations", "registry_path"),
                allowed_non_pack_prefixes=_strings(
                    locations, "locations", "allowed_non_pack_prefixes"
                ),
                min_pack_parts=_positive_int(locations, "locations", "min_pack_parts"),
            ),
            uris=UriRules(
                scan_suffixes=_strings(uris, "uris", "scan_suffixes"),
                allowed_test_orgs=_strings(uris, "uris", "allowed_test_orgs"),
                registry_path=_path(uris, "uris", "registry_path"),
            ),
        )
    except (OSError, TypeError, ValueError) as exc:
        raise ValueError(f"resource rules {path}: {exc}") from exc


# ============================================================================
# Private Helpers
# ============================================================================


def _table(payload: Mapping[str, object], section: str) -> Mapping[str, object]:
    """Return one required rules table."""
    table = payload.get(section)
    if not isinstance(table, Mapping):
        raise TypeError(f"[{section}] must be a table")
    return table


def _strings(table: Mapping[str, object], section: str, key: str) -> tuple[str, ...]:
    """Return one required list of strings without blank entries."""
    raw = table.get(key)
    if not isinstance(raw, list) or not all(isinstance(item, str) for item in raw):
        raise ValueError(f"{section}.{key} must be a list of strings")
    return tuple(item.strip() for item in raw if item.strip())


def _path(table: Mapping[str, object], section: str, key: str) -> Path:
    """Return one required relative path."""
    raw = table.get(key)
    if not isinstance(raw, str) or not raw.strip():
        raise ValueError(f"{section}.{key} must be a non-empty string")
    return Path(raw.strip())


def _positive_int(table: Mapping[str, object], section: str, key: str) -> int:
    """Return one required integer of at least one."""
    raw = table.get(key)
    if isinstance(raw, bool) or not isinstance(raw, int) or raw < 1:
        raise ValueError(f"{section}.{key} must be an integer >= 1")
    return raw
