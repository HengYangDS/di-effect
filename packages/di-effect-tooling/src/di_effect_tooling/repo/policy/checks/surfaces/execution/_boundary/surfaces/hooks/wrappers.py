"""Git-hook execution-boundary scanner.

Responsibility: validate hook wrapper, delegate, and direct delegate-module marker contracts.
Usage: import from execution-boundary orchestration or focused hook tests.
Boundary: hook source reads and marker validation only; no hook execution.
"""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import List
from typing import Optional
from typing import Sequence
from typing import Tuple

import di_effect_tooling.repo.policy.checks.surfaces.execution._boundary.policy.loading as boundary_policy
from di_effect_tooling.repo.policy.checks.surfaces.execution._boundary.sources.python import (
    collect_top_level_absolute_importfrom_paths,
)
from di_effect_tooling.repo.policy.contracts.payloads.text import TextPayloadSpec
from di_effect_tooling.repo.policy.contracts.plans.text import TextValidationPlan
from di_effect_tooling.repo.policy.contracts.plans.text import collect_text_validation_plan_issues
from di_effect_tooling.repo.policy.contracts.validation.suites.rules.markers import MarkerRule
from di_effect_tooling.repo.policy.contracts.validation.suites.text import TextValidationSuite

# ============================================================================
# Types and Constants
# ============================================================================

_HOOK_MODULE_ROOT = Path('.githooks')
_PRE_COMMIT = 'pre-commit'
_PRE_PUSH = 'pre-push'
_HookMarkerContract = Tuple[str, str, Path, Sequence[str]]

# ============================================================================
# Public API
# ============================================================================


def collect_hook_boundary_issues(root: Path) -> List[str]:
    """Validate pre-commit and pre-push docker-boundary markers."""
    return collect_text_validation_plan_issues(root, _hook_marker_plan(root))


# ============================================================================
# Private Helpers
# ============================================================================


def _hook_marker_contracts() -> Tuple[_HookMarkerContract, ...]:
    return (
        (
            _PRE_COMMIT,
            'pre-commit',
            boundary_policy.PRE_COMMIT_HOOK_PATH,
            boundary_policy.PRE_COMMIT_REQUIRED_MARKERS,
        ),
        (
            _PRE_PUSH,
            'pre-push',
            boundary_policy.PRE_PUSH_HOOK_PATH,
            boundary_policy.PRE_PUSH_REQUIRED_MARKERS,
        ),
    )


def _hook_marker_suite() -> TextValidationSuite:
    return TextValidationSuite(
        marker_rules=tuple(
            MarkerRule(
                content_key=key,
                label=label,
                required_markers=required_markers,
            )
            for key, label, _rel_path, required_markers in _hook_marker_contracts()
        )
    )


def _hook_marker_plan(root: Path) -> TextValidationPlan:
    return TextValidationPlan(
        payload_specs=tuple(
            TextPayloadSpec(
                key=key,
                required_paths=(rel_path,),
                optional_paths=_hook_boundary_dependency_paths(root, rel_path),
                missing_label='hook',
            )
            for key, _label, rel_path, _required_markers in _hook_marker_contracts()
        ),
        suite=_hook_marker_suite(),
    )


def _hook_boundary_dependency_paths(root: Path, hook_rel_path: Path) -> Tuple[Path, ...]:
    delegate_path = _resolve_hook_delegate_path(root, hook_rel_path)
    if delegate_path is None or not delegate_path.is_file():
        return ()
    paths = [delegate_path]
    paths.extend(_resolve_delegate_module_paths(root, delegate_path))
    return tuple(paths)


def _resolve_hook_delegate_path(root: Path, hook_rel_path: Path) -> Optional[Path]:
    paths = collect_top_level_absolute_importfrom_paths(
        root,
        root / hook_rel_path,
        module_root=_HOOK_MODULE_ROOT,
    )
    return paths[0] if paths else None


def _resolve_delegate_module_paths(root: Path, module_path: Path) -> List[Path]:
    return list(
        collect_top_level_absolute_importfrom_paths(
            root,
            module_path,
            module_root=_HOOK_MODULE_ROOT,
        )
    )
