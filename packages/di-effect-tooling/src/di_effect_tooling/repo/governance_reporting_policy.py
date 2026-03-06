"""Governance reporting policy helpers.

Responsibility: Load governance reporting defaults from policy TOML.
Usage: Import constants in governance reporting and scorecard scripts.
Boundary: Parse policy file with safe fallbacks.
"""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

from di_effect_tooling.repo.policy_loader import load_toml_policy_default
from di_effect_tooling.repo.policy_loader import load_toml_policy_override
from di_effect_tooling.repo.policy_loader import normalize_rel_path

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'GOVERNANCE_MAPPING_DOCS_OUTPUT_PATH',
    'GOVERNANCE_MAPPING_OUTPUT_JSON_PATH',
    'GOVERNANCE_MAPPING_OUTPUT_MD_PATH',
    'GOVERNANCE_QUALITY_INVENTORY_EXPECTED_MAX_UNCOVERED_CHECKS',
    'GOVERNANCE_QUALITY_INVENTORY_EXPECTED_MAX_UNCOVERED_RUNS',
    'GOVERNANCE_QUALITY_INVENTORY_HISTORY_PATH',
    'GOVERNANCE_QUALITY_INVENTORY_JSON_PATH',
    'GOVERNANCE_REPORTING_POLICY_DEFAULT_PATH',
    'GOVERNANCE_REPORTING_POLICY_ENV',
    'GOVERNANCE_REPORTING_POLICY_PATH',
    'GOVERNANCE_SCORECARD_MINIMUM_SCORE',
    'GOVERNANCE_SCORECARD_OUTPUT_JSON_PATH',
    'GOVERNANCE_SCORECARD_OUTPUT_MD_PATH',
    'GOVERNANCE_SCORECARD_WEIGHT_DOC',
    'GOVERNANCE_SCORECARD_WEIGHT_MAPPING',
    'GOVERNANCE_SCORECARD_WEIGHT_SECTION',
    'SECTION_GOVERNANCE_ATLAS_PATH',
    'SECTION_GOVERNANCE_BASELINE_PATH',
    'SECTION_GOVERNANCE_CONFIG_PATH',
    'SECTION_GOVERNANCE_HISTORY_PATH',
    'SECTION_GOVERNANCE_HOTSPOT_LIMIT',
    'SECTION_GOVERNANCE_WEEKLY_JSON_PATH',
    'SECTION_GOVERNANCE_WEEKLY_MD_PATH',
]

# ============================================================================
# Types and Constants
# ============================================================================

GOVERNANCE_REPORTING_POLICY_ENV = 'DI_EFFECT_GOVERNANCE_REPORTING_POLICY_PATH'
GOVERNANCE_REPORTING_POLICY_DEFAULT_PATH = Path('.config/tooling/repo/governance_reporting.toml')
GOVERNANCE_REPORTING_POLICY_PATH = GOVERNANCE_REPORTING_POLICY_DEFAULT_PATH.as_posix()

_DEFAULT_SECTION_GOVERNANCE_CONFIG_PATH = ''
_DEFAULT_SECTION_GOVERNANCE_BASELINE_PATH = ''
_DEFAULT_SECTION_GOVERNANCE_ATLAS_PATH = ''
_DEFAULT_SECTION_GOVERNANCE_HISTORY_PATH = ''
_DEFAULT_SECTION_GOVERNANCE_WEEKLY_JSON_PATH = ''
_DEFAULT_SECTION_GOVERNANCE_WEEKLY_MD_PATH = ''
_DEFAULT_SECTION_GOVERNANCE_HOTSPOT_LIMIT = 1

_DEFAULT_MAPPING_OUTPUT_JSON_PATH = ''
_DEFAULT_MAPPING_OUTPUT_MD_PATH = ''
_DEFAULT_MAPPING_DOCS_OUTPUT_PATH = ''

_DEFAULT_QUALITY_INVENTORY_JSON_PATH = ''
_DEFAULT_QUALITY_INVENTORY_HISTORY_PATH = ''
_DEFAULT_QUALITY_INVENTORY_EXPECTED_MAX_UNCOVERED_CHECKS = 1
_DEFAULT_QUALITY_INVENTORY_EXPECTED_MAX_UNCOVERED_RUNS = 1

