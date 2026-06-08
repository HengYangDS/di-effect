"""GitLab remote pipeline evidence capture.

Responsibility: record hosted GitLab pipeline observations as bounded CI evidence.
Usage: invoke via `di-effect ci evidence gitlab-pipelines`.
Boundary: provider read plus local evidence append only; no remote mutation or retry.
"""

# ============================================================================
# Imports
# ============================================================================

from collections.abc import Mapping
from collections.abc import Sequence
from datetime import UTC
from datetime import datetime
from pathlib import Path
from typing import cast
from urllib.parse import quote
from urllib.parse import urlencode

from di_effect_stdlib.config.loaders.formats.json.parse import parse_json_document
from di_effect_tooling.cli.reporting.output import emit_line
from di_effect_tooling.cli.runtime.command import run_local_prepared_command
from di_effect_tooling.cli.runtime.config import CONFIG_OPTION
from di_effect_tooling.cli.runtime.config import CONFIG_SECTION_OPTION
from di_effect_tooling.cli.runtime.config import LOG_JSON_OPTION
from di_effect_tooling.cli.runtime.contracts.options import false_option
from di_effect_tooling.cli.runtime.contracts.surface import dry_run_option
from di_effect_tooling.cli.runtime.entrypoint import typer
from di_effect_tooling.cli.runtime.entrypoint import typer_app_main
from di_effect_tooling.process.commands.execution.run import CommandRunConfig
from di_effect_tooling.process.commands.execution.run import run_command
from di_effect_tooling.process.commands.results.access import command_detail
from di_effect_tooling.process.commands.results.access import command_ok
from di_effect_tooling.process.commands.results.access import command_stdout
from di_effect_tooling.repo.runtime.arguments.namespace import RuntimeNamespace
from di_effect_tooling.repo.runtime.artifacts.writing.jsonl import append_jsonl_mapping_output
from di_effect_tooling.repo.runtime.paths.root import repo_root

# ============================================================================
# Types and Constants
# ============================================================================

DEFAULT_OUTPUT = 'var/evidence/ci/remote-pipelines.events.jsonl'
DEFAULT_PER_PAGE = 8
_SUCCESS_STATUSES = frozenset({'passed', 'success', 'succeeded'})
_PIPELINE_FIELD_MAP = (
    ('id', 'pipeline_id'),
    ('ref', 'ref'),
    ('sha', 'sha'),
    ('status', 'status'),
    ('source', 'source'),
    ('created_at', 'created_at'),
    ('updated_at', 'updated_at'),
    ('web_url', 'web_url'),
)
_JOB_FIELD_MAP = (
    ('id', 'job_id'),
    ('name', 'job_name'),
    ('stage', 'stage'),
    ('status', 'status'),
    ('created_at', 'created_at'),
    ('started_at', 'started_at'),
    ('finished_at', 'finished_at'),
    ('duration', 'duration'),
    ('queued_duration', 'queued_duration'),
    ('failure_reason', 'failure_reason'),
    ('web_url', 'web_url'),
)
_TRACE_FAILURE_PATTERNS = (
    'IncompleteRead',
    'ReadTimeoutError',
    'Connection broken',
    'Temporary failure resolving',
    'Could not fetch URL',
)
_TRACE_EXCERPT_LIMIT = 240

# ============================================================================
# CLI
# ============================================================================

PROJECT_OPTION = typer.Option(
    '',
    '--project',
    help='GitLab project id or URL-encoded path accepted by `glab api`.',
)

PIPELINE_ID_OPTION = typer.Option(
    None,
    '--pipeline-id',
    help='Pipeline id to capture; repeat for multiple explicit pipelines.',
)

REF_OPTION = typer.Option(
    None,
    '--ref',
    help='Pipeline ref to list; repeat for dev/master or other allowed refs.',
)

PER_PAGE_OPTION = typer.Option(
    DEFAULT_PER_PAGE,
    '--per-page',
    min=1,
    max=100,
    help='Number of pipelines to request for each list query.',
)

OUTPUT_OPTION = typer.Option(
    DEFAULT_OUTPUT,
    '--output',
    help='Repo-relative JSONL evidence output path.',
)

INCLUDE_JOBS_OPTION = false_option(
    '--include-jobs',
    help='Also record GitLab job observations for captured pipelines.',
)

INCLUDE_FAILED_JOB_TRACES_OPTION = false_option(
    '--include-failed-job-traces',
    help='Fetch failed GitLab job traces and record bounded runtime residual classification.',
)

app = typer.Typer(
    help='Record hosted GitLab pipeline status observations as CI evidence.',
    add_completion=False,
)


