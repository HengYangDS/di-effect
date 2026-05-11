"""Quality-tool inventory coverage policy runtime."""

# ============================================================================
# Imports
# ============================================================================

import json
from pathlib import Path
from typing import Dict
from typing import List
from typing import Optional
from typing import Set
from typing import Tuple
from typing import cast

from di_effect_stdlib.config.loaders.formats.json.load import load_json_mapping
from di_effect_stdlib.io.paths import format_path
from di_effect_tooling.cli.reporting.checks.report import emit_check_error
from di_effect_tooling.cli.reporting.checks.report import emit_check_notice
from di_effect_tooling.cli.reporting.checks.report import emit_check_success
from di_effect_tooling.cli.reporting.output import emit_report
from di_effect_tooling.cli.reporting.presentation import render_report
from di_effect_tooling.cli.reporting.presentation import render_section
from di_effect_tooling.lint.gate_policy import (
    QUALITY_INVENTORY_COVERAGE_ALLOWED_UNCOVERED_CHECK_GROUPS,
)
from di_effect_tooling.lint.gate_policy import QUALITY_INVENTORY_COVERAGE_ALLOWED_UNCOVERED_CHECKS
from di_effect_tooling.lint.gate_policy import (
    QUALITY_INVENTORY_COVERAGE_ALLOWED_UNCOVERED_RUN_GROUPS,
)
from di_effect_tooling.lint.gate_policy import QUALITY_INVENTORY_COVERAGE_ALLOWED_UNCOVERED_RUNS
from di_effect_tooling.lint.gate_policy import QUALITY_INVENTORY_COVERAGE_MAX_UNCOVERED_CHECKS
from di_effect_tooling.lint.gate_policy import QUALITY_INVENTORY_COVERAGE_MAX_UNCOVERED_RUNS
from di_effect_tooling.lint.gate_policy import QUALITY_INVENTORY_OUTPUT_JSON
from di_effect_tooling.repo.quality_tool_inventory._surface_planes import (
    QUALITY_TOOL_SURFACE_GROUP_ORDER,
)
from di_effect_tooling.repo.quality_tool_inventory._surface_planes import (
    QUALITY_TOOL_SURFACE_GROUP_RULES,
)
from di_effect_tooling.repo.quality_tool_inventory.text import string_list
from di_effect_tooling.repo.quality_tool_inventory.text import string_set
from di_effect_tooling.repo.runtime.arguments.namespace import RuntimeNamespace
from di_effect_tooling.repo.runtime.paths.root import repo_root
from di_effect_tooling.repo.runtime.surface_registry.projection import canonical_surface_source_path

# ============================================================================
# Types and Constants
# ============================================================================

DEFAULT_INVENTORY_PATH = QUALITY_INVENTORY_OUTPUT_JSON
DEFAULT_MAX_UNCOVERED_CHECKS = QUALITY_INVENTORY_COVERAGE_MAX_UNCOVERED_CHECKS
DEFAULT_MAX_UNCOVERED_RUNS = QUALITY_INVENTORY_COVERAGE_MAX_UNCOVERED_RUNS
_BACKEND_GAP_VIOLATION = (
    'Found principle-declared backends without active evidence or central exception.'
)
_FAILURE_HINT = 'update the quality inventory, the explicit allowlists, the central exception registry, or the uncovered-count thresholds together so the policy stays intentional'
_SURFACE_GROUP_ORDER_INDEX = {
    group: index for index, group in enumerate(QUALITY_TOOL_SURFACE_GROUP_ORDER)
}
_COVERAGE_LANES = ('check', 'run')
_LANE_ALLOWLIST_FIELDS = {
    'check': (
        'QUALITY_INVENTORY_COVERAGE_ALLOWED_UNCOVERED_CHECKS',
        QUALITY_INVENTORY_COVERAGE_ALLOWED_UNCOVERED_CHECKS,
        'QUALITY_INVENTORY_COVERAGE_ALLOWED_UNCOVERED_CHECK_GROUPS',
        QUALITY_INVENTORY_COVERAGE_ALLOWED_UNCOVERED_CHECK_GROUPS,
    ),
    'run': (
        'QUALITY_INVENTORY_COVERAGE_ALLOWED_UNCOVERED_RUNS',
        QUALITY_INVENTORY_COVERAGE_ALLOWED_UNCOVERED_RUNS,
        'QUALITY_INVENTORY_COVERAGE_ALLOWED_UNCOVERED_RUN_GROUPS',
        QUALITY_INVENTORY_COVERAGE_ALLOWED_UNCOVERED_RUN_GROUPS,
    ),
}