_DEFAULT_SCORECARD_OUTPUT_JSON_PATH = ''
_DEFAULT_SCORECARD_OUTPUT_MD_PATH = ''
_DEFAULT_SCORECARD_MINIMUM_SCORE = 1
_DEFAULT_SCORECARD_WEIGHT_SECTION = 1
_DEFAULT_SCORECARD_WEIGHT_DOC = 1
_DEFAULT_SCORECARD_WEIGHT_MAPPING = 1
_WEIGHT_MAX = 100

# ============================================================================
# Private Helpers
# ============================================================================


def _as_rel_path(raw: object, *, fallback: str) -> str:
    """Convert path token to normalized relative path.

    Args:
        raw (object): Candidate path token.
        fallback (str): Fallback path token.

    Returns:
        str: Normalized relative path.
    """
    if not isinstance(raw, str):
        return fallback
    token = normalize_rel_path(raw)
    return token if token else fallback


def _as_positive_int(raw: object, *, fallback: int) -> int:
    """Convert integer-like input into positive integer.

    Args:
        raw (object): Candidate integer-like value.
        fallback (int): Fallback integer value.

    Returns:
        int: Parsed positive integer, or fallback.
    """
    if isinstance(raw, int):
        return raw if raw >= 1 else fallback
    if isinstance(raw, str):
        try:
            parsed = int(raw.strip())
        except ValueError:
            return fallback
        return parsed if parsed >= 1 else fallback
    return fallback


def _normalize_weight(raw: object, *, fallback: int) -> int:
    """Normalize score weight to integer range [1, 100].

    Args:
        raw (object): Candidate weight.
        fallback (int): Fallback value.

    Returns:
        int: Normalized weight.
    """
    value = _as_positive_int(raw, fallback=fallback)
    if value > _WEIGHT_MAX:
        return _WEIGHT_MAX
    return value


