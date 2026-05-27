"""Agentic workflow summary artifact writers.

Responsibility: produce workflow summary and weekly metrics evidence payloads.
Usage: import from agentic workflow orchestration and focused evidence tests.
Boundary: evidence artifact IO only; command execution and planning stay elsewhere.
"""

# ============================================================================
# Imports
# ============================================================================

from collections.abc import Iterable
from collections.abc import Mapping
from collections.abc import Sequence
from pathlib import Path

from di_effect_contracts.repo.events.lease import LEASE_RELEASE_EVENT_TYPE
from di_effect_stdlib.config.loaders.formats.json.load import load_json_document
from di_effect_stdlib.config.loaders.formats.json.write import write_json_document
from di_effect_stdlib.config.loaders.formats.jsonl.load import tail_jsonl_mappings
from di_effect_tooling.repo.policy.checks.governance.agent_guide import (
    load_agent_guide_contract_policy,
)
from di_effect_tooling.runtime.shape import int_value
from di_effect_tooling.runtime.shape import mapping_or_empty

# ============================================================================
# Types and Constants
# ============================================================================

_CHRONICLE_METRICS_REL_PATH = Path('var/system/chronicle.jsonl')
_CHRONICLE_METRICS_TAIL_ROWS = 500
_CHRONICLE_METRICS_TAIL_BYTES = 500_000

# ============================================================================
# Public API
# ============================================================================


def write_weekly_metrics(
    *,
    evidence: object,
    root: Path,
    started_at: str,
    finished_at: str,
    step_results: Sequence[Mapping[str, object]],
    trace_id: str,
    workflow_id: str,
    policy_profile: str,
    runtime_provider: str,
) -> Path:
    """Write weekly agentic workflow metrics and return the artifact path."""
    evidence_dir = _require_evidence_dir(evidence)
    output = evidence_dir / 'weekly-metrics.json'
    throughput, throughput_window = _chronicle_throughput(root / _CHRONICLE_METRICS_REL_PATH)
    payload = {
        'trace_id': trace_id,
        'workflow_id': workflow_id,
        'policy_profile': policy_profile,
        'runtime_provider': runtime_provider,
        'started_at': started_at,
        'finished_at': finished_at,
        'throughput': throughput,
        'throughput_window': throughput_window,
        'gates': {
            'required_steps': sum(1 for step in step_results if bool(step.get('required'))),
            'required_failures': sum(
                1
                for step in step_results
                if bool(step.get('required')) and int_value(step.get('exit_code'), default=0) != 0
            ),
        },
        'feedback': {
            'revisit_assumptions': _count_revisit_assumptions(evidence_dir),
        },
    }
    _write_json(output, payload)
    return output


def write_summary(  # noqa: PLR0913
    *,
    evidence: object,
    started_at: str,
    finished_at: str,
    agent_id: str,
    profile: str,
    policy_mode: str,
    test_mode: str,
    docs_mode: str,
    workflow_id: str,
    trace_id: str,
    context: Mapping[str, object],
    weekly_metrics_path: Path | None,
    steps: Sequence[Mapping[str, object]],
) -> Path:
    """Write the agentic workflow summary and return the artifact path."""
    evidence_dir = _require_evidence_dir(evidence)
    output = evidence_dir / 'agentic-workflow-summary.json'
    payload: dict[str, object] = {
        'agent_id': agent_id,
        'profile': profile,
        'policy_mode': policy_mode,
        'test_mode': test_mode,
        'docs_mode': docs_mode,
        'workflow_id': workflow_id,
        'trace_id': trace_id,
        'started_at': started_at,
        'finished_at': finished_at,
        'steps': [dict(step) for step in steps],
        'weekly_metrics_path': str(weekly_metrics_path) if weekly_metrics_path else '',
        'required_reading': list(load_agent_guide_contract_policy().AGENT_GUIDE_REQUIRED_READING),
        'evidence_refs': collect_summary_evidence_refs(
            evidence_dir,
            exclude=('agentic-workflow-summary.json',),
        ),
        'next_steps': build_summary_next_steps(steps=steps, evidence_dir=evidence_dir),
    }
    payload.update(_summary_context_fields(context))
    _write_json(output, payload)
    return output