@app.command('run')
def command(  # noqa: PLR0913 - public Typer surface keeps explicit evidence options
    ctx: typer.Context,
    project: str = PROJECT_OPTION,
    pipeline_id: list[str] | None = PIPELINE_ID_OPTION,
    ref: list[str] | None = REF_OPTION,
    per_page: int = PER_PAGE_OPTION,
    output: str = OUTPUT_OPTION,
    *,
    include_jobs: bool = INCLUDE_JOBS_OPTION,
    include_failed_job_traces: bool = INCLUDE_FAILED_JOB_TRACES_OPTION,
    dry_run: bool = dry_run_option(default=False),
    config_path: str | None = CONFIG_OPTION,
    config_section: str | None = CONFIG_SECTION_OPTION,
    log_json: bool = LOG_JSON_OPTION,
) -> int:
    """Capture GitLab pipeline observations through `glab api`."""
    return run_local_prepared_command(
        locals(),
        runner=run,
    )


# ============================================================================
# Public API
# ============================================================================


def run(args: RuntimeNamespace) -> int:
    """Capture GitLab pipeline observations and append canonical evidence rows."""
    project = str(getattr(args, 'project', '') or '').strip()
    if not project:
        raise typer.BadParameter('--project is required')

    pipeline_ids = _normalized_values(getattr(args, 'pipeline_id', None))
    refs = _normalized_values(getattr(args, 'ref', None))
    per_page = _positive_int(getattr(args, 'per_page', DEFAULT_PER_PAGE), default=DEFAULT_PER_PAGE)
    output = str(getattr(args, 'output', DEFAULT_OUTPUT) or DEFAULT_OUTPUT)
    include_failed_job_traces = bool(getattr(args, 'include_failed_job_traces', False))
    include_jobs = bool(getattr(args, 'include_jobs', False)) or include_failed_job_traces
    dry_run = bool(getattr(args, 'dry_run', False))

    root = repo_root()
    observed_at = _utc_timestamp()
    rows: list[dict[str, object]] = []
    pipeline_rows: list[dict[str, object]] = []
    for endpoint in gitlab_pipeline_api_endpoints(
        project=project,
        pipeline_ids=pipeline_ids,
        refs=refs,
        per_page=per_page,
    ):
        payload = _glab_api_json(endpoint=endpoint, root=root)
        pipeline_rows.extend(gitlab_pipeline_observation_rows(payload, observed_at=observed_at))
    pipeline_rows.sort(key=_pipeline_observation_sort_key)
    if not include_jobs:
        rows.extend(pipeline_rows)
    else:
        for pipeline_row in pipeline_rows:
            rows.append(pipeline_row)
            rows.extend(
                _gitlab_job_observation_rows_for_pipelines(
                    project=project,
                    pipeline_rows=(pipeline_row,),
                    observed_at=observed_at,
                    root=root,
                    include_failed_job_traces=include_failed_job_traces,
                )
            )

    if not rows:
        emit_line('No GitLab evidence observations captured.')
        return 1

    if dry_run:
        emit_line(f'Would record {len(rows)} GitLab evidence observation(s).')
        return 0

    for row in rows:
        append_jsonl_mapping_output(root, output, row)

    emit_line(f'Recorded {len(rows)} GitLab evidence observation(s): {output}')
    return 0


def gitlab_pipeline_api_endpoints(
    *,
    project: str,
    pipeline_ids: Sequence[str],
    refs: Sequence[str],
    per_page: int,
) -> tuple[str, ...]:
    """Return `glab api` endpoints for the requested GitLab pipeline observations."""
    encoded_project = quote(project.strip(), safe='')
    if pipeline_ids:
        return tuple(
            f'projects/{encoded_project}/pipelines/{quote(pipeline_id, safe="")}'
            for pipeline_id in pipeline_ids
        )
    query_refs = refs or ('',)
    endpoints: list[str] = []
    for ref in query_refs:
        query = {'per_page': str(per_page)}
        if ref:
            query['ref'] = ref
        endpoints.append(f'projects/{encoded_project}/pipelines?{urlencode(query)}')
    return tuple(endpoints)


def gitlab_pipeline_jobs_api_endpoint(
    *, project: str, pipeline_id: object, include_retried: bool = False
) -> str:
    """Return the GitLab jobs endpoint for one pipeline."""
    encoded_project = quote(project.strip(), safe='')
    encoded_pipeline_id = quote(str(pipeline_id).strip(), safe='')
    query = {'per_page': '100'}
    if include_retried:
        query['include_retried'] = 'true'
    return f'projects/{encoded_project}/pipelines/{encoded_pipeline_id}/jobs?{urlencode(query)}'


def gitlab_job_trace_api_endpoint(*, project: str, job_id: object) -> str:
    """Return the GitLab trace endpoint for one job."""
    encoded_project = quote(project.strip(), safe='')
    encoded_job_id = quote(str(job_id).strip(), safe='')
    return f'projects/{encoded_project}/jobs/{encoded_job_id}/trace'


