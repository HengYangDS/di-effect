"""Validate quality tooling inventory coverage and thresholds."""

# ============================================================================
# Imports
# ============================================================================

import json
from pathlib import Path
from types import SimpleNamespace
from typing import Dict
from typing import List
from typing import Optional
from typing import Set
from typing import Tuple

from di_effect_stdlib.io.text import read_text
from di_effect_tooling.cli.config import CONFIG_OPTION
from di_effect_tooling.cli.config import CONFIG_SECTION_OPTION
from di_effect_tooling.cli.config import LOG_JSON_OPTION
from di_effect_tooling.cli.config import apply_cli_options
from di_effect_tooling.cli.output import emit_line
from di_effect_tooling.cli.runtime import run_app
from di_effect_tooling.cli.runtime import typer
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
from di_effect_tooling.repo.bootstrap import bootstrap_script
from di_effect_tooling.repo.root import repo_root

# ============================================================================
# Config
# ============================================================================

SCRIPT_ROOT = bootstrap_script(Path(__file__))

_UNCOVERED_RUN_GROUP_MEMBERS = {
    'run.analysis': (
        'scripts/run/run_grimp.py',
        'scripts/run/run_pyan.py',
        'scripts/run/run_pydeps.py',
        'scripts/run/run_pyreverse.py',
    ),
    'run.docs_rendering': (
        'scripts/run/run_agentic_mermaid_ci_gate.py',
        'scripts/run/run_mermaid_render.py',
    ),
    'run.integration': (
        'scripts/run/run_integration_stack.py',
        'scripts/run/run_integration_suite.py',
    ),
    'run.operational': (
        'scripts/run/run_architecture_graphs.py',
        'scripts/run/run_ide_apply.py',
        'scripts/run/run_mcp_inspector.py',
        'scripts/run/run_public_api_inventory.py',
        'scripts/run/run_wsgi_service.py',
    ),
    'run.scenario': (
        'scripts/run/run_daily_snapshots.py',
        'scripts/run/run_data_platform_golden_path.py',
    ),
    'run.testing': (
        'scripts/run/run_benchmarks.py',
        'scripts/run/run_mutation_tests.py',
    ),
}

_GROUP_OVERRIDES = {
    path: group for group, members in _UNCOVERED_RUN_GROUP_MEMBERS.items() for path in members
}

_GROUP_ORDER = (
    'checks.docs',
    'checks.policy',
    'run.analysis',
    'run.docs_rendering',
    'run.integration',
    'run.operational',
    'run.scenario',
    'run.testing',
    'run.other',
)

_DEFAULTS = SimpleNamespace(
    inventory=QUALITY_INVENTORY_OUTPUT_JSON,
    max_uncovered_checks=QUALITY_INVENTORY_COVERAGE_MAX_UNCOVERED_CHECKS,
    max_uncovered_runs=QUALITY_INVENTORY_COVERAGE_MAX_UNCOVERED_RUNS,
    warn_only=False,
)

# ============================================================================
# CLI
# ============================================================================

app = typer.Typer(help='Validate quality tooling inventory coverage.', add_completion=False)


@app.command()
def run(
    ctx: typer.Context,
    inventory: str = typer.Option(
        _DEFAULTS.inventory,
        '--inventory',
        help='Quality tooling inventory JSON path.',
    ),
    max_uncovered_checks: int = typer.Option(
        _DEFAULTS.max_uncovered_checks,
        '--max-uncovered-checks',
        help='Maximum allowed uncovered scripts/checks count.',
    ),
    max_uncovered_runs: int = typer.Option(
        _DEFAULTS.max_uncovered_runs,
        '--max-uncovered-runs',
        help='Maximum allowed uncovered scripts/run count.',
    ),
    warn_only: bool = typer.Option(
        _DEFAULTS.warn_only,
        '--warn-only',
        help='Report violations without failing.',
    ),
    config_path: Optional[str] = CONFIG_OPTION,
    config_section: Optional[str] = CONFIG_SECTION_OPTION,
    log_json: bool = LOG_JSON_OPTION,
) -> int:
    """Run inventory coverage validation."""
    args = SimpleNamespace(
        inventory=inventory,
        max_uncovered_checks=max_uncovered_checks,
        max_uncovered_runs=max_uncovered_runs,
        warn_only=warn_only,
    )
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
# Helpers
# ============================================================================


def _load_inventory(path: Path) -> Dict[str, object]:
    """Load quality tooling inventory JSON payload."""
    if not path.exists():
        raise FileNotFoundError(str(path))
    payload = json.loads(read_text(path, encoding='utf-8', errors='replace'))
    return payload if isinstance(payload, dict) else {}


def _list_value(payload: Dict[str, object], key: str) -> List[str]:
    """Return list of string values for a key."""
    value = payload.get(key)
    if not isinstance(value, list):
        return []
    items: List[str] = []
    for item in value:
        if not isinstance(item, str):
            continue
        token = item.strip()
        if token:
            items.append(token)
    return items