def _apply_payload(payload: dict) -> None:
    """Apply loaded policy payload to module globals.

    Args:
        payload (dict): Parsed policy payload.
    """
    global SECTION_GOVERNANCE_CONFIG_PATH  # noqa: PLW0603
    global SECTION_GOVERNANCE_BASELINE_PATH  # noqa: PLW0603
    global SECTION_GOVERNANCE_ATLAS_PATH  # noqa: PLW0603
    global SECTION_GOVERNANCE_HISTORY_PATH  # noqa: PLW0603
    global SECTION_GOVERNANCE_WEEKLY_JSON_PATH  # noqa: PLW0603
    global SECTION_GOVERNANCE_WEEKLY_MD_PATH  # noqa: PLW0603
    global SECTION_GOVERNANCE_HOTSPOT_LIMIT  # noqa: PLW0603
    global GOVERNANCE_MAPPING_OUTPUT_JSON_PATH  # noqa: PLW0603
    global GOVERNANCE_MAPPING_OUTPUT_MD_PATH  # noqa: PLW0603
    global GOVERNANCE_MAPPING_DOCS_OUTPUT_PATH  # noqa: PLW0603
    global GOVERNANCE_QUALITY_INVENTORY_JSON_PATH  # noqa: PLW0603
    global GOVERNANCE_QUALITY_INVENTORY_HISTORY_PATH  # noqa: PLW0603
    global GOVERNANCE_QUALITY_INVENTORY_EXPECTED_MAX_UNCOVERED_CHECKS  # noqa: PLW0603
    global GOVERNANCE_QUALITY_INVENTORY_EXPECTED_MAX_UNCOVERED_RUNS  # noqa: PLW0603
    global GOVERNANCE_SCORECARD_OUTPUT_JSON_PATH  # noqa: PLW0603
    global GOVERNANCE_SCORECARD_OUTPUT_MD_PATH  # noqa: PLW0603
    global GOVERNANCE_SCORECARD_MINIMUM_SCORE  # noqa: PLW0603
    global GOVERNANCE_SCORECARD_WEIGHT_SECTION  # noqa: PLW0603
    global GOVERNANCE_SCORECARD_WEIGHT_DOC  # noqa: PLW0603
    global GOVERNANCE_SCORECARD_WEIGHT_MAPPING  # noqa: PLW0603

    section_governance = payload.get('section_governance')
    if isinstance(section_governance, dict):
        SECTION_GOVERNANCE_CONFIG_PATH = _as_rel_path(
            section_governance.get('config_path'),
            fallback=_DEFAULT_SECTION_GOVERNANCE_CONFIG_PATH,
        )
        SECTION_GOVERNANCE_BASELINE_PATH = _as_rel_path(
            section_governance.get('baseline_path'),
            fallback=_DEFAULT_SECTION_GOVERNANCE_BASELINE_PATH,
        )
        SECTION_GOVERNANCE_ATLAS_PATH = _as_rel_path(
            section_governance.get('atlas_path'),
            fallback=_DEFAULT_SECTION_GOVERNANCE_ATLAS_PATH,
        )
        SECTION_GOVERNANCE_HISTORY_PATH = _as_rel_path(
            section_governance.get('history_path'),
            fallback=_DEFAULT_SECTION_GOVERNANCE_HISTORY_PATH,
        )
        SECTION_GOVERNANCE_WEEKLY_JSON_PATH = _as_rel_path(
            section_governance.get('weekly_json_path'),
            fallback=_DEFAULT_SECTION_GOVERNANCE_WEEKLY_JSON_PATH,
        )
        SECTION_GOVERNANCE_WEEKLY_MD_PATH = _as_rel_path(
            section_governance.get('weekly_md_path'),
            fallback=_DEFAULT_SECTION_GOVERNANCE_WEEKLY_MD_PATH,
        )
        SECTION_GOVERNANCE_HOTSPOT_LIMIT = _as_positive_int(
            section_governance.get('hotspot_limit'),
            fallback=_DEFAULT_SECTION_GOVERNANCE_HOTSPOT_LIMIT,
        )

    mapping = payload.get('mapping')
    if isinstance(mapping, dict):
        GOVERNANCE_MAPPING_OUTPUT_JSON_PATH = _as_rel_path(
            mapping.get('output_json_path'),
            fallback=_DEFAULT_MAPPING_OUTPUT_JSON_PATH,
        )
        GOVERNANCE_MAPPING_OUTPUT_MD_PATH = _as_rel_path(
            mapping.get('output_md_path'),
            fallback=_DEFAULT_MAPPING_OUTPUT_MD_PATH,
        )
        GOVERNANCE_MAPPING_DOCS_OUTPUT_PATH = _as_rel_path(
            mapping.get('docs_output_path'),
            fallback=_DEFAULT_MAPPING_DOCS_OUTPUT_PATH,
        )

    quality_inventory = payload.get('quality_inventory')
    if isinstance(quality_inventory, dict):
        GOVERNANCE_QUALITY_INVENTORY_JSON_PATH = _as_rel_path(
            quality_inventory.get('inventory_json_path'),
            fallback=_DEFAULT_QUALITY_INVENTORY_JSON_PATH,
        )
        GOVERNANCE_QUALITY_INVENTORY_HISTORY_PATH = _as_rel_path(
            quality_inventory.get('history_path'),
            fallback=_DEFAULT_QUALITY_INVENTORY_HISTORY_PATH,
        )
        GOVERNANCE_QUALITY_INVENTORY_EXPECTED_MAX_UNCOVERED_CHECKS = _as_positive_int(
            quality_inventory.get('expected_max_uncovered_checks'),
            fallback=_DEFAULT_QUALITY_INVENTORY_EXPECTED_MAX_UNCOVERED_CHECKS,
        )
        GOVERNANCE_QUALITY_INVENTORY_EXPECTED_MAX_UNCOVERED_RUNS = _as_positive_int(
            quality_inventory.get('expected_max_uncovered_runs'),
            fallback=_DEFAULT_QUALITY_INVENTORY_EXPECTED_MAX_UNCOVERED_RUNS,
        )

    scorecard = payload.get('scorecard')
    if isinstance(scorecard, dict):
        GOVERNANCE_SCORECARD_OUTPUT_JSON_PATH = _as_rel_path(
            scorecard.get('output_json_path'),
            fallback=_DEFAULT_SCORECARD_OUTPUT_JSON_PATH,
        )
        GOVERNANCE_SCORECARD_OUTPUT_MD_PATH = _as_rel_path(
            scorecard.get('output_md_path'),
            fallback=_DEFAULT_SCORECARD_OUTPUT_MD_PATH,
        )
        GOVERNANCE_SCORECARD_MINIMUM_SCORE = _normalize_weight(
            scorecard.get('minimum_score'),
            fallback=_DEFAULT_SCORECARD_MINIMUM_SCORE,
        )
        GOVERNANCE_SCORECARD_WEIGHT_SECTION = _normalize_weight(
            scorecard.get('weight_section'),
            fallback=_DEFAULT_SCORECARD_WEIGHT_SECTION,
        )
        GOVERNANCE_SCORECARD_WEIGHT_DOC = _normalize_weight(
            scorecard.get('weight_doc'),
            fallback=_DEFAULT_SCORECARD_WEIGHT_DOC,
        )
        GOVERNANCE_SCORECARD_WEIGHT_MAPPING = _normalize_weight(
            scorecard.get('weight_mapping'),
            fallback=_DEFAULT_SCORECARD_WEIGHT_MAPPING,
        )


