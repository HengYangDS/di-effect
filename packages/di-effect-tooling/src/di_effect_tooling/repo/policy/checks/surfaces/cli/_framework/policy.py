"""CLI framework policy helpers.

Responsibility: load CLI framework scan defaults from policy TOML.
Usage: import constants in CLI framework checks.
Boundary: parse policy file with strict validation only.
"""

# ============================================================================
# Imports
# ============================================================================

from dataclasses import dataclass
from pathlib import Path
from typing import TYPE_CHECKING
from typing import cast

from di_effect_tooling.repo.runtime.policy.bind.sequences import bind_path_tuple_fields
from di_effect_tooling.repo.runtime.policy.bind.sequences import bind_string_tuple_fields
from di_effect_tooling.repo.runtime.policy.loading import bind_lazy_toml_policy_attributes
from di_effect_tooling.repo.runtime.policy.require_scalar import require_string
from di_effect_tooling.repo.runtime.policy.require_sequence import require_string_tuple

# ============================================================================
# Type Checking
# ============================================================================

if TYPE_CHECKING:
    CLI_FRAMEWORK_DEFAULT_PATHS: tuple[str, ...]
    CLI_FRAMEWORK_ADAPTER_ENFORCED_PREFIXES: tuple[str, ...]
    CLI_FRAMEWORK_EXCLUDED_DIRS: tuple[str, ...]
    CLI_FRAMEWORK_ACTIVE_FRAMEWORK: str
    CLI_FRAMEWORK_ACTIVE_ADAPTER: str
    CLI_FRAMEWORK_CANDIDATE_FRAMEWORK: str
    CLI_FRAMEWORK_CANDIDATE_STATUS: str
    CLI_FRAMEWORK_PILOT_FRAMEWORK: str
    CLI_FRAMEWORK_PILOT_STATUS: str
    CLI_FRAMEWORK_PILOT_COMMAND_TOOL_IDS: tuple[str, ...]
    CLI_FRAMEWORK_MIGRATION_REQUIRES: tuple[str, ...]
    CLI_FRAMEWORK_MIGRATION_PROOF_GATES: tuple['CliFrameworkMigrationProofGate', ...]

# ============================================================================
# Types and Constants
# ============================================================================

CLI_FRAMEWORK_POLICY_ENV = 'DI_EFFECT_CLI_FRAMEWORK_POLICY_PATH'
CLI_FRAMEWORK_POLICY_DEFAULT_PATH = Path('.config/tooling/repo/cli_framework.toml')
CLI_FRAMEWORK_POLICY_PATH = CLI_FRAMEWORK_POLICY_DEFAULT_PATH.as_posix()
_LAZY_POLICY_ATTRIBUTE_NAMES = (
    'CLI_FRAMEWORK_DEFAULT_PATHS',
    'CLI_FRAMEWORK_ADAPTER_ENFORCED_PREFIXES',
    'CLI_FRAMEWORK_EXCLUDED_DIRS',
    'CLI_FRAMEWORK_ACTIVE_FRAMEWORK',
    'CLI_FRAMEWORK_ACTIVE_ADAPTER',
    'CLI_FRAMEWORK_CANDIDATE_FRAMEWORK',
    'CLI_FRAMEWORK_CANDIDATE_STATUS',
    'CLI_FRAMEWORK_PILOT_FRAMEWORK',
    'CLI_FRAMEWORK_PILOT_STATUS',
    'CLI_FRAMEWORK_PILOT_COMMAND_TOOL_IDS',
    'CLI_FRAMEWORK_MIGRATION_REQUIRES',
    'CLI_FRAMEWORK_MIGRATION_PROOF_GATES',
)

# ============================================================================
# Public API
# ============================================================================


@dataclass(frozen=True)
class CliFrameworkMigrationProofGate:
    """One structured proof gate required before a CLI framework migration."""

    id: str
    covers: tuple[str, ...]
    tool_ids: tuple[str, ...]
    evidence_scope: str