def gitlab_pipeline_observation_rows(
    payload: object,
    *,
    observed_at: str,
) -> list[dict[str, object]]:
    """Normalize one GitLab pipeline API payload into remote CI evidence rows."""
    rows = []
    for pipeline in _pipeline_mappings(payload):
        row = _pipeline_observation_row(pipeline, observed_at=observed_at)
        if row is not None:
            rows.append(row)
    return rows


def gitlab_job_observation_rows(
    payload: object,
    *,
    pipeline_context: Mapping[str, object],
    observed_at: str,
) -> list[dict[str, object]]:
    """Normalize one GitLab jobs API payload into remote CI evidence rows."""
    rows = []
    for job in _pipeline_mappings(payload):
        row = _job_observation_row(job, pipeline_context=pipeline_context, observed_at=observed_at)
        if row is not None:
            rows.append(row)
    return rows


def gitlab_failed_job_trace_residual_fields(trace_text: str) -> dict[str, object]:
    """Return compact residual fields derived from one failed GitLab job trace."""
    failure_pattern = _trace_failure_pattern(trace_text)
    if not failure_pattern:
        return {}
    fields: dict[str, object] = {
        'failure_pattern': failure_pattern,
        'retry_required': True,
        'recovery_action': 'job-retry',
        'log_excerpt': _trace_excerpt(trace_text, failure_pattern=failure_pattern),
    }
    if _trace_mentions_dependency_fetch(trace_text):
        fields['failure_category'] = 'dependency_fetch'
        fields['dependency_source'] = _trace_dependency_source(trace_text)
    return fields


# ============================================================================
# Private Helpers
# ============================================================================


def _gitlab_job_observation_rows_for_pipelines(
    *,
    project: str,
    pipeline_rows: Sequence[Mapping[str, object]],
    observed_at: str,
    root: Path,
    include_failed_job_traces: bool,
) -> list[dict[str, object]]:
    rows: list[dict[str, object]] = []
    for pipeline_row in pipeline_rows:
        pipeline_id = pipeline_row.get('pipeline_id')
        if not pipeline_id:
            continue
        payload = _glab_api_json(
            endpoint=gitlab_pipeline_jobs_api_endpoint(
                project=project,
                pipeline_id=pipeline_id,
                include_retried=include_failed_job_traces,
            ),
            root=root,
        )
        job_rows = [
            dict(row)
            for row in sorted(
                gitlab_job_observation_rows(
                    payload,
                    pipeline_context=pipeline_row,
                    observed_at=observed_at,
                ),
                key=_job_observation_sort_key,
            )
        ]
        if include_failed_job_traces:
            _add_failed_job_trace_details(project=project, root=root, rows=job_rows)
        rows.extend(job_rows)
    return rows


def _add_failed_job_trace_details(
    *,
    project: str,
    root: Path,
    rows: Sequence[dict[str, object]],
) -> None:
    for row in rows:
        if str(row.get('status') or '').strip().lower() not in {'failed', 'failure'}:
            continue
        job_id = row.get('job_id')
        if not job_id:
            continue
        trace_text = _glab_api_text(
            endpoint=gitlab_job_trace_api_endpoint(project=project, job_id=job_id),
            root=root,
        )
        row.update(gitlab_failed_job_trace_residual_fields(trace_text))


def _glab_api_json(*, endpoint: str, root: Path) -> object:
    result = run_command(
        ['glab', 'api', endpoint],
        config=CommandRunConfig(
            cwd=root,
            capture_output=True,
            text=True,
            encoding='utf-8',
        ),
    )
    if not command_ok(result):
        detail = command_detail(result) or f'glab api failed for endpoint: {endpoint}'
        raise RuntimeError(detail)
    try:
        return parse_json_document(command_stdout(result))
    except ValueError as exc:
        raise RuntimeError(f'glab api returned non-JSON output for endpoint: {endpoint}') from exc


def _glab_api_text(*, endpoint: str, root: Path) -> str:
    result = run_command(
        ['glab', 'api', endpoint],
        config=CommandRunConfig(
            cwd=root,
            capture_output=True,
            text=True,
            encoding='utf-8',
        ),
    )
    if not command_ok(result):
        detail = command_detail(result) or f'glab api failed for endpoint: {endpoint}'
        raise RuntimeError(detail)
    return command_stdout(result)


def _pipeline_mappings(payload: object) -> tuple[Mapping[object, object], ...]:
    if isinstance(payload, Mapping):
        return (cast('Mapping[object, object]', payload),)
    if isinstance(payload, Sequence) and not isinstance(payload, (str, bytes, bytearray)):
        return tuple(
            cast('Mapping[object, object]', item) for item in payload if isinstance(item, Mapping)
        )
    return ()


