"""Changed-scope guidance policy helpers.

Responsibility: load changed-scope guidance guardrails from policy TOML.
Usage: import the cached policy from changed-scope guidance checks.
Boundary: parse and normalize policy only; repository scanning lives in sibling surfaces.
"""

# ============================================================================
# Imports
# ============================================================================

import re
from functools import lru_cache
from pathlib import Path
from typing import Dict
from typing import Pattern
from typing import Tuple

from di_effect_compat.runtime.attrs import field
from di_effect_compat.runtime.attrs import frozen
from di_effect_tooling.repo.runtime.command_plane_registry.catalog import (
    iter_command_plane_command_specs,
)
from di_effect_tooling.repo.runtime.policy.loading import load_toml_policy_strict
from di_effect_tooling.repo.runtime.policy.require_scalar import require_string
from di_effect_tooling.repo.runtime.policy.require_sequence import require_guidance_hint
from di_effect_tooling.repo.runtime.policy.require_sequence import require_string_tuple
from di_effect_tooling.runtime.shape import mapping_or_empty

# ============================================================================
# Types and Constants
# ============================================================================

CHANGED_SCOPE_GUIDANCE_POLICY_ENV = 'DI_EFFECT_CHANGED_SCOPE_GUIDANCE_POLICY_PATH'
CHANGED_SCOPE_GUIDANCE_POLICY_DEFAULT_PATH = Path(
    '.config/tooling/repo/changed_scope_guidance.toml'
)
CHANGED_SCOPE_GUIDANCE_POLICY_PATH = CHANGED_SCOPE_GUIDANCE_POLICY_DEFAULT_PATH.as_posix()
_PUBLIC_COMMAND_PREFIX_REGEX = (
    r'(?<![A-Za-z0-9_.-])(?:di-effect|python\s+-m\s+di_effect_cli\.doctor)\s+'
)

# ============================================================================
# Public API
# ============================================================================


@frozen
class ChangedScopeGuidancePolicy:
    """One loaded changed-scope guidance policy."""

    scan_targets: Tuple[str, ...] = field(factory=tuple, converter=tuple)
    ignore_blocks: Tuple[Tuple[str, str], ...] = field(factory=tuple, converter=tuple)
    patterns: Tuple[Tuple[str, Pattern[str]], ...] = field(factory=tuple, converter=tuple)
    guidance_hint: str = ''


@lru_cache(maxsize=1)
def load_changed_scope_guidance_policy() -> ChangedScopeGuidancePolicy:
    """Return the cached changed-scope guidance policy."""
    payload = mapping_or_empty(
        load_toml_policy_strict(
            env_key=CHANGED_SCOPE_GUIDANCE_POLICY_ENV,
            default_rel=CHANGED_SCOPE_GUIDANCE_POLICY_DEFAULT_PATH,
        )
    )
    if not payload:
        raise TypeError('Changed-scope guidance policy must load as a dict payload.')
    return _apply_payload(payload)


# ============================================================================
# Private Helpers
# ============================================================================


def _compile_patterns(raw: object, *, label: str) -> Tuple[Tuple[str, Pattern[str]], ...]:
    if raw is None:
        return ()
    if not isinstance(raw, list):
        raise TypeError(f'Expected {label} list, got {type(raw).__name__}')
    compiled = []
    for item in raw:
        if not isinstance(item, dict):
            raise TypeError(f'Expected {label} item dict, got {type(item).__name__}')
        item_mapping = mapping_or_empty(item)
        pattern_label = require_string(item_mapping.get('label'), field=f'{label}.label').strip()
        regex = require_string(item_mapping.get('regex'), field=f'{label}.regex').strip()
        if not pattern_label or not regex:
            raise ValueError(f'{label} rows must contain non-empty label and regex')
        compiled.append((pattern_label, re.compile(regex)))
    return tuple(compiled)


def _compile_command_plane_patterns() -> Tuple[Tuple[str, Pattern[str]], ...]:
    compiled = []
    seen = set()
    for spec in iter_command_plane_command_specs():
        guidance = getattr(spec, 'changed_scope_guidance', None)
        if guidance is None:
            continue
        label = require_string(getattr(guidance, 'label', ''), field='changed_scope_guidance.label')
        command_regex = require_string(
            getattr(guidance, 'command_regex', ''),
            field='changed_scope_guidance.command_regex',
        ).strip()
        if not label.strip() or not command_regex:
            raise ValueError(
                'changed_scope_guidance rows must contain non-empty label and command_regex'
            )
        explicit_scope_regexes = tuple(
            str(item or '').strip()
            for item in getattr(guidance, 'explicit_scope_regexes', ()) or ()
            if str(item or '').strip()
        )
        regex = _PUBLIC_COMMAND_PREFIX_REGEX + command_regex
        if explicit_scope_regexes:
            regex += r'(?![^\n]*(?:{}))'.format('|'.join(explicit_scope_regexes))
        key = (label.strip(), regex)
        if key in seen:
            continue
        seen.add(key)
        compiled.append((label.strip(), re.compile(regex)))
    return tuple(compiled)


def _parse_ignore_blocks(raw: object, *, label: str) -> Tuple[Tuple[str, str], ...]:
    if raw is None:
        return ()
    if not isinstance(raw, list):
        raise TypeError(f'Expected {label} list, got {type(raw).__name__}')
    blocks = []
    for item in raw:
        if not isinstance(item, dict):
            raise TypeError(f'Expected {label} item dict, got {type(item).__name__}')
        item_mapping = mapping_or_empty(item)
        start = require_string(item_mapping.get('start'), field=f'{label}.start').strip()
        end = require_string(item_mapping.get('end'), field=f'{label}.end').strip()
        if not start or not end:
            raise ValueError(f'{label} rows must contain non-empty start and end markers')
        blocks.append((start, end))
    return tuple(blocks)


def _apply_payload(payload: Dict[str, object]) -> ChangedScopeGuidancePolicy:
    scan = mapping_or_empty(payload.get('scan'))
    ignore = mapping_or_empty(payload.get('ignore'))
    guidance = mapping_or_empty(payload.get('guidance'))
    patterns = (
        *_compile_command_plane_patterns(),
        *_compile_patterns(payload.get('patterns'), label='patterns'),
    )
    return ChangedScopeGuidancePolicy(
        scan_targets=require_string_tuple(scan.get('targets'), label='scan.targets'),
        ignore_blocks=_parse_ignore_blocks(ignore.get('block'), label='ignore.block'),
        patterns=patterns,
        guidance_hint=require_guidance_hint(
            guidance.get('segments'),
            label='guidance.segments',
        ),
    )
