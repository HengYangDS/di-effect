"""Evidence storage audit helpers.

Responsibility: summarize append-only evidence streams without turning them into prompt-sized
documents.
Usage: called by the skill opportunity report to expose storage/query posture.
Boundary: read-only filesystem metadata and bounded JSONL tail sampling only.
"""

# ============================================================================
# Imports
# ============================================================================

from collections.abc import Mapping
from pathlib import Path

from di_effect_stdlib.config.loaders.formats.jsonl.load import tail_jsonl_lines
from di_effect_tooling.format.policy.state import EVIDENCE_STORAGE_LARGE_JSONL_BYTES
from di_effect_tooling.format.policy.state import EVIDENCE_STORAGE_PARSER_DEPENDENCY_POLICY
from di_effect_tooling.format.policy.state import EVIDENCE_STORAGE_PROJECTION_RULE
from di_effect_tooling.format.policy.state import EVIDENCE_STORAGE_TAIL_SAMPLE_BYTES
from di_effect_tooling.format.policy.state import EVIDENCE_STORAGE_TAIL_SAMPLE_ROWS
from di_effect_tooling.repo.opportunity.skill_proof.contract import escape_markdown_table_cell
from di_effect_tooling.runtime.shape import mapping_or_empty
from di_effect_tooling.runtime.shape import mapping_sequence

# ============================================================================
# Types and Constants
# ============================================================================

SKILL_PORTFOLIO_GOVERNANCE_SKILL = 'di-effect-skill-portfolio-governance'

_AUDIT_ROOTS = (
    Path('var/system'),
    Path('var/evidence'),
    Path('var/reports'),
    Path('var/tools'),
)
_IGNORED_PREFIXES = (
    'var/cache/',
    'var/reports/tests/',
    'var/tmp/',
    'var/venv/',
    'var/venvs/',
)
_APPEND_ONLY_SUFFIX = '.jsonl'
_MAX_ROWS = 10
_MAX_OPPORTUNITY_PATHS = 5
_SIZE_CLASSES = (
    (10_000_000, '>=10MB'),
    (1_000_000, '>=1MB'),
)

_KNOWN_STREAM_STRATEGIES = {
    'var/system/chronicle.jsonl': (
        'chronicle_fact_stream',
        'row+byte-bounded skill evidence and workflow metrics windows plus Chronicle reference '
        'compaction',
        'Keep JSONL for append-only judged facts; compact rows or add a projection only after '
        'repeated long-window query evidence.',
    ),
    'var/evidence/ci/remote-pipelines.events.jsonl': (
        'remote_ci_fact_stream',
        'row+byte-bounded structured residual parser',
        'Keep JSONL for remote CI observations; latest unresolved residual drives live work.',
    ),
    'var/reports/hooks/pre-commit.events.jsonl': (
        'hook_timing_fact_stream',
        'row+byte-bounded latest parseable top-level budget posture',
        'Keep JSONL for hook timing facts; only the latest budget residual is live.',
    ),
    'var/reports/hooks/pre-push.events.jsonl': (
        'hook_timing_fact_stream',
        'row+byte-bounded latest parseable top-level budget posture',
        'Keep JSONL for hook timing facts; only the latest budget residual is live.',
    ),
    'var/reports/quality/policy-step-timings.jsonl': (
        'policy_timing_fact_stream',
        'row+byte-bounded timing history readers',
        'Keep JSONL while consumers use bounded timing windows.',
    ),
    'var/tools/mcp/events.jsonl': (
        'mcp_event_fact_stream',
        'row+byte-bounded MCP service-evidence readers',
        'Keep JSONL while consumers read bounded service evidence.',
    ),
}
_MCP_EVENTS_STREAM_STRATEGY = (
    'mcp_event_fact_stream',
    'row+byte-bounded MCP service-evidence readers',
    'Keep JSONL while consumers read bounded service evidence.',
)

# ============================================================================
# Public API
# ============================================================================


def build_skill_evidence_storage_audit(root: Path) -> dict[str, object]:
    """Return a compact read-only storage/query audit for evidence JSONL streams."""
    rows_with_sizes = [_jsonl_storage_row(root=root, path=path) for path in _iter_jsonl_files(root)]
    rows_with_sizes.sort(key=_storage_row_sort_key)
    rows = [row for _size, row in rows_with_sizes]
    projection_candidates = [row for row in rows if row.get('status') == 'projection_candidate']
    total_bytes = sum(size for size, _row in rows_with_sizes)
    return {
        'version': 1,
        'audited_roots': [root_path.as_posix() for root_path in _AUDIT_ROOTS],
        'jsonl_file_count': len(rows),
        'large_jsonl_count': sum(
            1 for size, _row in rows_with_sizes if size >= EVIDENCE_STORAGE_LARGE_JSONL_BYTES
        ),
        'projection_candidate_count': len(projection_candidates),
        'total_jsonl_size_class': _size_class(total_bytes),
        'tail_sample_rows': EVIDENCE_STORAGE_TAIL_SAMPLE_ROWS,
        'tail_sample_byte_limit': EVIDENCE_STORAGE_TAIL_SAMPLE_BYTES,
        'parser_policy': EVIDENCE_STORAGE_PARSER_DEPENDENCY_POLICY,
        'storage_policy': EVIDENCE_STORAGE_PROJECTION_RULE,
        'largest_jsonl': rows[:_MAX_ROWS],
    }


