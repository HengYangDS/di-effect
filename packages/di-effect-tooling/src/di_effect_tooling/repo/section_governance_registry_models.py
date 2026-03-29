"""Registry models for section-governance tooling.

Responsibility: hold immutable policy and exception models shared by section-governance tooling.
Usage: imported by repo helpers and check scripts that load section-governance policy state.
Boundary: data-model definitions only; no filesystem access, process execution, or network access.
"""

# ============================================================================
# Imports
# ============================================================================

from datetime import date
from typing import Optional
from typing import Tuple

from di_effect_compat.attrs import frozen
from di_effect_tooling.repo.section_governance_rule_models import Profile
from di_effect_tooling.repo.section_governance_rule_models import RuleSet

# ============================================================================
# Exports
# ============================================================================

__all__ = ['Policy', 'SectionException']

# ============================================================================
# Public API
# ============================================================================


@frozen
class Policy:
    """Section-governance policy payload.

    Attributes:
        include_globs (Tuple[str, ...]): Include globs used to scope governed files.
        exclude_globs (Tuple[str, ...]): Exclude globs removed from governed scope.
        markdown_suffixes (Tuple[str, ...]): Markdown suffixes excluded from non-Markdown scans.
        rules (RuleSet): Shared section-governance rules.
        profiles (Tuple[Profile, ...]): Named profiles evaluated in order.
        fallback_profile (Profile): Fallback profile used when no specific profile matches.
        default_exceptions_path (str): Default exception registry path from policy metadata.
        trend_baseline_path (Optional[str]): Optional trend baseline path from policy metadata.
        root_critical_profile (str): Profile name reserved for repo-root critical files.
    """

    include_globs: Tuple[str, ...]
    exclude_globs: Tuple[str, ...]
    markdown_suffixes: Tuple[str, ...]
    rules: RuleSet
    profiles: Tuple[Profile, ...]
    fallback_profile: Profile
    default_exceptions_path: str = '.config/tooling/repo/section_governance_exceptions.toml'
    trend_baseline_path: Optional[str] = None
    root_critical_profile: str = 'root-critical'


@frozen
class SectionException:
    """Scoped exception entry for section governance.

    Attributes:
        path (str): Repo-relative path or glob matched by the exception.
        owner (str): Owning person or team for the exception.
        reason (str): Human-readable justification for the exception.
        expires_on (date): UTC expiry date for the exception.
        profiles (Tuple[str, ...]): Lower-cased profile allowlist for the exception.
        rules (Tuple[str, ...]): Lower-cased rule-code allowlist for the exception.
    """

    path: str
    owner: str
    reason: str
    expires_on: date
    profiles: Tuple[str, ...]
    rules: Tuple[str, ...]
