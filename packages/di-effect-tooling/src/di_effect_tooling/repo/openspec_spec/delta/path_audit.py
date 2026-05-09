"""Shared OpenSpec markdown path audit helpers.

Responsibility: Audit one or more OpenSpec markdown paths using shared layout and content validators.
Usage: Import from spec-delta checks and related OpenSpec reporting flows.
Boundary: Local filesystem inspection only; no subprocess or network access.
"""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import Iterable
from typing import Tuple

from di_effect_compat.runtime.attrs import frozen
from di_effect_stdlib.io.text import read_text
from di_effect_tooling.repo.openspec_spec.validation.checks import validate_delta_spec_findings
from di_effect_tooling.repo.openspec_spec.validation.checks import (
    validate_live_capability_spec_findings,
)
from di_effect_tooling.repo.openspec_spec.validation.findings import OpenSpecSpecFinding
from di_effect_tooling.repo.openspec_spec.validation.findings import render_spec_findings
from di_effect_tooling.repo.openspec_spec.validation.paths import OPEN_SPEC_PREFIXES
from di_effect_tooling.repo.openspec_spec.validation.paths import is_archive_openspec_path
from di_effect_tooling.repo.openspec_spec.validation.paths import is_change_delta_spec_path
from di_effect_tooling.repo.openspec_spec.validation.paths import is_live_capability_spec_path
from di_effect_tooling.repo.openspec_spec.validation.paths import (
    layout_finding_for_openspec_markdown,
)

# ============================================================================
# Public API
# ============================================================================


@frozen
class OpenSpecSpecPathAudit:
    """Audit result for one OpenSpec markdown path."""

    relative_path: str
    findings: Tuple[OpenSpecSpecFinding, ...] = ()

    @property
    def issues(self) -> Tuple[str, ...]:
        """Return rendered finding lines for property callers."""
        return render_spec_findings(self.findings)


def audit_openspec_markdown_path(root: Path, path: str) -> OpenSpecSpecPathAudit:
    """Audit one OpenSpec markdown path."""
    if not _is_openspec_markdown_path(path):
        return OpenSpecSpecPathAudit(relative_path=path)

    layout_finding = layout_finding_for_openspec_markdown(path)
    if layout_finding is not None:
        return OpenSpecSpecPathAudit(relative_path=path, findings=(layout_finding,))

    abs_path = root / path
    if not abs_path.exists():
        return OpenSpecSpecPathAudit(relative_path=path)

    text = read_text(abs_path, encoding='utf-8')
    if is_live_capability_spec_path(path):
        findings = validate_live_capability_spec_findings(path, text)
    elif is_change_delta_spec_path(path):
        findings = validate_delta_spec_findings(path, text)
    else:
        findings = ()
    return OpenSpecSpecPathAudit(relative_path=path, findings=findings)


def audit_openspec_markdown_paths(
    root: Path,
    paths: Iterable[str],
) -> Tuple[OpenSpecSpecPathAudit, ...]:
    """Audit candidate OpenSpec markdown paths from one changed path set."""
    audits = []
    for path in paths:
        if not _is_candidate_path(path):
            continue
        audits.append(audit_openspec_markdown_path(root, path))
    return tuple(audits)


# ============================================================================
# Private Helpers
# ============================================================================


def _is_candidate_path(path: str) -> bool:
    return _is_openspec_markdown_path(path) and not is_archive_openspec_path(path)


def _is_openspec_markdown_path(path: str) -> bool:
    return path.endswith('.md') and path.startswith(OPEN_SPEC_PREFIXES)
