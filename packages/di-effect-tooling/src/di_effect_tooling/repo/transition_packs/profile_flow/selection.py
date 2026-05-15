"""Transition pack selection helpers.

Responsibility: select current transition packs for shared and external transition profiles.
Usage: import from transition explain, check, plan, run, and template surfaces.
Boundary: catalog selection and diagnostics only; no execution, proof IO, provider IO, or mutation.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import Mapping
from typing import Optional
from typing import Tuple

from di_effect_contracts.repo.transitions.runtime.context.profiles import TransitionPackManifest
from di_effect_contracts.repo.transitions.runtime.context.profiles import TransitionProfile
from di_effect_tooling.repo.transition_packs.catalog import iter_transition_pack_entries

# ============================================================================
# Public API
# ============================================================================


def selected_profile_pack_id(
    profile: TransitionProfile,
    *,
    pack_id: str = '',
) -> str:
    """Return the explicit CLI or first-class profile pack id."""
    return _text(pack_id).lower() or _text(profile.pack_id).lower() or _metadata_pack_id(profile)


def select_transition_pack(
    *,
    profile: Optional[TransitionProfile] = None,
    rail: str = '',
    pack_id: str = '',
) -> Mapping[str, object]:
    """Select one current transition pack and return selection diagnostics."""
    selected_rail = _text(rail).lower()
    requested_pack_id = _text(pack_id).lower()
    if profile is not None:
        selected_rail = selected_rail or profile.rail
        requested_pack_id = selected_profile_pack_id(profile, pack_id=requested_pack_id)
    entries = iter_transition_pack_entries(rail=selected_rail, pack_id=requested_pack_id)
    matched_pack_ids = tuple(entry.manifest.pack_id for entry in entries)
    selection = {
        'rail': selected_rail,
        'requested_pack_id': requested_pack_id,
        'matched_pack_ids': list(matched_pack_ids),
        'ambiguous': False,
    }
    if len(entries) == 1:
        return {'pack': entries[0].manifest, 'warnings': (), 'pack_selection': selection}
    if len(entries) > 1:
        selection['ambiguous'] = True
        return {
            'pack': None,
            'warnings': (
                'multiple packs match rail {}: {}; pass --pack'.format(
                    selected_rail or '-', ','.join(matched_pack_ids)
                ),
            ),
            'pack_selection': selection,
        }
    if requested_pack_id and selected_rail:
        warning = 'no current pack matches rail {} and pack {}'.format(
            selected_rail, requested_pack_id
        )
    elif requested_pack_id:
        warning = 'unknown transition pack: {}'.format(requested_pack_id)
    else:
        warning = 'no current pack matches rail {}'.format(selected_rail or '-')
    return {'pack': None, 'warnings': (warning,), 'pack_selection': selection}


def selected_pack_or_raise(
    *,
    profile: Optional[TransitionProfile] = None,
    rail: str = '',
    pack_id: str = '',
) -> TransitionPackManifest:
    """Return one selected pack or raise a clear selection error."""
    selection = select_transition_pack(profile=profile, rail=rail, pack_id=pack_id)
    pack = selection.get('pack')
    if isinstance(pack, TransitionPackManifest):
        return pack
    warnings = selection.get('warnings') or ()
    if isinstance(warnings, (list, tuple)) and warnings:
        message = str(warnings[0])
    else:
        message = 'transition pack selection failed'
    raise ValueError(message)


def pack_selection_warnings(selection: Mapping[str, object]) -> Tuple[str, ...]:
    """Return selection warnings as text tokens."""
    warnings = selection.get('warnings')
    if warnings in (None, ''):
        return ()
    if isinstance(warnings, (list, tuple)):
        return tuple(str(item).strip() for item in warnings if str(item).strip())
    token = str(warnings).strip()
    if not token:
        return ()
    return (token,)


# ============================================================================
# Private Helpers
# ============================================================================


def _metadata_pack_id(profile: TransitionProfile) -> str:
    metadata = profile.metadata.to_dict()
    return (
        _text(metadata.get('pack.id')).lower()
        or _text(metadata.get('pack_id')).lower()
        or _text(metadata.get('pack')).lower()
    )


def _text(value: object) -> str:
    return str(value or '').strip()