def collect_summary_evidence_refs(
    evidence_dir: Path,
    *,
    exclude: Iterable[str] = (),
) -> list[str]:
    """Return immediate evidence file names excluding generated summary artifacts."""
    excluded = {str(item) for item in exclude}
    if not evidence_dir.is_dir():
        return []
    return sorted(
        path.name for path in evidence_dir.iterdir() if path.is_file() and path.name not in excluded
    )


def build_summary_next_steps(
    *, steps: Sequence[Mapping[str, object]], evidence_dir: Path
) -> list[str]:
    """Return operator next steps derived from failures and feedback markers."""
    required_failures = _failed_step_labels(steps, required=True)
    optional_failures = _failed_step_labels(steps, required=False)
    next_steps: list[str] = []
    if required_failures:
        next_steps.append(
            'Fix and rerun required workflow steps: {}.'.format(', '.join(required_failures))
        )
    if optional_failures:
        next_steps.append(
            'Review optional step failures and decide whether to remediate: {}.'.format(
                ', '.join(optional_failures)
            )
        )
    revisit_count = _count_revisit_assumptions(evidence_dir)
    if revisit_count:
        next_steps.append(
            f'Revisit {revisit_count} recorded assumptions before promoting the workflow output.'
        )
    if next_steps:
        return next_steps
    return ['Review evidence bundle and complete integration or release handoff.']


# ============================================================================
# Private Helpers
# ============================================================================


def _summary_context_fields(context: Mapping[str, object]) -> dict[str, object]:
    return {
        'runtime_provider': context.get('runtime_provider'),
        'runtime_provider_native': bool(context.get('runtime_provider_native')),
        'runtime_provider_forced_override': bool(context.get('runtime_provider_forced_override')),
        'runtime_provider_strategy': context.get('runtime_provider_strategy'),
        'work_provider_control_plane': mapping_or_empty(context.get('work_provider_control_plane')),
    }


def _require_evidence_dir(evidence: object) -> Path:
    evidence_dir = getattr(evidence, 'evidence_dir', None)
    if not evidence_dir:
        raise ValueError('evidence.evidence_dir is required')
    path = Path(evidence_dir)
    path.mkdir(parents=True, exist_ok=True)
    return path


def _tail_jsonl(path: Path) -> list[dict[str, object]]:
    if not path.is_file():
        return []
    return tail_jsonl_mappings(
        path,
        max_rows=_CHRONICLE_METRICS_TAIL_ROWS,
        max_bytes=_CHRONICLE_METRICS_TAIL_BYTES,
        encoding='utf-8',
        skip_invalid=True,
    )


def _chronicle_throughput(path: Path) -> tuple[dict[str, int], dict[str, object]]:
    rows = _tail_jsonl(path)
    tasks_added = 0
    tasks_done = 0
    for row in rows:
        if row.get('event_type') == 'task.add':
            tasks_added += 1
        if _is_done_event(row):
            tasks_done += 1
    window: dict[str, object] = {
        'source': 'chronicle_tail',
        'path': _CHRONICLE_METRICS_REL_PATH.as_posix(),
        'max_rows': _CHRONICLE_METRICS_TAIL_ROWS,
        'max_bytes': _CHRONICLE_METRICS_TAIL_BYTES,
        'rows_sampled': len(rows),
        'available': path.is_file(),
    }
    return {'tasks_added': tasks_added, 'tasks_done': tasks_done}, window


def _load_json(path: Path) -> object:
    if not path.is_file():
        return None
    try:
        return load_json_document(path, encoding='utf-8')
    except (OSError, ValueError):
        return None


def _write_json(path: Path, payload: Mapping[str, object]) -> None:
    write_json_document(path, payload, indent=2, sort_keys=True, ensure_parent=True)


def _is_done_event(row: Mapping[str, object]) -> bool:
    return row.get('event_type') == LEASE_RELEASE_EVENT_TYPE and row.get('status') == 'done'


def _count_revisit_assumptions(evidence_dir: Path) -> int:
    payload = _load_json(evidence_dir / 'assumptions.json')
    if not isinstance(payload, list):
        return 0
    return sum(1 for item in payload if bool(mapping_or_empty(item).get('revisit')))


def _failed_step_labels(steps: Sequence[Mapping[str, object]], *, required: bool) -> list[str]:
    labels: list[str] = []
    for step in steps:
        if bool(step.get('required')) is not required:
            continue
        if int_value(step.get('exit_code'), default=0) == 0:
            continue
        label = str(step.get('label') or '').strip()
        if label:
            labels.append(label)
    return labels
