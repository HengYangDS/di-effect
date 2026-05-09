"""Config-layout scope and reporting helpers.

Responsibility: resolve changed-scope control-plane inputs and render config-layout reports.
Usage: import scope helpers in config-layout entrypoints and tests.
Boundary: scope detection and presentation only; no config validation rules.
"""

# ============================================================================
# Imports
# ============================================================================

import os
from pathlib import Path
from typing import Callable
from typing import List
from typing import Optional
from typing import Set
from typing import Tuple

from di_effect_tooling.cli.reporting.presentation import render_report
from di_effect_tooling.cli.reporting.presentation import render_section
from di_effect_tooling.git.commands.changes import git_changed_files
from di_effect_tooling.repo.config.layout_runtime.constants.repo.reporting import CHECK_TITLE
from di_effect_tooling.repo.config.layout_runtime.constants.repo.reporting import (
    CONFIG_LAYOUT_HINT_BULLETS,
)
from di_effect_tooling.repo.config.layout_runtime.constants.repo.reporting import (
    CONFIG_LAYOUT_SCOPE_MANIFEST,
)
from di_effect_tooling.repo.config.layout_runtime.constants.repo.reporting import (
    CONFIG_LAYOUT_SCOPE_REPO,
)
from di_effect_tooling.repo.runtime.changed_scope.resolution import control_plane_manifest_requested
from di_effect_tooling.runtime.shape import path_sequence
from di_effect_tooling.runtime.shape import string_sequence

# ============================================================================
# Public API
# ============================================================================


def scope_matches(
    changed_paths: Optional[Set[str]],
    *,
    exact: Tuple[str, ...] = (),
    prefixes: Tuple[str, ...] = (),
) -> bool:
    """Return whether changed scope intersects the requested exact/prefix paths."""
    if changed_paths is None:
        return True
    for path in changed_paths:
        if path in exact:
            return True
        if any(path.startswith(prefix) for prefix in prefixes):
            return True
    return False


def scope_has_python_targets(
    changed_paths: Optional[Set[str]],
    *,
    scan_dirs: object,
    allowed_files: object,
) -> bool:
    """Return whether changed scope touches Python files relevant to a literal scan."""
    if changed_paths is None:
        return True
    prefixes = tuple(path.as_posix().rstrip('/') + '/' for path in path_sequence(scan_dirs))
    allowed = {path.as_posix() for path in path_sequence(allowed_files)}
    for path in changed_paths:
        if not path.endswith(('.py', '.pyi')):
            continue
        if path in allowed or any(path.startswith(prefix) for prefix in prefixes):
            return True
    return False


def render_failure_report(*, issues: List[str], changed_paths: Optional[Set[str]]) -> str:
    """Render one structured config-layout failure report."""
    return render_report(
        CHECK_TITLE,
        [
            render_section(
                'Summary',
                rows=[
                    ('Status', 'failed'),
                    ('Scope', _scope_label(changed_paths)),
                    ('Issues', len(issues)),
                ],
            ),
            render_section('Issues', bullets=issues),
            render_section('Hint', bullets=CONFIG_LAYOUT_HINT_BULLETS),
        ],
    )


def resolve_changed_scope(
    root: Path,
    *,
    git_changed_files_fn: Callable[..., object] = git_changed_files,
) -> Optional[Set[str]]:
    """Return normalized changed-path scope when manifest mode is active."""
    if not _manifest_scope_requested():
        return None
    changed = git_changed_files_fn(root, base=None, head=None)
    if changed is None:
        return None
    return {item.strip().replace('\\', '/') for item in string_sequence(changed) if item.strip()}


# ============================================================================
# Private Helpers
# ============================================================================


def _manifest_scope_requested() -> bool:
    return control_plane_manifest_requested(env=os.environ)


def _scope_label(changed_paths: Optional[Set[str]]) -> str:
    if changed_paths is None:
        return CONFIG_LAYOUT_SCOPE_REPO
    return CONFIG_LAYOUT_SCOPE_MANIFEST