# ============================================================================
# Public API
# ============================================================================


def group_quality_tool_inventory_path(path: str) -> str:
    """Return one capability-oriented group key for an uncovered surface path."""
    normalized = str(path or '').strip().replace('\\', '/')
    canonical_path = canonical_surface_source_path(normalized) or (
        normalized if normalized.startswith('packages/') else ''
    )
    return (
        next(
            (
                rule.group
                for rule in QUALITY_TOOL_SURFACE_GROUP_RULES
                if canonical_path
                and any(canonical_path.startswith(prefix) for prefix in rule.canonical_prefixes)
            ),
            '',
        )
        or Path(canonical_path or normalized).stem
    )


def find_unknown_quality_tool_inventory_paths(
    paths: List[str],
    *,
    allowed_paths: Set[str],
    allowed_groups: Set[str],
) -> List[str]:
    """Return uncovered paths not allowed by explicit path or semantic group."""
    return [
        path
        for path in sorted(paths)
        if path not in allowed_paths
        and group_quality_tool_inventory_path(path) not in allowed_groups
    ]


def render_quality_tool_inventory_coverage_failure_report(  # noqa: PLR0913
    *,
    inventory_path: Path,
    root: Path,
    uncovered_checks: List[str],
    uncovered_runs: List[str],
    missing_backend_ids: List[str],
    excepted_backend_ids: List[str],
    unknown_checks: List[str],
    unknown_runs: List[str],
    violations: List[str],
    max_uncovered_checks: int,
    max_uncovered_runs: int,
    warn_only: bool,
) -> str:
    """Render one structured quality-tool inventory coverage failure report."""
    lanes = [
        _coverage_lane(
            lane,
            uncovered=uncovered,
            unknown=unknown,
            max_uncovered=max_uncovered,
        )
        for lane, uncovered, unknown, max_uncovered in (
            ('check', uncovered_checks, unknown_checks, max_uncovered_checks),
            ('run', uncovered_runs, unknown_runs, max_uncovered_runs),
        )
    ]
    return render_report(
        'Quality tooling inventory coverage',
        [
            render_section(
                'Summary',
                rows=[
                    ('Status', 'failed'),
                    ('Inventory', format_path(inventory_path, root)),
                    ('Warn only', warn_only),
                    ('Issues', len(violations)),
                    *[row for lane in lanes for row in lane.summary_rows],
                    ('Missing principle backends', len(missing_backend_ids)),
                    ('Excepted principle backends', len(excepted_backend_ids)),
                ],
            ),
            render_section('Violations', bullets=violations),
            *[
                render_section(title, bullets=bullets)
                for lane in lanes
                for title, bullets in (
                    (lane.uncovered_title, lane.grouped_bullets),
                    (lane.unknown_title, lane.unknown_bullets),
                )
                if bullets
            ],
            *[
                render_section(title, bullets=sorted(values))
                for title, values in (
                    ('Missing principle backends', missing_backend_ids),
                    ('Excepted principle backends', excepted_backend_ids),
                )
                if values
            ],
            render_section('Hint', bullets=[_FAILURE_HINT]),
        ],
    )


