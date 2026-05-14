"""ADR/DEC family-surface symmetry checks.

Responsibility: validate that decision-record families expose the same governed mechanism.
Usage: invoked by ``di-effect docs check quality decision-family-symmetry``.
Boundary: family layout and contract shape only; record metadata/content checks live elsewhere.
"""

# ============================================================================
# Imports
# ============================================================================

import re
from pathlib import Path
from typing import List
from typing import Optional
from typing import Sequence
from typing import Tuple

from di_effect_stdlib.io.text import read_text
from di_effect_tooling.docs.decisions.lifecycle._review_support import DECISION_CLOSEOUT_GATES
from di_effect_tooling.docs.quality.decisions.record_family.model import DecisionRecordFamilySpec
from di_effect_tooling.docs.quality.decisions.record_family.model import DecisionRecordMetadataSpec
from di_effect_tooling.docs.quality.decisions.record_family.registry import (
    EXPECTED_DECISION_FAMILY_PREFIXES,
)
from di_effect_tooling.docs.quality.decisions.record_family.registry import (
    decision_family_registry_findings,
)
from di_effect_tooling.docs.quality.decisions.record_family.registry import decision_record_families
from di_effect_tooling.docs.quality.scan_runtime import emit_findings
from di_effect_tooling.repo.runtime.paths.root import repo_root

# ============================================================================
# Types and Constants
# ============================================================================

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
_FIELD_LINE_RE = re.compile(r'^-\s+\*\*(?P<name>[^*]+)\*\*:[ \t]*(?P<value>.*?)[ \t]*$')
_TEMPLATE_REQUIRED_TOKENS = (
    'Decision Record Operating Model',
    'Decision Change Ledger',
    'di-effect docs decision transaction',
    'di-effect docs decision update',
    'di-effect docs decision refresh',
    'di-effect docs check quality decision-family-symmetry',
    'di-effect docs check quality decision-integrity',
    'di-effect docs check quality decision-conflicts',
    'di-effect docs check quality decision-boundary',
)
_README_REQUIRED_TOKENS = (
    'di-effect docs decision create',
    'di-effect docs decision transaction',
    'di-effect docs decision update',
    'di-effect docs decision supersede',
    'di-effect docs decision archive',
    'di-effect docs decision refresh',
    'di-effect docs decision check',
    'di-effect docs check quality decision-family-symmetry',
    'di-effect docs check quality decision-integrity',
    'di-effect docs check quality decision-conflicts',
    'di-effect docs check quality decision-boundary',
)
_SYSTEM_AUDIT_PATH = Path('docs/operations/decision-record-system-audit.md')
_CLOSEOUT_PLAN_PATH = Path('docs/operations/decision-record-closeout-plan.md')
_POLICY_DOCS_SLICE_PATH = Path(
    'packages/di-effect-tooling/src/di_effect_tooling/repo/policy/catalog/slices/docs.py'
)

# ============================================================================
# Public API
# ============================================================================


def run(args: object) -> int:
    """Run decision-record family symmetry validation."""
    del args
    root = repo_root()
    families = decision_record_families(root)
    findings: List[str] = []
    findings.extend(decision_family_registry_findings(root))
    findings.extend(_family_set_findings(families))
    findings.extend(_shared_contract_findings(families))
    findings.extend(_governance_document_findings(root))
    findings.extend(_policy_catalog_gate_findings(root))
    for family in families:
        findings.extend(_family_surface_findings(root, family))
    return emit_findings(
        'Decision family symmetry',
        findings,
        success_detail=f'{len(families)} decision-record family surface(s) checked',
        hint='Keep ADR and DEC layouts, generated artifacts, and quality gates symmetric.',
    )


# ============================================================================
# Private Helpers
# ============================================================================


def _family_set_findings(families: Sequence[DecisionRecordFamilySpec]) -> List[str]:
    prefixes = tuple(family.metadata.prefix for family in families)
    findings: List[str] = []
    if prefixes != EXPECTED_DECISION_FAMILY_PREFIXES:
        findings.append(
            'decision family order must be {}; got {}'.format(
                ', '.join(EXPECTED_DECISION_FAMILY_PREFIXES),
                ', '.join(prefixes) or '<none>',
            )
        )
    if len(set(prefixes)) != len(prefixes):
        findings.append('decision family prefixes must be unique')
    return findings


