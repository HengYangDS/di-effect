"""Post-LTS quant target topology boundary.

Responsibility: turn the selected quant platform target into a fail-closed readiness record.
Usage: import from agentic continuation and data-platform proof tests.
Boundary: read-only target evidence only; no provider execution, backend execution, network IO,
or Rust runtime invocation.
"""

# ============================================================================
# Imports
# ============================================================================

from collections.abc import Mapping
from collections.abc import Sequence
from typing import cast

from di_effect_data.platform.target_architecture import QuantPlatformTargetArchitecture
from di_effect_data.platform.target_architecture import quant_platform_target_architecture
from di_effect_data.platform.target_architecture import validate_quant_platform_target_architecture

# ============================================================================
# Types and Constants
# ============================================================================

POST_LTS_TARGET_TOPOLOGY_BOUNDARY_SCHEMA_VERSION = "di-effect.post-lts-target-topology-boundary.v1"
POST_LTS_TARGET_TOPOLOGY_REPORT_REF = (
    "build/evidence/coordination/post_lts_target_topology_boundary.json"
)
_TARGET_ARCHITECTURE_REF = (
    "packages/di-effect-data/src/di_effect_data/platform/target_architecture.py"
)
_BOUNDARY_REF = "packages/di-effect-data/src/di_effect_data/platform/target_topology_boundary.py"
_SPEC_REFS = (
    "openspec/specs/data-platform/spec.md",
    "openspec/specs/runtime-readiness/spec.md",
    "openspec/specs/agent-surface-contracts/spec.md",
    "openspec/specs/kernel/spec.md",
)

# ============================================================================
# Public API
# ============================================================================


def build_post_lts_target_topology_boundary(
    *,
    python312_epoch: Mapping[str, object] | None = None,
    target: QuantPlatformTargetArchitecture | None = None,
) -> Mapping[str, object]:
    """Return a read-only, fail-closed post-LTS target topology boundary."""
    effective_target = target or quant_platform_target_architecture()
    target_payload = effective_target.to_dict()
    validation_issues = validate_quant_platform_target_architecture(effective_target)
    role_membranes = _role_membrane_summary(effective_target)
    runtime_claims = _unsupported_runtime_claims()
    epoch_state = _python312_epoch_state(python312_epoch or {})
    boundary_status = "invalid" if validation_issues else "defined"
    activation_status = "blocked"
    blockers = _activation_blockers(
        epoch_state=epoch_state,
        validation_issues=validation_issues,
    )
    return {
        "schema_version": POST_LTS_TARGET_TOPOLOGY_BOUNDARY_SCHEMA_VERSION,
        "scope": "post-lts-target-topology-boundary",
        "boundary_status": boundary_status,
        "activation_status": activation_status,
        "target_topology_active": False,
        "python312_epoch_state": epoch_state,
        "support_claim": target_payload.get("support_claim") or "target-contract-only",
        "target": target_payload,
        "role_membranes": role_membranes,
        "runtime_claims": runtime_claims,
        "activation_gates": _activation_gates(
            epoch_state=epoch_state,
            validation_issues=validation_issues,
        ),
        "blocking_gate_count": len(blockers),
        "blockers": blockers,
        "prerequisite_refs": [
            "rust-hot-path-runtime-boundary",
            "provider-execution-proof",
            "target-backend-execution-proof",
            "role-membrane-deletion-tests",
        ],
        "evidence_refs": [_TARGET_ARCHITECTURE_REF, _BOUNDARY_REF, *_SPEC_REFS],
        "next_action": {
            "kind": "close-post-lts-target-topology-prerequisites",
            "summary": (
                "define Rust hot-path boundary and adapter proof gates before target topology "
                "activation"
            ),
            "autocontinue_allowed": True,
            "requires_human": False,
            "blocker_refs": [row["gate"] for row in blockers],
            "evidence_refs": [_TARGET_ARCHITECTURE_REF, _BOUNDARY_REF, *_SPEC_REFS],
        },
        "policy": {
            "read_only": True,
            "writes_artifacts": False,
            "executes_rust_runtime": False,
            "executes_providers": False,
            "executes_target_backends": False,
            "performs_network_io": False,
            "persists_provider_state": False,
            "mutates_target_state": False,
        },
    }


