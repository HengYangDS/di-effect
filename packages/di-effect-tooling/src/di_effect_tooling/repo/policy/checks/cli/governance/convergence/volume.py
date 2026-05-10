"""Check convergence-volume pressure.

Responsibility: expose convergence-volume inspection as one governance CLI surface.
Usage: invoke through `di-effect repo check governance convergence-volume`.
Boundary: CLI/report orchestration only; git inspection lives in the surface owner.
"""

# ============================================================================
# Imports
# ============================================================================

import os
from typing import Optional
from typing import Sequence
from typing import Union

from di_effect_compat.runtime.attrs import frozen
from di_effect_tooling.cli.reporting.checks.snapshot import run_snapshot_issue_check_cli
from di_effect_tooling.cli.runtime_support.parsing.arguments import (
    parse_compact_cli_args_with_integer_options,
)
from di_effect_tooling.repo.policy.checks.surfaces.governance.convergence.volume.budget import (
    ConvergenceBudget,
)
from di_effect_tooling.repo.policy.checks.surfaces.governance.convergence.volume.control import (
    CHECK_HINT,
)
from di_effect_tooling.repo.policy.checks.surfaces.governance.convergence.volume.control import (
    CHECK_TITLE,
)
from di_effect_tooling.repo.policy.checks.surfaces.governance.convergence.volume.control import (
    CONVERGENCE_STRICT_ENV,
)
from di_effect_tooling.repo.policy.checks.surfaces.governance.convergence.volume.control import (
    build_convergence_budget,
)
from di_effect_tooling.repo.policy.checks.surfaces.governance.convergence.volume.control import (
    collect_convergence_volume_snapshot,
)
from di_effect_tooling.repo.policy.checks.surfaces.governance.convergence.volume.control import (
    convergence_volume_issues,
)
from di_effect_tooling.repo.policy.checks.surfaces.governance.convergence.volume.control import (
    convergence_volume_summary_rows,
)
from di_effect_tooling.repo.policy.checks.surfaces.governance.convergence.volume.control import (
    render_convergence_summary,
)
from di_effect_tooling.repo.policy.checks.surfaces.governance.convergence.volume.records import (
    VolumeSnapshot,
)
from di_effect_tooling.repo.runtime.command_plane_registry.execution.commands import (
    build_command_plane_tool_text,
)
from di_effect_tooling.repo.runtime.paths.root import repo_root

# ============================================================================
# Types and Constants
# ============================================================================

_USAGE = build_command_plane_tool_text('repo.check.governance.convergence-volume', '[OPTIONS]')
_DESCRIPTION = (
    'Report repository line-volume pressure against a git base; use --strict or budgets to fail '
    'when migration growth exceeds the convergence contract.'
)
_TRUTHY_ENV_VALUES = frozenset({'1', 'true', 'yes', 'on'})
_FLAG_OPTIONS = {
    '--strict': ('strict', True),
    '--advisory': ('strict', False),
}
_VALUE_OPTIONS = {
    '--base': 'base_ref',
    '--max-net-lines': 'max_net_lines',
    '--max-changed-files': 'max_changed_files',
    '--max-owner-net-lines': 'max_owner_net_lines',
    '--top': 'top',
}
_INTEGER_VALUE_OPTIONS = {
    '--max-net-lines': 'max_net_lines',
    '--max-changed-files': 'max_changed_files',
    '--max-owner-net-lines': 'max_owner_net_lines',
    '--top': 'top',
}

# ============================================================================
# Private Helpers
# ============================================================================


@frozen
class _ParsedArgs:
    """Parsed convergence-volume CLI arguments."""

    base_ref: str
    budget: ConvergenceBudget
    top: int


def _parse_convergence_args(tokens: Sequence[str]) -> Union[str, _ParsedArgs]:
    parsed = parse_compact_cli_args_with_integer_options(
        tokens,
        flag_options=_FLAG_OPTIONS,
        value_options=_VALUE_OPTIONS,
        integer_value_options=_INTEGER_VALUE_OPTIONS,
        defaults={'strict': _strict_from_env()},
    )
    if isinstance(parsed, str):
        return parsed
    return _ParsedArgs(
        base_ref=str(parsed.values.get('base_ref') or ''),
        budget=build_convergence_budget(
            strict=bool(parsed.values.get('strict', False)),
            integer_values=parsed.integer_values,
        ),
        top=max(0, parsed.integer_values.get('top', 5) or 0),
    )


def _collect_snapshot(parsed: _ParsedArgs) -> VolumeSnapshot:
    return collect_convergence_volume_snapshot(repo_root(), base_ref=parsed.base_ref)


def _strict_from_env() -> bool:
    return str(os.environ.get(CONVERGENCE_STRICT_ENV) or '').strip().lower() in _TRUTHY_ENV_VALUES


# ============================================================================
# Main
# ============================================================================


def main(
    argv: Optional[Sequence[str]] = None,
    *,
    command_name: str = _USAGE,
) -> int:
    """CLI entrypoint."""
    return run_snapshot_issue_check_cli(
        CHECK_TITLE,
        () if argv is None else argv,
        usage=command_name,
        description=_DESCRIPTION,
        parse_args=_parse_convergence_args,
        collect_snapshot=_collect_snapshot,
        collect_issues=lambda snapshot, parsed: convergence_volume_issues(
            snapshot,
            budget=parsed.budget,
        ),
        rows_provider=lambda snapshot, parsed: convergence_volume_summary_rows(
            snapshot,
            top=parsed.top,
        ),
        render_success_detail=lambda snapshot, parsed: render_convergence_summary(
            snapshot,
            top=parsed.top,
        ),
        hint=CHECK_HINT,
    )