def _pipeline_observation_row(
    payload: Mapping[object, object],
    *,
    observed_at: str,
) -> dict[str, object] | None:
    pipeline_id = _payload_scalar(payload, 'id')
    status = _payload_scalar(payload, 'status')
    if not pipeline_id or not status:
        return None

    row: dict[str, object] = {
        'event': 'remote_ci_pipeline_observation',
        'provider': 'gitlab',
        'observed_at': observed_at,
    }
    for source_key, target_key in _PIPELINE_FIELD_MAP:
        value = _payload_scalar(payload, source_key)
        if value:
            row[target_key] = value
    if str(status).strip().lower() in _SUCCESS_STATUSES:
        row['recovered_status'] = status
    return row


def _job_observation_row(
    payload: Mapping[object, object],
    *,
    pipeline_context: Mapping[str, object],
    observed_at: str,
) -> dict[str, object] | None:
    job_id = _payload_scalar(payload, 'id')
    status = _payload_scalar(payload, 'status')
    if not job_id or not status:
        return None

    row: dict[str, object] = {
        'event': 'remote_ci_job_observation',
        'provider': 'gitlab',
        'observed_at': observed_at,
    }
    for key in ('pipeline_id', 'ref', 'sha'):
        value = pipeline_context.get(key)
        if value:
            row[key] = value
    for source_key, target_key in _JOB_FIELD_MAP:
        value = _payload_scalar(payload, source_key)
        if value:
            row[target_key] = value
    if str(status).strip().lower() in _SUCCESS_STATUSES:
        row['recovered_status'] = status
    return row


def _job_observation_sort_key(row: Mapping[str, object]) -> tuple[str, str, str, int]:
    return (
        str(row.get('created_at') or ''),
        str(row.get('started_at') or ''),
        str(row.get('finished_at') or ''),
        _int_sort_token(row.get('job_id')),
    )


def _pipeline_observation_sort_key(row: Mapping[str, object]) -> tuple[str, int]:
    return (
        str(row.get('created_at') or ''),
        _int_sort_token(row.get('pipeline_id')),
    )


def _int_sort_token(value: object) -> int:
    if value is None or isinstance(value, bool):
        return 0
    if isinstance(value, int):
        return value
    if isinstance(value, float):
        return int(value)
    try:
        return int(str(value).strip())
    except ValueError:
        return 0


def _payload_scalar(payload: Mapping[object, object], key: str) -> object:
    value = payload.get(key)
    if value is None:
        return ''
    if isinstance(value, bool):
        return value
    if isinstance(value, (int, float)):
        return value
    return str(value).strip()


def _trace_failure_pattern(trace_text: str) -> str:
    for pattern in _TRACE_FAILURE_PATTERNS:
        if pattern.lower() in trace_text.lower():
            return pattern
    return ''


def _trace_mentions_dependency_fetch(trace_text: str) -> bool:
    lowered = trace_text.lower()
    return any(
        token in lowered
        for token in (
            'pip',
            'pypi',
            'collecting ',
            'metadata',
            'dependency',
            'download',
            'could not install packages',
            'install packages',
        )
    )


def _trace_dependency_source(trace_text: str) -> str:
    lowered = trace_text.lower()
    if any(token in lowered for token in ('pip', 'pypi', 'collecting ', 'metadata')):
        return 'pypi'
    return 'external_dependency'


def _trace_excerpt(trace_text: str, *, failure_pattern: str) -> str:
    lines = [line.strip() for line in trace_text.splitlines() if line.strip()]
    lowered_pattern = failure_pattern.lower()
    matching_lines = [line for line in lines if lowered_pattern in line.lower()]
    excerpt = ' | '.join(matching_lines[:2] or lines[:2])
    if len(excerpt) > _TRACE_EXCERPT_LIMIT:
        return f'{excerpt[: _TRACE_EXCERPT_LIMIT - 3]}...'
    return excerpt


def _normalized_values(value: object) -> tuple[str, ...]:
    if value is None:
        return ()
    if isinstance(value, str):
        values = (value,)
    elif isinstance(value, Sequence):
        values = tuple(str(item) for item in value)
    else:
        values = (str(value),)
    return tuple(item.strip() for item in values if item.strip())


def _positive_int(value: object, *, default: int) -> int:
    if isinstance(value, bool) or not isinstance(value, (int, float, str)):
        return default
    try:
        parsed = int(value)
    except (TypeError, ValueError):
        return default
    return parsed if parsed > 0 else default


def _utc_timestamp() -> str:
    return datetime.now(UTC).replace(microsecond=0).isoformat().replace('+00:00', 'Z')


# ============================================================================
# Main
# ============================================================================

main = typer_app_main(app)
