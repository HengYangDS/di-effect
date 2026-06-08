"""Advisory quality policy contracts.

Responsibility: load advisory-quality policy constants from the canonical repository policy TOML.
Usage: import advisory audit modes and diff-coverage defaults from CI/runtime planners.
Boundary: strict policy loading only; no CLI, subprocess, or repo mutation behavior.
"""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import TYPE_CHECKING
from typing import Any
from typing import cast

from di_effect_tooling.repo.runtime.policy.loading import bind_lazy_policy_attributes
from di_effect_tooling.repo.runtime.policy.loading import load_toml_policy_strict
from di_effect_tooling.repo.runtime.policy.paths import normalize_rel_path
from di_effect_tooling.repo.runtime.policy.require_scalar import require_string

# ============================================================================
# Type Checking
# ============================================================================

if TYPE_CHECKING:
    QUALITY_ADVISORY_DIFF_COVERAGE_JSON: Any
    QUALITY_ADVISORY_MODES: Any

# ============================================================================
# Types and Constants
# ============================================================================

QUALITY_ADVISORY_POLICY_ENV = 'DI_EFFECT_LINT_GATES_POLICY_PATH'
QUALITY_ADVISORY_POLICY_DEFAULT_PATH = Path('.config/tooling/repo/lint_gates.toml')
QUALITY_ADVISORY_POLICY_PATH = QUALITY_ADVISORY_POLICY_DEFAULT_PATH.as_posix()
_LAZY_POLICY_ATTRIBUTE_NAMES = (
    'QUALITY_ADVISORY_DIFF_COVERAGE_JSON',
    'QUALITY_ADVISORY_MODES',
)

# ============================================================================
# Private Helpers
# ============================================================================


def _as_modes(raw: object) -> tuple[str, ...]:
    if not isinstance(raw, list):
        raise TypeError(f'Expected list, got {type(raw).__name__}')
    values = []
    for item in raw:
        if not isinstance(item, str):
            raise TypeError(f'Expected list[str], got {type(item).__name__}')
        mode = item.strip().lower()
        if mode:
            values.append(mode)
    return tuple(values)


def _load_policy_payload() -> dict[str, object]:
    return load_toml_policy_strict(
        env_key=QUALITY_ADVISORY_POLICY_ENV,
        default_rel=QUALITY_ADVISORY_POLICY_DEFAULT_PATH,
    )


def _build_policy_values(payload: dict[str, object]) -> dict[str, object]:
    advisory_quality = cast('dict[str, object]', payload['advisory_quality'])
    return {
        'QUALITY_ADVISORY_MODES': _as_modes(advisory_quality['modes']),
        'QUALITY_ADVISORY_DIFF_COVERAGE_JSON': normalize_rel_path(
            require_string(
                advisory_quality['diff_coverage_json'],
                field='advisory_quality.diff_coverage_json',
            )
        ),
    }


def _load_default_policy_values() -> dict[str, object]:
    return _build_policy_values(_load_policy_payload())


# ============================================================================
# Module State
# ============================================================================

_BOUND_POLICY_VALUES = bind_lazy_policy_attributes(
    globals(),
    names=_LAZY_POLICY_ATTRIBUTE_NAMES,
    values_loader=_load_default_policy_values,
)
