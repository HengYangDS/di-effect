#!/usr/bin/env python
"""Check that documentation directory nesting does not exceed the allowed depth.

Scans all directories under a given root (default ``docs``) and reports any
directory whose nesting depth exceeds the configured maximum.  This prevents
the documentation tree from growing into an unnavigable hierarchy.

Exit codes:
    0 – all directories are within the depth limit
    1 – at least one directory exceeds the limit
"""
# ============================================================================
# Imports
# ============================================================================
import sys
from pathlib import Path
from typing import List, Tuple

# ============================================================================
# Constants
# ============================================================================
DEFAULT_ROOT = "docs"
DEFAULT_MAX_DEPTH = 3

# Directories that are exempt from the depth check (relative to root).
EXEMPT_DIRS: Tuple[str, ...] = (
    "_build",
    "_generated",
    "_static",
    "_templates",
    "research",
)


# ============================================================================
# Core logic
# ============================================================================
def find_deep_directories(
    root: Path,
    max_depth: int = DEFAULT_MAX_DEPTH,
    exempt: Tuple[str, ...] = EXEMPT_DIRS,
) -> List[Tuple[Path, int]]:
    """Return ``(path, depth)`` pairs for directories exceeding *max_depth*.

    *depth* is counted as the number of path components between *root*
    (exclusive) and the directory (inclusive).  So ``root/a`` has depth 1,
    ``root/a/b`` has depth 2, etc.
    """
    violations: List[Tuple[Path, int]] = []
    if not root.is_dir():
        return violations

    for dirpath in sorted(root.rglob("*")):
        if not dirpath.is_dir():
            continue
        rel = dirpath.relative_to(root)
        parts = rel.parts
        # Skip exempt top-level directories.
        if parts and parts[0] in exempt:
            continue
        depth = len(parts)
        if depth > max_depth:
            violations.append((rel, depth))
    return violations


# ============================================================================
# CLI
# ============================================================================
def main(argv: List[str] | None = None) -> int:
    import argparse

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--root",
        default=DEFAULT_ROOT,
        help=f"Root directory to scan (default: {DEFAULT_ROOT})",
    )
    parser.add_argument(
        "--max-depth",
        type=int,
        default=DEFAULT_MAX_DEPTH,
        help=f"Maximum allowed nesting depth (default: {DEFAULT_MAX_DEPTH})",
    )
    args = parser.parse_args(argv)

    root = Path(args.root)
    if not root.is_dir():
        print(f"ERROR: root directory does not exist: {root}")
        return 1

    violations = find_deep_directories(root, max_depth=args.max_depth)
    if not violations:
        print(f"OK: all directories under {root} are within depth {args.max_depth}")
        return 0

    print(
        f"FAIL: {len(violations)} director(y/ies) exceed max depth {args.max_depth}:"
    )
    for rel, depth in violations:
        print(f"  depth={depth}  {rel}")
    return 1


if __name__ == "__main__":
    sys.exit(main())
