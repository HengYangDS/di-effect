"""Governance reporting policy helpers.

Responsibility: Load governance reporting settings from policy TOML.
Usage: Import constants in governance reporting and scorecard scripts.
Boundary: Parse policy file with strict validation.
"""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import Optional

from di_effect_tooling.repo.policy_loader import load_toml_policy_strict
from di_effect_tooling.repo.policy_loader import normalize_rel_path

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'GOVERNANCE_REFLECTION_OUTPUT_JSON_PATH',
    'GOVERNANCE_REFLECTION_OUTPUT_MD_PATH',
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

_WEIGHT_MAX = 100

SECTION_GOVERNANCE_CONFIG_PATH = None  # type: object
SECTION_GOVERNANCE_BASELINE_PATH = None  # type: object
SECTION_GOVERNANCE_ATLAS_PATH = None  # type: object
SECTION_GOVERNANCE_HISTORY_PATH = None  # type: object
SECTION_GOVERNANCE_WEEKLY_JSON_PATH = None  # type: object
SECTION_GOVERNANCE_WEEKLY_MD_PATH = None  # type: object
SECTION_GOVERNANCE_HOTSPOT_LIMIT = None  # type: object
GOVERNANCE_REFLECTION_OUTPUT_JSON_PATH = None  # type: object
GOVERNANCE_REFLECTION_OUTPUT_MD_PATH = None  # type: object
GOVERNANCE_MAPPING_OUTPUT_JSON_PATH = None  # type: object
GOVERNANCE_MAPPING_OUTPUT_MD_PATH = None  # type: object
GOVERNANCE_MAPPING_DOCS_OUTPUT_PATH = None  # type: object
GOVERNANCE_QUALITY_INVENTORY_JSON_PATH = None  # type: object
GOVERNANCE_QUALITY_INVENTORY_HISTORY_PATH = None  # type: object
GOVERNANCE_QUALITY_INVENTORY_EXPECTED_MAX_UNCOVERED_CHECKS = None  # type: object
GOVERNANCE_QUALITY_INVENTORY_EXPECTED_MAX_UNCOVERED_RUNS = None  # type: object
GOVERNANCE_SCORECARD_OUTPUT_JSON_PATH = None  # type: object
GOVERNANCE_SCORECARD_OUTPUT_MD_PATH = None  # type: object
GOVERNANCE_SCORECARD_MINIMUM_SCORE = None  # type: object
GOVERNANCE_SCORECARD_WEIGHT_SECTION = None  # type: object
GOVERNANCE_SCORECARD_WEIGHT_DOC = None  # type: object
GOVERNANCE_SCORECARD_WEIGHT_MAPPING = None  # type: object

# ============================================================================
# Private Helpers
# ============================================================================


def _as_rel_path(raw: object) -> str:
    if not isinstance(raw, str):
        raise TypeError(f'Expected str path, got {type(raw).__name__}')
    return normalize_rel_path(raw)


def _as_optional_rel_path(raw: object) -> Optional[str]:
    if not isinstance(raw, str):
        return None
    token = normalize_rel_path(raw)
    return token or None


def _as_positive_int(raw: object) -> int:
    if isinstance(raw, int):
        value = raw
    elif isinstance(raw, str):
        value = int(raw.strip())
    else:
        raise TypeError(f'Expected int-like value, got {type(raw).__name__}')
    if value < 1:
        raise ValueError(f'Expected positive int, got {value}')
    return value


def _as_nonneg_int(raw: object) -> int:
    if isinstance(raw, int):
        value = raw
    elif isinstance(raw, str):
        value = int(raw.strip())
    else:
        raise TypeError(f'Expected int-like value, got {type(raw).__name__}')
    if value < 0:
        raise ValueError(f'Expected non-negative int, got {value}')
    return value


def _normalize_weight(raw: object) -> int:
    value = _as_positive_int(raw)
    return _WEIGHT_MAX if value > _WEIGHT_MAX else value


