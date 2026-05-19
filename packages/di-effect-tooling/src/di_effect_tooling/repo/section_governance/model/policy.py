"""Section-governance policy model.

Responsibility: hold the immutable repository policy projection used by section-governance tooling.
Usage: imported by section-governance policy loaders and runtime target resolution.
Boundary: data-model definitions only; no filesystem access, process execution, or network access.
"""

# ============================================================================
# Imports
# ============================================================================

from di_effect_foundation.runtime.attrs import frozen
from di_effect_tooling.repo.section_governance.model.rules import Profile
from di_effect_tooling.repo.section_governance.model.rules import RuleSet

# ============================================================================
# Public API
# ============================================================================


@frozen
class Policy:
    """Section-governance policy payload."""

    include_globs: tuple[str, ...]
    exclude_globs: tuple[str, ...]
    markdown_suffixes: tuple[str, ...]
    rules: RuleSet
    profiles: tuple[Profile, ...]
    fallback_profile: Profile
    default_exceptions_path: str = '.config/tooling/repo/section_governance_exceptions.toml'
    trend_baseline_path: str | None = None
    root_critical_profile: str = 'root-critical'