def run_quality_tool_inventory_coverage_check(
    args: RuntimeNamespace,
    *,
    root: Optional[Path] = None,
) -> int:
    """Execute quality-tool inventory coverage checks."""
    current_root = repo_root() if root is None else root
    inventory_path = Path(args.inventory)
    if not inventory_path.is_absolute():
        inventory_path = current_root / inventory_path
    try:
        coverage, principle_backend_summary = _coverage_payload(inventory_path)
    except FileNotFoundError:
        return _emit_coverage_error(
            f'inventory file not found: {format_path(inventory_path, current_root)}'
        )
    except json.JSONDecodeError as exc:
        return _emit_coverage_error(
            f'invalid JSON in {format_path(inventory_path, current_root)}: {exc}'
        )
    except OSError as exc:
        return _emit_coverage_error(
            f'failed to read {format_path(inventory_path, current_root)}: {exc}'
        )
    except KeyError:
        return _emit_coverage_error(
            f'missing surface_coverage in {format_path(inventory_path, current_root)}'
        )

    lanes = [
        _coverage_lane(
            lane,
            uncovered=string_list(coverage.get(f'uncovered_{lane}_surfaces')),
            max_uncovered=int(getattr(args, f'max_uncovered_{lane}s')),
        )
        for lane in _COVERAGE_LANES
    ]
    missing_backend_ids = string_list(principle_backend_summary.get('missing_backend_ids'))
    excepted_backend_ids = string_list(principle_backend_summary.get('excepted_backend_ids'))
    violations = (
        [message for lane in lanes for message in lane.allowlist_violations]
        + [message for lane in lanes for message in lane.count_violations]
        + ([_BACKEND_GAP_VIOLATION] if missing_backend_ids else [])
    )
    if not violations:
        emit_check_success(
            'Quality tooling inventory coverage',
            detail='{}, backend gaps {}, excepted backends {}.'.format(
                ', '.join(lane.success_detail for lane in lanes),
                len(missing_backend_ids),
                len(excepted_backend_ids),
            ),
        )
        return 0

    emit_report(
        render_quality_tool_inventory_coverage_failure_report(
            inventory_path=inventory_path,
            root=current_root,
            missing_backend_ids=missing_backend_ids,
            excepted_backend_ids=excepted_backend_ids,
            violations=violations,
            warn_only=bool(args.warn_only),
            **{key: value for lane in lanes for key, value in lane.report_kwargs},
        ),
        level='error',
    )
    if args.warn_only:
        emit_check_notice(
            'Quality tooling inventory coverage',
            notice='warn-only enabled; report did not fail',
        )
        return 0
    return 1


# ============================================================================
# Private Helpers
# ============================================================================


def _coverage_payload(path: Path) -> Tuple[Dict[str, object], Dict[str, object]]:
    if not path.exists():
        raise FileNotFoundError(str(path))
    payload = load_json_mapping(path)
    coverage = payload.get('surface_coverage')
    if not isinstance(coverage, dict):
        raise KeyError('surface_coverage')
    coverage_mapping = cast(Dict[str, object], coverage)
    summary = payload.get('principle_tool_backends')
    if isinstance(summary, dict):
        summary_mapping = cast(Dict[str, object], summary)
        summary = summary_mapping.get('summary')
    return coverage_mapping, cast(Dict[str, object], summary) if isinstance(summary, dict) else {}


def _emit_coverage_error(reason: str) -> int:
    emit_check_error('Quality tooling inventory coverage', reason=reason)
    return 2


def _coverage_lane(
    lane: str,
    *,
    uncovered: List[str],
    max_uncovered: int,
    unknown: Optional[List[str]] = None,
) -> RuntimeNamespace:
    path_field, default_paths, group_field, default_groups = _LANE_ALLOWLIST_FIELDS[lane]
    unknown_paths = (
        sorted(unknown)
        if unknown is not None
        else find_unknown_quality_tool_inventory_paths(
            uncovered,
            allowed_paths=string_set(globals().get(path_field, default_paths)),
            allowed_groups=string_set(globals().get(group_field, default_groups)),
        )
    )
    grouped: Dict[str, List[str]] = {}
    for path in sorted(uncovered):
        grouped.setdefault(group_quality_tool_inventory_path(path), []).append(path)
    uncovered_title = f'Uncovered {lane} surfaces'
    return RuntimeNamespace(
        uncovered_title=uncovered_title,
        unknown_title=f'Unknown uncovered {lane} surfaces',
        grouped_bullets=[
            '\n'.join([f'{group} ({len(values)})', *[f'  - {path}' for path in values]])
            for group, values in sorted(
                grouped.items(),
                key=lambda item: (
                    _SURFACE_GROUP_ORDER_INDEX.get(item[0], len(_SURFACE_GROUP_ORDER_INDEX)),
                    item[0],
                ),
            )
        ],
        unknown_bullets=unknown_paths,
        summary_rows=[
            (uncovered_title, len(uncovered)),
            (f'Allowed uncovered {lane} surfaces', max_uncovered),
            (f'Unknown uncovered {lane} surfaces', len(unknown_paths)),
        ],
        allowlist_violations=(
            [f'Found {uncovered_title.lower()} not in allowlist.'] if unknown_paths else []
        ),
        count_violations=(
            [f'{uncovered_title} count {len(uncovered)} exceeds max {max_uncovered}.']
            if len(uncovered) > max_uncovered
            else []
        ),
        success_detail=f'{uncovered_title.lower()} {len(uncovered)}/{max_uncovered}',
        report_kwargs=(
            (f'uncovered_{lane}s', uncovered),
            (f'unknown_{lane}s', unknown_paths),
            (f'max_uncovered_{lane}s', max_uncovered),
        ),
    )