# ============================================================================
# Module State
# ============================================================================

SECTION_GOVERNANCE_CONFIG_PATH = _DEFAULT_SECTION_GOVERNANCE_CONFIG_PATH
SECTION_GOVERNANCE_BASELINE_PATH = _DEFAULT_SECTION_GOVERNANCE_BASELINE_PATH
SECTION_GOVERNANCE_ATLAS_PATH = _DEFAULT_SECTION_GOVERNANCE_ATLAS_PATH
SECTION_GOVERNANCE_HISTORY_PATH = _DEFAULT_SECTION_GOVERNANCE_HISTORY_PATH
SECTION_GOVERNANCE_WEEKLY_JSON_PATH = _DEFAULT_SECTION_GOVERNANCE_WEEKLY_JSON_PATH
SECTION_GOVERNANCE_WEEKLY_MD_PATH = _DEFAULT_SECTION_GOVERNANCE_WEEKLY_MD_PATH
SECTION_GOVERNANCE_HOTSPOT_LIMIT = _DEFAULT_SECTION_GOVERNANCE_HOTSPOT_LIMIT
GOVERNANCE_MAPPING_OUTPUT_JSON_PATH = _DEFAULT_MAPPING_OUTPUT_JSON_PATH
GOVERNANCE_MAPPING_OUTPUT_MD_PATH = _DEFAULT_MAPPING_OUTPUT_MD_PATH
GOVERNANCE_MAPPING_DOCS_OUTPUT_PATH = _DEFAULT_MAPPING_DOCS_OUTPUT_PATH
GOVERNANCE_QUALITY_INVENTORY_JSON_PATH = _DEFAULT_QUALITY_INVENTORY_JSON_PATH
GOVERNANCE_QUALITY_INVENTORY_HISTORY_PATH = _DEFAULT_QUALITY_INVENTORY_HISTORY_PATH
GOVERNANCE_QUALITY_INVENTORY_EXPECTED_MAX_UNCOVERED_CHECKS = (
    _DEFAULT_QUALITY_INVENTORY_EXPECTED_MAX_UNCOVERED_CHECKS
)
GOVERNANCE_QUALITY_INVENTORY_EXPECTED_MAX_UNCOVERED_RUNS = (
    _DEFAULT_QUALITY_INVENTORY_EXPECTED_MAX_UNCOVERED_RUNS
)
GOVERNANCE_SCORECARD_OUTPUT_JSON_PATH = _DEFAULT_SCORECARD_OUTPUT_JSON_PATH
GOVERNANCE_SCORECARD_OUTPUT_MD_PATH = _DEFAULT_SCORECARD_OUTPUT_MD_PATH
GOVERNANCE_SCORECARD_MINIMUM_SCORE = _DEFAULT_SCORECARD_MINIMUM_SCORE
GOVERNANCE_SCORECARD_WEIGHT_SECTION = _DEFAULT_SCORECARD_WEIGHT_SECTION
GOVERNANCE_SCORECARD_WEIGHT_DOC = _DEFAULT_SCORECARD_WEIGHT_DOC
GOVERNANCE_SCORECARD_WEIGHT_MAPPING = _DEFAULT_SCORECARD_WEIGHT_MAPPING

