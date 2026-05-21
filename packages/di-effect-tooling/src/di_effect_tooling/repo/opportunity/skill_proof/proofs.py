"""Skill proof ledger loading.

Responsibility: load the single tracked skill proof ledger.
Usage: shared by skill-scan, skill-proof coverage, and skill-proof reports.
Boundary: YAML loading and suite lookup only; case validation stays in shape-check modules.
"""

# ============================================================================
# Imports
# ============================================================================

from collections.abc import Mapping
from collections.abc import Mapping as MappingABC
from pathlib import Path
from typing import Any
from typing import cast

import yaml

from di_effect_stdlib.io.text import read_text
from di_effect_tooling.runtime.shape import mapping_or_empty

# ============================================================================
# Types and Constants
# ============================================================================

SKILL_PROOFS_PATH = Path('.config/tooling/repo/skill_proofs.yaml')

# ============================================================================
# Public API
# ============================================================================


def skill_proof_payload(root: Path) -> Mapping[str, object]:
    """Return the root skill proof payload."""
    path = root / SKILL_PROOFS_PATH
    if not path.is_file():
        return {}
    return _parse_yaml_mapping(path)


def skill_proof_suites(root: Path) -> Mapping[str, object]:
    """Return the configured skill proof suites."""
    payload = skill_proof_payload(root)
    suites = payload.get('suites')
    return mapping_or_empty(suites) if isinstance(suites, MappingABC) else {}


def skill_proof_suite(
    *,
    root: Path,
    skill_name: str,
) -> Mapping[str, object] | None:
    """Return one skill proof suite when present."""
    suite = skill_proof_suites(root).get(skill_name)
    return mapping_or_empty(suite) if isinstance(suite, MappingABC) else None


# ============================================================================
# Private Helpers
# ============================================================================


def _parse_yaml_mapping(path: Path) -> Mapping[str, object]:
    payload = _yaml_safe_load(read_text(path, encoding='utf-8')) or {}
    return mapping_or_empty(payload) if isinstance(payload, MappingABC) else {}


def _yaml_safe_load(text: str) -> object:
    return cast(Any, yaml.safe_load(text))
