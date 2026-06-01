"""Pydantic optional promotion proof-gate policy helpers.

Responsibility: Parse and validate structured gates required before Pydantic promotion.
Usage: Imported by optional dependency policy loading and CI/runtime policy checks.
Boundary: Pydantic promotion proof gates only; owner, extra, and lock checks stay in sibling helpers.
"""

# ============================================================================
# Imports
# ============================================================================

from dataclasses import dataclass
from typing import cast

from di_effect_tooling.repo.runtime.command_plane_registry.resolution.lookup import (
    resolve_command_plane_command_spec_for_tool,
)
from di_effect_tooling.repo.runtime.policy.require_scalar import require_string
from di_effect_tooling.repo.runtime.policy.require_sequence import require_string_tuple

# ============================================================================
# Types and Constants
# ============================================================================

_EXPECTED_PYDANTIC_PROMOTION_PROOF_GATES: dict[
    str,
    tuple[tuple[str, ...], tuple[str, ...], str],
] = {
    'core-invariant': (
        ('live-core-invariant', 'owner-package-boundary', 'optional-extra-boundary'),
        (
            'repo.check.config.ci-runtime-policy',
            'repo.check.dependencies.optional-usage',
            'repo.check.dependencies.optional-extras',
        ),
        'runtime-readiness.pydantic-optionality',
    ),
    'import-baseline': (
        ('import-baseline', 'package-import-boundary', 'dependency-unused-boundary'),
        ('repo.check.boundaries.package-imports', 'repo.check.quality.deptry'),
        'core-runtime-import-baseline',
    ),
    'dependency-impact-benchmark': (
        ('dependency-lockfile-impact', 'python-minor-portability', 'cold-start-benchmark'),
        ('test.benchmarks', 'test.benchmark.baseline', 'test.benchmark.compare'),
        'python-portability-authority.runtime.portability-lanes',
    ),
}

# ============================================================================
# Public API
# ============================================================================


@dataclass(frozen=True)
class PydanticPromotionProofGate:
    """Structured proof required before Pydantic can become mandatory."""

    id: str
    covers: tuple[str, ...]
    tool_ids: tuple[str, ...]
    evidence_scope: str


def parse_pydantic_promotion_proof_gates(
    raw: object,
) -> tuple[PydanticPromotionProofGate, ...]:
    """Parse structured Pydantic promotion proof gates from policy TOML."""
    if raw is None:
        return ()
    if not isinstance(raw, list):
        raise TypeError(f'Expected pydantic.promotion_proof_gate list, got {type(raw).__name__}')
    parsed: list[PydanticPromotionProofGate] = []
    for item in raw:
        if not isinstance(item, dict):
            raise TypeError('pydantic.promotion_proof_gate rows must be TOML tables')
        row = cast(dict[str, object], item)
        gate_id = require_string(row.get('id'), field='pydantic.promotion_proof_gate.id')
        parsed.append(
            PydanticPromotionProofGate(
                id=gate_id,
                covers=require_string_tuple(
                    row.get('covers'),
                    field=f'pydantic.promotion_proof_gate.{gate_id}.covers',
                ),
                tool_ids=require_string_tuple(
                    row.get('tool_ids'),
                    field=f'pydantic.promotion_proof_gate.{gate_id}.tool_ids',
                ),
                evidence_scope=require_string(
                    row.get('evidence_scope'),
                    field=f'pydantic.promotion_proof_gate.{gate_id}.evidence_scope',
                ),
            )
        )
    return tuple(parsed)


def collect_pydantic_promotion_proof_gate_issues(
    gates: tuple[PydanticPromotionProofGate, ...],
    *,
    policy_path: str,
) -> list[str]:
    """Return structured optional-to-mandatory Pydantic promotion proof issues."""
    issues: list[str] = []
    _check_expected_pydantic_promotion_gate_ids(issues, gates, policy_path=policy_path)
    for gate in gates:
        expected = _EXPECTED_PYDANTIC_PROMOTION_PROOF_GATES.get(gate.id)
        if expected is None:
            continue
        expected_covers, expected_tool_ids, expected_scope = expected
        _check_exact_tokens(
            issues,
            gate_id=gate.id,
            label='covers',
            actual=gate.covers,
            expected=expected_covers,
            policy_path=policy_path,
        )
        _check_exact_tokens(
            issues,
            gate_id=gate.id,
            label='tool_ids',
            actual=gate.tool_ids,
            expected=expected_tool_ids,
            policy_path=policy_path,
        )
        if gate.evidence_scope != expected_scope:
            issues.append(
                f'{policy_path}: pydantic promotion gate {gate.id!r} evidence_scope must be '
                f'{expected_scope!r}'
            )
        for tool_id in gate.tool_ids:
            if resolve_command_plane_command_spec_for_tool(tool_id) is None:
                issues.append(
                    f'{policy_path}: pydantic promotion gate {gate.id!r} references '
                    f'unregistered command-plane tool id {tool_id!r}'
                )
    return issues


# ============================================================================
# Private Helpers
# ============================================================================


def _check_expected_pydantic_promotion_gate_ids(
    issues: list[str],
    gates: tuple[PydanticPromotionProofGate, ...],
    *,
    policy_path: str,
) -> None:
    seen: set[str] = set()
    duplicates: set[str] = set()
    for gate in gates:
        if gate.id in seen:
            duplicates.add(gate.id)
        seen.add(gate.id)
    expected = set(_EXPECTED_PYDANTIC_PROMOTION_PROOF_GATES)
    missing = sorted(expected - seen)
    extra = sorted(seen - expected)
    if missing:
        issues.append(
            f'{policy_path}: missing pydantic promotion proof gates: ' + ', '.join(missing)
        )
    if extra:
        issues.append(f'{policy_path}: unknown pydantic promotion proof gates: ' + ', '.join(extra))
    if duplicates:
        issues.append(
            f'{policy_path}: duplicate pydantic promotion proof gates: '
            + ', '.join(sorted(duplicates))
        )


def _check_exact_tokens(
    issues: list[str],
    *,
    gate_id: str,
    label: str,
    actual: tuple[str, ...],
    expected: tuple[str, ...],
    policy_path: str,
) -> None:
    actual_set = set(actual)
    expected_set = set(expected)
    duplicates = sorted({token for token in actual if actual.count(token) > 1})
    missing = sorted(expected_set - actual_set)
    extra = sorted(actual_set - expected_set)
    if missing:
        issues.append(
            f'{policy_path}: pydantic promotion gate {gate_id!r} {label} missing: '
            + ', '.join(missing)
        )
    if extra:
        issues.append(
            f'{policy_path}: pydantic promotion gate {gate_id!r} {label} unknown: '
            + ', '.join(extra)
        )
    if duplicates:
        issues.append(
            f'{policy_path}: pydantic promotion gate {gate_id!r} {label} duplicates: '
            + ', '.join(duplicates)
        )
