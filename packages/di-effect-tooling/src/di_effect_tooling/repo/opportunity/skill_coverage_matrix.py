"""Skill coverage matrix projection.

Responsibility: project the activation-contract SSOT into a compact skill coverage matrix.
Usage: called by skill opportunity scans to expose subject and required-scope coverage.
Boundary: read-only projection only; activation contracts remain the routing authority.
"""

# ============================================================================
# Imports
# ============================================================================

from collections.abc import Mapping
from collections.abc import Mapping as MappingABC
from collections.abc import Sequence
from pathlib import Path

from di_effect_tooling.repo.opportunity.skill_proof.contract import escape_markdown_table_cell
from di_effect_tooling.repo.opportunity.skill_proof.proofs import skill_proof_suite
from di_effect_tooling.repo.runtime.skill_activation.model.contracts import load_contract_payload
from di_effect_tooling.repo.runtime.skill_activation.model.scope import match_skill_names
from di_effect_tooling.runtime.shape import int_value
from di_effect_tooling.runtime.shape import mapping_or_empty
from di_effect_tooling.runtime.shape import mapping_sequence
from di_effect_tooling.runtime.shape import string_sequence

# ============================================================================
# Public API
# ============================================================================


def build_skill_coverage_matrix(*, root: Path, skills_root: Path) -> dict[str, object]:
    """Build a read-only coverage matrix from tracked activation contracts."""
    contract = _load_contract(root)
    rows = tuple(mapping_sequence(contract.get('skills')))
    resolved_skills_root = _resolve_repo_relative(root, skills_root)
    skill_rows = [
        _skill_matrix_row(root=root, skills_root=resolved_skills_root, row=row) for row in rows
    ]
    required_scope_rows = _required_scope_rows(contract, rows)
    return {
        'summary': _summary(skill_rows, required_scope_rows),
        'skills': skill_rows,
        'required_scope': required_scope_rows,
    }


def render_skill_coverage_matrix_markdown_lines(coverage_matrix: Mapping[str, object]) -> list[str]:
    """Render skill coverage matrix sections for the skill-scan Markdown report."""
    matrix_rows = coverage_matrix.get('skills')
    skill_matrix_rows = matrix_rows if isinstance(matrix_rows, list) else []
    required_scope = coverage_matrix.get('required_scope')
    required_scope_rows = required_scope if isinstance(required_scope, list) else []
    lines = [
        '',
        '## Coverage Matrix',
        '',
        '| Skill | Subject | Authority | Operation | Paths | Proof | References |',
        '| --- | --- | --- | --- | --- | --- | --- |',
    ]
    if not skill_matrix_rows:
        lines.append('| _none_ | _none_ | _none_ | _none_ | 0 | no | 0 |')
    for row in skill_matrix_rows:
        if not isinstance(row, MappingABC):
            continue
        row_mapping = mapping_or_empty(row)
        lines.append(
            '| `{}` | `{}` | {} | {} | {} | {} | {} |'.format(
                escape_markdown_table_cell(row_mapping.get('skill')),
                escape_markdown_table_cell(row_mapping.get('subject')),
                escape_markdown_table_cell(row_mapping.get('authority')),
                escape_markdown_table_cell(row_mapping.get('operation')),
                escape_markdown_table_cell(row_mapping.get('path_glob_count')),
                _yes_no(row_mapping.get('has_proof_suite')),
                escape_markdown_table_cell(row_mapping.get('reference_count')),
            )
        )
    lines.extend(
        (
            '',
            '## Required Scope',
            '',
            '| Kind | Path | Covered | Matched Skills |',
            '| --- | --- | --- | --- |',
        )
    )
    if not required_scope_rows:
        lines.append('| _none_ | _none_ | yes | _none_ |')
    for row in required_scope_rows:
        if not isinstance(row, MappingABC):
            continue
        row_mapping = mapping_or_empty(row)
        lines.append(
            '| {} | `{}` | {} | {} |'.format(
                escape_markdown_table_cell(row_mapping.get('kind')),
                escape_markdown_table_cell(row_mapping.get('path')),
                _yes_no(row_mapping.get('covered')),
                _join_table_values(row_mapping.get('matched_skills')),
            )
        )
    return lines


# ============================================================================
# Private Helpers
# ============================================================================


def _load_contract(root: Path) -> Mapping[str, object]:
    try:
        return load_contract_payload(root)
    except (OSError, TypeError, ValueError):
        return {}


