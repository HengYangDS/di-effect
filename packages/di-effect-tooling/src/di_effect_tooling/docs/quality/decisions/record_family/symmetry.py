"""ADR/DEC family-surface symmetry checks.

Responsibility: validate that decision-record families expose the same governed mechanism.
Usage: invoked by ``di-effect docs check quality decision-family-symmetry``.
Boundary: family layout and contract shape only; record metadata/content checks live elsewhere.
"""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import List
from typing import Sequence

from di_effect_tooling.docs.quality.decisions.record_family.contract import DECISION_RECORD_FAMILIES
from di_effect_tooling.docs.quality.decisions.record_family.model import DecisionRecordFamilySpec
from di_effect_tooling.docs.quality.decisions.record_family.model import DecisionRecordMetadataSpec
from di_effect_tooling.docs.quality.scan_runtime import emit_findings
from di_effect_tooling.repo.runtime.paths.root import repo_root

# ============================================================================
# Types and Constants
# ============================================================================

_EXPECTED_PREFIXES = ('ADR', 'DEC')
_COMMON_REQUIRED_FIELDS = (
    'Decision Makers',
    'Status',
    'Decision Date',
    'Decision Version',
    'Decision Change Date',
    'Record Review Date',
    'Scope',
    'Reference map',
)
_FAMILY_REQUIRED_FIELD_EXTRAS = {
    'ADR': ('Priority', 'Constraints'),
    'DEC': (),
}

# ============================================================================
# Public API
# ============================================================================


def run(args: object) -> int:
    """Run decision-record family symmetry validation."""
    del args
    root = repo_root()
    families = DECISION_RECORD_FAMILIES
    findings: List[str] = []
    findings.extend(_family_set_findings(families))
    findings.extend(_shared_contract_findings(families))
    for family in families:
        findings.extend(_family_surface_findings(root, family))
    return emit_findings(
        'Decision family symmetry',
        findings,
        success_detail='{} decision-record family surface(s) checked'.format(len(families)),
        hint='Keep ADR and DEC layouts, generated artifacts, and quality gates symmetric.',
    )


# ============================================================================
# Private Helpers
# ============================================================================


def _family_set_findings(families: Sequence[DecisionRecordFamilySpec]) -> List[str]:
    prefixes = tuple(family.metadata.prefix for family in families)
    findings: List[str] = []
    if prefixes != _EXPECTED_PREFIXES:
        findings.append(
            'decision family order must be {}; got {}'.format(
                ', '.join(_EXPECTED_PREFIXES),
                ', '.join(prefixes) or '<none>',
            )
        )
    if len(set(prefixes)) != len(prefixes):
        findings.append('decision family prefixes must be unique')
    return findings


def _shared_contract_findings(families: Sequence[DecisionRecordFamilySpec]) -> List[str]:
    findings: List[str] = []
    if not families:
        return ['decision family contract must declare ADR and DEC families']
    reference = families[0].metadata
    for family in families:
        metadata = family.metadata
        findings.extend(_required_field_contract_findings(metadata))
        if metadata.frontmatter_required_fields != reference.frontmatter_required_fields:
            findings.append(
                '{}: frontmatter required fields must match {}'.format(
                    metadata.prefix,
                    reference.prefix,
                )
            )
        if metadata.frontmatter_nonempty_fields != reference.frontmatter_nonempty_fields:
            findings.append(
                '{}: frontmatter nonempty fields must match {}'.format(
                    metadata.prefix,
                    reference.prefix,
                )
            )
        if metadata.frontmatter_allowed_fields != reference.frontmatter_allowed_fields:
            findings.append(
                '{}: frontmatter allowed fields must match {}'.format(
                    metadata.prefix,
                    reference.prefix,
                )
            )
        if metadata.readme_covers_all_records != reference.readme_covers_all_records:
            findings.append(
                '{}: README coverage mode must match {}'.format(
                    metadata.prefix,
                    reference.prefix,
                )
            )
        findings.extend(_artifact_marker_findings(family))
    return findings


def _required_field_contract_findings(metadata: DecisionRecordMetadataSpec) -> List[str]:
    findings: List[str] = []
    allowed = set(_COMMON_REQUIRED_FIELDS)
    allowed.update(_FAMILY_REQUIRED_FIELD_EXTRAS.get(metadata.prefix, ()))
    fields = set(metadata.required_fields)
    missing = [field for field in _COMMON_REQUIRED_FIELDS if field not in fields]
    extra = sorted(fields - allowed)
    if missing:
        findings.append(
            '{}: missing shared required metadata fields: {}'.format(
                metadata.prefix,
                ', '.join(missing),
            )
        )
    if extra:
        findings.append(
            '{}: unregistered family-specific metadata fields: {}'.format(
                metadata.prefix,
                ', '.join(extra),
            )
        )
    return findings


def _artifact_marker_findings(family: DecisionRecordFamilySpec) -> List[str]:
    findings: List[str] = []
    marker_fields = (
        'index_replace_after',
        'index_insert_before',
        'dependency_map_replace_after',
        'dependency_map_insert_before',
    )
    for field in marker_fields:
        if not str(getattr(family, field, '') or '').strip():
            findings.append('{}: {} must be declared'.format(family.metadata.prefix, field))
    return findings


def _family_surface_findings(root: Path, family: DecisionRecordFamilySpec) -> List[str]:
    metadata = family.metadata
    lower = metadata.prefix.lower()
    expected_root = Path('docs') / lower
    findings: List[str] = []
    expected_paths = (
        ('root', metadata.root, expected_root, 'directory'),
        ('accepted_root', metadata.accepted_root, expected_root / 'accepted', 'directory'),
        ('archive_root', metadata.archive_root, expected_root / 'archive', 'directory'),
        ('template_root', metadata.template_root, expected_root / 'templates', 'directory'),
        ('readme_path', metadata.readme_path, expected_root / 'README.md', 'file'),
        ('index_path', metadata.index_path, expected_root / '{}-index.md'.format(lower), 'file'),
        (
            'dependency_map_path',
            metadata.dependency_map_path,
            expected_root / '{}-dependency-map.md'.format(lower),
            'file',
        ),
        (
            'code_links_path',
            metadata.code_links_path,
            expected_root / '{}-code-links.md'.format(lower),
            'file',
        ),
    )
    for label, actual, expected, kind in expected_paths:
        findings.extend(
            _path_contract_findings(root, metadata.prefix, label, actual, expected, kind)
        )
    reports_path = root / metadata.root / 'reports'
    if reports_path.exists():
        findings.append(
            '{}: family-local reports directory is forbidden: {}'.format(
                metadata.prefix,
                _format_path(root, reports_path),
            )
        )
    return findings


def _path_contract_findings(
    root: Path,
    prefix: str,
    label: str,
    actual: object,
    expected: Path,
    kind: str,
) -> List[str]:
    findings: List[str] = []
    if actual != expected:
        findings.append(
            '{}: {} must be {}; got {}'.format(
                prefix,
                label,
                expected.as_posix(),
                _path_text(actual),
            )
        )
        return findings
    path = root / expected
    if kind == 'directory' and not path.is_dir():
        findings.append('{}: missing {} directory {}'.format(prefix, label, expected.as_posix()))
    if kind == 'file' and not path.is_file():
        findings.append('{}: missing {} file {}'.format(prefix, label, expected.as_posix()))
    return findings


def _path_text(value: object) -> str:
    if isinstance(value, Path):
        return value.as_posix()
    return str(value)


def _format_path(root: Path, path: Path) -> str:
    try:
        return path.resolve().relative_to(root.resolve()).as_posix()
    except ValueError:
        return path.as_posix()
