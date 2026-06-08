"""External project governance CLI surface.

Responsibility: expose the observe/advise external governance runtime as a command-plane callable.
Usage: invoke through ``di-effect repo governance external-run --profile profile.json``.
Boundary: CLI parsing and runtime composition only; filesystem adapters run only when explicitly
requested.
"""

# ============================================================================
# Imports
# ============================================================================

import argparse
import json
import sys
from collections.abc import Sequence
from pathlib import Path

from di_effect_contracts.repo.governance.external.composition import ExternalGovernanceProfile
from di_effect_contracts.repo.governance.kernel.errors import GovernanceError
from di_effect_contracts.repo.transitions.runtime.outcomes import TransitionOutcome
from di_effect_governance.kernel.adapters.filesystem.chronicle import FilesystemChroniclePublisher
from di_effect_governance.kernel.adapters.filesystem.evidence import FilesystemEvidencePublisher
from di_effect_governance.kernel.adapters.filesystem.observe import FilesystemAdviceProducer
from di_effect_governance.kernel.adapters.filesystem.observe import FilesystemStateScanner
from di_effect_governance.kernel.adapters.filesystem.projection import FilesystemProjectionPublisher
from di_effect_governance.kernel.adapters.filesystem.proof import CommandProofRunner
from di_effect_governance.kernel.adapters.runtime import GovernanceRuntimeAdapters
from di_effect_governance.kernel.external.payloads import external_governance_outcome_payload
from di_effect_governance.kernel.external.payloads import external_governance_summary_lines
from di_effect_governance.kernel.external.profiles import first_profile_text
from di_effect_governance.kernel.external.profiles import load_external_governance_profile
from di_effect_governance.kernel.external.profiles import resolve_external_profile_runtime_root
from di_effect_governance.kernel.external.runtime import run_external_governance_profile

# ============================================================================
# Types and Constants
# ============================================================================

_DEFAULT_EVIDENCE_SINK = 'var/evidence'

# ============================================================================
# Definition Bindings
# ============================================================================

_DEFAULT_COMMAND_NAME = 'di-effect repo governance external-run'

# ============================================================================
# Private Helpers
# ============================================================================


def _emit_outcome(output: str, outcome: TransitionOutcome) -> int:
    payload = external_governance_outcome_payload(outcome)
    if output == 'summary':
        sys.stdout.write('\n'.join(external_governance_summary_lines(payload)))
        sys.stdout.write('\n')
    else:
        sys.stdout.write(json.dumps(payload, indent=2, sort_keys=True))
        sys.stdout.write('\n')
    return 0


def _parser(command_name: str) -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog=command_name,
        description='Run external project governance observe/advise runtime.',
    )
    parser.add_argument('--profile', required=True, help='Path to an external governance profile.')
    parser.add_argument(
        '--mode',
        default='observe',
        choices=('observe', 'advise'),
        help='Runtime mode.',
    )
    parser.add_argument(
        '--subject',
        action='append',
        default=[],
        help='Subject id to include; may be repeated.',
    )
    parser.add_argument(
        '--contract',
        action='append',
        default=[],
        help='Contract id to attach to resolved subjects; may be repeated.',
    )
    parser.add_argument(
        '--filesystem-runtime',
        action='store_true',
        help='Run explicit local filesystem adapters for refs and evidence.',
    )
    parser.add_argument(
        '--output',
        default='json',
        choices=('json', 'summary'),
        help='Output format.',
    )
    return parser


def _filesystem_adapters(
    profile: ExternalGovernanceProfile,
    profile_path: Path,
) -> GovernanceRuntimeAdapters:
    root = resolve_external_profile_runtime_root(profile, profile_path)
    sink_ref = first_profile_text(profile.evidence_sink.refs) or _DEFAULT_EVIDENCE_SINK
    return GovernanceRuntimeAdapters(
        state_scanner=FilesystemStateScanner(root, sink_ref=_join_sink(sink_ref, 'state')),
        advice_producer=FilesystemAdviceProducer(root, sink_ref=_join_sink(sink_ref, 'advice')),
        proof_runner=CommandProofRunner(root, sink_ref=_join_sink(sink_ref, 'proofs')),
        evidence_publisher=FilesystemEvidencePublisher(
            root, sink_ref=_join_sink(sink_ref, 'bundles')
        ),
        chronicle_publisher=FilesystemChroniclePublisher(
            root, sink_ref=_join_sink(sink_ref, 'chronicle')
        ),
        projection_publisher=FilesystemProjectionPublisher(
            root, sink_ref=_join_sink(sink_ref, 'projections')
        ),
    )


def _emit_error(reason: str, exc: BaseException) -> None:
    sys.stderr.write(
        json.dumps(
            {'status': 'failed', 'reason': reason, 'error': str(exc)},
            indent=2,
            sort_keys=True,
        )
    )
    sys.stderr.write('\n')


def _emit_governance_error_status(error: GovernanceError) -> int:
    _emit_governance_error(error)
    return 1


def _emit_governance_error(error: GovernanceError) -> None:
    sys.stderr.write(
        json.dumps(
            {
                'status': 'failed',
                'code': error.code,
                'message': error.message,
                'stage': error.stage,
                'subject_ids': list(error.subject_ids),
                'details': error.details.to_dict(),
            },
            indent=2,
            sort_keys=True,
        )
    )
    sys.stderr.write('\n')


def _join_sink(sink_ref: str, name: str) -> str:
    return str(Path(sink_ref) / name)


# ============================================================================
# Main
# ============================================================================


def main(
    args: Sequence[str] | None = None,
    *,
    command_name: str = _DEFAULT_COMMAND_NAME,
) -> int:
    """Run the external project governance command."""
    namespace = _parser(command_name).parse_args(list(args or ()))
    profile_path = Path(namespace.profile)
    try:
        profile = load_external_governance_profile(profile_path)
        adapters = (
            _filesystem_adapters(profile, profile_path) if namespace.filesystem_runtime else None
        )
        result = run_external_governance_profile(
            profile,
            mode=namespace.mode,
            subject_ids=namespace.subject or None,
            contract_ids=namespace.contract or None,
            runtime_adapters=adapters,
        )
    except (OSError, TypeError, ValueError) as exc:
        _emit_error('external governance profile invalid', exc)
        return 2
    return result.fold(
        _emit_governance_error_status,
        lambda outcome: _emit_outcome(namespace.output, outcome),
    )