def _skill_matrix_row(
    *,
    root: Path,
    skills_root: Path,
    row: Mapping[str, object],
) -> dict[str, object]:
    skill_name = str(row.get('name') or '').strip()
    skill_dir = skills_root / skill_name
    references_dir = skill_dir / 'references'
    reference_count = len(tuple(references_dir.rglob('*.md'))) if references_dir.is_dir() else 0
    return {
        'skill': skill_name,
        'subject': str(row.get('subject') or '').strip(),
        'operation': str(row.get('operation') or '').strip(),
        'authority': str(row.get('authority') or '').strip(),
        'lifecycle': str(row.get('lifecycle') or '').strip(),
        'priority': int_value(row.get('priority'), default=0),
        'intent_tokens': string_sequence(row.get('intent_tokens')),
        'path_glob_count': len(string_sequence(row.get('path_globs'))),
        'may_coactivate': string_sequence(row.get('may_coactivate')),
        'supports': string_sequence(row.get('supports')),
        'excludes': string_sequence(row.get('excludes')),
        'has_interface': (skill_dir / 'agents' / 'interface.yaml').is_file(),
        'reference_count': reference_count,
        'has_proof_suite': skill_proof_suite(root=root, skill_name=skill_name) is not None,
    }


def _required_scope_rows(
    contract: Mapping[str, object],
    rows: Sequence[Mapping[str, object]],
) -> list[dict[str, object]]:
    scope_rows: list[dict[str, object]] = []
    for root_token in string_sequence(contract.get('required_roots')):
        matched_skills = _skills_for_required_root(root_token, rows)
        scope_rows.append(
            {
                'kind': 'root',
                'path': root_token,
                'matched_skills': matched_skills,
                'covered': bool(matched_skills),
            }
        )
    for rel_path in string_sequence(contract.get('required_paths')):
        matched_skills = list(match_skill_names(rows, rel_path))
        scope_rows.append(
            {
                'kind': 'path',
                'path': rel_path,
                'matched_skills': matched_skills,
                'covered': bool(matched_skills),
            }
        )
    return scope_rows


def _skills_for_required_root(
    root_token: str,
    rows: Sequence[Mapping[str, object]],
) -> list[str]:
    matched = []
    for row in rows:
        if _row_covers_required_root(root_token, row):
            skill_name = str(row.get('name') or '').strip()
            if skill_name:
                matched.append(skill_name)
    return matched


def _row_covers_required_root(root_token: str, row: Mapping[str, object]) -> bool:
    normalized_root = root_token.strip().rstrip('/')
    if not normalized_root:
        return False
    for pattern in string_sequence(row.get('path_globs')):
        normalized_pattern = pattern.strip().removesuffix('/**')
        if normalized_pattern == normalized_root or normalized_pattern.startswith(
            normalized_root + '/'
        ):
            return True
    return False


def _summary(
    skill_rows: Sequence[Mapping[str, object]],
    required_scope_rows: Sequence[Mapping[str, object]],
) -> dict[str, object]:
    primary_subjects = {
        str(row.get('subject') or '')
        for row in skill_rows
        if row.get('authority') == 'primary' and row.get('subject')
    }
    return {
        'skill_count': len(skill_rows),
        'primary_subject_count': len(primary_subjects),
        'primary_skill_count': sum(1 for row in skill_rows if row.get('authority') == 'primary'),
        'action_skill_count': sum(1 for row in skill_rows if row.get('authority') == 'action'),
        'proof_suite_count': sum(1 for row in skill_rows if row.get('has_proof_suite')),
        'required_scope_count': len(required_scope_rows),
        'covered_required_scope_count': sum(1 for row in required_scope_rows if row.get('covered')),
        'uncovered_required_scope_count': sum(
            1 for row in required_scope_rows if not row.get('covered')
        ),
    }


def _resolve_repo_relative(root: Path, path: Path) -> Path:
    candidate = path if path.is_absolute() else root / path
    resolved = candidate.resolve()
    try:
        resolved.relative_to(root.resolve())
    except ValueError as exc:
        message = f'Path must stay inside the repository: {path}'
        raise ValueError(message) from exc
    return resolved


def _join_table_values(value: object) -> str:
    if not isinstance(value, (list, tuple)):
        return '_none_'
    items = [str(item) for item in value if str(item).strip()]
    if not items:
        return '_none_'
    return ', '.join(f'`{escape_markdown_table_cell(item)}`' for item in items)


def _yes_no(value: object) -> str:
    return 'yes' if bool(value) else 'no'
