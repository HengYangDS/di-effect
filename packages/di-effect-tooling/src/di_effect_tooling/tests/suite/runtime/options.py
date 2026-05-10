"""Default test-suite runtime option helpers.

Responsibility: normalize suite runtime options from CLI defaults and environment overrides.
Usage: import from suite runtime orchestration before executing the managed test process.
Boundary: option shaping only; report configuration and registry sync stay elsewhere.
"""

# ============================================================================
# Imports
# ============================================================================

import os
from pathlib import Path
from typing import Iterable
from typing import List
from typing import Optional
from typing import Tuple

from di_effect_stdlib.runtime.parallel import available_cpu_count
from di_effect_tooling.evidence.session import EvidenceSession
from di_effect_tooling.repo.runtime.arguments.namespace import RuntimeNamespace

# ============================================================================
# Types and Constants
# ============================================================================

_KERNEL_CONVERGENCE_CLOSE_FIRST_PYTEST_ARGS = (
    'tests/unit/di_effect_cli/test_command_plane_governance.py',
    'tests/unit/di_effect_cli/test_control_plane_snapshot_projection.py',
    'tests/unit/di_effect_cli/test_run_policy.py',
    'tests/unit/di_effect_cli/test_run_policy_static_checks.py',
    'tests/unit/di_effect_cli/test_run_policy_surface_checks.py',
    'tests/unit/di_effect_cli/test_run_policy_tail.py',
    'tests/unit/di_effect_cli/test_run_policy_tooling_core_authority.py',
    'tests/unit/di_effect_tooling/repo/control_plane/test_convergence.py',
    'tests/unit/di_effect_tooling/repo/policy/cli/test_run_listing.py',
    'tests/unit/di_effect_tooling/repo/policy/profiles/test_runtime.py',
    'tests/unit/di_effect_tooling/repo/policy/checks/cli/governance/policy/test_action_profile_contracts.py',
    'tests/unit/di_effect_tooling/repo/policy/checks/cli/governance/policy/test_directives.py',
    'tests/unit/di_effect_tooling/test_landed_task_retirement.py',
    'tests/unit/di_effect_tooling/test_preserved_local_state.py',
    'tests/unit/di_effect_tooling/repo/task_execution/test_reconcile.py',
    'tests/unit/di_effect_contracts/test_governance_kernel.py',
    'tests/unit/di_effect_governance/test_kernel_effects.py',
)
_KERNEL_CONVERGENCE_CLOSE_FIRST_FALLBACK_PYTEST_ARGS = (
    'tests/unit/di_effect_cli',
    'tests/unit/di_effect_tooling/repo/control_plane',
    'tests/unit/di_effect_tooling/repo/policy',
    'tests/unit/di_effect_tooling/repo/task_execution',
    'tests/unit/di_effect_contracts/test_governance_kernel.py',
    'tests/unit/di_effect_governance/test_kernel_effects.py',
)

# ============================================================================
# Public API
# ============================================================================


def apply_fast_mode(args: RuntimeNamespace) -> None:
    """Apply fast-mode defaults to one parsed suite argument namespace."""
    if not args.fast:
        return
    if args.maxfail is None:
        args.maxfail = 1
    args.no_coverage = True
    args.no_report = True
    args.skip_registry_sync = True


def apply_selection_presets(args: RuntimeNamespace, root: Optional[Path] = None) -> None:
    """Apply tracked suite-selection presets to one parsed suite argument namespace."""
    if not bool(getattr(args, 'kernel_convergence_close_first', False)):
        return
    args.fast = True
    preset_args = kernel_convergence_close_first_pytest_args(root or Path.cwd())
    args.pytest_args = _prepend_unique_tokens(
        preset_args,
        list(getattr(args, 'pytest_args', None) or []),
    )


def kernel_convergence_close_first_pytest_args(root: Optional[Path] = None) -> Tuple[str, ...]:
    """Return existing pytest selectors for the kernel-convergence close-first bundle."""
    selected = _existing_pytest_selectors(
        _KERNEL_CONVERGENCE_CLOSE_FIRST_PYTEST_ARGS,
        root=root,
    )
    if selected:
        return selected
    return _existing_pytest_selectors(
        _KERNEL_CONVERGENCE_CLOSE_FIRST_FALLBACK_PYTEST_ARGS,
        root=root,
    )


