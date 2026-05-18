"""Filesystem observe/advise adapters.

Responsibility: write bounded read-only state snapshots and advice artifacts for observe/advise
governance runtime runs.
Usage: inject ``FilesystemStateScanner`` and ``FilesystemAdviceProducer`` into
``GovernanceRuntimeAdapters``.
Boundary: local observe/advise artifacts only; no provider execution, provider persistence,
mutation, rollback, block mode, auto mode, or proof execution.
"""

# ============================================================================
# Imports
# ============================================================================

import hashlib
from pathlib import Path
from typing import Mapping
from typing import Tuple
from typing import Union

from di_effect_compat.runtime.attrs import field
from di_effect_compat.runtime.attrs import frozen
from di_effect_contracts.repo.transitions.runtime.evidence import EvidenceBundle
from di_effect_contracts.repo.transitions.runtime.normalization import (
    normalize_transition_runtime_tokens,
)
from di_effect_contracts.repo.transitions.runtime.plans import TransitionPlan

from .io import path_ref
from .io import resolve_path
from .io import safe_filename_token
from .io import target_dir
from .io import truncate
from .io import write_json

# ============================================================================
# Types and Constants
# ============================================================================

DEFAULT_SCAN_MAX_FILES = 64
DEFAULT_ADVICE_MAX_REFS = 32
DEFAULT_ADVICE_TOKEN_CHARS = 512
STATE_SNAPSHOT_SCHEMA_VERSION = 'di-effect.governance.filesystem.state.v1'
ADVICE_SCHEMA_VERSION = 'di-effect.governance.filesystem.advice.v1'
PathRef = Union[str, Path]
UNSUPPORTED_ADVICE_ACTIONS = (
    'provider_execution',
    'provider_persistence',
    'mutation',
    'rollback',
    'block',
    'auto',
)

# ============================================================================
# Public API
# ============================================================================


@frozen
class FilesystemStateScanner:
    """Write a bounded read-only filesystem state snapshot for one transition plan."""

    root: PathRef
    sink_ref: str = 'var/evidence/state'
    source_refs: Tuple[str, ...] = field(
        factory=tuple,
        converter=normalize_transition_runtime_tokens,
    )
    max_files: int = DEFAULT_SCAN_MAX_FILES

    def scan_state(self, plan: TransitionPlan) -> str:
        """Scan selected plan source refs and return a snapshot path ref."""
        output_dir = target_dir(self.root, self.sink_ref)
        output_dir.mkdir(parents=True, exist_ok=True)
        payload = state_snapshot_payload(
            self.root,
            plan,
            source_refs=self.source_refs,
            max_files=self.max_files,
        )
        output_path = output_dir / f'{safe_filename_token(plan.plan_id)}.json'
        write_json(output_path, payload)
        return str(output_path)


@frozen
class FilesystemAdviceProducer:
    """Write bounded advice artifacts as local JSON files."""

    root: PathRef
    sink_ref: str = 'var/evidence/advice'
    source_refs: Tuple[str, ...] = field(
        factory=tuple,
        converter=normalize_transition_runtime_tokens,
    )
    max_refs: int = DEFAULT_ADVICE_MAX_REFS
    token_chars: int = DEFAULT_ADVICE_TOKEN_CHARS

    def produce_advice(
        self,
        plan: TransitionPlan,
        evidence_bundle: EvidenceBundle,
    ) -> str:
        """Write one advice artifact and return its path ref."""
        output_dir = target_dir(self.root, self.sink_ref)
        output_dir.mkdir(parents=True, exist_ok=True)
        output_path = output_dir / f'{safe_filename_token(plan.plan_id)}.json'
        write_json(
            output_path,
            advice_payload(
                plan,
                evidence_bundle,
                source_refs=self.source_refs,
                max_refs=self.max_refs,
                token_chars=self.token_chars,
            ),
        )
        return str(output_path)


def state_snapshot_payload(
    root: PathRef,
    plan: TransitionPlan,
    *,
    source_refs: Tuple[str, ...],
    max_files: int,
) -> Mapping[str, object]:
    """Return one bounded filesystem state snapshot payload."""
    refs = source_refs or plan_source_refs(plan)
    files = []
    omitted = 0
    for ref in refs:
        for candidate in iter_scan_files(root, ref, max_files=max_files - len(files)):
            if len(files) >= max_files:
                omitted += 1
                break
            files.append(file_state(root, candidate))
    return {
        'schema_version': STATE_SNAPSHOT_SCHEMA_VERSION,
        'plan_id': plan.plan_id,
        'mode': plan.mode,
        'profile_id': plan.profile_id,
        'pack_id': plan.pack_id,
        'source_refs': list(refs),
        'max_files': max_files,
        'file_count': len(files),
        'omitted_files': omitted,
        'files': files,
    }