def collect_skill_evidence_storage_opportunities(
    audit: Mapping[str, object],
) -> list[dict[str, object]]:
    """Return existing-skill opportunities for unclassified large evidence streams."""
    rows = audit.get('largest_jsonl')
    if not isinstance(rows, list):
        return []
    candidates = [
        row for row in mapping_sequence(rows) if row.get('status') == 'projection_candidate'
    ]
    if not candidates:
        return []
    paths = [str(row.get('path') or '') for row in candidates if str(row.get('path') or '')]
    evidence_paths = ', '.join(paths[:_MAX_OPPORTUNITY_PATHS])
    if len(paths) > _MAX_OPPORTUNITY_PATHS:
        evidence_paths = f'{evidence_paths}, ...'
    detail = '; '.join(
        '{} bytes={}; tail_sample_bytes={}; strategy={}'.format(
            row.get('path'),
            row.get('bytes'),
            row.get('tail_sample_bytes'),
            row.get('query_strategy'),
        )
        for row in candidates[:_MAX_OPPORTUNITY_PATHS]
    )
    return [
        {
            'id': (f'{SKILL_PORTFOLIO_GOVERNANCE_SKILL}:evidence_storage_projection_candidate'),
            'skill': SKILL_PORTFOLIO_GOVERNANCE_SKILL,
            'issue': 'evidence_storage_projection_candidate',
            'severity': 35,
            'evidence': (
                f'{len(candidates)} large unclassified evidence JSONL stream(s) need a '
                f'bounded reader, compaction, or query projection: {evidence_paths}; '
                f'source details: {detail}'
            ),
            'category': 'evidence_existing_skill',
            'source_count': len(candidates),
            'sources': paths,
            'source_details': {str(row.get('path')): _row_detail(row) for row in candidates},
        }
    ]


def render_skill_evidence_storage_markdown_lines(value: object) -> list[str]:
    """Render evidence storage posture as compact Markdown report lines."""
    audit = mapping_or_empty(value)
    if not audit:
        return []
    rows = audit.get('largest_jsonl')
    storage_rows = mapping_sequence(rows) if isinstance(rows, list) else []
    lines = [
        '',
        '## Evidence Storage Audit',
        '',
        f'- JSONL files: {audit.get("jsonl_file_count", 0)}',
        f'- Large JSONL files: {audit.get("large_jsonl_count", 0)}',
        f'- Projection candidates: {audit.get("projection_candidate_count", 0)}',
        f'- Total JSONL size class: {audit.get("total_jsonl_size_class", "<10KB")}',
        (
            '- Tail sample row limit: '
            f'{audit.get("tail_sample_rows", EVIDENCE_STORAGE_TAIL_SAMPLE_ROWS)}'
        ),
        (
            '- Tail sample byte limit: '
            f'{audit.get("tail_sample_byte_limit", EVIDENCE_STORAGE_TAIL_SAMPLE_BYTES)}'
        ),
        f'- Parser policy: {escape_markdown_table_cell(audit.get("parser_policy"))}',
        f'- Storage policy: {escape_markdown_table_cell(audit.get("storage_policy"))}',
        '',
        '| Path | Size | Status | Query Strategy | Tail Sample |',
        '| --- | --- | --- | --- | --- |',
    ]
    if not storage_rows:
        lines.append('| _none_ | _none_ | _none_ | _no JSONL streams found_ | _none_ |')
        return lines
    for row in storage_rows:
        lines.append(
            '| `{}` | {} | {} | {} | {} |'.format(
                escape_markdown_table_cell(row.get('path')),
                escape_markdown_table_cell(_row_size_label(row)),
                escape_markdown_table_cell(row.get('status')),
                escape_markdown_table_cell(row.get('query_strategy')),
                escape_markdown_table_cell(_row_tail_sample_label(row)),
            )
        )
    return lines


# ============================================================================
# Private Helpers
# ============================================================================


def _iter_jsonl_files(root: Path) -> tuple[Path, ...]:
    files: list[Path] = []
    for relative_root in _AUDIT_ROOTS:
        audit_root = root / relative_root
        if not audit_root.is_dir():
            continue
        for path in audit_root.rglob(f'*{_APPEND_ONLY_SUFFIX}'):
            if not path.is_file():
                continue
            rel_path = _repo_rel(root, path)
            if _is_ignored_path(rel_path):
                continue
            files.append(path)
    return tuple(sorted(set(files)))


