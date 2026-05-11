"""Command-plane changed-scope guidance model.

Responsibility: define immutable changed-scope guidance contracts and canonical message rendering.
Usage: import from command-plane catalogs, lookup helpers, and changed-scope reporting surfaces.
Boundary: guidance model and pure rendering only; command specs and constants live in sibling modules.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import List
from typing import Sequence
from typing import Tuple

from di_effect_compat.runtime.attrs import frozen

# ============================================================================
# Types and Constants
# ============================================================================

_PAIR_COUNT = 2

# ============================================================================
# Public API
# ============================================================================


@frozen
class ChangedScopeGuidanceSpec:
    """One changed-scope guidance contract projected from the command plane."""

    label: str
    command_regex: str
    explicit_scope_regexes: Tuple[str, ...] = ()
    source_keys: Tuple[str, ...] = ()
    source_resolution_order: Tuple[str, ...] = ()
    source_conflict_sets: Tuple[Tuple[str, ...], ...] = ()
    public_options: Tuple[str, ...] = ()
    subject: str = ''
    allow_frontloaded_scope: bool = False
    publishes_governance_facts_manifest_authority: bool = False

    @property
    def normalized_source_keys(self) -> Tuple[str, ...]:
        """Return normalized source keys in stable first-seen order."""
        return _normalize_tokens(self.source_keys)

    @property
    def normalized_public_options(self) -> Tuple[str, ...]:
        """Return normalized public option spellings in stable first-seen order."""
        return _normalize_tokens(self.public_options)

    @property
    def normalized_source_resolution_order(self) -> Tuple[str, ...]:
        """Return one deterministic source shadowing order when the contract publishes one."""
        configured = _normalize_tokens(self.source_resolution_order)
        if not configured:
            return ()
        ordered = list(configured)
        for source_key in self.normalized_source_keys:
            if source_key not in ordered:
                ordered.append(source_key)
        return tuple(ordered)

    @property
    def normalized_source_conflict_sets(self) -> Tuple[Tuple[str, ...], ...]:
        """Return normalized conflicting source groups in stable first-seen order."""
        return _normalize_token_groups(self.source_conflict_sets)

    def render_missing_scope_message(self, *, subject: str = '') -> str:
        """Return the canonical missing-scope guidance message."""
        resolved_subject = str(subject or self.subject).strip() or 'changed-scope execution'
        suffix = (
            'requires explicit scope or front-loaded governance facts'
            if self.allow_frontloaded_scope
            else 'requires explicit scope'
        )
        options = _render_option_list(self.normalized_public_options)
        if not options:
            return f'{resolved_subject} {suffix}'
        return f'{resolved_subject} {suffix}; use {options}'

    def render_conflict_message(
        self,
        selected_sources: Sequence[str],
        *,
        subject: str = '',
    ) -> str:
        """Return the canonical conflicting-scope guidance message."""
        resolved_subject = str(subject or self.subject).strip() or 'changed-scope execution'
        sources = _render_source_list(selected_sources)
        return f'{resolved_subject} must declare exactly one scope source; got {sources}'

    def render_unsupported_source_message(
        self,
        selected_sources: Sequence[str],
        *,
        subject: str = '',
    ) -> str:
        """Return the canonical unsupported-source guidance message."""
        resolved_subject = str(subject or self.subject).strip() or 'changed-scope execution'
        sources = _render_source_list(selected_sources)
        options = _render_option_list(self.normalized_public_options)
        if not options:
            return f'{resolved_subject} does not accept unsupported scope sources: {sources}'
        return f'{resolved_subject} does not accept unsupported scope sources: {sources}; use {options}'


# ============================================================================
# Private Helpers
# ============================================================================


def _normalize_tokens(tokens: Sequence[str]) -> Tuple[str, ...]:
    normalized: List[str] = []
    for raw in tokens:
        token = str(raw or '').strip()
        if token and token not in normalized:
            normalized.append(token)
    return tuple(normalized)


def _normalize_token_groups(
    token_groups: Sequence[Sequence[str]],
) -> Tuple[Tuple[str, ...], ...]:
    normalized_groups: List[Tuple[str, ...]] = []
    for raw_group in token_groups:
        group = _normalize_tokens(raw_group)
        if len(group) < _PAIR_COUNT:
            continue
        if group not in normalized_groups:
            normalized_groups.append(group)
    return tuple(normalized_groups)


def _render_option_list(options: Sequence[str]) -> str:
    values = _normalize_tokens(options)
    if not values:
        return ''
    if len(values) == 1:
        return values[0]
    if len(values) == _PAIR_COUNT:
        return f'{values[0]} or {values[1]}'
    return '{}, or {}'.format(', '.join(values[:-1]), values[-1])


def _render_source_list(source_keys: Sequence[str]) -> str:
    return ', '.join(_normalize_tokens(source_keys))
