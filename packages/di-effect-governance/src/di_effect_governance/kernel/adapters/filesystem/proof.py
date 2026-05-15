"""Filesystem command proof-runner adapter.

Responsibility: run explicit proof commands and write command-result JSON evidence.
Usage: inject ``CommandProofRunner`` into ``GovernanceRuntimeAdapters.proof_runner``.
Boundary: explicit command execution only; no mutation orchestration, rollback, or proof selection.
"""

# ============================================================================
# Imports
# ============================================================================

import subprocess
from typing import Mapping
from typing import Tuple

from di_effect_compat.runtime.attrs import field
from di_effect_compat.runtime.attrs import frozen
from di_effect_contracts.repo.governance.kernel.errors import GovernanceError
from di_effect_contracts.repo.governance.kernel.errors import build_governance_error
from di_effect_contracts.repo.transitions.runtime.evidence import EvidenceBundle
from di_effect_contracts.repo.transitions.runtime.normalization import (
    normalize_transition_runtime_tokens,
)
from di_effect_contracts.repo.transitions.runtime.plans import TransitionPlan
from di_effect_core.result.base import Result

from .io import safe_filename_token
from .io import target_dir
from .io import truncate
from .io import write_json

# ============================================================================
# Types and Constants
# ============================================================================

DEFAULT_CAPTURE_CHARS = 20000
COMMAND_PROOF_SCHEMA_VERSION = 'di-effect.governance.filesystem.proof-command.v1'

# ============================================================================
# Public API
# ============================================================================


@frozen
class CommandProofRunner:
    """Run explicit proof commands and write command-result evidence JSON."""

    root: object
    sink_ref: str = 'var/evidence/proofs'
    commands: Tuple[str, ...] = field(
        factory=tuple,
        converter=normalize_transition_runtime_tokens,
    )
    timeout_seconds: int = 0
    capture_chars: int = DEFAULT_CAPTURE_CHARS

    def run_proofs(
        self,
        plan: TransitionPlan,
        evidence_bundle: EvidenceBundle,
    ) -> Result[GovernanceError, Tuple[str, ...]]:
        """Run explicit proof commands and return JSON evidence refs."""
        selected_commands = self.commands or evidence_bundle.replay_commands
        refs = []
        for index, command in enumerate(selected_commands):
            command_result = run_command(
                self.root,
                command,
                timeout_seconds=self.timeout_seconds,
                capture_chars=self.capture_chars,
            )
            ref = write_command_result(
                self.root,
                self.sink_ref,
                plan.plan_id,
                index,
                command_result,
            )
            refs.append(ref)
            if command_result['returncode'] != 0:
                return Result.failure(
                    build_governance_error(
                        'governance.proof_command_failed',
                        'governance proof command failed',
                        stage='prove',
                        subject_ids=plan.transition_contract.to_dict().get('subject_ids', []),
                        details={
                            'command': command,
                            'returncode': command_result['returncode'],
                            'evidence_ref': ref,
                        },
                    )
                )
        return Result.success(tuple(refs))


def run_command(
    root: object,
    command: str,
    *,
    timeout_seconds: int,
    capture_chars: int,
) -> Mapping[str, object]:
    """Run one shell command and return a serializable result payload."""
    try:
        completed = subprocess.run(  # noqa: S602
            command,
            cwd=str(root),
            shell=True,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            universal_newlines=True,
            timeout=timeout_seconds or None,
            check=False,
        )
        return {
            'schema_version': COMMAND_PROOF_SCHEMA_VERSION,
            'command': command,
            'returncode': completed.returncode,
            'stdout': truncate(completed.stdout, capture_chars),
            'stderr': truncate(completed.stderr, capture_chars),
        }
    except subprocess.TimeoutExpired as exc:
        return {
            'schema_version': COMMAND_PROOF_SCHEMA_VERSION,
            'command': command,
            'returncode': 124,
            'stdout': truncate(exc.stdout, capture_chars),
            'stderr': truncate(exc.stderr, capture_chars),
            'timed_out': True,
        }


def write_command_result(
    root: object,
    sink_ref: str,
    plan_id: str,
    index: int,
    command_result: Mapping[str, object],
) -> str:
    """Write one command-result JSON payload and return its path ref."""
    output_dir = target_dir(root, sink_ref)
    output_dir.mkdir(parents=True, exist_ok=True)
    output_path = output_dir / '{}.{}.json'.format(safe_filename_token(plan_id), index)
    write_json(output_path, command_result)
    return str(output_path)
