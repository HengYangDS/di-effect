"""MCP profile ownership checks for skill-activation contracts.

Responsibility: enforce ownership of MCP assembly profile tokens by one skill contract.
Usage: called by the skill-activation contract policy rule engine.
Boundary: MCP profile token extraction and ownership validation only.
"""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import List
from typing import Mapping
from typing import Sequence
from typing import Tuple

from di_effect_core.normalize.tokens.text import text_token
from di_effect_stdlib.config.loaders.formats.toml import load_toml_mapping
from di_effect_tooling.config.mcp import DEFAULT_ASSEMBLY_CONFIG_REL
from di_effect_tooling.runtime.shape import mapping_or_empty

# ============================================================================
# Types and Constants
# ============================================================================

_MCP_PROFILE_OWNER_SKILL_NAME = 'di-effect-mcp-profile-ops'
_MCP_PROFILE_TOKEN_EXEMPTIONS = frozenset(('default',))

# ============================================================================
# Public API
# ============================================================================


def collect_mcp_profile_token_ownership_issues(
    root: Path,
    rows: Sequence[Mapping[str, object]],
    *,
    policy_path: Path,
) -> List[str]:
    """Return MCP profile token ownership issues for activation contract rows."""
    profile_tokens, issues = _load_mcp_profile_intent_tokens(
        root,
        policy_path=policy_path,
    )
    if not profile_tokens:
        return issues
    row_by_name = {text_token(row.get('name')): row for row in rows if isinstance(row, Mapping)}
    owner_row = row_by_name.get(_MCP_PROFILE_OWNER_SKILL_NAME)
    if owner_row is None:
        issues.append(
            f'{policy_path.as_posix()}: missing MCP profile token owner contract '
            f'{_MCP_PROFILE_OWNER_SKILL_NAME!r} required by '
            f'{DEFAULT_ASSEMBLY_CONFIG_REL.as_posix()!r}'
        )
        return issues
    owner_tokens = set(_row_intent_tokens(owner_row))
    for profile_token in profile_tokens:
        if profile_token in owner_tokens:
            continue
        issues.append(
            f'{policy_path.as_posix()}: skill activation contract '
            f'{_MCP_PROFILE_OWNER_SKILL_NAME!r} must include MCP profile '
            f'intent_token {profile_token!r} from '
            f'{DEFAULT_ASSEMBLY_CONFIG_REL.as_posix()!r}'
        )
    reserved_tokens = set(profile_tokens)
    for row in rows:
        if not isinstance(row, Mapping):
            continue
        skill_name = text_token(row.get('name'))
        if not skill_name or skill_name == _MCP_PROFILE_OWNER_SKILL_NAME:
            continue
        for token in _row_intent_tokens(row):
            if token not in reserved_tokens:
                continue
            issues.append(
                f'{policy_path.as_posix()}: skill activation contract {skill_name!r} '
                f'intent_token {token!r} is an MCP profile token owned by '
                f'{_MCP_PROFILE_OWNER_SKILL_NAME!r} from '
                f'{DEFAULT_ASSEMBLY_CONFIG_REL.as_posix()!r}'
            )
    return issues


# ============================================================================
# Private Helpers
# ============================================================================


def _load_mcp_profile_intent_tokens(
    root: Path,
    *,
    policy_path: Path,
) -> Tuple[Tuple[str, ...], List[str]]:
    assembly_path = root / DEFAULT_ASSEMBLY_CONFIG_REL
    if not assembly_path.is_file():
        return (), []
    try:
        payload = mapping_or_empty(load_toml_mapping(assembly_path, encoding='utf-8'))
    except (OSError, TypeError, ValueError) as exc:
        return (), [
            f'{policy_path.as_posix()}: unable to load MCP profile token source '
            f'{DEFAULT_ASSEMBLY_CONFIG_REL.as_posix()!r}: {exc}'
        ]
    issues: List[str] = []
    raw_tokens: List[object] = []
    profiles = payload.get('profiles')
    if not isinstance(profiles, Mapping):
        issues.append(
            f'{policy_path.as_posix()}: MCP profile token source '
            f'{DEFAULT_ASSEMBLY_CONFIG_REL.as_posix()!r} must define a [profiles] table'
        )
    else:
        raw_tokens.extend(mapping_or_empty(profiles).keys())
    aliases = payload.get('aliases')
    if isinstance(aliases, Mapping):
        raw_tokens.extend(mapping_or_empty(aliases).keys())
    elif aliases is not None:
        issues.append(
            f'{policy_path.as_posix()}: MCP profile token source '
            f'{DEFAULT_ASSEMBLY_CONFIG_REL.as_posix()!r} aliases must be a table'
        )
    contract_profiles = payload.get('contract_profiles')
    if isinstance(contract_profiles, list):
        raw_tokens.extend(contract_profiles)
    elif contract_profiles is not None:
        issues.append(
            f'{policy_path.as_posix()}: MCP profile token source '
            f'{DEFAULT_ASSEMBLY_CONFIG_REL.as_posix()!r} contract_profiles must be a list'
        )
    raw_tokens.append(payload.get('default_profile'))
    tokens = tuple(
        sorted(
            {
                token
                for token in (text_token(raw) for raw in raw_tokens)
                if token and token not in _MCP_PROFILE_TOKEN_EXEMPTIONS
            }
        )
    )
    return tokens, issues


def _row_intent_tokens(row: Mapping[str, object]) -> Tuple[str, ...]:
    intent_tokens = row.get('intent_tokens')
    if not isinstance(intent_tokens, (list, tuple)):
        return ()
    return tuple(token for token in (text_token(raw) for raw in intent_tokens) if token)
