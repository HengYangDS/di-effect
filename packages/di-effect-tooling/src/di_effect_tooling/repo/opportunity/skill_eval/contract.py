"""Skill evaluation contract structure checks.

Responsibility: validate tracked ``skills/<skill>/eval.yaml`` contract shape for opportunity scans.
Usage: called by skill opportunity scanning and the skill eval report builder.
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

from di_effect_tooling.runtime.shape import mapping_or_empty

# ============================================================================
# Types and Constants
# ============================================================================

EVAL_VERSION = 1
EVAL_REQUIRED_TOKENS = (
    'meta skill',
    'meta-skill',
    'skill evaluation',
    'trigger accuracy',
    'negative control',
    'forward-test',
)
EVAL_REQUIRED_CASE_KINDS = (
    'positive_activation',
    'negative_activation',
    'boundary_activation',
    'closure_validation',
)
EVAL_COMPOSITION_CASE_KINDS = (
    'composition_activation',
    'conflict_resolution',
)
EVAL_CASE_KINDS = frozenset((*EVAL_REQUIRED_CASE_KINDS, *EVAL_COMPOSITION_CASE_KINDS))

# ============================================================================
# Public API
# ============================================================================


def collect_skill_eval_opportunities(
    *,
    root: Path,
    skill_dir: Path,
    text: str,
) -> list[dict[str, object]]:
    """Collect opportunity rows for one skill evaluation contract."""
    skill_name = skill_dir.name
    eval_path = skill_dir / 'eval.yaml'
    if not eval_path.is_file():
        lowered_text = text.lower()
        if any(token in lowered_text for token in EVAL_REQUIRED_TOKENS):
            return [_row(skill_name, 'missing_eval_contract', 30, 'skills/<skill>/eval.yaml')]
        return []
    eval_rel = repo_relative_path(root, eval_path)
    payload = parse_yaml_mapping(eval_path)
    eval_payload = payload.get('eval')
    if not isinstance(eval_payload, MappingABC):
        return [_row(skill_name, 'eval_missing_root', 35, 'eval mapping', path=eval_rel)]
    rows = []
    if eval_payload.get('version') != EVAL_VERSION:
        rows.append(
            _row(
                skill_name,
                'eval_version_mismatch',
                25,
                f'{eval_rel} eval.version must be {EVAL_VERSION}',
                path=eval_rel,
            )
        )
    declared_skill = str(eval_payload.get('skill') or '').strip()
    if declared_skill != skill_name:
        rows.append(
            _row(
                skill_name,
                'eval_skill_mismatch',
                35,
                f'{eval_rel} eval.skill must be {skill_name!r}',
                path=eval_rel,
            )
        )
    cases = eval_payload.get('cases')
    if not eval_is_sequence(cases):
        rows.append(
            _row(
                skill_name,
                'eval_missing_cases',
                30,
                f'{eval_rel} eval.cases',
                path=eval_rel,
            )
        )
        return rows
    if len(cases) == 0:
        rows.append(
            _row(
                skill_name,
                'eval_missing_cases',
                30,
                f'{eval_rel} eval.cases',
                path=eval_rel,
            )
        )
        return rows
    rows.extend(_missing_required_case_kind_rows(skill_name, eval_rel, cases))
    for index, case in enumerate(cases, start=1):
        if not isinstance(case, MappingABC):
            rows.append(
                _row(
                    skill_name,
                    'eval_case_invalid',
                    25,
                    f'{eval_rel} eval.cases[{index}] must be a mapping',
                    path=eval_rel,
                )
            )
            continue
        rows.extend(
            _eval_case_opportunities(
                skill_name=skill_name,
                eval_rel=eval_rel,
                index=index,
                case=case,
            )
        )
    return rows


def eval_is_sequence(value: object) -> bool:
    """Return whether a value is a non-string sequence."""
    return isinstance(value, Sequence) and not isinstance(value, (str, bytes))


def eval_string_sequence(value: object) -> tuple[str, ...]:
    """Normalize a YAML sequence into non-empty strings."""
    if not eval_is_sequence(value):
        return ()
    return tuple(item.strip() for item in value if isinstance(item, str) and item.strip())


def parse_yaml_mapping(path: Path) -> Mapping[str, object]:
    """Load a YAML file as a mapping, returning an empty mapping for non-mapping payloads."""
    payload = _yaml_safe_load(path.read_text(encoding='utf-8')) or {}
    return mapping_or_empty(payload) if isinstance(payload, MappingABC) else {}


def missing_eval_required_case_kinds(cases: Sequence[object]) -> tuple[str, ...]:
    """Return required eval case kinds absent from a case sequence."""
    present_kinds = {
        str(case.get('kind') or '').strip() for case in cases if isinstance(case, MappingABC)
    }
    return tuple(kind for kind in EVAL_REQUIRED_CASE_KINDS if kind not in present_kinds)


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


def _missing_required_case_kind_rows(
    skill_name: str,
    eval_rel: str,
    cases: Sequence[object],
) -> list[dict[str, object]]:
    missing_required_kinds = missing_eval_required_case_kinds(cases)
    if not missing_required_kinds:
        return []
    return [
        _row(
            skill_name,
            'eval_missing_required_case_kind',
            30,
            f'{eval_rel} eval.cases missing required kind(s): {", ".join(missing_required_kinds)}',
            path=eval_rel,
        )
    ]


def _eval_case_opportunities(
    *,
    skill_name: str,
    eval_rel: str,
    index: int,
    case: Mapping[object, object],
) -> list[dict[str, object]]:
    rows = []
    case_id = str(case.get('id') or '').strip()
    if not case_id:
        rows.append(
            _row(
                skill_name,
                'eval_case_missing_id',
                20,
                f'{eval_rel} eval.cases[{index}].id',
                path=eval_rel,
            )
        )
    prompt = str(case.get('prompt') or '').strip()
    if not prompt:
        rows.append(
            _row(
                skill_name,
                'eval_case_missing_prompt',
                25,
                f'{eval_rel} eval.cases[{index}].prompt',
                path=eval_rel,
            )
        )
    kind = str(case.get('kind') or '').strip()
    if kind not in EVAL_CASE_KINDS:
        rows.append(
            _row(
                skill_name,
                'eval_case_kind_invalid',
                25,
                f'{eval_rel} eval.cases[{index}].kind must be one of {sorted(EVAL_CASE_KINDS)!r}',
                path=eval_rel,
            )
        )
        return rows
    expected_skills = eval_string_sequence(case.get('expected_skills'))
    forbidden_skills = eval_string_sequence(case.get('forbidden_skills'))
    validation_commands = eval_string_sequence(case.get('validation_commands'))
    expected_primary_skill = str(case.get('expected_primary_skill') or '').strip()
    expected_supporting_skills = eval_string_sequence(case.get('expected_supporting_skills'))
    if kind == 'positive_activation' and skill_name not in expected_skills:
        rows.append(
            _row(
                skill_name,
                'eval_case_missing_expected_skill',
                30,
                f'{eval_rel} eval.cases[{index}] must expect {skill_name!r}',
                path=eval_rel,
            )
        )
    if kind == 'negative_activation' and skill_name not in forbidden_skills:
        rows.append(
            _row(
                skill_name,
                'eval_case_missing_forbidden_skill',
                30,
                f'{eval_rel} eval.cases[{index}] must forbid {skill_name!r}',
                path=eval_rel,
            )
        )
    if kind == 'boundary_activation' and not (expected_skills or forbidden_skills):
        rows.append(
            _row(
                skill_name,
                'eval_case_missing_expectation',
                25,
                f'{eval_rel} eval.cases[{index}] must name expected_skills or forbidden_skills',
                path=eval_rel,
            )
        )
    if kind == 'closure_validation' and not validation_commands:
        rows.append(
            _row(
                skill_name,
                'eval_case_missing_validation',
                25,
                f'{eval_rel} eval.cases[{index}] must name validation_commands',
                path=eval_rel,
            )
        )
    if kind in {'composition_activation', 'conflict_resolution'} and not expected_primary_skill:
        rows.append(
            _row(
                skill_name,
                'eval_case_missing_primary_skill',
                25,
                f'{eval_rel} eval.cases[{index}] must name expected_primary_skill',
                path=eval_rel,
            )
        )
    if kind == 'composition_activation' and not expected_supporting_skills:
        rows.append(
            _row(
                skill_name,
                'eval_case_missing_supporting_skill',
                25,
                f'{eval_rel} eval.cases[{index}] must name expected_supporting_skills',
                path=eval_rel,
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
