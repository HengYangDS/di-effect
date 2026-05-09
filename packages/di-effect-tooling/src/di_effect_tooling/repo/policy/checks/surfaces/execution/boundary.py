"""Execution-boundary issue collection orchestration.

Responsibility: collect Docker-first execution-boundary violations from tracked repo surfaces.
Usage: import from package-owned CLI surfaces or focused runtime tests.
Boundary: repository reads and validation only; no script bootstrap or terminal emission.
"""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import Callable
from typing import List
from typing import Tuple

from ._boundary.surfaces.collaboration.profiles import collect_collaboration_profile_issues
from ._boundary.surfaces.hooks.wrappers import collect_hook_boundary_issues
from ._boundary.surfaces.modules.entrypoints import collect_module_execution_entrypoint_issues
from ._boundary.surfaces.pipelines.ci import collect_ci_pipeline_boundary_issues
from ._boundary.surfaces.recipes.justfile import collect_justfile_boundary_issues
from .repo_python_subprocess_env import collect_repo_python_subprocess_env_issues

# ============================================================================
# Types and Constants
# ============================================================================

CHECK_TITLE = 'Execution boundary'
CHECK_HINT = (
    'route host execution through the docker gate, keep repo-module subprocess env explicit, '
    'keep module-executed entrypoints real, and keep agent profile contracts aligned'
)
_Collector = Callable[[Path], List[str]]

# ============================================================================
# Public API
# ============================================================================


def collect_execution_boundary_issues(root: Path) -> List[str]:
    """Collect execution-boundary issues from governed repo surfaces."""
    issues: List[str] = []
    for collector in _boundary_collectors():
        issues.extend(collector(root))
    return issues


# ============================================================================
# Private Helpers
# ============================================================================


def _boundary_collectors() -> Tuple[_Collector, ...]:
    return (
        collect_justfile_boundary_issues,
        collect_hook_boundary_issues,
        collect_ci_pipeline_boundary_issues,
        collect_repo_python_subprocess_env_issues,
        collect_module_execution_entrypoint_issues,
        collect_collaboration_profile_issues,
    )
