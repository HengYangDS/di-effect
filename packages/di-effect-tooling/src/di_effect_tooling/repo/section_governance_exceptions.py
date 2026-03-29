"""Section-governance exception helpers.

Responsibility: suppress governed findings using canonical exception registry entries.
Usage: imported by the section-governance CLI and focused unit tests.
Boundary: pure in-memory filtering only; no filesystem access, mutation, process execution, or network access.
"""

# ============================================================================
# Imports
# ============================================================================

import fnmatch
from itertools import zip_longest
from typing import List
from typing import Sequence
from typing import Tuple

from di_effect_tooling.repo.section_governance_registry_models import SectionException
from di_effect_tooling.repo.section_governance_result_models import FileResult

# ============================================================================
# Exports
# ============================================================================

__all__ = ['apply_exceptions']

# ============================================================================
# Public API
# ============================================================================


def apply_exceptions(
    results: Sequence[FileResult],
    exceptions: Sequence[SectionException],
) -> Tuple[List[FileResult], int]:
    """Apply scoped exceptions and return filtered results.

    Args:
        results (Sequence[FileResult]): Per-file evaluation results to filter.
        exceptions (Sequence[SectionException]): Loaded exception registry entries.

    Returns:
        Tuple[List[FileResult], int]: Filtered results and total suppressed issue count.
    """
    if not exceptions:
        return list(results), 0

    filtered: List[FileResult] = []
    suppressed_total = 0
    for result in results:
        kept_issues: List[str] = []
        kept_codes: List[str] = []
        suppressed = 0
        for issue, code in zip_longest(result.issues, result.issue_codes, fillvalue='unknown'):
            normalized_code = str(code).lower()
            if any(
                _is_exception_match(
                    exception,
                    rel_path=result.path,
                    profile_name=result.profile,
                    rule_code=normalized_code,
                )
                for exception in exceptions
            ):
                suppressed += 1
                suppressed_total += 1
                continue
            kept_issues.append(str(issue))
            kept_codes.append(normalized_code)
        filtered.append(
            FileResult(
                path=result.path,
                profile=result.profile,
                section_blocks=result.section_blocks,
                issues=tuple(kept_issues),
                issue_codes=tuple(kept_codes),
                updated=result.updated,
                would_update=result.would_update,
                suppressed_issues=suppressed,
            )
        )
    return filtered, suppressed_total


# ============================================================================
# Private Helpers
# ============================================================================


def _path_matches_exception(rel_path: str, pattern: str) -> bool:
    """Return whether one path matches an exception path pattern.

    Args:
        rel_path (str): Repository-relative path under evaluation.
        pattern (str): Exact path or glob pattern from the exception entry.

    Returns:
        bool: True when the path matches the exception pattern.
    """
    if any(token in pattern for token in '*?['):
        return fnmatch.fnmatchcase(rel_path, pattern)
    return rel_path == pattern


def _is_exception_match(
    exception: SectionException,
    *,
    rel_path: str,
    profile_name: str,
    rule_code: str,
) -> bool:
    """Return whether one exception entry applies to one issue.

    Args:
        exception (SectionException): Exception entry to evaluate.
        rel_path (str): Repository-relative path under evaluation.
        profile_name (str): Applied profile name for the file.
        rule_code (str): Lower-cased issue rule code.

    Returns:
        bool: True when the exception suppresses the issue.
    """
    if not _path_matches_exception(rel_path, exception.path):
        return False
    if exception.profiles and profile_name.lower() not in exception.profiles:
        return False
    return not (exception.rules and rule_code.lower() not in exception.rules)
