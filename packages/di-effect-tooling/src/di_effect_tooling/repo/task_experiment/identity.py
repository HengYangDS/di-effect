"""Experiment-lane identity and text normalization helpers.

Responsibility: normalize experiment slugs, candidate names, and canonical artifact refs.
Usage: import from concrete experiment planning, matrix, retrospective, and operation modules.
Boundary: pure string normalization only; no filesystem, Git, branch, or worktree mutation.
"""

# ============================================================================
# Imports
# ============================================================================

from collections.abc import Sequence

from di_effect_tooling.repo.task_branch.experiment.status import normalize_experiment_slug
from di_effect_tooling.repo.task_worktree.branches.identity import normalize_task_branch_name

# ============================================================================
# Public API
# ============================================================================


def experiment_candidate_branch_name(experiment_slug: str, candidate: str) -> str:
    """Return the canonical local task branch for one experiment candidate."""
    slug = normalize_experiment_slug(experiment_slug)
    candidate_name = normalize_candidate_name(candidate)
    return normalize_task_branch_name(f'task/{slug}/candidate/{candidate_name}')


def experiment_candidate_disposition_ref(experiment_slug: str, candidate: str) -> str:
    """Return the canonical disposition JSON path for one experiment candidate."""
    slug = normalize_experiment_slug(experiment_slug)
    candidate_name = normalize_candidate_name(candidate)
    return f'var/artifacts/experiments/{slug}/dispositions/{candidate_name}.json'


def normalize_candidate_name(value: str) -> str:
    """Return the branch/artifact-safe candidate name."""
    text = normalize_experiment_slug(str(value or '').strip())
    if not text or text == 'unknown':
        raise ValueError('Experiment candidate name must be non-empty.')
    return text


def normalize_candidate_names(values: Sequence[str]) -> tuple[str, ...]:
    """Return unique normalized candidate names in declaration order."""
    return tuple(dict.fromkeys(normalize_candidate_name(value) for value in values))


def require_experiment_slug(value: str) -> str:
    """Return a normalized non-empty experiment slug."""
    if not str(value or '').strip():
        raise ValueError('Experiment slug is required for mutation commands.')
    return normalize_experiment_slug(value)


def require_text(value: str, *, field: str) -> str:
    """Return a stripped non-empty experiment text field."""
    text = str(value or '').strip()
    if not text:
        raise ValueError(f'Experiment {field} must be non-empty.')
    return text


def require_text_items(values: Sequence[str], *, field: str) -> tuple[str, ...]:
    """Return non-empty text items for a required repeated field."""
    items = text_tuple(values)
    if not items:
        raise ValueError(f'Experiment {field} must include at least one item.')
    return items


def text_tuple(value: object) -> tuple[str, ...]:
    """Return stripped truthy text values from a sequence-like object."""
    return tuple(str(item) for item in _sequence(value) if str(item or '').strip())


# ============================================================================
# Private Helpers
# ============================================================================


def _sequence(value: object) -> Sequence[object]:
    if isinstance(value, (list, tuple)):
        return value
    return ()
