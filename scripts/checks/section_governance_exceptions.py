"""Exception matching helpers for section governance checks."""

# ============================================================================
# Imports
# ============================================================================

import fnmatch
from typing import Any

# ============================================================================
# Helpers
# ============================================================================


def _path_matches_exception(rel_path: str, pattern: str) -> bool:
    """Return whether rel_path matches exception path pattern."""
    if any(token in pattern for token in '*?['):
        return fnmatch.fnmatchcase(rel_path, pattern)
    return rel_path == pattern


def _is_exception_match(
    exception: Any,
    *,
    rel_path: str,
    profile_name: str,
    rule_code: str,
) -> bool:
    """Return whether an exception entry applies to one issue."""
    if not _path_matches_exception(rel_path, str(getattr(exception, 'path', ''))):
        return False
    profiles = getattr(exception, 'profiles', ())
    if profiles and profile_name.lower() not in profiles:
        return False
    rules = getattr(exception, 'rules', ())
    return not (rules and rule_code.lower() not in rules)