def plan_source_refs(plan: TransitionPlan) -> Tuple[str, ...]:
    """Return source refs selected from plan artifacts or owner surfaces."""
    refs = []
    for artifact in plan.artifacts:
        refs.extend(artifact.source_refs)
    if refs:
        return tuple(refs)
    contract = plan.transition_contract.to_dict()
    return normalize_transition_runtime_tokens(contract.get('owner_surfaces'))


def iter_scan_files(root: PathRef, ref: str, *, max_files: int) -> Tuple[Path, ...]:
    """Return bounded file paths for one source ref."""
    if max_files <= 0:
        return ()
    path = resolve_path(root, ref)
    if path.is_file():
        return (path,)
    if not path.is_dir():
        return ()
    files = []
    for candidate in sorted(path.rglob('*')):
        if len(files) >= max_files:
            break
        if candidate.is_file():
            files.append(candidate)
    return tuple(files)


def file_state(root: PathRef, path: Path) -> Mapping[str, object]:
    """Return metadata and digest for one file."""
    return {
        'path': path_ref(root, path),
        'size': path.stat().st_size,
        'sha256': sha256(path),
    }


def sha256(path: Path) -> str:
    """Return the SHA-256 digest for one file."""
    digest = hashlib.sha256()
    with path.open('rb') as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b''):
            digest.update(chunk)
    return digest.hexdigest()


def advice_payload(
    plan: TransitionPlan,
    evidence_bundle: EvidenceBundle,
    *,
    source_refs: Tuple[str, ...],
    max_refs: int,
    token_chars: int,
) -> Mapping[str, object]:
    """Return one serializable bounded advice artifact payload."""
    transition_contract = plan.transition_contract.to_dict()
    subject_ids = _bounded_tokens(
        transition_contract.get('subject_ids'),
        max_refs=max_refs,
        token_chars=token_chars,
    )
    owner_surfaces = _bounded_tokens(
        transition_contract.get('owner_surfaces'),
        max_refs=max_refs,
        token_chars=token_chars,
    )
    selected_source_refs = _bounded_tokens(
        source_refs or owner_surfaces,
        max_refs=max_refs,
        token_chars=token_chars,
    )
    proof_set_ids = _bounded_tokens(
        _merge_tokens(evidence_bundle.proof_set_ids, plan.proof_set_ids),
        max_refs=max_refs,
        token_chars=token_chars,
    )
    replay_commands = _bounded_tokens(
        evidence_bundle.replay_commands,
        max_refs=max_refs,
        token_chars=token_chars,
    )
    evidence_refs = _bounded_tokens(
        evidence_bundle.evidence_refs,
        max_refs=max_refs,
        token_chars=token_chars,
    )
    recommendations = advice_recommendations(
        plan,
        subject_ids=subject_ids,
        proof_set_ids=proof_set_ids,
        replay_commands=replay_commands,
        evidence_refs=evidence_refs,
    )
    return {
        'schema_version': ADVICE_SCHEMA_VERSION,
        'plan_id': plan.plan_id,
        'mode': plan.mode,
        'profile_id': plan.profile_id,
        'pack_id': plan.pack_id,
        'transition_id': evidence_bundle.transition_id,
        'evidence_bundle_id': evidence_bundle.bundle_id,
        'subject_ids': list(subject_ids),
        'owner_surfaces': list(owner_surfaces),
        'source_refs': list(selected_source_refs),
        'proof_set_ids': list(proof_set_ids),
        'replay_commands': list(replay_commands),
        'evidence_refs': list(evidence_refs),
        'omitted_evidence_refs': _omitted_count(evidence_bundle.evidence_refs, max_refs=max_refs),
        'recommendations': list(recommendations),
        'action_row_count': len(recommendations),
        'requires_human_confirmation': True,
        'provider_execution_supported': False,
        'provider_persistence_supported': False,
        'mutation_supported': False,
        'rollback_supported': False,
        'block_supported': False,
        'auto_supported': False,
        'unsupported_actions': list(UNSUPPORTED_ADVICE_ACTIONS),
    }


