"""Regression guard for active public command-surface residue."""

# ============================================================================
# Imports
# ============================================================================

import re
from pathlib import Path
from typing import List

from di_effect_tooling.repo.runtime.paths.root import resolve_repo_root

# ============================================================================
# Test Data
# ============================================================================

_REPO_ROOT = resolve_repo_root(__file__)
_ACTIVE_SURFACE_ROOTS = (
    Path('docs'),
    Path('.config'),
    Path('README.md'),
    Path('AGENTS.md'),
    Path('justfile'),
    Path('tools'),
)
_EXCLUDED_PREFIXES = (
    'docs/planning/archive/',
    'docs/studies/archive/',
    'docs/guides/reference/archive/',
)
_EXCLUDED_EXACT = {
    'docs/operations/release/CHANGELOG.md',
}
_REPO_OWNED_MODULE_PATTERN = re.compile(
    r'python -m ((?:di_effect_tooling|di_effect_cli|scripts)\.[A-Za-z0-9_\.]+)'
)

# ============================================================================
# Private Helpers
# ============================================================================


def _collect_repo_owned_module_command_hits() -> List[str]:
    """Return active public-surface residue hits for repo-owned module commands."""
    hits: List[str] = []
    for target in _ACTIVE_SURFACE_ROOTS:
        abs_target = _REPO_ROOT / target
        paths = (
            [abs_target]
            if abs_target.is_file()
            else [path for path in abs_target.rglob('*') if path.is_file()]
        )
        for path in paths:
            rel = path.relative_to(_REPO_ROOT).as_posix()
            if rel in _EXCLUDED_EXACT or any(
                rel.startswith(prefix) for prefix in _EXCLUDED_PREFIXES
            ):
                continue
            try:
                lines = path.read_text(encoding='utf-8').splitlines()
            except UnicodeDecodeError:
                continue
            for line_no, line in enumerate(lines, start=1):
                if _REPO_OWNED_MODULE_PATTERN.search(line):
                    hits.append(f'{rel}:{line_no}: {line.strip()}')
    return hits


# ============================================================================
# Tests
# ============================================================================


def test_active_public_surfaces_do_not_advertise_repo_owned_module_commands() -> None:
    assert _collect_repo_owned_module_command_hits() == []