def _governance_document_findings(root: Path) -> List[str]:
    findings: List[str] = []
    audit_text = _read_optional_text(root / _SYSTEM_AUDIT_PATH)
    closeout_text = _read_optional_text(root / _CLOSEOUT_PLAN_PATH)
    if not audit_text or not closeout_text:
        return findings
    if (
        'No correctness backlog remains' in closeout_text
        and '## Residual Watch Items' in audit_text
    ):
        findings.append(
            f'{_SYSTEM_AUDIT_PATH.as_posix()}: residual watch-item section contradicts the closeout plan no-correctness-backlog state'
        )
    if (
        'This branch is ready for closeout review' in closeout_text
        or 'only intentionally open action should be the official OpenSpec archive step'
        in closeout_text
    ):
        findings.append(
            f'{_CLOSEOUT_PLAN_PATH.as_posix()}: closeout document must describe the completed local closeout state, not pre-closeout instructions'
        )
    return findings


def _read_optional_text(path: Path) -> str:
    if not path.is_file():
        return ''
    return read_text(path, encoding='utf-8')


def _policy_catalog_gate_findings(root: Path) -> List[str]:
    text = _read_optional_text(root / _POLICY_DOCS_SLICE_PATH)
    if not text:
        return []
    findings: List[str] = []
    for gate in DECISION_CLOSEOUT_GATES:
        check_name = _decision_quality_check_name(gate)
        if not check_name:
            continue
        expected = "build_docs_quality_check_command('{}')".format(check_name)
        if expected not in text:
            findings.append(
                '{}: closeout gate `{}` is missing from docs policy catalog'.format(
                    _POLICY_DOCS_SLICE_PATH.as_posix(),
                    gate,
                )
            )
    return findings


def _decision_quality_check_name(gate: str) -> str:
    prefix = 'di-effect docs check quality '
    if not gate.startswith(prefix):
        return ''
    check_name = gate[len(prefix) :].strip()
    return check_name if check_name.startswith('decision-') else ''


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
                f'{metadata.prefix}: frontmatter required fields must match {reference.prefix}'
            )
        if metadata.frontmatter_nonempty_fields != reference.frontmatter_nonempty_fields:
            findings.append(
                f'{metadata.prefix}: frontmatter nonempty fields must match {reference.prefix}'
            )
        if metadata.frontmatter_allowed_fields != reference.frontmatter_allowed_fields:
            findings.append(
                f'{metadata.prefix}: frontmatter allowed fields must match {reference.prefix}'
            )
        if metadata.readme_covers_all_records != reference.readme_covers_all_records:
            findings.append(
                f'{metadata.prefix}: README coverage mode must match {reference.prefix}'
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
            findings.append(f'{family.metadata.prefix}: {field} must be declared')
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
        ('index_path', metadata.index_path, expected_root / f'{lower}-index.md', 'file'),
        (
            'dependency_map_path',
            metadata.dependency_map_path,
            expected_root / f'{lower}-dependency-map.md',
            'file',
        ),
        (
            'code_links_path',
            metadata.code_links_path,
            expected_root / f'{lower}-code-links.md',
            'file',
        ),
        (
            'template_path',
            metadata.template_root / f'{lower}-template.md',
            expected_root / 'templates' / f'{lower}-template.md',
            'file',
        ),
    )
    for label, actual, expected, kind in expected_paths:
        findings.extend(
            _path_contract_findings(root, metadata.prefix, label, actual, expected, kind)
        )
    findings.extend(_template_surface_findings(root, family))
    reports_path = root / metadata.root / 'reports'
    if reports_path.exists():
        findings.append(
            f'{metadata.prefix}: family-local reports directory is forbidden: {_format_path(root, reports_path)}'
        )
    findings.extend(_family_template_content_findings(root, metadata))
    findings.extend(_family_readme_content_findings(root, metadata))
    return findings