def advice_recommendations(
    plan: TransitionPlan,
    *,
    subject_ids: Tuple[str, ...],
    proof_set_ids: Tuple[str, ...],
    replay_commands: Tuple[str, ...],
    evidence_refs: Tuple[str, ...],
) -> Tuple[Mapping[str, object], ...]:
    """Return deterministic bounded recommendation rows for one governance run."""
    evidence_anchor = _first_token(evidence_refs)
    next_command = _first_token(replay_commands)
    confidence = _recommendation_confidence(proof_set_ids, evidence_refs)
    if plan.mode == 'advise':
        action = 'review-before-provider-action'
        finding_id = 'provider-action-review'
        finding = 'provider action remains outside the current local filesystem runtime'
        recommended_action = (
            'Review the bounded evidence refs and replay commands before any provider action.'
        )
        reason = (
            'Advise mode can recommend next steps, but provider execution and mutation remain '
            'disabled in the current runtime.'
        )
        risk = 'provider actions remain unsupported by the current runtime'
        risk_level = 'medium'
    else:
        action = 'record-observation'
        finding_id = 'local-observation-recorded'
        finding = 'observe mode recorded local governance evidence only'
        recommended_action = 'Record the observation and use the evidence refs for later review.'
        reason = (
            'Observe mode records local governance evidence only; no provider action is authorized.'
        )
        risk = 'mutation and provider action are not part of observe mode'
        risk_level = 'low'

    rows = [
        _advice_action_row(
            {
                'finding_id': finding_id,
                'finding': finding,
                'action': action,
                'recommended_action': recommended_action,
                'reason': reason,
                'risk': risk,
                'risk_level': risk_level,
            },
            evidence_anchor=evidence_anchor,
            evidence_refs=evidence_refs,
            next_command=next_command,
            confidence=confidence,
            subject_count=len(subject_ids),
            proof_set_count=len(proof_set_ids),
        )
    ]
    if proof_set_ids or replay_commands:
        rows.append(
            _advice_action_row(
                {
                    'finding_id': 'local-proof-replay',
                    'finding': 'local proof context is available for replay',
                    'action': 'replay-local-proof-command',
                    'recommended_action': (
                        'Replay the declared local proof command before escalation.'
                    ),
                    'reason': (
                        'The evidence bundle exposes proof ids or replay commands that can be '
                        'checked locally without provider execution.'
                    ),
                    'risk': 'proof replay may fail and should be handled before escalation',
                    'risk_level': 'medium' if next_command else 'low',
                },
                evidence_anchor=evidence_anchor,
                evidence_refs=evidence_refs,
                next_command=next_command,
                confidence=confidence,
                subject_count=len(subject_ids),
                proof_set_count=len(proof_set_ids),
            )
        )
    return tuple(rows)


# ============================================================================
# Private Helpers
# ============================================================================


def _advice_action_row(
    row: Mapping[str, object],
    *,
    evidence_anchor: str,
    evidence_refs: Tuple[str, ...],
    next_command: str,
    confidence: str,
    subject_count: int,
    proof_set_count: int,
) -> Mapping[str, object]:
    payload = dict(row)
    payload.update(
        {
            'next_command': next_command,
            'evidence_anchor': evidence_anchor,
            'evidence_refs': list(evidence_refs),
            'confidence': confidence,
            'subject_count': subject_count,
            'proof_set_count': proof_set_count,
            'evidence_ref_count': len(evidence_refs),
            'requires_human_confirmation': True,
            'provider_execution_supported': False,
            'provider_persistence_supported': False,
            'mutation_supported': False,
            'rollback_supported': False,
            'block_supported': False,
            'auto_supported': False,
            'unsupported_actions': list(UNSUPPORTED_ADVICE_ACTIONS),
        }
    )
    return payload


def _first_token(tokens: Tuple[str, ...]) -> str:
    return tokens[0] if tokens else ''


def _recommendation_confidence(
    proof_set_ids: Tuple[str, ...],
    evidence_refs: Tuple[str, ...],
) -> str:
    if proof_set_ids and evidence_refs:
        return 'high'
    if proof_set_ids:
        return 'medium'
    return 'low'


def _bounded_tokens(value: object, *, max_refs: int, token_chars: int) -> Tuple[str, ...]:
    limit = max(0, max_refs)
    tokens = normalize_transition_runtime_tokens(value)
    if not limit:
        return ()
    return tuple(truncate(token, token_chars) for token in tokens[:limit])


def _omitted_count(value: object, *, max_refs: int) -> int:
    tokens = normalize_transition_runtime_tokens(value)
    return max(0, len(tokens) - max(0, max_refs))


def _merge_tokens(*rows: object) -> Tuple[str, ...]:
    values = []
    seen = set()
    for row in rows:
        for token in normalize_transition_runtime_tokens(row):
            if token in seen:
                continue
            seen.add(token)
            values.append(token)
    return tuple(values)
