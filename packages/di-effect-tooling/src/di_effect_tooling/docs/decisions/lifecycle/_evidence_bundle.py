"""Evidence bundle support for decision-record closeout reports.

Responsibility: render local evidence bundles and their machine payloads.
Usage: imported by ``di-effect docs decision evidence-bundle`` runtime.
Boundary: evidence bundle path validation and rendering only; command orchestration stays separate.
"""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import Any
from typing import Dict
from typing import List
from typing import Sequence
from typing import Tuple

from di_effect_tooling.docs.decisions.lifecycle._review_support import DECISION_CLOSEOUT_GATES
from di_effect_tooling.docs.decisions.lifecycle._review_support import format_path

# ============================================================================
# Public API
# ============================================================================


def evidence_bundle_output_path(root: Path, raw: object) -> Tuple[Path, List[str]]:
    """Resolve and validate the local evidence-bundle output path."""
    path = Path(str(raw or '') or 'var/evidence/decision-record-closeout/evidence.md')
    if path.is_absolute():
        return path, ['--output must be a repository-local var/evidence path']
    resolved = (root / path).resolve()
    evidence_root = (root / 'var' / 'evidence').resolve()
    if evidence_root not in (resolved, *resolved.parents):
        return resolved, ['--output must stay under var/evidence/']
    return resolved, []


def evidence_bundle_json_payload(
    root: Path,
    output: Path,
    *,
    base_ref: str,
    head_ref: str,
    records: Sequence[Any],
    edges: Sequence[object],
    artifact_updates: Sequence[object],
    artifact_findings: Sequence[str],
) -> Dict[str, object]:
    """Return the schema-versioned evidence-bundle report payload."""
    return {
        'schema_version': 1,
        'report_type': 'decision_evidence_bundle_report',
        'status': 'written',
        'output': format_path(root, output),
        'base_ref': base_ref,
        'head_ref': head_ref,
        'primary_records': len(records),
        'graph_edges': len(edges),
        'generated_artifact_drift': len(artifact_updates),
        'generated_artifacts': [
            format_path(root, getattr(update, 'path', Path('unknown')))
            for update in artifact_updates
        ],
        'artifact_findings': list(artifact_findings),
        'latest_records': [
            {
                'record_id': record.record_id,
                'version': record.decision_version,
                'decision_changed': record.decision_changed,
                'path': format_path(root, record.path),
            }
            for record in sorted(
                records,
                key=lambda item: item.decision_changed,
                reverse=True,
            )[:10]
        ],
    }


def render_evidence_bundle(
    root: Path,
    *,
    base_ref: str,
    head_ref: str,
    records: Sequence[Any],
    edges: Sequence[object],
    artifact_updates: Sequence[object],
    artifact_findings: Sequence[str],
) -> str:
    """Render the local Markdown evidence bundle."""
    latest_records = sorted(
        records,
        key=lambda item: item.decision_changed,
        reverse=True,
    )[:10]
    lines = [
        '# Decision Record Closeout Evidence',
        '',
        '- Status: local evidence bundle',
        '- Policy command: `di-effect policy run --base {} --head {} --mode fast --docs-changed-only --mypy-changed-only --cli-changed-only --mermaid-cache`'.format(
            base_ref,
            head_ref,
        ),
        '- Primary records: {}'.format(len(records)),
        '- Graph edges: {}'.format(len(edges)),
        '- Generated artifact drift: {}'.format(len(artifact_updates)),
        '- Artifact findings: {}'.format(len(artifact_findings)),
        '',
        '## Required Gates',
        '',
    ]
    lines.extend('- `{}`'.format(gate) for gate in DECISION_CLOSEOUT_GATES)
    lines.extend(
        [
            '',
            '## Trace Samples',
            '',
            '- `di-effect docs decision trace --record ADR-041 --limit 20`',
            '- `di-effect docs decision trace --group-by package --limit 20`',
            '- `di-effect docs decision trace --group-by command --limit 20`',
            '- `di-effect docs decision trace --group-by openspec-capability --limit 20`',
            '',
            '## Generated Artifact Drift',
            '',
        ]
    )
    if artifact_updates:
        lines.extend(
            '- {}'.format(format_path(root, getattr(update, 'path', Path('unknown'))))
            for update in artifact_updates
        )
    else:
        lines.append('- no generated decision artifact drift')
    if artifact_findings:
        lines.extend(['', '## Artifact Findings', ''])
        lines.extend('- {}'.format(finding) for finding in artifact_findings)
    lines.extend(['', '## Latest Ledger Events', ''])
    lines.extend(
        '- {} {} changed {} at {}'.format(
            record.record_id,
            record.decision_version,
            record.decision_changed,
            format_path(root, record.path),
        )
        for record in latest_records
    )
    lines.append('')
    return '\n'.join(lines)
