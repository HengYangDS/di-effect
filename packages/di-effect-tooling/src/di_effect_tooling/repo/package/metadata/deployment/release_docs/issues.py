"""Release-doc issue composition for package deployment metadata.

Responsibility: expose release-doc scanning and latest release-version resolution.
Usage: import from deployment contract composition or focused package metadata tests.
Boundary: public release-doc issue surface only; detailed scanning and package-impact logic lives in sibling modules.
"""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import List
from typing import Optional

from .discovery import _latest_release_version
from .package_impact.alignment import collect_package_impact_summary_alignment_issues
from .surface_scan import collect_release_doc_contract_issues
from .surface_scan import collect_release_hub_current_example_issues

# ============================================================================
# Public API
# ============================================================================


def latest_release_version(root: Path) -> Optional[str]:
    """Return semantic version encoded in the latest versioned release-notes path."""
    return _latest_release_version(root)


def collect_release_surface_contract_issues(root: Path) -> List[str]:
    """Collect release-surface deployment contract issues from tracked docs."""
    issues = collect_release_doc_contract_issues(root)
    issues.extend(collect_package_impact_summary_alignment_issues(root))
    issues.extend(collect_release_hub_current_example_issues(root))
    return issues
