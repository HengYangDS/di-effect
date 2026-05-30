"""Validate guideline activation route shape.

Responsibility: Keep guideline route steps MECE against the taxonomy owner.
Usage: Called by the agent guide contract checker.
Boundary: Route-shape validation only; document loading and taxonomy membership live in guide.py.
"""

# ============================================================================
# Imports
# ============================================================================

from collections import Counter
from collections.abc import Mapping
from collections.abc import Sequence

from di_effect_tooling.repo.runtime.arguments.namespace import RuntimeNamespace

# ============================================================================
# Public API
# ============================================================================


def collect_guideline_route_issues(
    *,
    memberships: Mapping[str, tuple[str, ...]],
    policy: RuntimeNamespace,
) -> list[str]:
    """Return route-shape issues for the configured guideline taxonomy."""
    route_steps = tuple(policy.GUIDELINE_ROUTE_STEPS)
    route_step_names = tuple(str(getattr(row, 'step', '')).strip() for row in route_steps)
    decision_paths = set(policy.GUIDELINE_DECISION_PATHS)
    route_allowed = decision_paths | set(policy.GUIDELINE_REFERENCE_PATHS)
    route_target_steps, routed_decision_paths, target_issues = _collect_route_target_index(
        route_steps=route_steps,
        route_step_names=route_step_names,
        decision_paths=decision_paths,
    )
    return [
        *_collect_duplicate_step_issues(route_step_names),
        *target_issues,
        *_collect_route_coverage_issues(
            declared_guidelines=set(memberships),
            decision_paths=decision_paths,
            route_allowed=route_allowed,
            route_paths=set(route_target_steps),
            routed_decision_paths=routed_decision_paths,
        ),
    ]


# ============================================================================
# Private Helpers
# ============================================================================


def _collect_duplicate_step_issues(route_step_names: Sequence[str]) -> list[str]:
    issues: list[str] = []
    for step, count in sorted(Counter(name for name in route_step_names if name).items()):
        if count > 1:
            issues.append(
                f'guideline route step {step!r} is declared more than once; '
                'keep activation route steps mutually exclusive'
            )
    return issues


def _collect_route_target_index(
    *,
    route_steps: tuple[object, ...],
    route_step_names: Sequence[str],
    decision_paths: set[str],
) -> tuple[dict[str, str], set[str], list[str]]:
    issues: list[str] = []
    route_target_steps: dict[str, str] = {}
    routed_decision_paths: set[str] = set()
    for step, row in zip(route_step_names, route_steps, strict=True):
        raw_paths = getattr(row, 'paths', ())
        if not isinstance(raw_paths, tuple):
            continue
        for raw_path in raw_paths:
            rel_path = str(raw_path)
            if rel_path in decision_paths:
                routed_decision_paths.add(rel_path)
            previous_step = route_target_steps.get(rel_path)
            if previous_step is None:
                route_target_steps[rel_path] = step
                continue
            issues.append(
                f'{rel_path}: guideline route target appears in both '
                f'{previous_step!r} and {step!r}; keep each route target in exactly one step'
            )
    return route_target_steps, routed_decision_paths, issues


def _collect_route_coverage_issues(
    *,
    declared_guidelines: set[str],
    decision_paths: set[str],
    route_allowed: set[str],
    route_paths: set[str],
    routed_decision_paths: set[str],
) -> list[str]:
    issues: list[str] = []
    for rel_path in sorted(route_paths.difference(declared_guidelines)):
        issues.append(
            f'{rel_path}: guideline route step targets a path outside guideline_taxonomy; '
            'add the path to the taxonomy or remove it from route_steps'
        )
    for rel_path in sorted(route_paths.difference(route_allowed)):
        issues.append(
            f'{rel_path}: guideline route step must point to decision or reference material; '
            'entrypoint, index, and metadata files cannot own the decision route'
        )
    for rel_path in sorted(decision_paths.difference(routed_decision_paths)):
        issues.append(
            f'{rel_path}: guideline decision document is missing from guideline route_steps; '
            'route every decision page exactly once before exposing it through the taxonomy'
        )
    return issues
