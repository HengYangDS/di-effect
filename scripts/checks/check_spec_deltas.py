"""Require spec deltas when code changes."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import Iterable
from typing import List
from typing import Optional

from di_effect_tooling.cli.output import emit_line
from di_effect_tooling.git.commands import git_changed_files
from di_effect_tooling.repo.bootstrap import bootstrap_script
from di_effect_tooling.repo.paths.strings import normalize_slash_path
from di_effect_tooling.repo.root import repo_root

# ============================================================================
# Config
# ============================================================================

SCRIPT_ROOT = bootstrap_script(Path(__file__))

SPEC_PREFIXES = (
    'specs/',
    'changes/',
    'decisions/',
)
CODE_PREFIXES = (
    'packages/',
    'examples/',
    'scripts/',
    'tools/',
    'tests/',
)
IGNORED_PREFIXES = (
    '.config/',
    '.github/',
    '.idea/',
    '.githooks/',
    '.git/',
    'docs/',
    'rules/',
    'var/',
)

# ============================================================================
# Helpers
# ============================================================================


def _normalize_paths(paths: Iterable[str]) -> List[str]:
    """Normalize paths."""
    return [normalize_slash_path(path).lstrip('./') for path in paths]


def _has_prefix(
    paths: Iterable[str],
    prefixes: Iterable[str],
    *,
    ignore: Optional[Iterable[str]] = None,
) -> bool:
    """Return whether prefix."""
    ignore_prefixes = tuple(ignore or ())
    for path in paths:
        if ignore_prefixes and path.startswith(ignore_prefixes):
            continue
        if path.startswith(tuple(prefixes)):
            return True
    return False


# ============================================================================
# Main
# ============================================================================


def main() -> int:
    """CLI entrypoint."""
    root = repo_root()
    changed = git_changed_files(root, base=None, head=None)
    if not changed:
        emit_line('No changed files detected.')
        return 0

    normalized = _normalize_paths(changed)
    spec_touched = _has_prefix(normalized, SPEC_PREFIXES)
    code_touched = _has_prefix(normalized, CODE_PREFIXES, ignore=IGNORED_PREFIXES)

    if not code_touched:
        emit_line('No code changes detected.')
        return 0

    if spec_touched:
        emit_line('Spec delta detected.')
        return 0

    emit_line('Spec delta required for code changes.')
    emit_line('Add a file under specs/, changes/, or decisions/.')
    return 1


if __name__ == '__main__':
    raise SystemExit(main())
