#!/usr/bin/env python
"""Check for orphan markdown files not registered in the DocOS registry.

Scans all ``.md`` files under specified documentation zones and verifies that
each file has a corresponding entry in the registry TOML.  Files that exist on
disk but are absent from the registry are reported as orphans.

Exit codes:
    0 – no orphans found
    1 – at least one orphan detected
"""
# ============================================================================
# Imports
# ============================================================================
import sys
from pathlib import Path
from typing import Dict, List, Set, Tuple

try:
    import tomllib  # Python 3.11+
except ModuleNotFoundError:  # pragma: no cover
    import tomli as tomllib  # type: ignore[no-redef]

# ============================================================================
# Constants
# ============================================================================
DEFAULT_REGISTRY = "docs/ssot/_meta/registry.toml"
DEFAULT_ZONES: Tuple[str, ...] = ("docs",)

# Paths that are always exempt (relative to repo root).
EXEMPT_PREFIXES: Tuple[str, ...] = (
    "docs/_build/",
    "docs/_generated/",
    "docs/_static/",
    "docs/_templates/",
    "docs/api/",
    "docs/portal/",
)

EXEMPT_NAMES: Tuple[str, ...] = (
    "index.rst",
    "conf.py",
)


# ============================================================================
# Core logic
# ============================================================================
def load_registry_paths(registry_path: Path) -> Set[str]:
    """Load registered document paths from the registry TOML."""
    if not registry_path.is_file():
        return set()
    with open(registry_path, "rb") as fh:
        data = tomllib.load(fh)
    paths: Set[str] = set()
    for entry in data.get("docs", []):
        p = entry.get("path", "")
        if p:
            paths.add(p.replace("\\", "/"))
    return paths


def find_orphans(
    zones: Tuple[str, ...],
    registered: Set[str],
    exempt_prefixes: Tuple[str, ...] = EXEMPT_PREFIXES,
    exempt_names: Tuple[str, ...] = EXEMPT_NAMES,
) -> List[str]:
    """Return list of markdown file paths that are not in *registered*."""
    orphans: List[str] = []
    for zone in zones:
        zone_path = Path(zone)
        if not zone_path.is_dir():
            continue
        for md in sorted(zone_path.rglob("*.md")):
            rel = md.as_posix()
            if md.name in exempt_names:
                continue
            if any(rel.startswith(pfx) for pfx in exempt_prefixes):
                continue
            if rel not in registered:
                orphans.append(rel)
    return orphans


# ============================================================================
# CLI
# ============================================================================
def main(argv: List[str] | None = None) -> int:
    import argparse

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--registry",
        default=DEFAULT_REGISTRY,
        help=f"Path to registry TOML (default: {DEFAULT_REGISTRY})",
    )
    parser.add_argument(
        "--zones",
        nargs="*",
        default=list(DEFAULT_ZONES),
        help="Documentation zones to scan (default: docs)",
    )
    args = parser.parse_args(argv)

    registry_path = Path(args.registry)
    if not registry_path.is_file():
        print(f"WARNING: registry not found at {registry_path}, skipping check")
        return 0

    registered = load_registry_paths(registry_path)
    orphans = find_orphans(tuple(args.zones), registered)

    if not orphans:
        print(f"OK: all markdown files are registered ({len(registered)} entries)")
        return 0

    print(f"FAIL: {len(orphans)} orphan file(s) not in registry:")
    for o in orphans[:50]:
        print(f"  {o}")
    if len(orphans) > 50:
        print(f"  ... and {len(orphans) - 50} more")
    return 1


if __name__ == "__main__":
    sys.exit(main())