_DEFAULT_POLICY_PAYLOAD = load_toml_policy_default(
    default_rel=GOVERNANCE_REPORTING_POLICY_DEFAULT_PATH,
)
if _DEFAULT_POLICY_PAYLOAD is not None:
    _apply_payload(_DEFAULT_POLICY_PAYLOAD)

_DEFAULT_SECTION_GOVERNANCE_CONFIG_PATH = SECTION_GOVERNANCE_CONFIG_PATH
_DEFAULT_SECTION_GOVERNANCE_BASELINE_PATH = SECTION_GOVERNANCE_BASELINE_PATH
_DEFAULT_SECTION_GOVERNANCE_ATLAS_PATH = SECTION_GOVERNANCE_ATLAS_PATH
_DEFAULT_SECTION_GOVERNANCE_HISTORY_PATH = SECTION_GOVERNANCE_HISTORY_PATH
_DEFAULT_SECTION_GOVERNANCE_WEEKLY_JSON_PATH = SECTION_GOVERNANCE_WEEKLY_JSON_PATH
_DEFAULT_SECTION_GOVERNANCE_WEEKLY_MD_PATH = SECTION_GOVERNANCE_WEEKLY_MD_PATH
_DEFAULT_SECTION_GOVERNANCE_HOTSPOT_LIMIT = SECTION_GOVERNANCE_HOTSPOT_LIMIT
_DEFAULT_MAPPING_OUTPUT_JSON_PATH = GOVERNANCE_MAPPING_OUTPUT_JSON_PATH
_DEFAULT_MAPPING_OUTPUT_MD_PATH = GOVERNANCE_MAPPING_OUTPUT_MD_PATH
_DEFAULT_MAPPING_DOCS_OUTPUT_PATH = GOVERNANCE_MAPPING_DOCS_OUTPUT_PATH
_DEFAULT_QUALITY_INVENTORY_JSON_PATH = GOVERNANCE_QUALITY_INVENTORY_JSON_PATH
_DEFAULT_QUALITY_INVENTORY_HISTORY_PATH = GOVERNANCE_QUALITY_INVENTORY_HISTORY_PATH
_DEFAULT_QUALITY_INVENTORY_EXPECTED_MAX_UNCOVERED_CHECKS = GOVERNANCE_QUALITY_INVENTORY_EXPECTED_MAX_UNCOVERED_CHECKS
_DEFAULT_QUALITY_INVENTORY_EXPECTED_MAX_UNCOVERED_RUNS = GOVERNANCE_QUALITY_INVENTORY_EXPECTED_MAX_UNCOVERED_RUNS
_DEFAULT_SCORECARD_OUTPUT_JSON_PATH = GOVERNANCE_SCORECARD_OUTPUT_JSON_PATH
_DEFAULT_SCORECARD_OUTPUT_MD_PATH = GOVERNANCE_SCORECARD_OUTPUT_MD_PATH
_DEFAULT_SCORECARD_MINIMUM_SCORE = GOVERNANCE_SCORECARD_MINIMUM_SCORE
_DEFAULT_SCORECARD_WEIGHT_SECTION = GOVERNANCE_SCORECARD_WEIGHT_SECTION
_DEFAULT_SCORECARD_WEIGHT_DOC = GOVERNANCE_SCORECARD_WEIGHT_DOC
_DEFAULT_SCORECARD_WEIGHT_MAPPING = GOVERNANCE_SCORECARD_WEIGHT_MAPPING

_OVERRIDE_POLICY_PAYLOAD = load_toml_policy_override(
    env_key=GOVERNANCE_REPORTING_POLICY_ENV,
)
if _OVERRIDE_POLICY_PAYLOAD is not None:
    _apply_payload(_OVERRIDE_POLICY_PAYLOAD)
