"""OpenSpec validation path owner.

Responsibility: classify repo-relative OpenSpec paths and construct layout findings for misplaced markdown.
Usage: import from path-audit, changed-surface, and owner-focused tests.
Boundary: one semantic owner for OpenSpec path rules.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import Optional

from di_effect_tooling.repo.openspec_spec.validation.findings import OPENSPEC_SPEC_FINDING_ERROR
from di_effect_tooling.repo.openspec_spec.validation.findings import OPENSPEC_SPEC_FINDING_LAYOUT
from di_effect_tooling.repo.openspec_spec.validation.findings import OpenSpecSpecFinding

# ============================================================================
# Types and Constants
# ============================================================================

OPEN_SPEC_PREFIXES = ('openspec/specs/', 'openspec/changes/')
OPEN_SPEC_CONTROL_NAMES = ('README.md', 'template.md')
_ROOT_CONTROL_PART_COUNT = 3
_CAPABILITY_DOC_PART_COUNT = 4

# ============================================================================
# Public API
# ============================================================================


def is_archive_openspec_path(path: str) -> bool:
    """Return whether one repo-relative OpenSpec path is inside archive."""
    return '/archive/' in path


def is_live_capability_spec_path(path: str) -> bool:
    """Return whether one repo-relative path targets a live capability spec."""
    return str(path).startswith('openspec/specs/') and str(path).endswith('/spec.md')


def is_change_delta_spec_path(path: str) -> bool:
    """Return whether one repo-relative path targets a change delta spec."""
    return str(path).startswith('openspec/changes/') and '/specs/' in str(path)


def layout_finding_for_openspec_markdown(path: str) -> Optional[OpenSpecSpecFinding]:
    """Return a layout finding when OpenSpec markdown is in an invalid location."""
    if not path.endswith('.md') or not path.startswith(OPEN_SPEC_PREFIXES):
        return None
    parts = path.split('/')
    name = parts[-1]
    if len(parts) == _ROOT_CONTROL_PART_COUNT and name in OPEN_SPEC_CONTROL_NAMES:
        return None
    if path.startswith('openspec/specs/'):
        if (
            len(parts) == _CAPABILITY_DOC_PART_COUNT
            and name in {'spec.md', 'design.md'}
            and parts[2] != 'archive'
        ):
            return None
        return OpenSpecSpecFinding(
            relative_path=path,
            severity=OPENSPEC_SPEC_FINDING_ERROR,
            category=OPENSPEC_SPEC_FINDING_LAYOUT,
            code='invalid_spec_location',
            message=(
                'invalid spec location. Capability specs must be at '
                'openspec/specs/<capability>/spec.md and optional supporting docs at '
                'openspec/specs/<capability>/design.md.'
            ),
        )
    if path.startswith('openspec/changes/'):
        if is_archive_openspec_path(path):
            return None
        if len(parts) >= _CAPABILITY_DOC_PART_COUNT and parts[2] == 'active':
            return OpenSpecSpecFinding(
                relative_path=path,
                severity=OPENSPEC_SPEC_FINDING_ERROR,
                category=OPENSPEC_SPEC_FINDING_LAYOUT,
                code='invalid_active_change_location',
                message=(
                    'invalid change location. Active changes must be at '
                    'openspec/changes/<slug>/, not openspec/changes/active/<slug>/.'
                ),
            )
        return None
    return None


def layout_issue_for_openspec_markdown(path: str) -> str:
    """Return a layout issue when OpenSpec markdown is in an invalid location."""
    finding = layout_finding_for_openspec_markdown(path)
    return '' if finding is None else finding.text
