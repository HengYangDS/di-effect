"""Transition pack catalog projection.

Responsibility: expose current LTS governance and capability pack manifests as one discovery
catalog for command-plane, agent, and future MCP surfaces.
Usage: import from transition pack CLI or tests that need the current pack list.
Boundary: discovery and projection only; no pack execution, proof IO, provider execution, or
mutation.
"""

# ============================================================================
# Imports
# ============================================================================

from collections.abc import Iterable
from collections.abc import Mapping

from attrs import field
from attrs import frozen

from di_effect_contracts.repo.transitions.runtime.context.capability_packs import (
    build_capability_pack_contract,
)
from di_effect_contracts.repo.transitions.runtime.context.profiles import TransitionPackManifest
from di_effect_contracts.repo.transitions.runtime.context.providers import (
    build_transition_provider_membrane,
)
from di_effect_data.pipeline.plan.runtime_plans import build_pipeline_pack_manifest
from di_effect_governance.kernel.runtime_plans import build_governance_pack_manifest
from di_effect_orchestration.runtime.compiled.runtime_plans import build_orchestration_pack_manifest
from di_effect_orchestration.runtime.projections.runtime_plans import (
    build_projection_bundle_pack_manifest,
)
from di_effect_tooling.runtime.shape import mapping_or_empty

# ============================================================================
# Types and Constants
# ============================================================================

TRANSITION_PACK_CATALOG_SCHEMA_VERSION = 'di-effect.transition-packs.catalog.v1'
TRANSITION_PACK_MENTAL_MODEL = 'Declare -> Compile -> Run -> Prove -> Evolve'
TRANSITION_PACK_CATALOG_SCOPE = 'discovery-only'

# ============================================================================
# Public API
# ============================================================================


@frozen
class TransitionPackCatalogEntry:
    """Catalog row for one current LTS transition pack."""

    manifest: TransitionPackManifest
    summary: str
    support_level: str = 'current-lts'
    limitations: tuple[str, ...] = field(factory=tuple)

    def to_dict(self) -> dict:
        """Return a JSON-friendly catalog row."""
        payload = self.manifest.to_dict()
        payload['provider_membrane'] = _provider_membrane_payload(self.manifest)
        payload['capability_contract'] = _capability_contract_payload(self.manifest)
        payload.update(
            {
                'summary': self.summary,
                'support_level': self.support_level,
                'limitations': list(self.limitations),
            }
        )
        return payload


def iter_transition_pack_entries(
    *,
    rail: str = '',
    pack_id: str = '',
) -> tuple[TransitionPackCatalogEntry, ...]:
    """Return current LTS transition pack catalog entries."""
    selected_rail = _normalize_filter(rail)
    selected_pack_id = _normalize_filter(pack_id)
    rows = []
    for entry in _current_pack_entries():
        manifest = entry.manifest
        if selected_rail and manifest.rail != selected_rail:
            continue
        if selected_pack_id and manifest.pack_id != selected_pack_id:
            continue
        rows.append(entry)
    return tuple(rows)


def transition_pack_catalog_payload(
    *,
    rail: str = '',
    pack_id: str = '',
) -> Mapping[str, object]:
    """Return the stable transition pack catalog payload."""
    entries = iter_transition_pack_entries(rail=rail, pack_id=pack_id)
    return {
        'schema_version': TRANSITION_PACK_CATALOG_SCHEMA_VERSION,
        'mental_model': TRANSITION_PACK_MENTAL_MODEL,
        'scope': TRANSITION_PACK_CATALOG_SCOPE,
        'filters': {
            'rail': _normalize_filter(rail),
            'pack_id': _normalize_filter(pack_id),
        },
        'count': len(entries),
        'packs': [entry.to_dict() for entry in entries],
    }


