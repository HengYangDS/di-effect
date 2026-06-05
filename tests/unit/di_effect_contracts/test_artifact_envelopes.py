"""Tests for bounded artifact envelope contracts."""

from di_effect_contracts.repo.artifacts.envelopes import ARTIFACT_ENVELOPE_SCHEMA_VERSION
from di_effect_contracts.repo.artifacts.envelopes import artifact_envelope_summary_lines
from di_effect_contracts.repo.artifacts.envelopes import build_artifact_envelope
from di_effect_contracts.repo.artifacts.envelopes import build_artifact_source_map
from di_effect_contracts.repo.artifacts.envelopes import validate_artifact_envelope


def test_artifact_envelope_projects_bounded_refs_and_source_map() -> None:
    source_map = build_artifact_source_map(
        source_refs=[
            ' docs/operations/blueprint/bp-034-dual-rail-perfect-terminal-architecture.md '
        ],
        derived_refs=['var/artifacts/terminal/native-hot-path-proof.json'],
        normalized_hash='hash.native-hot-path',
    )

    envelope = build_artifact_envelope(
        artifact_kind='NativeHotPathProofPack',
        owner_refs=['agent-surface-contracts', 'NativeHotPathIR'],
        subject_refs=['terminal.native-hot-path'],
        artifact_refs=['artifact.native-hot-path.proof-pack'],
        proof_refs=['proof.native-hot-path.parity'],
        evidence_refs=['var/evidence/native-hot-path/parity.json'],
        chronicle_refs=['chronicle.terminal.native-hot-path'],
        token_budget_note='bounded refs only; do not inline benchmark logs',
        source_map=source_map,
    )

    assert validate_artifact_envelope(envelope) == ()
    assert envelope.envelope_id == 'envelope.nativehotpathproofpack.hash.native-hot-path'
    payload = envelope.to_dict()
    assert payload['schema_version'] == ARTIFACT_ENVELOPE_SCHEMA_VERSION
    assert payload['artifact_kind'] == 'nativehotpathproofpack'
    assert payload['source_map'] == {
        'source_refs': [
            'docs/operations/blueprint/bp-034-dual-rail-perfect-terminal-architecture.md'
        ],
        'derived_refs': ['var/artifacts/terminal/native-hot-path-proof.json'],
        'source_digest': '',
        'normalized_hash': 'hash.native-hot-path',
        'metadata': {},
    }


def test_artifact_envelope_validation_requires_terminal_context_refs() -> None:
    envelope = build_artifact_envelope(
        artifact_kind='handoff',
        source_map={'source_refs': ['docs/source.md']},
    )

    assert validate_artifact_envelope(envelope) == (
        'envelope.handoff.docs/source.md missing owner_refs',
        'envelope.handoff.docs/source.md missing subject_refs',
        'envelope.handoff.docs/source.md missing artifact_refs',
        'envelope.handoff.docs/source.md missing proof_refs',
        'envelope.handoff.docs/source.md missing evidence_refs',
        'envelope.handoff.docs/source.md missing chronicle_refs',
        'envelope.handoff.docs/source.md missing source_map.derived_refs',
        'envelope.handoff.docs/source.md missing token_budget_note',
    )


def test_artifact_envelope_summary_counts_refs_without_payload_expansion() -> None:
    envelope = build_artifact_envelope(
        artifact_kind='handoff',
        owner_refs=['agent-surface-contracts'],
        subject_refs=['terminal.handoff'],
        artifact_refs=['artifact.handoff'],
        proof_refs=['proof.handoff'],
        evidence_refs=['var/evidence/handoff.json'],
        chronicle_refs=['chronicle.handoff'],
        token_budget_note='compact refs only',
        source_map={
            'source_refs': ['openspec/specs/agent-surface-contracts/spec.md'],
            'derived_refs': ['var/artifacts/handoff.json'],
        },
    )

    assert artifact_envelope_summary_lines(envelope) == (
        'schema: di-effect.artifact-envelope.v1',
        'envelope: envelope.handoff.openspec/specs/agent-surface-contracts/spec.md kind=handoff',
        'refs: owners=1 subjects=1 artifacts=1 sources=1 derived=1',
        'proof: proofs=1 evidence=1 chronicle=1',
        'token_budget: compact refs only',
    )
