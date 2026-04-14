"""Shared lint/doc gate policy loaded from repository config.

Responsibility: Centralize scope and strictness defaults for lint/doc scripts.
Usage: Import constants in scripts to avoid duplicated hardcoded defaults.
Boundary: Parse policy file with strict validation.
"""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import Tuple

from di_effect_tooling.lint._gate_policy_sections import _policy_constants
from di_effect_tooling.repo.policy_loader import load_toml_policy_strict

# ============================================================================
# Types and Constants
# ============================================================================

LINT_GATES_POLICY_ENV = 'DI_EFFECT_LINT_GATES_POLICY_PATH'
LINT_GATES_POLICY_DEFAULT_PATH = Path('.config/tooling/repo/lint_gates.toml')
LINT_GATES_POLICY_PATH = LINT_GATES_POLICY_DEFAULT_PATH.as_posix()

# Standardized policy gate modes (populated from TOML)
POLICY_GATE_BANDIT_MODES: Tuple[str, ...]
POLICY_GATE_DEPTRY_MODES: Tuple[str, ...]
POLICY_GATE_IMPORT_LINTER_MODES: Tuple[str, ...]
POLICY_GATE_PIP_AUDIT_MODES: Tuple[str, ...]
QUALITY_ADVISORY_MODES: Tuple[str, ...]
QUALITY_INVENTORY_COVERAGE_MODES: Tuple[str, ...]
QUALITY_INVENTORY_POLICY_MODES: Tuple[str, ...]
QUALITY_STRICT_AUDIT_MODES: Tuple[str, ...]

# ============================================================================
# Module State
# ============================================================================

_POLICY_PAYLOAD = load_toml_policy_strict(
    env_key=LINT_GATES_POLICY_ENV,
    default_rel=LINT_GATES_POLICY_DEFAULT_PATH,
)
_POLICY_CONSTANTS = _policy_constants(_POLICY_PAYLOAD)
for _policy_name, _policy_value in _POLICY_CONSTANTS.items():
    globals()[_policy_name] = _policy_value

_LINT_POLICY_LOADED = True
