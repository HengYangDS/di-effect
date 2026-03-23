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

from pathlib import Path
from types import SimpleNamespace
from typing import List
from typing import Optional
from typing import Tuple

from di_effect_tooling.cli.config import CONFIG_OPTION
from di_effect_tooling.cli.config import CONFIG_SECTION_OPTION
from di_effect_tooling.cli.config import LOG_JSON_OPTION
from di_effect_tooling.cli.config import apply_cli_options
from di_effect_tooling.cli.output import emit_line
from di_effect_tooling.cli.runtime import run_app
from di_effect_tooling.cli.runtime import typer

# ============================================================================
# Config
# ============================================================================

DEFAULT_ROOT = 'docs'
DEFAULT_MAX_DEPTH = 3

# Directories that are exempt from the depth check (relative to root).
EXEMPT_DIRS: Tuple[str, ...] = (
    '_build',
    '_generated',
    '_static',
    '_templates',
    'research',
)

# ============================================================================
# CLI
# ============================================================================

app = typer.Typer(
    help='Check that documentation directory nesting does not exceed the allowed depth.',
    add_completion=False,
)


@app.command()
def run(
    ctx: typer.Context,
    root: str = typer.Option(DEFAULT_ROOT, '--root', help='Root directory to scan.'),
    max_depth: int = typer.Option(
        DEFAULT_MAX_DEPTH,
        '--max-depth',
        help='Maximum allowed nesting depth.',
    ),
    config_path: Optional[str] = CONFIG_OPTION,
    config_section: Optional[str] = CONFIG_SECTION_OPTION,
    log_json: bool = LOG_JSON_OPTION,
) -> int:
    """Run the documentation depth check."""
    args = SimpleNamespace(root=root, max_depth=max_depth)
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
# Helpers
# ============================================================================


def _run(args: SimpleNamespace) -> int:
    """Execute the documentation depth check."""
    root = Path(str(args.root))
    if not root.is_dir():
        emit_line(f'ERROR: root directory does not exist: {root}')
        return 1

    violations = find_deep_directories(root, max_depth=int(args.max_depth))
    if not violations:
        emit_line(f'OK: all directories under {root} are within depth {int(args.max_depth)}')
        return 0

    emit_line(f'FAIL: {len(violations)} director(y/ies) exceed max depth {int(args.max_depth)}:')
    for rel, depth in violations:
        emit_line(f'  depth={depth}  {rel}')
    return 1


def main(argv: Optional[List[str]] = None) -> int:
    """CLI entrypoint."""
    if argv is not None:
        import sys

        sys.argv = [sys.argv[0], *list(argv)]
    return run_app(app)


if __name__ == '__main__':
    raise SystemExit(main())
