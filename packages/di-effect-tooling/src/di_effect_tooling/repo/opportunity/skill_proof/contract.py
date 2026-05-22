"""Skill proof structure checks.

Responsibility: validate tracked skill proof shape for opportunity scans.
Usage: called by skill opportunity scanning and the skill proof report builder.
Boundary: local YAML shape checks only; case execution and command execution stay out of scope.
"""

# ============================================================================
# Imports
# ============================================================================

import re
from collections.abc import Mapping
from collections.abc import Mapping as MappingABC
from collections.abc import Sequence
from pathlib import Path
from typing import Any
from typing import cast

import yaml

from di_effect_stdlib.io.text import read_text
from di_effect_tooling.repo.opportunity.skill_proof.proofs import SKILL_PROOFS_PATH
from di_effect_tooling.repo.opportunity.skill_proof.proofs import skill_proof_payload
from di_effect_tooling.repo.opportunity.skill_proof.proofs import skill_proof_suite
from di_effect_tooling.repo.opportunity.skill_proof.validation.command_coverage import (
    command_path_label,
)
from di_effect_tooling.repo.opportunity.skill_proof.validation.command_coverage import (
    missing_closure_validation_command_paths,
)
from di_effect_tooling.repo.opportunity.skill_proof.validation.strength import (
    PROOF_COMPOSITION_CASE_KINDS,
)
from di_effect_tooling.repo.opportunity.skill_proof.validation.strength import (
    proof_case_has_weak_relation_acceptance,
)
from di_effect_tooling.repo.opportunity.skill_proof.validation.strength import (
    proof_case_primary_suite_mismatch,
)
from di_effect_tooling.repo.opportunity.skill_proof.validation.strength import (
    proof_case_should_check_relation_acceptance,
)
from di_effect_tooling.repo.runtime.skill_activation.model.contracts import POLICY_PATH
from di_effect_tooling.repo.runtime.skill_activation.model.contracts import load_contract_payload
from di_effect_tooling.runtime.shape import mapping_or_empty
from di_effect_tooling.runtime.shape import mapping_sequence

# ============================================================================
# Types and Constants
# ============================================================================

PROOF_VERSION = 1
PROOF_REQUIRED_TOKENS = (
    'meta skill',
    'meta-skill',
    'skill evaluation',
    'trigger accuracy',
    'negative control',
    'forward-test',
)
PROOF_REQUIRED_CASE_KINDS = (
    'positive_activation',
    'negative_activation',
    'boundary_activation',
    'closure_validation',
)
PROOF_CASE_KINDS = frozenset((*PROOF_REQUIRED_CASE_KINDS, *PROOF_COMPOSITION_CASE_KINDS))

# ============================================================================
# Public API
# ============================================================================


def collect_skill_proof_opportunities(
    *,
    root: Path,
    skill_dir: Path,
    text: str,
) -> list[dict[str, object]]:
    """Collect opportunity rows for one skill proof suite."""
    skill_name = skill_dir.name
    rows = []
    legacy_eval_path = skill_dir / 'eval.yaml'
    if legacy_eval_path.is_file():
        rows.append(
            _row(
                skill_name,
                'legacy_skill_eval_yaml',
                35,
                f'move {repo_relative_path(root, legacy_eval_path)} into '
                f'{SKILL_PROOFS_PATH.as_posix()}',
                path=repo_relative_path(root, legacy_eval_path),
            )
        )
    proof_path = root / SKILL_PROOFS_PATH
    suite = skill_proof_suite(root=root, skill_name=skill_name)
    if suite is None:
        lowered_text = text.lower()
        if any(token in lowered_text for token in PROOF_REQUIRED_TOKENS):
            rows.append(
                _row(
                    skill_name,
                    'missing_skill_proof_suite',
                    30,
                    f'{SKILL_PROOFS_PATH.as_posix()} suite {skill_name!r}',
                    path=SKILL_PROOFS_PATH.as_posix(),
                )
            )
        return rows
    proof_rel = repo_relative_path(root, proof_path)
    if skill_proof_payload(root).get('version') != PROOF_VERSION:
        rows.append(
            _row(
                skill_name,
                'proof_version_mismatch',
                25,
                f'{proof_rel} version must be {PROOF_VERSION}',
                path=proof_rel,
            )
        )
    cases = suite.get('cases')
    if not proof_is_sequence(cases):
        rows.append(
            _row(
                skill_name,
                'proof_missing_cases',
                30,
                f'{proof_rel} suite cases',
                path=proof_rel,
            )
        )
        return rows
    case_sequence = cast(Sequence[object], cases)
    if len(case_sequence) == 0:
        rows.append(
            _row(
                skill_name,
                'proof_missing_cases',
                30,
                f'{proof_rel} suite cases',
                path=proof_rel,
            )
        )
        return rows
    rows.extend(
        _post_check_command_rows(
            root=root,
            skill_name=skill_name,
            suite=suite,
        )
    )
    rows.extend(_missing_required_case_kind_rows(skill_name, proof_rel, case_sequence))
    for index, case in enumerate(case_sequence, start=1):
        if not isinstance(case, MappingABC):
            rows.append(
                _row(
                    skill_name,
                    'proof_case_invalid',
                    25,
                    f'{proof_rel} suite cases[{index}] must be a mapping',
                    path=proof_rel,
                )
            )
            continue
        rows.extend(
            _proof_case_opportunities(
                skill_name=skill_name,
                proof_rel=proof_rel,
                index=index,
                case=cast(Mapping[object, object], case),
            )
        )
    return rows