def _apply_payload(payload: dict) -> None:
    global SECTION_GOVERNANCE_CONFIG_PATH  # noqa: PLW0603
    global SECTION_GOVERNANCE_BASELINE_PATH  # noqa: PLW0603
    global SECTION_GOVERNANCE_ATLAS_PATH  # noqa: PLW0603
    global SECTION_GOVERNANCE_HISTORY_PATH  # noqa: PLW0603
    global SECTION_GOVERNANCE_WEEKLY_JSON_PATH  # noqa: PLW0603
    global SECTION_GOVERNANCE_WEEKLY_MD_PATH  # noqa: PLW0603
    global SECTION_GOVERNANCE_HOTSPOT_LIMIT  # noqa: PLW0603
    global GOVERNANCE_REFLECTION_OUTPUT_JSON_PATH  # noqa: PLW0603
    global GOVERNANCE_REFLECTION_OUTPUT_MD_PATH  # noqa: PLW0603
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

    section_governance = payload['section_governance']
    SECTION_GOVERNANCE_CONFIG_PATH = _as_rel_path(section_governance['config_path'])
    SECTION_GOVERNANCE_BASELINE_PATH = _as_optional_rel_path(section_governance['baseline_path'])
    SECTION_GOVERNANCE_ATLAS_PATH = _as_rel_path(section_governance['atlas_path'])
    SECTION_GOVERNANCE_HISTORY_PATH = _as_rel_path(section_governance['history_path'])
    SECTION_GOVERNANCE_WEEKLY_JSON_PATH = _as_rel_path(section_governance['weekly_json_path'])
    SECTION_GOVERNANCE_WEEKLY_MD_PATH = _as_rel_path(section_governance['weekly_md_path'])
    SECTION_GOVERNANCE_HOTSPOT_LIMIT = _as_positive_int(section_governance['hotspot_limit'])

    reflection = payload['reflection']
    GOVERNANCE_REFLECTION_OUTPUT_JSON_PATH = _as_rel_path(reflection['output_json_path'])
    GOVERNANCE_REFLECTION_OUTPUT_MD_PATH = _as_rel_path(reflection['output_md_path'])

    mapping = payload['mapping']
    GOVERNANCE_MAPPING_OUTPUT_JSON_PATH = _as_rel_path(mapping['output_json_path'])
    GOVERNANCE_MAPPING_OUTPUT_MD_PATH = _as_rel_path(mapping['output_md_path'])
    GOVERNANCE_MAPPING_DOCS_OUTPUT_PATH = _as_rel_path(mapping['docs_output_path'])

    quality_inventory = payload['quality_inventory']
    GOVERNANCE_QUALITY_INVENTORY_JSON_PATH = _as_rel_path(quality_inventory['inventory_json_path'])
    GOVERNANCE_QUALITY_INVENTORY_HISTORY_PATH = _as_rel_path(quality_inventory['history_path'])
    GOVERNANCE_QUALITY_INVENTORY_EXPECTED_MAX_UNCOVERED_CHECKS = _as_nonneg_int(
        quality_inventory['expected_max_uncovered_checks']
    )
    GOVERNANCE_QUALITY_INVENTORY_EXPECTED_MAX_UNCOVERED_RUNS = _as_nonneg_int(
        quality_inventory['expected_max_uncovered_runs']
    )

    scorecard = payload['scorecard']
    GOVERNANCE_SCORECARD_OUTPUT_JSON_PATH = _as_rel_path(scorecard['output_json_path'])
    GOVERNANCE_SCORECARD_OUTPUT_MD_PATH = _as_rel_path(scorecard['output_md_path'])
    GOVERNANCE_SCORECARD_MINIMUM_SCORE = _normalize_weight(scorecard['minimum_score'])
    GOVERNANCE_SCORECARD_WEIGHT_SECTION = _normalize_weight(scorecard['weight_section'])
    GOVERNANCE_SCORECARD_WEIGHT_DOC = _normalize_weight(scorecard['weight_doc'])
    GOVERNANCE_SCORECARD_WEIGHT_MAPPING = _normalize_weight(scorecard['weight_mapping'])


# ============================================================================
# Module State
# ============================================================================

_POLICY_PAYLOAD = load_toml_policy_strict(
    env_key=GOVERNANCE_REPORTING_POLICY_ENV,
    default_rel=GOVERNANCE_REPORTING_POLICY_DEFAULT_PATH,
)
if True:
    _apply_payload(_POLICY_PAYLOAD)