def _jsonl_storage_row(*, root: Path, path: Path) -> tuple[int, dict[str, object]]:
    rel_path = _repo_rel(root, path)
    size = path.stat().st_size
    tail_lines = tail_jsonl_lines(
        path,
        max_lines=EVIDENCE_STORAGE_TAIL_SAMPLE_ROWS,
        max_bytes=EVIDENCE_STORAGE_TAIL_SAMPLE_BYTES,
    )
    tail_sample_bytes = sum(len(f'{line}\n'.encode()) for line in tail_lines)
    storage_role, query_strategy, recommended_action = _stream_strategy(rel_path, size)
    status = _status(rel_path, size)
    row: dict[str, object] = {
        'path': rel_path,
        'size_class': _size_class(size),
        'large': size >= EVIDENCE_STORAGE_LARGE_JSONL_BYTES,
        'status': status,
        'storage_role': storage_role,
        'query_strategy': query_strategy,
        'recommended_action': recommended_action,
    }
    if size >= EVIDENCE_STORAGE_LARGE_JSONL_BYTES or status == 'projection_candidate':
        row['tail_sample_window'] = _tail_sample_window(size=size, row_count=len(tail_lines))
    if status == 'projection_candidate':
        row['bytes'] = size
        row['tail_sample_rows'] = len(tail_lines)
        row['tail_sample_bytes'] = tail_sample_bytes
    else:
        row['tail_sample_size_class'] = _size_class(tail_sample_bytes)
    return size, row


def _storage_row_sort_key(item: tuple[int, Mapping[str, object]]) -> tuple[int, int, str]:
    size, row = item
    return (-_size_class_rank(size), _status_sort_rank(row), str(row.get('path') or ''))


def _status_sort_rank(row: Mapping[str, object]) -> int:
    status = str(row.get('status') or '')
    if status == 'projection_candidate':
        return 0
    if status == 'bounded':
        return 1
    return 2


def _stream_strategy(rel_path: str, size: int) -> tuple[str, str, str]:
    known = _known_stream_strategy(rel_path)
    if known is not None:
        return known
    if size >= EVIDENCE_STORAGE_LARGE_JSONL_BYTES:
        return (
            'unclassified_evidence_stream',
            'unknown; no approved bounded reader or projection is declared',
            'Classify the governing skill and add a bounded reader, compaction rule, or projection '
            'before mining it as skill evidence.',
        )
    return (
        'small_append_only_evidence',
        'small-file read is acceptable under the generic evidence scan threshold',
        'Keep as JSONL unless it grows beyond the bounded scan threshold.',
    )


def _status(rel_path: str, size: int) -> str:
    if _known_stream_strategy(rel_path) is not None:
        return 'bounded'
    if size >= EVIDENCE_STORAGE_LARGE_JSONL_BYTES:
        return 'projection_candidate'
    return 'small'


def _known_stream_strategy(rel_path: str) -> tuple[str, str, str] | None:
    known = _KNOWN_STREAM_STRATEGIES.get(rel_path)
    if known is not None:
        return known
    if rel_path.startswith('var/tools/mcp/') and rel_path.endswith('/mcp_servers/events.jsonl'):
        return _MCP_EVENTS_STREAM_STRATEGY
    return None


def _row_detail(row: Mapping[str, object]) -> str:
    return 'bytes={}; tail_sample_bytes={}; query_strategy={}'.format(
        row.get('bytes'),
        row.get('tail_sample_bytes'),
        row.get('query_strategy'),
    )


def _row_size_label(row: Mapping[str, object]) -> str:
    if row.get('status') == 'projection_candidate':
        return f'{row.get("bytes", 0)} bytes'
    return str(row.get('size_class') or '<10KB')


def _row_tail_sample_label(row: Mapping[str, object]) -> str:
    window = str(row.get('tail_sample_window') or '').strip()
    if row.get('status') == 'projection_candidate':
        label = f'{row.get("tail_sample_bytes", 0)} bytes'
        return f'{window} ({label})' if window else label
    label = str(row.get('tail_sample_size_class') or '<10KB')
    return f'{window} ({label})' if window else label


def _tail_sample_window(*, size: int, row_count: int) -> str:
    if row_count >= EVIDENCE_STORAGE_TAIL_SAMPLE_ROWS:
        return 'row_limited'
    if size > EVIDENCE_STORAGE_TAIL_SAMPLE_BYTES:
        return 'byte_limited'
    return 'complete_file'


def _size_class(size: int) -> str:
    for threshold, label in _SIZE_CLASSES:
        if size >= threshold:
            return label
    return '<1MB'


def _size_class_rank(size: int) -> int:
    for rank, (threshold, _label) in zip(
        range(len(_SIZE_CLASSES), 0, -1),
        _SIZE_CLASSES,
        strict=True,
    ):
        if size >= threshold:
            return rank
    return 0


def _is_ignored_path(rel_path: str) -> bool:
    return any(rel_path.startswith(prefix) for prefix in _IGNORED_PREFIXES)


def _repo_rel(root: Path, path: Path) -> str:
    return path.resolve().relative_to(root.resolve()).as_posix()