# ============================================================================
# Private Helpers
# ============================================================================


def _parse_migration_proof_gates(
    raw: object,
) -> tuple[CliFrameworkMigrationProofGate, ...]:
    if not isinstance(raw, list):
        raise TypeError(f'Expected decision.migration_proof_gate list, got {type(raw).__name__}')
    parsed: list[CliFrameworkMigrationProofGate] = []
    for item in raw:
        if not isinstance(item, dict):
            raise TypeError('decision.migration_proof_gate rows must be TOML tables')
        row = cast(dict[str, object], item)
        parsed.append(
            CliFrameworkMigrationProofGate(
                id=require_string(row.get('id'), field='decision.migration_proof_gate.id'),
                covers=require_string_tuple(
                    row.get('covers'),
                    field='decision.migration_proof_gate.covers',
                ),
                tool_ids=require_string_tuple(
                    row.get('tool_ids'),
                    field='decision.migration_proof_gate.tool_ids',
                ),
                evidence_scope=require_string(
                    row.get('evidence_scope'),
                    field='decision.migration_proof_gate.evidence_scope',
                ),
            )
        )
    return tuple(parsed)


def _apply_payload(namespace: dict[str, object], payload: dict[str, object]) -> None:
    scan = cast(dict[str, object], payload['scan'])
    bind_path_tuple_fields(
        namespace,
        scan,
        section='scan',
        bindings=(
            ('CLI_FRAMEWORK_DEFAULT_PATHS', 'default_paths'),
            ('CLI_FRAMEWORK_ADAPTER_ENFORCED_PREFIXES', 'adapter_enforced_prefixes'),
        ),
    )
    bind_string_tuple_fields(
        namespace,
        scan,
        section='scan',
        bindings=(('CLI_FRAMEWORK_EXCLUDED_DIRS', 'excluded_dirs'),),
    )
    decision = cast(dict[str, object], payload['decision'])
    namespace['CLI_FRAMEWORK_ACTIVE_FRAMEWORK'] = require_string(
        decision.get('active_framework'),
        field='decision.active_framework',
    )
    namespace['CLI_FRAMEWORK_ACTIVE_ADAPTER'] = require_string(
        decision.get('active_adapter'),
        field='decision.active_adapter',
    )
    namespace['CLI_FRAMEWORK_CANDIDATE_FRAMEWORK'] = require_string(
        decision.get('candidate_framework'),
        field='decision.candidate_framework',
    )
    namespace['CLI_FRAMEWORK_CANDIDATE_STATUS'] = require_string(
        decision.get('candidate_status'),
        field='decision.candidate_status',
    )
    namespace['CLI_FRAMEWORK_PILOT_FRAMEWORK'] = require_string(
        decision.get('pilot_framework'),
        field='decision.pilot_framework',
    )
    namespace['CLI_FRAMEWORK_PILOT_STATUS'] = require_string(
        decision.get('pilot_status'),
        field='decision.pilot_status',
    )
    bind_string_tuple_fields(
        namespace,
        decision,
        section='decision',
        bindings=(
            ('CLI_FRAMEWORK_PILOT_COMMAND_TOOL_IDS', 'pilot_command_tool_ids'),
            ('CLI_FRAMEWORK_MIGRATION_REQUIRES', 'migration_requires'),
        ),
    )
    namespace['CLI_FRAMEWORK_MIGRATION_PROOF_GATES'] = _parse_migration_proof_gates(
        decision.get('migration_proof_gate')
    )


# ============================================================================
# Module State
# ============================================================================

_default_policy_values = bind_lazy_toml_policy_attributes(
    globals(),
    names=_LAZY_POLICY_ATTRIBUTE_NAMES,
    env_key=CLI_FRAMEWORK_POLICY_ENV,
    default_rel=CLI_FRAMEWORK_POLICY_DEFAULT_PATH,
    apply_payload=_apply_payload,
)