def proof_is_sequence(value: object) -> bool:
    """Return whether a value is a non-string sequence."""
    return isinstance(value, Sequence) and not isinstance(value, (str, bytes))


def proof_string_sequence(value: object) -> tuple[str, ...]:
    """Normalize a YAML sequence into non-empty strings."""
    if not proof_is_sequence(value):
        return ()
    sequence = cast(Sequence[object], value)
    return tuple(item.strip() for item in sequence if isinstance(item, str) and item.strip())


def parse_yaml_mapping(path: Path) -> Mapping[str, object]:
    """Load a YAML file as a mapping, returning an empty mapping for non-mapping payloads."""
    payload = _yaml_safe_load(read_text(path, encoding='utf-8')) or {}
    return mapping_or_empty(payload) if isinstance(payload, MappingABC) else {}


def missing_proof_required_case_kinds(cases: Sequence[object]) -> tuple[str, ...]:
    """Return required proof case kinds absent from a case sequence."""
    present_kinds = {
        str(cast(Mapping[object, object], case).get('kind') or '').strip()
        for case in cases
        if isinstance(case, MappingABC)
    }
    return tuple(kind for kind in PROOF_REQUIRED_CASE_KINDS if kind not in present_kinds)


def resolve_repo_relative_path(root: Path, path: Path) -> Path:
    """Resolve a path under the repository root."""
    candidate = path if path.is_absolute() else root / path
    resolved = candidate.resolve()
    try:
        resolved.relative_to(root.resolve())
    except ValueError as exc:
        message = f'Path must stay inside the repository: {path}'
        raise ValueError(message) from exc
    return resolved


def repo_relative_path(root: Path, path: Path) -> str:
    """Return a repository-relative POSIX path."""
    return path.resolve().relative_to(root.resolve()).as_posix()


def escape_markdown_table_cell(value: object) -> str:
    """Escape Markdown table cell content."""
    if value is None:
        return ''
    return str(value).replace('|', '\\|')


# ============================================================================
# Private Helpers
# ============================================================================


def _skill_activation_contract_row(
    *,
    root: Path,
    skill_name: str,
) -> Mapping[str, object] | None:
    """Return one activation contract row for a skill when available."""
    try:
        payload = load_contract_payload(root)
    except (OSError, TypeError, ValueError):
        return None
    for row in mapping_sequence(payload.get('skills')):
        if str(row.get('name') or '').strip() == skill_name:
            return row
    return None


def _missing_required_case_kind_rows(
    skill_name: str,
    proof_rel: str,
    cases: Sequence[object],
) -> list[dict[str, object]]:
    missing_required_kinds = missing_proof_required_case_kinds(cases)
    if not missing_required_kinds:
        return []
    return [
        _row(
            skill_name,
            'proof_missing_required_case_kind',
            30,
            f'{proof_rel} proof suite missing required kind(s): {", ".join(missing_required_kinds)}',
            path=proof_rel,
        )
    ]


