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
from di_effect_tooling.cli.runtime_support.command import run_local_prepared_command
from di_effect_tooling.cli.runtime_support.config import CONFIG_OPTION
from di_effect_tooling.cli.runtime_support.config import CONFIG_SECTION_OPTION
from di_effect_tooling.cli.runtime_support.config import LOG_JSON_OPTION
from di_effect_tooling.cli.runtime_support.contracts.surface import dry_run_option
from di_effect_tooling.cli.runtime_support.entrypoint import typer
from di_effect_tooling.cli.runtime_support.entrypoint import typer_app_main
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

app = typer.Typer(
    help='Record hosted GitLab pipeline status observations as CI evidence.',
    add_completion=False,
)


@app.command('run')
def command(
    ctx: typer.Context,
    project: str = PROJECT_OPTION,
    pipeline_id: list[str] | None = PIPELINE_ID_OPTION,
    ref: list[str] | None = REF_OPTION,
    per_page: int = PER_PAGE_OPTION,
    output: str = OUTPUT_OPTION,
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
    dry_run = bool(getattr(args, 'dry_run', False))

    root = repo_root()
    observed_at = _utc_timestamp()
    rows: list[dict[str, object]] = []
    for endpoint in gitlab_pipeline_api_endpoints(
        project=project,
        pipeline_ids=pipeline_ids,
        refs=refs,
        per_page=per_page,
    ):
        payload = _glab_api_json(endpoint=endpoint, root=root)
        rows.extend(gitlab_pipeline_observation_rows(payload, observed_at=observed_at))

    if not rows:
        emit_line('No GitLab pipeline observations captured.')
        return 1

    if dry_run:
        emit_line(f'Would record {len(rows)} GitLab pipeline observation(s).')
        return 0

    for row in rows:
        append_jsonl_mapping_output(root, output, row)

    emit_line(f'Recorded {len(rows)} GitLab pipeline observation(s): {output}')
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


# ============================================================================
# Private Helpers
# ============================================================================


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


def _pipeline_mappings(payload: object) -> tuple[Mapping[object, object], ...]:
    if isinstance(payload, Mapping):
        return (cast(Mapping[object, object], payload),)
    if isinstance(payload, Sequence) and not isinstance(payload, (str, bytes, bytearray)):
        return tuple(
            cast(Mapping[object, object], item) for item in payload if isinstance(item, Mapping)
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


def _payload_scalar(payload: Mapping[object, object], key: str) -> object:
    value = payload.get(key)
    if value is None:
        return ''
    if isinstance(value, bool):
        return value
    if isinstance(value, (int, float)):
        return value
    return str(value).strip()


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
