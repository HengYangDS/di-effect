"""Check convergence-shape pressure.

Responsibility: expose structural boilerplate pressure as one governance CLI surface.
Usage: invoke through `di-effect repo check governance convergence-shape`.
Boundary: CLI/report orchestration only; source inspection lives in the surface owner.
"""

# ============================================================================
# Imports
# ============================================================================

from collections.abc import Sequence

from di_effect_tooling.cli.reporting.checks.snapshot import run_snapshot_issue_check_cli
from di_effect_tooling.repo.policy.checks.surfaces.governance.convergence.shape import CACHE_ENV
from di_effect_tooling.repo.policy.checks.surfaces.governance.convergence.shape import CACHE_KEY
from di_effect_tooling.repo.policy.checks.surfaces.governance.convergence.shape import (
    CACHE_PATH_ENV,
)
from di_effect_tooling.repo.policy.checks.surfaces.governance.convergence.shape import CACHE_VERSION
from di_effect_tooling.repo.policy.checks.surfaces.governance.convergence.shape import CHECK_HINT
from di_effect_tooling.repo.policy.checks.surfaces.governance.convergence.shape import CHECK_TITLE
from di_effect_tooling.repo.policy.checks.surfaces.governance.convergence.shape import (
    DEFAULT_CACHE_PATH,
)
from di_effect_tooling.repo.policy.checks.surfaces.governance.convergence.shape import (
    ConvergenceShapeSnapshot,
)
from di_effect_tooling.repo.policy.checks.surfaces.governance.convergence.shape import (
    collect_convergence_shape_snapshot,
)
from di_effect_tooling.repo.policy.checks.surfaces.governance.convergence.shape import (
    compute_convergence_shape_fingerprint,
)
from di_effect_tooling.repo.policy.checks.surfaces.governance.convergence.shape import (
    convergence_shape_issues,
)
from di_effect_tooling.repo.policy.checks.surfaces.governance.convergence.shape import (
    convergence_shape_summary_rows,
)
from di_effect_tooling.repo.policy.checks.surfaces.governance.convergence.shape import (
    parse_convergence_shape_args,
)
from di_effect_tooling.repo.policy.checks.surfaces.governance.convergence.shape import (
    render_convergence_shape_summary,
)
from di_effect_tooling.repo.runtime.command_plane_registry.execution.commands import (
    build_command_plane_tool_text,
)
from di_effect_tooling.repo.runtime.paths.root import repo_root

# ============================================================================
# Types and Constants
# ============================================================================

_DESCRIPTION = (
    'Report structural boilerplate pressure that should converge into attrs value objects, '
    'command kernels, and cache/report lifecycle owners.'
)

# ============================================================================
# Definition Bindings
# ============================================================================

_USAGE = build_command_plane_tool_text(
    'repo.check.governance.convergence-shape', '[OPTIONS]', '[SCAN_ROOT ...]'
)

# ============================================================================
# Private Helpers
# ============================================================================


def _collect_snapshot(parsed: object) -> ConvergenceShapeSnapshot:
    root = repo_root()
    scan_roots = tuple(getattr(parsed, 'scan_roots', ()) or ())
    if scan_roots:
        return collect_convergence_shape_snapshot(root, scan_roots=scan_roots)
    return collect_convergence_shape_snapshot(root)


# ============================================================================
# Main
# ============================================================================


def main(
    argv: Sequence[str] | None = None,
    *,
    command_name: str = _USAGE,
) -> int:
    """CLI entrypoint."""
    root = repo_root()
    return run_snapshot_issue_check_cli(
        CHECK_TITLE,
        argv,
        usage=command_name,
        description=_DESCRIPTION,
        parse_args=parse_convergence_shape_args,
        collect_snapshot=_collect_snapshot,
        collect_issues=lambda snapshot, parsed: convergence_shape_issues(
            snapshot,
            budget=parsed.budget,
        ),
        rows_provider=lambda snapshot, _parsed: convergence_shape_summary_rows(snapshot),
        render_success_detail=lambda snapshot, _parsed: render_convergence_shape_summary(snapshot),
        root=root,
        cache_env=CACHE_ENV,
        cache_path_env=CACHE_PATH_ENV,
        default_path=DEFAULT_CACHE_PATH,
        cache_version=CACHE_VERSION,
        cache_key=CACHE_KEY,
        fingerprint_provider=lambda parsed: compute_convergence_shape_fingerprint(
            root,
            scan_roots=parsed.scan_roots,
            budget=parsed.budget,
        ),
        hint=CHECK_HINT,
    )