def _template_surface_findings(root: Path, family: DecisionRecordFamilySpec) -> List[str]:
    metadata = family.metadata
    findings: List[str] = []
    for path in sorted((root / metadata.template_root).glob('*.md')):
        rel = _format_path(root, path)
        text = read_text(path, encoding='utf-8')
        findings.extend(_sample_identifier_findings(metadata.prefix, rel, text))
        findings.extend(_template_metadata_order_findings(metadata, rel, text))
    return findings


def _sample_identifier_findings(prefix: str, rel: str, text: str) -> List[str]:
    pattern = re.compile(rf'\b{prefix}-\d{{4,}}\b', re.IGNORECASE)
    if pattern.search(text) is None:
        return []
    return [f'{prefix}: {rel} sample identifiers must use three digits such as {prefix}-000']


def _template_metadata_order_findings(
    metadata: DecisionRecordMetadataSpec,
    rel: str,
    text: str,
) -> List[str]:
    fields = _metadata_block_fields(metadata.prefix, text)
    if not fields:
        return [f'{metadata.prefix}: {rel} template must include a body metadata block']
    expected = tuple(metadata.required_fields)
    if fields == expected:
        return []
    return [
        '{}: {} body metadata fields must appear in canonical order: {}'.format(
            metadata.prefix,
            rel,
            ', '.join(expected),
        )
    ]


def _metadata_block_fields(prefix: str, text: str) -> Tuple[str, ...]:
    lines = text.splitlines()
    heading_index = _template_heading_index(prefix, lines)
    if heading_index is None:
        return ()
    block_range = _metadata_block_range(lines, heading_index + 1)
    if block_range is None:
        return ()
    start, end = block_range
    fields: List[str] = []
    for line in lines[start:end]:
        match = _FIELD_LINE_RE.match(line)
        if match is None:
            return ()
        fields.append(match.group('name').strip())
    return tuple(fields)


def _template_heading_index(prefix: str, lines: Sequence[str]) -> Optional[int]:
    for index, line in enumerate(lines):
        if line.startswith(f'# {prefix}-'):
            return index
    return None


def _metadata_block_range(lines: Sequence[str], start_at: int) -> Optional[Tuple[int, int]]:
    start: Optional[int] = None
    for index in range(start_at, len(lines)):
        line = lines[index]
        if start is None:
            if not line.strip():
                continue
            if _FIELD_LINE_RE.match(line):
                start = index
                continue
            return None
        if not _FIELD_LINE_RE.match(line):
            return start, index
    if start is None:
        return None
    return start, len(lines)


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
            f'{prefix}: {label} must be {expected.as_posix()}; got {_path_text(actual)}'
        )
        return findings
    path = root / expected
    if kind == 'directory' and not path.is_dir():
        findings.append(f'{prefix}: missing {label} directory {expected.as_posix()}')
    if kind == 'file' and not path.is_file():
        findings.append(f'{prefix}: missing {label} file {expected.as_posix()}')
    return findings


def _path_text(value: object) -> str:
    if isinstance(value, Path):
        return value.as_posix()
    return str(value)


def _family_template_content_findings(
    root: Path,
    metadata: DecisionRecordMetadataSpec,
) -> List[str]:
    lower = metadata.prefix.lower()
    template_path = root / metadata.template_root / f'{lower}-template.md'
    if not template_path.is_file():
        return []
    return _required_token_findings(
        metadata.prefix,
        template_path,
        _TEMPLATE_REQUIRED_TOKENS,
        root=root,
        label='template',
    )


def _family_readme_content_findings(
    root: Path,
    metadata: DecisionRecordMetadataSpec,
) -> List[str]:
    readme_path = root / metadata.readme_path
    if not readme_path.is_file():
        return []
    return _required_token_findings(
        metadata.prefix,
        readme_path,
        _README_REQUIRED_TOKENS,
        root=root,
        label='README',
    )


def _required_token_findings(
    prefix: str,
    path: Path,
    tokens: Sequence[str],
    *,
    root: Path,
    label: str,
) -> List[str]:
    text = read_text(path, encoding='utf-8')
    findings: List[str] = []
    for token in tokens:
        if token not in text:
            findings.append(f'{prefix}: {_format_path(root, path)} {label} must mention `{token}`')
    return findings


def _format_path(root: Path, path: Path) -> str:
    try:
        return path.resolve().relative_to(root.resolve()).as_posix()
    except ValueError:
        return path.as_posix()
