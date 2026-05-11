"""RepoOS identifier helpers for layout-aware policy loaders.

Responsibility: Validate RepoOS prefixes and derive canonical names from prefixed identifiers.
Usage: Import from RepoOS-native policy helpers under di_effect_tooling.repo.*.
Boundary: Pure identifier helpers only; no ontology loading or policy file IO.
"""

# ============================================================================
# Public API
# ============================================================================


def validate_prefixed_id(value: str, *, prefix: str, field: str) -> str:
    """Validate that one normalized id uses the expected RepoOS prefix."""
    expected_prefix = prefix + ':'
    if not value.startswith(expected_prefix):
        raise ValueError(f'{field} must start with {expected_prefix!r}')
    return value


def name_from_prefixed_id(asset_id: str, *, prefix: str, field: str) -> str:
    """Return the suffix portion of one validated RepoOS asset identifier."""
    token = validate_prefixed_id(asset_id, prefix=prefix, field=field)
    return token.split(':', 1)[1]
