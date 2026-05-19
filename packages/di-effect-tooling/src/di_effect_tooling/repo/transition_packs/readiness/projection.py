"""Dual-rail transition readiness projection.

Responsibility: project current governance and capability pack manifests into one read-only
readiness view for humans, agents, and future MCP surfaces.
Usage: import from the transition readiness CLI or tests that need current support boundaries.
Boundary: projection only; no profile execution, proof IO, provider IO, branch operations, or
mutation.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import Iterable
from typing import Mapping
from typing import Tuple
from typing import cast

from di_effect_contracts.repo.transitions.runtime.context.capability_packs import (
    build_capability_pack_contract,
)
from di_effect_contracts.repo.transitions.runtime.context.providers import (
    build_transition_provider_membrane,
)
from di_effect_tooling.repo.runtime.command_plane_registry.execution.commands import (
    build_command_plane_tool_text,
)
from di_effect_tooling.repo.transition_packs.catalog import TRANSITION_PACK_MENTAL_MODEL
from di_effect_tooling.repo.transition_packs.catalog import TransitionPackCatalogEntry
from di_effect_tooling.repo.transition_packs.catalog import iter_transition_pack_entries

# ============================================================================
# Types and Constants
# ============================================================================

TRANSITION_READINESS_SCHEMA_VERSION = 'di-effect.transition-readiness.v1'
TRANSITION_READINESS_CAPSULE_SCHEMA_VERSION = 'di-effect.transition-readiness-capsule.v1'
TRANSITION_READINESS_SCOPE = 'dual-rail-current-lts-readiness'
TRANSITION_READINESS_CAPSULE_SCOPE = 'dual-rail-next-slice-capsule'

_UNSUPPORTED_RUNTIME_ACTIONS = (
    'provider_execution',
    'provider_persistence',
    'mutation',
    'rollback',
    'block',
    'auto',
)
_TARGET_ONLY_BOUNDARIES = (
    'python>=3.12-topology',
    'target-package-repartition',
    'pants',
    'dagger',
    'seattunnel',
    'dolphindb',
    'openmetadata',
    'openlineage-provider-execution',
    'scheduler-provider-execution',
)
_CURRENT_SHARED_SURFACES = (
    'transition-pack-catalog',
    'transition-profile-template',
    'transition-profile-check',
    'provider-neutral-transition-plan',
    'controlled-transition-run',
    'transition-workcell',
    'transition-context-capsule',
)
_NEXT_SLICES = (
    {
        'slice_id': 'mutation-gate-promotion',
        'rail': 'governance',
        'summary': 'promote mutation only after coordination, rollback, and evidence gates close',
        'implementation_status': 'landed-current-lts-gated',
        'promotes': ['block', 'auto'],
        'requires': [
            'safe coordination state',
            'rollback evidence gate',
            'mutation preflight closure',
        ],
        'evidence_refs': [
            'openspec/specs/kernel/spec.md',
            'packages/di-effect-tooling/src/di_effect_tooling/repo/transition_packs/'
            'profile_flow/mutation/preflight.py',
            'tests/unit/di_effect_tooling/repo/transition_packs/test_mutation_preflight.py',
        ],
        'blocker_refs': [
            'provider_execution',
            'provider_persistence',
            'mutation',
            'rollback',
            'block',
            'auto',
        ],
    },
    {
        'slice_id': 'capability-pack-generalization',
        'rail': 'capability',
        'summary': 'extend from the current data/orchestration gold path before adding new packs',
        'implementation_status': 'landed-current-lts-authoring-contract',
        'promotes': ['capability authoring', 'capability projection'],
        'requires': [
            'repo-owned contract',
            'IR or artifact envelope',
            'runtime-plan lowering',
            'proof and evidence refs',
        ],
        'evidence_refs': [
            'openspec/specs/data-platform/spec.md',
            'packages/di-effect-contracts/src/di_effect_contracts/repo/transitions/'
            'runtime/context/capability_packs.py',
            'packages/di-effect-tooling/src/di_effect_tooling/repo/transition_packs/'
            'readiness/projection.py',
        ],
        'blocker_refs': [
            'provider_execution',
            'provider_persistence',
            'target-backend-execution',
            'python>=3.12-topology',
        ],
    },
    {
        'slice_id': 'target-topology-activation',
        'rail': 'capability',
        'summary': 'activate P312 and target backends only through a governed floor/topology gate',
        'implementation_status': 'deferred-post-lts',
        'promotes': ['target engines', 'provider execution'],
        'requires': [
            'python-floor activation',
            'tracked adapters',
            'proof lanes',
        ],
        'evidence_refs': [
            'docs/planning/design-prep/terminal-absorption.md',
            'docs/operations/blueprint/bp-033-dual-rail-architecture-and-roadmap.md',
        ],
        'blocker_refs': [
            'current-epoch-py36-lts',
            'target-backend-proof-lanes-missing',
        ],
    },
)

# ============================================================================
# Public API
# ============================================================================


def transition_readiness_payload(
    *,
    rail: str = '',
    pack_id: str = '',
) -> Mapping[str, object]:
    """Return one read-only dual-rail readiness payload."""
    selected_rail = _normalize_filter(rail)
    selected_pack_id = _normalize_filter(pack_id)
    entries = iter_transition_pack_entries(rail=selected_rail, pack_id=selected_pack_id)
    packs = tuple(_pack_readiness(entry) for entry in entries)
    return {
        'schema_version': TRANSITION_READINESS_SCHEMA_VERSION,
        'mental_model': TRANSITION_PACK_MENTAL_MODEL,
        'scope': TRANSITION_READINESS_SCOPE,
        'read_only': True,
        'filters': {
            'rail': selected_rail,
            'pack_id': selected_pack_id,
        },
        'summary': _summary_payload(packs),
        'support_boundaries': {
            'current_epoch': 'py36+ LTS',
            'current_support_claim': (
                'profile-driven planning plus explicit local observe/advise and proof/evidence '
                'closure'
            ),
            'post_lts_backend_activation': {
                'status': 'deferred-post-lts',
                'requires': [
                    'python floor activation',
                    'tracked provider adapters',
                    'provider proof lanes',
                    'rollback evidence',
                ],
                'deferred_pack_report_ref': (
                    'var/artifacts/coordination/design_prep_deferred_packs.json'
                ),
                'current_lts_support_claim': False,
            },
            'target_only': list(_TARGET_ONLY_BOUNDARIES),
            'unsupported_runtime_actions': list(_UNSUPPORTED_RUNTIME_ACTIONS),
            'does_not_execute': [
                'profiles',
                'proofs',
                'providers',
                'filesystem adapters',
                'branch operations',
                'mutations',
            ],
        },
        'packs': list(packs),
        'next_slices': list(_NEXT_SLICES),
    }


def transition_readiness_summary_lines(payload: Mapping[str, object]) -> Tuple[str, ...]:
    """Return compact human-readable transition readiness lines."""
    summary = _mapping(payload.get('summary'))
    boundaries = _mapping(payload.get('support_boundaries'))
    packs = _packs_from_payload(payload)
    lines = [
        'schema: {}'.format(payload.get('schema_version') or TRANSITION_READINESS_SCHEMA_VERSION),
        'model: {}'.format(payload.get('mental_model') or TRANSITION_PACK_MENTAL_MODEL),
        'scope: {}'.format(payload.get('scope') or TRANSITION_READINESS_SCOPE),
        'read_only: {}'.format(str(bool(payload.get('read_only'))).lower()),
        'packs: {} governance={} capability={}'.format(
            summary.get('pack_count') or 0,
            summary.get('governance_pack_count') or 0,
            summary.get('capability_pack_count') or 0,
        ),
        'current_epoch: {}'.format(boundaries.get('current_epoch') or 'py36+ LTS'),
        'current_support: {}'.format(boundaries.get('current_support_claim') or '-'),
        'unsupported_runtime: {}'.format(
            _summary_tokens(boundaries.get('unsupported_runtime_actions'))
        ),
        'target_only: {}'.format(_summary_tokens(boundaries.get('target_only'))),
    ]
    for pack in packs:
        current = _mapping(pack.get('current_support'))
        lines.append(
            (
                '- {pack_id} [{rail}] local_apply={local_apply} provider={provider} '
                'mutation={mutation} next={next_slice}'
            ).format(
                pack_id=pack.get('pack_id') or 'pack.default',
                rail=pack.get('rail') or '-',
                local_apply=str(bool(current.get('local_filesystem_apply'))).lower(),
                provider=str(bool(current.get('provider_execution'))).lower(),
                mutation=str(bool(current.get('mutation'))).lower(),
                next_slice=pack.get('next_slice_id') or '-',
            )
        )
    return tuple(lines)


def transition_readiness_capsule_payload(
    *,
    rail: str = '',
    pack_id: str = '',
    slice_id: str = '',
) -> Mapping[str, object]:
    """Return one compact next-slice capsule over the readiness payload."""
    readiness = transition_readiness_payload(rail=rail, pack_id=pack_id)
    selected_slice = _selected_next_slice(
        readiness,
        rail=_normalize_filter(rail),
        slice_id=_normalize_filter(slice_id),
    )
    packs = _packs_from_payload(readiness)
    status = 'ready' if selected_slice and packs else 'warning'
    return {
        'schema_version': TRANSITION_READINESS_CAPSULE_SCHEMA_VERSION,
        'scope': TRANSITION_READINESS_CAPSULE_SCOPE,
        'read_only': True,
        'status': status,
        'filters': readiness.get('filters') or {},
        'selected_slice': selected_slice,
        'available_slice_ids': _available_slice_ids(readiness),
        'current_state': _capsule_current_state(readiness),
        'pack_refs': _capsule_pack_refs(packs),
        'blocked_runtime_actions': list(
            _iter_text(
                _mapping(readiness.get('support_boundaries')).get('unsupported_runtime_actions')
            )
        ),
        'target_only': list(
            _iter_text(_mapping(readiness.get('support_boundaries')).get('target_only'))
        ),
        'validation_commands': _capsule_validation_commands(),
        'next_action': _capsule_next_action(
            selected_slice=selected_slice,
            status=status,
        ),
        'deep_context_refs': {
            'readiness_command': build_command_plane_tool_text(
                'repo.transition.readiness',
                '--output',
                'json',
            ),
            'readiness_schema': readiness.get('schema_version')
            or TRANSITION_READINESS_SCHEMA_VERSION,
        },
    }


def transition_readiness_capsule_summary_lines(
    capsule: Mapping[str, object],
) -> Tuple[str, ...]:
    """Return compact human-readable readiness capsule lines."""
    current_state = _mapping(capsule.get('current_state'))
    selected_slice = _mapping(capsule.get('selected_slice'))
    next_action = _mapping(capsule.get('next_action'))
    return (
        'schema: {}'.format(
            capsule.get('schema_version') or TRANSITION_READINESS_CAPSULE_SCHEMA_VERSION
        ),
        'scope: {}'.format(capsule.get('scope') or TRANSITION_READINESS_CAPSULE_SCOPE),
        'status: {}'.format(capsule.get('status') or 'unknown'),
        'slice: {} rail={}'.format(
            selected_slice.get('slice_id') or '-',
            selected_slice.get('rail') or '-',
        ),
        'packs: {} governance={} capability={}'.format(
            current_state.get('pack_count') or 0,
            current_state.get('governance_pack_count') or 0,
            current_state.get('capability_pack_count') or 0,
        ),
        'unsupported_runtime: {}'.format(_summary_tokens(capsule.get('blocked_runtime_actions'))),
        'target_only: {}'.format(_summary_tokens(capsule.get('target_only'))),
        'next_action: {}'.format(next_action.get('summary') or '-'),
    )


# ============================================================================
# Private Helpers
# ============================================================================


def _pack_readiness(entry: TransitionPackCatalogEntry) -> Mapping[str, object]:
    manifest = entry.manifest
    membrane = build_transition_provider_membrane(
        pack_id=manifest.pack_id,
        rail=manifest.rail,
        effect_level='apply' if 'apply' in manifest.effect_levels else '',
        runtime_closure='local-filesystem' if 'apply' in manifest.effect_levels else '',
        unsupported_actions=manifest.unsupported_actions,
        boundary_refs=manifest.entrypoint_refs,
        metadata={'source': 'transition-readiness'},
    )
    membrane_payload = membrane.to_dict()
    local_apply = membrane_payload.get('status') == 'local-closure-only'
    current_support = {
        'discoverable': True,
        'profile_template': True,
        'profile_check': True,
        'provider_neutral_plan': True,
        'controlled_run': True,
        'transition_workcell': True,
        'transition_context_capsule': True,
        'local_filesystem_observe_advise': 'advise' in manifest.effect_levels,
        'local_filesystem_apply': bool(local_apply),
        'proof_execution': bool(membrane_payload.get('proof_execution_supported')),
        'evidence_write': bool(membrane_payload.get('evidence_write_supported')),
        'chronicle_write': bool(membrane_payload.get('chronicle_write_supported')),
        'projection_publish': bool(membrane_payload.get('projection_publish_supported')),
        'provider_execution': False,
        'provider_persistence': False,
        'mutation': False,
        'rollback': False,
        'block': False,
        'auto': False,
    }
    return {
        'pack_id': manifest.pack_id,
        'rail': manifest.rail,
        'support_level': getattr(entry, 'support_level', 'current-lts'),
        'owner_surfaces': list(manifest.owner_surfaces),
        'entrypoint_refs': list(manifest.entrypoint_refs),
        'subject_kinds': list(manifest.subject_kinds),
        'contract_ids': list(manifest.contract_ids),
        'effect_levels': list(manifest.effect_levels),
        'supported_modes': list(manifest.supported_modes),
        'current_support': current_support,
        'capability_contract': _capability_contract_payload(manifest),
        'provider_membrane': membrane_payload,
        'unsupported_actions': _sorted_tokens(
            _UNSUPPORTED_RUNTIME_ACTIONS,
            manifest.unsupported_actions,
            membrane_payload.get('unsupported_actions'),
        ),
        'target_boundary': _target_boundary(manifest.rail),
        'next_slice_id': _next_slice_id(manifest.rail),
        'limitations': list(getattr(entry, 'limitations', ())),
    }


def _summary_payload(packs: Tuple[Mapping[str, object], ...]) -> Mapping[str, object]:
    governance_count = len([pack for pack in packs if pack.get('rail') == 'governance'])
    capability_count = len([pack for pack in packs if pack.get('rail') == 'capability'])
    return {
        'pack_count': len(packs),
        'governance_pack_count': governance_count,
        'capability_pack_count': capability_count,
        'current_shared_surfaces': list(_CURRENT_SHARED_SURFACES),
        'provider_execution_supported': False,
        'provider_persistence_supported': False,
        'mutation_supported': False,
        'rollback_supported': False,
        'block_auto_supported': False,
    }


def _selected_next_slice(
    readiness: Mapping[str, object],
    *,
    rail: str,
    slice_id: str,
) -> Mapping[str, object]:
    slices = _next_slices_from_payload(readiness)
    if slice_id:
        for row in slices:
            if row.get('slice_id') == slice_id:
                return row
        return {}
    if rail:
        for row in slices:
            if row.get('rail') == rail:
                return row
    if slices:
        return slices[0]
    return {}


def _next_slices_from_payload(readiness: Mapping[str, object]) -> Tuple[Mapping[str, object], ...]:
    rows = readiness.get('next_slices')
    if not isinstance(rows, list):
        return ()
    slices = []
    for row in rows:
        if isinstance(row, Mapping):
            slices.append(cast(Mapping[str, object], row))
    return tuple(slices)


def _available_slice_ids(readiness: Mapping[str, object]) -> list:
    return [
        row.get('slice_id') for row in _next_slices_from_payload(readiness) if row.get('slice_id')
    ]


def _capsule_current_state(readiness: Mapping[str, object]) -> Mapping[str, object]:
    summary = _mapping(readiness.get('summary'))
    boundaries = _mapping(readiness.get('support_boundaries'))
    return {
        'pack_count': summary.get('pack_count') or 0,
        'governance_pack_count': summary.get('governance_pack_count') or 0,
        'capability_pack_count': summary.get('capability_pack_count') or 0,
        'current_epoch': boundaries.get('current_epoch') or 'py36+ LTS',
        'current_support_claim': boundaries.get('current_support_claim') or '',
        'post_lts_backend_activation': dict(
            _mapping(boundaries.get('post_lts_backend_activation'))
        ),
        'provider_execution_supported': bool(summary.get('provider_execution_supported')),
        'mutation_supported': bool(summary.get('mutation_supported')),
        'block_auto_supported': bool(summary.get('block_auto_supported')),
    }


def _capsule_pack_refs(packs: Tuple[Mapping[str, object], ...]) -> list:
    rows = []
    for pack in packs:
        current = _mapping(pack.get('current_support'))
        contract = _mapping(pack.get('capability_contract'))
        runtime_registry = _mapping(contract.get('runtime_plan_registry'))
        composition_graph = _mapping(contract.get('composition_graph'))
        rows.append(
            {
                'pack_id': pack.get('pack_id') or '',
                'rail': pack.get('rail') or '',
                'support_level': pack.get('support_level') or '',
                'local_filesystem_apply': bool(current.get('local_filesystem_apply')),
                'provider_execution': bool(current.get('provider_execution')),
                'mutation': bool(current.get('mutation')),
                'next_slice_id': pack.get('next_slice_id') or '',
                'capability_contract_id': contract.get('contract_id') or '',
                'runtime_plan_boundary': contract.get('runtime_plan_boundary') or '',
                'runtime_plan_lowering_refs': list(
                    _iter_text(
                        _mapping(contract.get('authoring_flow')).get('runtime_plan_lowering_refs')
                    )
                ),
                'runtime_plan_registry_status': runtime_registry.get('status') or '',
                'runtime_plan_registry_refs': list(
                    _iter_text(runtime_registry.get('lowering_refs'))
                ),
                'composition_graph_nodes': list(_iter_text(composition_graph.get('nodes'))),
                'composition_graph_edges': list(_iter_text(composition_graph.get('edges'))),
                'authoring_stages': list(
                    _iter_text(_mapping(contract.get('authoring_flow')).get('stages'))
                ),
                'authoring_required': list(
                    _iter_text(
                        _mapping(contract.get('authoring_contract')).get('required_profile_fields')
                    )
                ),
            }
        )
    return rows


def _capsule_validation_commands() -> list:
    return [
        './di-effect repo transition readiness --output summary',
        './di-effect test run --skip-registry-sync --no-coverage '
        '--pytest-args tests/unit/di_effect_tooling/repo/transition_packs/test_readiness.py '
        '--pytest-args -q',
        './di-effect repo check portability py36 '
        'packages/di-effect-tooling/src/di_effect_tooling/repo/transition_packs/readiness',
    ]


def _capability_contract_payload(manifest: object) -> Mapping[str, object]:
    if getattr(manifest, 'rail', '') != 'capability':
        return {}
    return build_capability_pack_contract(
        manifest,
        metadata={'source': 'transition-readiness'},
    ).to_dict()


def _capsule_next_action(
    *,
    selected_slice: Mapping[str, object],
    status: str,
) -> Mapping[str, object]:
    if status == 'ready' and selected_slice:
        slice_id = str(selected_slice.get('slice_id') or '')
        if _slice_landed(selected_slice):
            return {
                'kind': 'inspect-landed-slice-evidence',
                'summary': selected_slice.get('summary') or '',
                'autocontinue_allowed': True,
                'authority': 'advisory-readiness-context',
                'command': build_command_plane_tool_text(
                    'repo.transition.readiness',
                    '--capsule',
                    '--slice',
                    slice_id,
                    '--output',
                    'json',
                ),
            }
        return {
            'kind': 'implement-next-slice',
            'summary': selected_slice.get('summary') or '',
            'autocontinue_allowed': True,
            'authority': 'advisory-readiness-context',
            'command': build_command_plane_tool_text(
                'repo.transition.readiness',
                '--capsule',
                '--slice',
                slice_id,
                '--output',
                'json',
            ),
        }
    return {
        'kind': 'inspect-readiness',
        'summary': 'select a known transition readiness next slice',
        'autocontinue_allowed': False,
        'authority': 'advisory-readiness-context',
        'command': build_command_plane_tool_text(
            'repo.transition.readiness',
            '--output',
            'json',
        ),
    }


def _target_boundary(rail: str) -> Mapping[str, object]:
    if rail == 'capability':
        return {
            'status': 'target-design-not-current-support',
            'not_current_support': [
                'target data engines',
                'target schedulers',
                'metadata portals',
                'lineage systems',
                'model registries',
                'python>=3.12 topology',
            ],
        }
    return {
        'status': 'mutation-capable-governance-not-current-support',
        'not_current_support': [
            'block mode',
            'auto mode',
            'repository mutation',
            'rollback automation',
            'provider persistence',
        ],
    }


def _next_slice_id(rail: str) -> str:
    if rail == 'capability':
        return 'capability-pack-generalization'
    return 'mutation-gate-promotion'


def _slice_landed(slice_row: Mapping[str, object]) -> bool:
    status = str(slice_row.get('implementation_status') or '').strip()
    return status.startswith('landed-current-lts')


def _normalize_filter(value: object) -> str:
    return str(value or '').strip().lower()


def _mapping(value: object) -> Mapping[str, object]:
    if isinstance(value, Mapping):
        return cast(Mapping[str, object], value)
    return {}


def _packs_from_payload(payload: Mapping[str, object]) -> Tuple[Mapping[str, object], ...]:
    packs = payload.get('packs')
    if not isinstance(packs, list):
        return ()
    rows = []
    for pack in packs:
        if isinstance(pack, Mapping):
            rows.append(cast(Mapping[str, object], pack))
    return tuple(rows)


def _summary_tokens(value: object) -> str:
    tokens = tuple(_iter_text(value))
    if not tokens:
        return '-'
    return ','.join(tokens)


def _sorted_tokens(*rows: object) -> list:
    return sorted(set(_iter_many(rows)))


def _iter_many(rows: Iterable[object]) -> Tuple[str, ...]:
    values = []
    for row in rows:
        values.extend(_iter_text(row))
    return tuple(values)


def _iter_text(value: object) -> Tuple[str, ...]:
    if value in (None, ''):
        return ()
    if isinstance(value, (list, tuple)):
        return tuple(str(item).strip() for item in value if str(item).strip())
    token = str(value).strip()
    if not token:
        return ()
    return (token,)