def apply_env_workers(args: RuntimeNamespace, evidence: EvidenceSession) -> None:
    """Apply the optional `DI_EFFECT_TEST_WORKERS` environment override."""
    if args.workers is not None:
        return
    raw = os.environ.get('DI_EFFECT_TEST_WORKERS')
    if not raw:
        return
    value = raw.strip()
    if not value:
        return
    if value.lower() == 'auto':
        resolved = available_cpu_count()
        args.workers = max(1, resolved)
        evidence.emit(f'Using DI_EFFECT_TEST_WORKERS=auto -> {args.workers}')
        return
    try:
        resolved = int(value)
    except ValueError:
        evidence.emit(f'Ignoring DI_EFFECT_TEST_WORKERS={raw!r} (not an integer)')
        return
    if resolved < 1:
        evidence.emit(f'Ignoring DI_EFFECT_TEST_WORKERS={raw!r} (must be >= 1)')
        return
    args.workers = resolved
    evidence.emit(f'Using DI_EFFECT_TEST_WORKERS={resolved}')


def apply_env_durations(args: RuntimeNamespace, evidence: EvidenceSession) -> None:
    """Apply the optional `DI_EFFECT_TEST_DURATIONS` environment override."""
    if args.durations is not None:
        return
    raw = os.environ.get('DI_EFFECT_TEST_DURATIONS')
    if not raw:
        return
    value = raw.strip()
    if not value:
        return
    try:
        resolved = int(value)
    except ValueError:
        evidence.emit(f'Ignoring DI_EFFECT_TEST_DURATIONS={raw!r} (not an integer)')
        return
    if resolved < 1:
        evidence.emit(f'Ignoring DI_EFFECT_TEST_DURATIONS={raw!r} (must be >= 1)')
        return
    args.durations = resolved
    evidence.emit(f'Using DI_EFFECT_TEST_DURATIONS={resolved}')


def apply_env_cov_epsilon(args: RuntimeNamespace, evidence: EvidenceSession) -> None:
    """Apply the optional `DI_EFFECT_COV_EPSILON` environment override."""
    raw = os.environ.get('DI_EFFECT_COV_EPSILON')
    if not raw:
        return
    value = raw.strip()
    if not value:
        return
    try:
        resolved = float(value)
    except ValueError:
        evidence.emit(f'Ignoring DI_EFFECT_COV_EPSILON={raw!r} (not a float)')
        return
    if resolved < 0:
        evidence.emit(f'Ignoring DI_EFFECT_COV_EPSILON={raw!r} (must be >= 0)')
        return
    args.cov_epsilon = resolved
    evidence.emit(f'Using DI_EFFECT_COV_EPSILON={resolved}')


def normalize_paths(args: RuntimeNamespace, root: Path) -> None:
    """Normalize configured report and coverage paths relative to the repo root."""
    if args.allure:
        results_dir = _absolute_path(root, args.allure_results_dir)
        report_dir = _absolute_path(root, args.allure_report_dir)
        if results_dir:
            args.allure_results_dir = results_dir
        if report_dir:
            args.allure_report_dir = report_dir
    args.coverage_json = _absolute_path(root, args.coverage_json)
    args.coverage_xml = _absolute_path(root, args.coverage_xml)
    args.junit_xml = _absolute_path(root, args.junit_xml)


# ============================================================================
# Private Helpers
# ============================================================================


def _absolute_path(root: Path, raw: Optional[str]) -> Optional[str]:
    if not raw:
        return None
    path = Path(raw)
    if not path.is_absolute():
        path = root / path
    return str(path)


def _prepend_unique_tokens(primary: Iterable[str], secondary: Iterable[str]) -> List[str]:
    merged: List[str] = []
    seen = set()
    for raw in [*primary, *secondary]:
        token = str(raw or '').strip()
        if not token or token in seen:
            continue
        merged.append(token)
        seen.add(token)
    return merged


def _existing_pytest_selectors(
    selectors: Iterable[str],
    *,
    root: Optional[Path],
) -> Tuple[str, ...]:
    if root is None:
        return tuple(str(selector) for selector in selectors)
    existing = []
    for selector in selectors:
        token = str(selector or '').strip()
        if not token:
            continue
        selector_path = token.split('::', 1)[0]
        if (root / selector_path).exists():
            existing.append(token)
    return tuple(existing)
