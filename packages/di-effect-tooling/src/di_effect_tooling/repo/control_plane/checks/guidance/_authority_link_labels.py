"""Validate guide-contract authority labels against native Markdown policy.

Responsibility: keep guide-contract authority and projection labels covered by canonical
Markdown target labels.
Usage: called by the agent guide contract checker before scanning active Markdown surfaces.
Boundary: policy-to-policy consistency only; Markdown line scanning lives in the shared
reference-label runtime.
"""

# ============================================================================
# Imports
# ============================================================================

import posixpath
from collections.abc import Sequence

from attrs import frozen

from di_effect_tooling.repo.runtime.arguments.namespace import RuntimeNamespace
from di_effect_tooling.repo.runtime.markdown.reference_labels import ReferenceLabelPolicy
from di_effect_tooling.repo.runtime.policy.paths import normalize_rel_path

# ============================================================================
# Public API
# ============================================================================


def collect_canonical_target_label_policy_issues(
    policy: RuntimeNamespace,
    reference_policy: ReferenceLabelPolicy,
) -> list[str]:
    """Return guide-contract labels missing from native Markdown canonical target policy."""
    canonical_labels = _canonical_target_label_policy_map(reference_policy)
    issues: list[str] = []
    for requirement in _canonical_target_label_requirements(policy):
        labels = canonical_labels.get(requirement.target_path)
        if labels is None:
            issues.append(
                f'{requirement.owner}: canonical target-label policy is missing target '
                f'{requirement.target_path!r} for label {requirement.label!r}'
            )
            continue
        if requirement.label in labels:
            continue
        issues.append(
            f'{requirement.owner}: canonical target-label policy for target '
            f'{requirement.target_path!r} is missing label {requirement.label!r}'
        )
    return issues


# ============================================================================
# Private Helpers
# ============================================================================


@frozen
class _CanonicalTargetLabelRequirement:
    target_path: str
    label: str
    owner: str


def _canonical_target_label_policy_map(
    reference_policy: ReferenceLabelPolicy,
) -> dict[str, frozenset[str]]:
    return {
        _normalize_canonical_target_path(row.target_path): frozenset(row.labels)
        for row in reference_policy.canonical_target_labels
    }


def _canonical_target_label_requirements(
    policy: RuntimeNamespace,
) -> tuple[_CanonicalTargetLabelRequirement, ...]:
    requirements: list[_CanonicalTargetLabelRequirement] = []
    _append_path_label_requirements(
        requirements,
        tuple(policy.RULES_ROOT_AUTHORITY_ROWS),
        owner='rules_root.authority_rows',
    )
    _append_surface_label_requirements(
        requirements,
        tuple(policy.RULES_ROOT_PLACEMENT_ROWS),
        owner='rules_root.placement_rows',
    )
    _append_path_label_requirements(
        requirements,
        tuple(policy.AGENT_GUIDE_AUTHORITY_ROWS),
        owner='agent_guide.authority_rows',
    )
    _append_required_reading_label_requirements(
        requirements,
        tuple(policy.AGENT_GUIDE_REQUIRED_READING_ROWS),
        owner='agent_guide.required_reading_rows',
    )
    _append_surface_label_requirements(
        requirements,
        tuple(policy.AGENT_RULES_ROLE_ROWS),
        owner='agent_rules_taxonomy.roles',
    )
    _append_surface_label_requirements(
        requirements,
        tuple(policy.GUIDELINE_ROLE_ROWS),
        owner='guideline_taxonomy.roles',
    )
    _append_surface_label_requirements(
        requirements,
        tuple(policy.AIASSISTANT_RULES_ROLE_ROWS),
        owner='aiassistant_rules_taxonomy.roles',
    )
    return tuple(dict.fromkeys(requirements))


def _append_path_label_requirements(
    requirements: list[_CanonicalTargetLabelRequirement],
    rows: Sequence[RuntimeNamespace],
    *,
    owner: str,
) -> None:
    for row in rows:
        for path, label in zip(tuple(row.paths), tuple(row.path_labels), strict=False):
            _append_canonical_target_label_requirement(requirements, path, label, owner)


def _append_required_reading_label_requirements(
    requirements: list[_CanonicalTargetLabelRequirement],
    rows: Sequence[RuntimeNamespace],
    *,
    owner: str,
) -> None:
    for row in rows:
        _append_canonical_target_label_requirement(requirements, row.path, row.label, owner)


def _append_surface_label_requirements(
    requirements: list[_CanonicalTargetLabelRequirement],
    rows: Sequence[RuntimeNamespace],
    *,
    owner: str,
) -> None:
    for row in rows:
        _append_canonical_target_label_requirement(
            requirements,
            row.surface_path,
            row.surface_label,
            owner,
        )


def _append_canonical_target_label_requirement(
    requirements: list[_CanonicalTargetLabelRequirement],
    target_path: object,
    label: object,
    owner: str,
) -> None:
    normalized_target = _normalize_canonical_target_path(str(target_path))
    normalized_label = str(label).strip()
    if not normalized_target or not normalized_label:
        return
    requirements.append(
        _CanonicalTargetLabelRequirement(
            target_path=normalized_target,
            label=normalized_label,
            owner=owner,
        )
    )


def _normalize_canonical_target_path(target_path: str) -> str:
    normalized = posixpath.normpath(normalize_rel_path(str(target_path).strip()))
    if normalized == '.':
        return ''
    return normalized.removeprefix('./')