def _group_key(path: str) -> str:
    """Return an inventory group key for an uncovered script path."""
    rel = path.replace('\\', '/')
    override = _GROUP_OVERRIDES.get(rel)
    if override:
        return override
    name = Path(rel).name
    stem = Path(rel).stem
    if rel.startswith('scripts/checks/check_doc_'):
        return 'checks.docs'
    if rel.startswith('scripts/checks/check_'):
        return 'checks.policy'
    if rel.startswith('scripts/run/run_'):
        if any(token in name for token in ('benchmark', 'mutation')):
            return 'run.testing'
        if any(token in name for token in ('pydeps', 'pyan', 'pyreverse', 'grimp')):
            return 'run.analysis'
        if any(token in name for token in ('snapshot', 'golden', 'workflow', 'pipeline')):
            return 'run.scenario'
        if 'integration' in name:
            return 'run.integration'
        if 'mermaid' in name or 'doc' in name:
            return 'run.docs_rendering'
        return 'run.other'
    return stem


def _group_paths(paths: List[str]) -> Dict[str, List[str]]:
    """Group paths into stable categories."""
    grouped: Dict[str, List[str]] = {}
    for path in sorted(paths):
        key = _group_key(path)
        grouped.setdefault(key, []).append(path)
    return grouped


def _group_sort_key(group: str) -> Tuple[int, str]:
    """Return a stable, capability-oriented sort key for grouped output."""
    try:
        return (_GROUP_ORDER.index(group), group)
    except ValueError:
        return (len(_GROUP_ORDER), group)


def _emit_grouped(label: str, paths: List[str]) -> None:
    """Emit grouped path report."""
    if not paths:
        emit_line('{0}: none'.format(label))
        return
    emit_line('{0}: {1}'.format(label, len(paths)))
    grouped = _group_paths(paths)
    for group in sorted(grouped, key=_group_sort_key):
        emit_line('- {0} ({1})'.format(group, len(grouped[group])))
        for path in grouped[group]:
            emit_line('  - {0}'.format(path))


def _find_unknown_paths(
    paths: List[str],
    *,
    allowed_paths: Set[str],
    allowed_groups: Set[str],
) -> List[str]:
    """Return uncovered paths not allowed by explicit path or semantic group."""
    unknown: List[str] = []
    for path in sorted(paths):
        if path in allowed_paths:
            continue
        if _group_key(path) in allowed_groups:
            continue
        unknown.append(path)
    return unknown


def _run(args: SimpleNamespace) -> int:
    """Execute inventory coverage checks."""
    root = repo_root()
    inventory_path = Path(args.inventory)
    if not inventory_path.is_absolute():
        inventory_path = root / inventory_path
    payload = _load_inventory(inventory_path)
    coverage = payload.get('script_coverage')
    if not isinstance(coverage, dict):
        emit_line('Missing script_coverage in quality inventory payload.')
        return 1

    uncovered_checks = _list_value(coverage, 'uncovered_check_scripts')
    uncovered_runs = _list_value(coverage, 'uncovered_run_scripts')
    allowed_checks = set(QUALITY_INVENTORY_COVERAGE_ALLOWED_UNCOVERED_CHECKS)
    allowed_check_groups = set(QUALITY_INVENTORY_COVERAGE_ALLOWED_UNCOVERED_CHECK_GROUPS)
    allowed_runs = set(QUALITY_INVENTORY_COVERAGE_ALLOWED_UNCOVERED_RUNS)
    allowed_run_groups = set(QUALITY_INVENTORY_COVERAGE_ALLOWED_UNCOVERED_RUN_GROUPS)

    unknown_checks = _find_unknown_paths(
        uncovered_checks,
        allowed_paths=allowed_checks,
        allowed_groups=allowed_check_groups,
    )
    unknown_runs = _find_unknown_paths(
        uncovered_runs,
        allowed_paths=allowed_runs,
        allowed_groups=allowed_run_groups,
    )
    check_over_limit = len(uncovered_checks) > int(args.max_uncovered_checks)
    run_over_limit = len(uncovered_runs) > int(args.max_uncovered_runs)

    _emit_grouped('Uncovered scripts/checks', uncovered_checks)
    _emit_grouped('Uncovered scripts/run', uncovered_runs)

    violations: List[str] = []
    if unknown_checks:
        violations.append('Found uncovered checks not in allowlist.')
    if unknown_runs:
        violations.append('Found uncovered run scripts not in allowlist.')
    if check_over_limit:
        violations.append(
            'Uncovered checks count {0} exceeds max {1}.'.format(
                len(uncovered_checks),
                int(args.max_uncovered_checks),
            )
        )
    if run_over_limit:
        violations.append(
            'Uncovered run scripts count {0} exceeds max {1}.'.format(
                len(uncovered_runs),
                int(args.max_uncovered_runs),
            )
        )

    if not violations:
        emit_line('Quality tooling inventory coverage check passed.')
        return 0

    emit_line('Quality tooling inventory coverage violations:')
    for message in violations:
        emit_line('- {0}'.format(message))
    if unknown_checks:
        emit_line('Unknown uncovered checks:')
        for path in unknown_checks:
            emit_line('- {0}'.format(path))
    if unknown_runs:
        emit_line('Unknown uncovered run scripts:')
        for path in unknown_runs:
            emit_line('- {0}'.format(path))
    if args.warn_only:
        emit_line('warn-only enabled; not failing.')
        return 0
    return 1


# ============================================================================
# Main
# ============================================================================


def main() -> int:
    """CLI entrypoint."""
    return run_app(app)


if __name__ == '__main__':
    raise SystemExit(main())