def _proof_case_opportunities(
    *,
    skill_name: str,
    proof_rel: str,
    index: int,
    case: Mapping[object, object],
) -> list[dict[str, object]]:
    rows = []
    case_id = str(case.get('id') or '').strip()
    if not case_id:
        rows.append(
            _row(
                skill_name,
                'proof_case_missing_id',
                20,
                f'{proof_rel} suite cases[{index}].id',
                path=proof_rel,
            )
        )
    prompt = str(case.get('prompt') or '').strip()
    if not prompt:
        rows.append(
            _row(
                skill_name,
                'proof_case_missing_prompt',
                25,
                f'{proof_rel} suite cases[{index}].prompt',
                path=proof_rel,
            )
        )
    kind = str(case.get('kind') or '').strip()
    if kind not in PROOF_CASE_KINDS:
        rows.append(
            _row(
                skill_name,
                'proof_case_kind_invalid',
                25,
                f'{proof_rel} suite cases[{index}].kind must be one of {sorted(PROOF_CASE_KINDS)!r}',
                path=proof_rel,
            )
        )
        return rows
    expected_skills = proof_string_sequence(case.get('expected_skills'))
    forbidden_skills = proof_string_sequence(case.get('forbidden_skills'))
    validation_commands = proof_string_sequence(case.get('validation_commands'))
    expected_primary_skill = str(case.get('expected_primary_skill') or '').strip()
    expected_supporting_skills = proof_string_sequence(case.get('expected_supporting_skills'))
    acceptance = proof_string_sequence(case.get('acceptance'))
    if kind == 'positive_activation' and skill_name not in expected_skills:
        rows.append(
            _row(
                skill_name,
                'proof_case_missing_expected_skill',
                30,
                f'{proof_rel} suite cases[{index}] must expect {skill_name!r}',
                path=proof_rel,
            )
        )
    if kind == 'negative_activation' and skill_name not in forbidden_skills:
        rows.append(
            _row(
                skill_name,
                'proof_case_missing_forbidden_skill',
                30,
                f'{proof_rel} suite cases[{index}] must forbid {skill_name!r}',
                path=proof_rel,
            )
        )
    if kind == 'boundary_activation' and not (expected_skills or forbidden_skills):
        rows.append(
            _row(
                skill_name,
                'proof_case_missing_expectation',
                25,
                f'{proof_rel} suite cases[{index}] must name expected_skills or forbidden_skills',
                path=proof_rel,
            )
        )
    if kind == 'closure_validation' and not validation_commands:
        rows.append(
            _row(
                skill_name,
                'proof_case_missing_validation',
                25,
                f'{proof_rel} suite cases[{index}] must name validation_commands',
                path=proof_rel,
            )
        )
    if kind in {'composition_activation', 'conflict_resolution'} and not expected_primary_skill:
        rows.append(
            _row(
                skill_name,
                'proof_case_missing_primary_skill',
                25,
                f'{proof_rel} suite cases[{index}] must name expected_primary_skill',
                path=proof_rel,
            )
        )
    if kind == 'composition_activation' and not expected_supporting_skills:
        rows.append(
            _row(
                skill_name,
                'proof_case_missing_supporting_skill',
                25,
                f'{proof_rel} suite cases[{index}] must name expected_supporting_skills',
                path=proof_rel,
            )
        )
    rows.extend(
        _proof_case_relation_strength_rows(
            skill_name=skill_name,
            proof_rel=proof_rel,
            index=index,
            kind=kind,
            expected_primary_skill=expected_primary_skill,
            expected_supporting_skills=expected_supporting_skills,
            acceptance=acceptance,
        )
    )
    return rows


def _post_check_command_rows(
    *,
    root: Path,
    skill_name: str,
    suite: Mapping[str, object],
) -> list[dict[str, object]]:
    contract = _skill_activation_contract_row(root=root, skill_name=skill_name)
    if contract is None:
        return []
    rows = []
    for command_path in missing_closure_validation_command_paths(contract=contract, suite=suite):
        command_label = command_path_label(command_path)
        rows.append(
            _row(
                skill_name,
                'proof_missing_post_check_command',
                30,
                f'{SKILL_PROOFS_PATH.as_posix()} closure_validation must cover '
                f'{command_label!r} from {POLICY_PATH.as_posix()} post_checks',
                path=SKILL_PROOFS_PATH.as_posix(),
            )
        )
    return rows


def _row(
    skill: str,
    issue: str,
    severity: int,
    evidence: str,
    *,
    path: str | None = None,
) -> dict[str, object]:
    row: dict[str, object] = {
        'id': re.sub(r'[^A-Za-z0-9_.:-]+', '-', f'{skill}:{issue}').strip('-'),
        'skill': skill,
        'issue': issue,
        'severity': severity,
        'evidence': evidence,
    }
    if path is not None:
        row['path'] = path
    return row


def _yaml_safe_load(text: str) -> object:
    return cast(Any, yaml.safe_load(text))


def _proof_case_relation_strength_rows(
    *,
    skill_name: str,
    proof_rel: str,
    index: int,
    kind: str,
    expected_primary_skill: str,
    expected_supporting_skills: Sequence[str],
    acceptance: Sequence[str],
) -> list[dict[str, object]]:
    rows = []
    if proof_case_primary_suite_mismatch(
        skill_name=skill_name,
        kind=kind,
        expected_primary_skill=expected_primary_skill,
    ):
        rows.append(
            _row(
                skill_name,
                'proof_case_primary_suite_mismatch',
                15,
                f'{proof_rel} suite cases[{index}] should live under {expected_primary_skill!r}',
                path=proof_rel,
            )
        )
    if proof_case_should_check_relation_acceptance(
        kind=kind,
        expected_primary_skill=expected_primary_skill,
        expected_supporting_skills=expected_supporting_skills,
    ) and proof_case_has_weak_relation_acceptance(kind=kind, acceptance=acceptance):
        rows.append(
            _row(
                skill_name,
                'proof_case_weak_relation_acceptance',
                15,
                f'{proof_rel} suite cases[{index}] should name the relation proof boundary',
                path=proof_rel,
            )
        )
    return rows
