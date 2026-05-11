"""Module-layout target-resolution policy helpers.

Responsibility: Provide private target and path-exception policy normalization helpers.
Usage: Import from sibling target-resolution modules only.
Boundary: Private policy shaping only; no filesystem inspection or glob matching behavior.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import Tuple

from di_effect_tooling.repo.module_layout.policy_parsing import string_tuple

# ============================================================================
# Private Helpers
# ============================================================================


def _target_specs(policy: dict) -> Tuple[dict, ...]:
    raw = policy.get('targets')
    if not isinstance(raw, list):
        return ()
    specs = []
    for item in raw:
        if isinstance(item, dict):
            specs.append(item)
    return tuple(specs)


def _path_exception_specs(policy: dict) -> Tuple[dict, ...]:
    raw = policy.get('top_level_call_exceptions')
    if not isinstance(raw, list):
        return ()
    specs = []
    for item in raw:
        if isinstance(item, dict):
            specs.append(item)
    return tuple(specs)


def _spec_paths(spec: dict) -> Tuple[str, ...]:
    return string_tuple(spec.get('paths'))
