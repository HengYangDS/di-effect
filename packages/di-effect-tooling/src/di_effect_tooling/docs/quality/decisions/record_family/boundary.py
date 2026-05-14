"""ADR/DEC authority-boundary validation.

Responsibility: catch decision records assigned to the wrong ADR/DEC authority family.
Usage: invoked by ``di-effect docs check quality decision-boundary`` and decision authoring checks.
Boundary: conservative family classification only; detailed metadata and graph checks live elsewhere.
"""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import List
from typing import Sequence

from di_effect_stdlib.io.text import read_text
from di_effect_tooling.docs.decisions.records.codec import DECISION_RECORDS
from di_effect_tooling.docs.quality.decisions.record_family.contract import (
    DECISION_RECORD_METADATA_SPECS,
)
from di_effect_tooling.docs.quality.decisions.record_family.model import DecisionRecordMetadataSpec
from di_effect_tooling.docs.quality.scan_runtime import emit_findings
from di_effect_tooling.repo.runtime.paths.root import repo_root

# ============================================================================
# Types and Constants
# ============================================================================

ADR_TERMS = (
    'architecture',
    'boundary',
    'capability',
    'contract',
    'core',
    'dependency',
    'effect',
    'extension',
    'global',
    'graph',
    'invariant',
    'kernel',
    'module',
    'ontology',
    'package',
    'portability',
    'runtime',
    'semantics',
    'system',
    'topology',
    'type',
)
DEC_TERMS = (
    'agent',
    'archive',
    'ci',
    'collaboration',
    'command',
    'control-plane',
    'control plane',
    'governance',
    'gitlab',
    'mcp',
    'modeling',
    'openspec',
    'operational',
    'policy',
    'process',
    'projection',
    'quality',
    'registry',
    'sdd',
    'tool',
    'toolchain',
    'tooling',
    'workflow',
    'worktree',
)
DEC_FORBIDDEN_FIELDS = ('Priority', 'Constraints')

# ============================================================================
# Public API
# ============================================================================


def run(args: object) -> int:
    """Run ADR/DEC authority-boundary validation."""
    del args
    root = repo_root()
    findings: List[str] = []
    for spec in DECISION_RECORD_METADATA_SPECS:
        findings.extend(_family_boundary_findings(root, spec))
    return emit_findings(
        'Decision boundary',
        findings,
        success_detail='ADR/DEC authority boundaries are classified',
        hint='Use ADR for architecture authority and DEC for tooling/process authority.',
    )


def decision_boundary_findings(root: Path) -> List[str]:
    """Return authority-boundary findings for all decision families."""
    findings: List[str] = []
    for spec in DECISION_RECORD_METADATA_SPECS:
        findings.extend(_family_boundary_findings(root, spec))
    return findings


# ============================================================================
# Private Helpers
# ============================================================================


def _family_boundary_findings(root: Path, spec: DecisionRecordMetadataSpec) -> List[str]:
    findings: List[str] = []
    for path in DECISION_RECORDS.all_record_paths(root, spec):
        findings.extend(_record_boundary_findings(root, spec, path))
    return findings


def _record_boundary_findings(
    root: Path, spec: DecisionRecordMetadataSpec, path: Path
) -> List[str]:
    rel = DECISION_RECORDS.format_path(root, path)
    text = read_text(path, encoding='utf-8')
    fields = DECISION_RECORDS.metadata_fields(text)
    findings: List[str] = []
    scope = fields.get('Scope', '')
    title = _title_text(text)
    evidence_text = '{} {}'.format(title, scope).lower()
    if spec.prefix == 'ADR':
        if scope and not _contains_any(evidence_text, ADR_TERMS):
            findings.append(
                '{}: ADR scope must identify architecture, runtime, package, or kernel authority'.format(
                    rel
                )
            )
        return findings
    for field in DEC_FORBIDDEN_FIELDS:
        if field in fields:
            findings.append('{}: DEC records must not declare ADR-only field {}'.format(rel, field))
    if (
        scope
        and _contains_any(evidence_text, ADR_TERMS)
        and not _contains_any(evidence_text, DEC_TERMS)
    ):
        findings.append(
            '{}: DEC scope looks architecture-owned; use ADR unless tooling/process authority is explicit'.format(
                rel
            )
        )
    return findings


def _contains_any(value: str, terms: Sequence[str]) -> bool:
    return any(term in value for term in terms)


def _title_text(text: str) -> str:
    for line in text.splitlines():
        if line.startswith('# '):
            return line[2:].strip()
    return ''
