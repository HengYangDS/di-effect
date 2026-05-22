"""Skill proof command coverage helpers.

Responsibility: compare registered activation post-check commands with closure proof commands.
Usage: called by skill proof reports, opportunity scans, and case validation command checks.
Boundary: command-family normalization only; never executes proof or post-check commands.
"""

# ============================================================================
# Imports
# ============================================================================

import shlex
from collections.abc import Mapping
from collections.abc import Sequence

from di_effect_tooling.repo.runtime.command_plane_registry.resolution.lookup import (
    resolve_command_plane_command_spec_prefix,
)
from di_effect_tooling.runtime.shape import mapping_or_empty
from di_effect_tooling.runtime.shape import string_sequence

# ============================================================================
# Types and Constants
# ============================================================================

_DI_EFFECT_LAUNCHERS = frozenset(('di-effect', './di-effect'))
_CLOSURE_VALIDATION_KIND = 'closure_validation'

# ============================================================================
# Public API
# ============================================================================


def registered_command_path(command: str) -> tuple[str, ...]:
    """Return the registered command-plane family for one di-effect command string."""
    tokens = _di_effect_command_tokens(command)
    if not tokens:
        return ()
    spec = resolve_command_plane_command_spec_prefix(tokens)
    return tuple(spec.path) if spec is not None else ()


def registered_command_paths(commands: Sequence[str]) -> tuple[tuple[str, ...], ...]:
    """Return stable unique registered command families from command strings."""
    paths = []
    seen: set[tuple[str, ...]] = set()
    for command in commands:
        path = registered_command_path(command)
        if not path or path in seen:
            continue
        paths.append(path)
        seen.add(path)
    return tuple(paths)


def missing_closure_validation_command_paths(
    *,
    contract: Mapping[str, object],
    suite: Mapping[str, object],
) -> tuple[tuple[str, ...], ...]:
    """Return post-check command families absent from closure validation proof cases."""
    required = set(registered_command_paths(string_sequence(contract.get('post_checks'))))
    if not required:
        return ()
    actual = set(_closure_validation_command_paths(suite))
    return tuple(sorted(required - actual))


def command_path_label(path: Sequence[str]) -> str:
    """Render a command family as a user-facing di-effect command label."""
    return 'di-effect {}'.format(' '.join(path)).strip()


# ============================================================================
# Private Helpers
# ============================================================================


def _closure_validation_command_paths(suite: Mapping[str, object]) -> tuple[tuple[str, ...], ...]:
    cases = suite.get('cases')
    if not isinstance(cases, Sequence) or isinstance(cases, (str, bytes)):
        return ()
    paths = []
    for case in cases:
        if not isinstance(case, Mapping):
            continue
        case_mapping = mapping_or_empty(case)
        kind = str(case_mapping.get('kind') or '').strip()
        if kind != _CLOSURE_VALIDATION_KIND:
            continue
        paths.extend(
            registered_command_paths(string_sequence(case_mapping.get('validation_commands')))
        )
    return tuple(paths)


def _di_effect_command_tokens(command: str) -> tuple[str, ...]:
    try:
        tokens = tuple(shlex.split(command))
    except ValueError:
        return ()
    for index, token in enumerate(tokens):
        if token in _DI_EFFECT_LAUNCHERS:
            return tuple(item for item in tokens[index + 1 :] if item)
    return ()
