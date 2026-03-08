"""Shared constants for policy gate orchestration."""

# ============================================================================
# Imports
# ============================================================================

from di_effect_tooling.lint.text_suffixes import TEXT_SUFFIXES as DEFAULT_TEXT_SUFFIXES
from di_effect_tooling.workflow.policy_runtime import DEFAULT_FAST_STEP_ENV_OVERRIDES

# ============================================================================
# Config
# ============================================================================

POLICY_MODE_ENV = 'DI_EFFECT_POLICY_MODE'
POLICY_DOCS_CHANGED_ENV = 'DI_EFFECT_POLICY_DOCS_CHANGED_ONLY'
POLICY_MYPY_CHANGED_ENV = 'DI_EFFECT_POLICY_MYPY_CHANGED_ONLY'
POLICY_CLI_CHANGED_ENV = 'DI_EFFECT_POLICY_CLI_CHANGED_ONLY'
POLICY_FORMAT_FULL_STRICT_ENV = 'DI_EFFECT_FORMAT_SELECTION_FULL_STRICT'
SECTION_GOVERNANCE_STAGE_ENV = 'DI_EFFECT_SECTION_GOVERNANCE_STAGE'

POLICY_MODE_FAST = 'fast'
POLICY_MODE_LOCAL = 'local'
POLICY_MODE_FULL = 'full'
POLICY_MODE_SCHEDULED = 'scheduled'

SECTION_GOVERNANCE_STAGE_WARN = 'warn'
SECTION_GOVERNANCE_STAGE_CHANGED = 'changed'
SECTION_GOVERNANCE_STAGE_FULL = 'full'
SECTION_GOVERNANCE_STAGES = {
    SECTION_GOVERNANCE_STAGE_WARN,
    SECTION_GOVERNANCE_STAGE_CHANGED,
    SECTION_GOVERNANCE_STAGE_FULL,
}
SECTION_GOVERNANCE_TREND_BASELINE = 'resources/locks/section-governance.baseline.json'

POLICY_MODES = {
    POLICY_MODE_FAST,
    POLICY_MODE_LOCAL,
    POLICY_MODE_FULL,
    POLICY_MODE_SCHEDULED,
}

POLICY_CHANGES_MD_ENV = 'DI_EFFECT_POLICY_CHANGES_MD'

MAX_INLINE_TARGETS = 200
MAX_INLINE_TARGETS_LEN = 6000

CLI_TOOLING_PATHS = {'scripts/_shared/_cli_inventory.py'}

TEXT_SUFFIXES = DEFAULT_TEXT_SUFFIXES

FAST_POLICY_MODES = {POLICY_MODE_FAST, POLICY_MODE_LOCAL}
CLEAR_PYTHONPATH_LABELS = {'Check pipeline specs'}
FAST_STEP_ENV_OVERRIDES = DEFAULT_FAST_STEP_ENV_OVERRIDES
