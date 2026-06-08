"""Experiment-lane matrix expansion helpers.

Responsibility: expand bounded experiment design matrices into local task candidate worktrees.
Usage: import from experiment matrix CLI surfaces after lane scope is known.
Boundary: matrix parsing and candidate worktree creation only; remote publication is forbidden.
"""

# ============================================================================
# Imports
# ============================================================================

from collections.abc import Mapping
from collections.abc import Sequence
from itertools import product
from pathlib import Path
from typing import Protocol
from typing import cast

from attrs import frozen

from di_effect_stdlib.runtime.time import utc_now
from di_effect_tooling.repo.runtime.artifacts.writing.json_document import (
    write_json_document_output,
)
from di_effect_tooling.repo.task_branch.experiment.status import experiment_matrix_report_ref
from di_effect_tooling.repo.task_experiment.identity import experiment_candidate_branch_name
from di_effect_tooling.repo.task_experiment.identity import normalize_candidate_name
from di_effect_tooling.repo.task_experiment.identity import require_experiment_slug
from di_effect_tooling.repo.task_experiment.identity import text_tuple
from di_effect_tooling.repo.task_experiment.operations import create_experiment_candidate

# ============================================================================
# Types and Constants
# ============================================================================

EXPERIMENT_MATRIX_SCHEMA_VERSION = 'di-effect.experiment-lane-matrix.v1'
_DEFAULT_MAX_MATRIX_CANDIDATES = 12


class _CandidateBootstrap(Protocol):
    created: bool
    reused_existing: bool
    worktree_path: Path


class _CandidateCreation(Protocol):
    branch_name: str
    bootstrap: _CandidateBootstrap


@frozen
class _ExperimentMatrixCreationResult:
    """Structured result for one experiment matrix expansion."""

    experiment_slug: str
    matrix_path: Path
    axes: tuple[Mapping[str, object], ...]
    candidates: tuple[Mapping[str, object], ...]
    creations: tuple[_CandidateCreation, ...]


# ============================================================================
# Public API
# ============================================================================


def create_experiment_matrix_candidates(
    primary_root: Path,
    *,
    experiment_slug: str,
    axes: Sequence[str],
    current_root: Path | None = None,
    base_ref: str | None = None,
    expected_primary_branch: str | None = None,
    max_candidates: int = _DEFAULT_MAX_MATRIX_CANDIDATES,
) -> _ExperimentMatrixCreationResult:
    """Create or reuse all candidate task worktrees in one bounded experiment matrix."""
    slug = require_experiment_slug(experiment_slug)
    parsed_axes = parse_matrix_axes(axes)
    candidates = matrix_candidate_rows(parsed_axes, experiment_slug=slug)
    limit = int(max_candidates)
    if limit <= 0:
        raise ValueError('Experiment matrix max-candidates must be positive.')
    if len(candidates) > limit:
        message = (
            f'Experiment matrix expands to {len(candidates)} candidates, '
            f'above max-candidates={limit}.'
        )
        raise ValueError(message)
    creations = cast(
        'tuple[_CandidateCreation, ...]',
        tuple(
            create_experiment_candidate(
                primary_root,
                experiment_slug=slug,
                candidate=str(candidate.get('candidate') or ''),
                current_root=current_root,
                base_ref=base_ref,
                expected_primary_branch=expected_primary_branch,
            )
            for candidate in candidates
        ),
    )
    payload = {
        'schema_version': EXPERIMENT_MATRIX_SCHEMA_VERSION,
        'generated_at': utc_now(),
        'experiment_slug': slug,
        'axes': parsed_axes,
        'candidate_count': len(candidates),
        'candidates': candidates,
        'branch_names': tuple(result.branch_name for result in creations),
        'policy': {
            'candidate_branches_local_only': True,
            'max_candidates': limit,
            'matrix_is_candidate_generation_input': True,
        },
    }
    matrix_path = write_json_document_output(
        primary_root,
        experiment_matrix_report_ref(slug),
        payload,
        indent=2,
        ensure_ascii=True,
        sort_keys=True,
        encoding='utf-8',
    )
    return _ExperimentMatrixCreationResult(
        experiment_slug=slug,
        matrix_path=matrix_path,
        axes=parsed_axes,
        candidates=candidates,
        creations=creations,
    )


def parse_matrix_axes(axis_specs: Sequence[str]) -> tuple[Mapping[str, object], ...]:
    """Parse repeated matrix axis specs in ``name=value-a,value-b`` form."""
    axes = []
    seen = set()
    for raw_spec in axis_specs:
        spec = str(raw_spec or '').strip()
        if not spec:
            continue
        if '=' not in spec:
            raise ValueError(f'Experiment matrix axis must use name=value-a,value-b: {spec}')
        raw_name, raw_values = spec.split('=', 1)
        name = _require_axis_name(raw_name, spec=spec)
        values = tuple(
            normalize_candidate_name(value)
            for value in raw_values.split(',')
            if str(value or '').strip()
        )
        if name in seen:
            raise ValueError(f'Experiment matrix axis is duplicated: {name}')
        if not values:
            raise ValueError(f'Experiment matrix axis must declare at least one value: {name}')
        axes.append({'axis': name, 'values': values})
        seen.add(name)
    if not axes:
        raise ValueError('Experiment matrix requires at least one --axis entry.')
    return tuple(axes)


def matrix_candidate_rows(
    axes: Sequence[Mapping[str, object]],
    *,
    experiment_slug: str,
) -> tuple[Mapping[str, object], ...]:
    """Return expanded candidate rows for parsed matrix axes."""
    axis_names = tuple(str(axis.get('axis') or '') for axis in axes)
    value_sets = tuple(text_tuple(axis.get('values')) for axis in axes)
    rows = []
    for values in product(*value_sets):
        dimensions = tuple(
            {'axis': axis_name, 'value': value}
            for axis_name, value in zip(axis_names, values, strict=True)
        )
        candidate = _matrix_candidate_name(dimensions)
        rows.append(
            {
                'candidate': candidate,
                'dimensions': dimensions,
                'branch_name': experiment_candidate_branch_name(experiment_slug, candidate),
            }
        )
    return tuple(rows)


# ============================================================================
# Private Helpers
# ============================================================================


def _require_axis_name(value: str, *, spec: str) -> str:
    try:
        return normalize_candidate_name(value)
    except ValueError as exc:
        raise ValueError(f'Experiment matrix axis name is invalid: {spec}') from exc


def _matrix_candidate_name(dimensions: Sequence[Mapping[str, object]]) -> str:
    parts = []
    for dimension in dimensions:
        parts.append(str(dimension.get('axis') or 'axis'))
        parts.append(str(dimension.get('value') or 'value'))
    return normalize_candidate_name('-'.join(parts))