def transition_pack_summary_lines(payload: Mapping[str, object]) -> tuple[str, ...]:
    """Return compact human-readable transition pack catalog lines."""
    packs = _packs_from_payload(payload)
    lines = [
        'schema: {}'.format(
            payload.get('schema_version') or TRANSITION_PACK_CATALOG_SCHEMA_VERSION
        ),
        'model: {}'.format(payload.get('mental_model') or TRANSITION_PACK_MENTAL_MODEL),
        'scope: {}'.format(payload.get('scope') or TRANSITION_PACK_CATALOG_SCOPE),
        f'packs: {len(packs)}',
    ]
    for pack in packs:
        lines.append(
            (
                '- {pack_id} [{rail}] mode={mode} effects={effects} '
                'subjects={subjects} contracts={contracts}'
            ).format(
                pack_id=pack.get('pack_id') or 'pack.default',
                rail=pack.get('rail') or 'rail.unspecified',
                mode=pack.get('default_mode') or 'observe',
                effects=_summary_tokens(pack.get('effect_levels')),
                subjects=_summary_tokens(pack.get('subject_kinds')),
                contracts=_summary_tokens(pack.get('contract_ids')),
            )
        )
    return tuple(lines)


# ============================================================================
# Private Helpers
# ============================================================================


def _current_pack_entries() -> tuple[TransitionPackCatalogEntry, ...]:
    return (
        TransitionPackCatalogEntry(
            manifest=build_governance_pack_manifest(),
            summary='Governance observe/advise transition planning pack.',
            limitations=(
                'apply limited to explicit local filesystem proof/evidence/chronicle closure',
                'provider execution unsupported',
                'provider persistence unsupported',
                'mutation unsupported',
                'rollback unsupported',
            ),
        ),
        TransitionPackCatalogEntry(
            manifest=build_pipeline_pack_manifest(),
            summary='Data pipeline capability pack over PipelineSpec, IR/CAS, and TransitionPlan.',
            limitations=(
                'compile/planning support plus local apply evidence closure',
                'provider execution not implied',
                'mutation unsupported',
            ),
        ),
        TransitionPackCatalogEntry(
            manifest=build_orchestration_pack_manifest(),
            summary='Compiled orchestration capability pack over CompiledOrchestrationSource.',
            limitations=(
                'compiled-source planning plus local apply evidence closure',
                'scheduler execution not implied',
                'mutation unsupported',
            ),
        ),
        TransitionPackCatalogEntry(
            manifest=build_projection_bundle_pack_manifest(),
            summary='Orchestration projection capability pack over provider projection bundles.',
            limitations=(
                'projection planning plus local apply evidence closure',
                'provider persistence not implied',
                'mutation unsupported',
            ),
        ),
    )


def _normalize_filter(value: object) -> str:
    return str(value or '').strip().lower()


def _provider_membrane_payload(manifest: TransitionPackManifest) -> Mapping[str, object]:
    return build_transition_provider_membrane(
        pack_id=manifest.pack_id,
        rail=manifest.rail,
        unsupported_actions=manifest.unsupported_actions,
        boundary_refs=manifest.entrypoint_refs,
        metadata={'source': 'transition-pack-catalog'},
    ).to_dict()


def _capability_contract_payload(manifest: TransitionPackManifest) -> Mapping[str, object]:
    if manifest.rail != 'capability':
        return {}
    return build_capability_pack_contract(
        manifest,
        metadata={'source': 'transition-pack-catalog'},
    ).to_dict()


def _packs_from_payload(payload: Mapping[str, object]) -> tuple[Mapping[str, object], ...]:
    packs = payload.get('packs')
    if not isinstance(packs, list):
        return ()
    rows: list[dict[str, object]] = []
    for pack in packs:
        if isinstance(pack, Mapping):
            rows.append(mapping_or_empty(pack))
    return tuple(rows)


def _summary_tokens(value: object) -> str:
    tokens = tuple(_iter_text(value))
    if not tokens:
        return '-'
    return ','.join(tokens)


def _iter_text(value: object) -> Iterable[str]:
    if value in (None, ''):
        return ()
    if isinstance(value, (list, tuple)):
        return tuple(str(item).strip() for item in value if str(item).strip())
    token = str(value).strip()
    if not token:
        return ()
    return (token,)