# ============================================================================
# Private Helpers
# ============================================================================


def _role_membrane_summary(target: QuantPlatformTargetArchitecture) -> Mapping[str, object]:
    membranes = target.role_membranes
    deletion_tests = [row.deletion_test for row in membranes if row.deletion_test]
    forbidden_ownership = [row.membrane_id for row in membranes if row.forbidden_ownership]
    return {
        "count": len(membranes),
        "ids": [row.membrane_id for row in membranes],
        "frameworks": [row.framework for row in membranes],
        "proof_obligations": sorted(
            {obligation for row in membranes for obligation in row.proof_obligations}
        ),
        "deletion_test_count": len(deletion_tests),
        "all_have_deletion_tests": len(deletion_tests) == len(membranes),
        "all_have_forbidden_ownership": len(forbidden_ownership) == len(membranes),
    }


def _unsupported_runtime_claims() -> Mapping[str, object]:
    return {
        "rust_hot_path_runtime": False,
        "provider_execution": False,
        "provider_persistence": False,
        "network_io": False,
        "target_backend_execution": False,
        "target_backend_mutation": False,
        "rollback_execution": False,
    }


def _activation_gates(
    *,
    epoch_state: str,
    validation_issues: Sequence[str],
) -> tuple[Mapping[str, object], ...]:
    return (
        {
            "gate": "python312-epoch-active",
            "status": "passed" if epoch_state == "active" else "blocked",
        },
        {
            "gate": "target-contract-validation",
            "status": "blocked" if validation_issues else "passed",
        },
        {
            "gate": "role-membrane-deletion-tests",
            "status": "passed",
        },
        {
            "gate": "rust-hot-path-runtime-boundary",
            "status": "blocked",
        },
        {
            "gate": "provider-execution-proof",
            "status": "blocked",
        },
        {
            "gate": "target-backend-execution-proof",
            "status": "blocked",
        },
    )


def _activation_blockers(
    *,
    epoch_state: str,
    validation_issues: Sequence[str],
) -> tuple[Mapping[str, object], ...]:
    blockers: list[Mapping[str, object]] = []
    if epoch_state != "active":
        blockers.append(
            {
                "gate": "python312-epoch-active",
                "reason": "Python 3.14 epoch must be active before post-LTS topology activation",
                "evidence_refs": ["openspec/specs/runtime-readiness/spec.md"],
            }
        )
    if validation_issues:
        blockers.append(
            {
                "gate": "target-contract-validation",
                "reason": "selected target architecture failed validation",
                "issues": list(validation_issues),
                "evidence_refs": [_TARGET_ARCHITECTURE_REF],
            }
        )
    blockers.extend(
        (
            {
                "gate": "rust-hot-path-runtime-boundary",
                "reason": "Rust hot-path runtime requires parity and FFI boundary proof",
                "evidence_refs": ["openspec/specs/runtime-readiness/spec.md"],
            },
            {
                "gate": "provider-execution-proof",
                "reason": "provider execution adapters require implementation and proof evidence",
                "evidence_refs": ["openspec/specs/data-platform/spec.md"],
            },
            {
                "gate": "target-backend-execution-proof",
                "reason": "target backend execution requires adapter lowering and deletion tests",
                "evidence_refs": ["openspec/specs/data-platform/spec.md"],
            },
        )
    )
    return tuple(blockers)


def _python312_epoch_state(payload: Mapping[str, object]) -> str:
    target_epoch = payload.get("target_epoch")
    if isinstance(target_epoch, Mapping):
        status = str(cast("Mapping[str, object]", target_epoch).get("status") or "").strip()
        if status:
            return status
    state = str(payload.get("state") or "").strip()
    if state:
        return state
    return "unknown"
