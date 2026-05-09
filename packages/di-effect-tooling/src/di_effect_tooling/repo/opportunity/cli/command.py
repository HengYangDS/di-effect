"""Opportunity command-plane CLI.

Responsibility: expose local opportunity discovery, tuning, and sync workflows.
Usage: invoked through ``di-effect repo opportunity ...`` command-plane bindings.
Boundary: local artifact production only; provider mutation stays in work-tracking adapters.
"""

# ============================================================================
# Imports
# ============================================================================

import importlib
from collections.abc import Mapping as MappingABC
from pathlib import Path
from typing import Any
from typing import Dict
from typing import List
from typing import Mapping
from typing import Optional
from typing import Sequence
from typing import cast

import di_effect_tooling.repo.runtime.artifacts.refactor_opportunities as refactor_paths
import di_effect_tooling.repo.runtime.artifacts.skill_opportunities as skill_paths
from di_effect_stdlib.config.loaders.formats.json.load import load_json_mapping
from di_effect_stdlib.io.text import read_text_lines
from di_effect_tooling.cli.reporting.output import emit_line
from di_effect_tooling.cli.runtime_support.command import run_local_prepared_command
from di_effect_tooling.cli.runtime_support.config import CONFIG_OPTION
from di_effect_tooling.cli.runtime_support.config import CONFIG_SECTION_OPTION
from di_effect_tooling.cli.runtime_support.config import LOG_JSON_OPTION
from di_effect_tooling.cli.runtime_support.contracts.surface import check_option
from di_effect_tooling.cli.runtime_support.entrypoint import typer
from di_effect_tooling.cli.runtime_support.entrypoint import typer_app_main
from di_effect_tooling.repo.opportunity.refactor import build_refactor_destructive_lane
from di_effect_tooling.repo.opportunity.refactor import build_refactor_graph_index
from di_effect_tooling.repo.opportunity.refactor import build_refactor_opportunity_report
from di_effect_tooling.repo.opportunity.refactor import build_refactor_recommendation_report
from di_effect_tooling.repo.opportunity.refactor import build_refactor_task_projection
from di_effect_tooling.repo.opportunity.refactor import refactor_opportunity_weights
from di_effect_tooling.repo.opportunity.refactor import refactor_sync_policy
from di_effect_tooling.repo.opportunity.refactor import render_refactor_opportunity_markdown
from di_effect_tooling.repo.runtime.arguments.access import namespace_bool
from di_effect_tooling.repo.runtime.arguments.access import namespace_path
from di_effect_tooling.repo.runtime.arguments.access import namespace_str
from di_effect_tooling.repo.runtime.arguments.namespace import RuntimeNamespace
from di_effect_tooling.repo.runtime.artifacts.sync import text_artifact_projection
from di_effect_tooling.repo.runtime.artifacts.writing.json_mapping import write_json_mapping_path
from di_effect_tooling.repo.runtime.paths.root import repo_root
from di_effect_tooling.runtime.shape import mapping_or_empty

# ============================================================================
# Types and Constants
# ============================================================================

_STALE_SKILL_TOKENS = (
    'python -m scripts',
    'agentic-team-' + 'gitlab',
    'YouTrack',
    'youtrack',
    '.config/tooling/agents',
    'tools/youtrack',
)
_DEFAULT_WEIGHTS = {
    'missing_interface': 30,
    'missing_description': 50,
    'stale_token': 40,
    'oversized_skill': 15,
    'missing_reference': 10,
}
_DEFAULT_SYNC_POLICY = {
    'provider': 'control_plane',
    'mode': 'local-artifact-first',
    'task_state': 'planned',
    'max_tasks': 20,
}
_LONG_SKILL_LINE_THRESHOLD = 120
_FRONTMATTER_MIN_LINES = 3

# ============================================================================
# CLI
# ============================================================================

app = typer.Typer(help='Discover and synchronize repository opportunities.', add_completion=False)

SKILLS_ROOT_OPTION = typer.Option('skills', '--skills-root', help='Tracked skills root.')

SKILL_OPPORTUNITIES_OUTPUT_OPTION = typer.Option(
    skill_paths.SKILLS_OPPORTUNITIES_JSON, '--output', help='JSON opportunity report output.'
)

SKILL_OPPORTUNITIES_MARKDOWN_OUTPUT_OPTION = typer.Option(
    skill_paths.SKILLS_OPPORTUNITIES_MARKDOWN,
    '--markdown-output',
    help='Markdown opportunity report output.',
)

SKILL_WEIGHTS_OUTPUT_OPTION = typer.Option(
    skill_paths.SKILLS_OPPORTUNITY_WEIGHTS_JSON, '--output', help='Weights artifact output.'
)

SKILL_SYNC_POLICY_OUTPUT_OPTION = typer.Option(
    skill_paths.SKILLS_OPPORTUNITY_SYNC_POLICY_JSON,
    '--output',
    help='Sync policy artifact output.',
)

SKILL_SYNC_OPPORTUNITIES_OPTION = typer.Option(
    skill_paths.SKILLS_OPPORTUNITIES_JSON,
    '--opportunities',
    help='Input opportunities JSON report.',
)

SKILL_TASKS_OUTPUT_OPTION = typer.Option(
    skill_paths.SKILLS_OPPORTUNITY_TASKS_JSON, '--output', help='Task projection output.'
)

REFACTOR_OPPORTUNITIES_OUTPUT_OPTION = typer.Option(
    refactor_paths.REFACTOR_OPPORTUNITIES_JSON,
    '--output',
    help='JSON refactor opportunity report output.',
)

REFACTOR_OPPORTUNITIES_MARKDOWN_OUTPUT_OPTION = typer.Option(
    refactor_paths.REFACTOR_OPPORTUNITIES_MARKDOWN,
    '--markdown-output',
    help='Markdown refactor opportunity report output.',
)

REFACTOR_RECOMMENDATIONS_OUTPUT_OPTION = typer.Option(
    refactor_paths.REFACTOR_RECOMMENDATIONS_JSON, '--output', help='Refactor recommendation output.'
)

REFACTOR_DESTRUCTIVE_LANE_OUTPUT_OPTION = typer.Option(
    refactor_paths.REFACTOR_DESTRUCTIVE_LANE_JSON,
    '--output',
    help='Destructive refactor lane output.',
)

REFACTOR_GRAPH_INDEX_OUTPUT_OPTION = typer.Option(
    refactor_paths.REFACTOR_GRAPH_INDEX_JSON, '--output', help='Refactor graph index output.'
)

REFACTOR_TASKS_OUTPUT_OPTION = typer.Option(
    refactor_paths.REFACTOR_OPPORTUNITY_TASKS_JSON,
    '--output',
    help='Refactor task projection output.',
)

REFACTOR_WEIGHTS_OUTPUT_OPTION = typer.Option(
    refactor_paths.REFACTOR_OPPORTUNITY_WEIGHTS_JSON,
    '--output',
    help='Refactor opportunity weights output.',
)

REFACTOR_SYNC_POLICY_OUTPUT_OPTION = typer.Option(
    refactor_paths.REFACTOR_OPPORTUNITY_SYNC_POLICY_JSON,
    '--output',
    help='Refactor sync policy output.',
)

REFACTOR_OPPORTUNITIES_INPUT_OPTION = typer.Option(
    refactor_paths.REFACTOR_OPPORTUNITIES_JSON,
    '--opportunities',
    help='Input refactor opportunities JSON report.',
)

SKILL_SYNC_PROVIDER_OPTION = typer.Option(
    'control_plane',
    '--provider',
    help='Target provider label recorded in the local projection.',
)

APPLY_OPTION = typer.Option(False, '--apply', help='Write the task projection.')

CHECK_REPORT_OPTION = check_option(help_text='Verify report without writing.')

CHECK_WEIGHTS_OPTION = check_option(help_text='Verify weights without writing.')

CHECK_SYNC_POLICY_OPTION = check_option(help_text='Verify sync policy without writing.')

CHECK_TASKS_OPTION = check_option(help_text='Verify task projection without writing.')

CHECK_REFACTOR_REPORT_OPTION = check_option(help_text='Verify refactor report without writing.')

CHECK_REFACTOR_ARTIFACT_OPTION = check_option(help_text='Verify refactor artifact without writing.')


@app.command(name='skill-scan')
def _skill_scan(
    ctx: typer.Context,
    skills_root: Path = SKILLS_ROOT_OPTION,
    output: Path = SKILL_OPPORTUNITIES_OUTPUT_OPTION,
    markdown_output: Path = SKILL_OPPORTUNITIES_MARKDOWN_OUTPUT_OPTION,
    check: bool = CHECK_REPORT_OPTION,
    config_path: Optional[str] = CONFIG_OPTION,
    config_section: Optional[str] = CONFIG_SECTION_OPTION,
    log_json: bool = LOG_JSON_OPTION,
) -> int:
    return run_local_prepared_command(locals(), runner=_run_skill_scan)


@app.command(name='skill-tune-weights')
def _skill_tune_weights(
    ctx: typer.Context,
    output: Path = SKILL_WEIGHTS_OUTPUT_OPTION,
    check: bool = CHECK_WEIGHTS_OPTION,
    config_path: Optional[str] = CONFIG_OPTION,
    config_section: Optional[str] = CONFIG_SECTION_OPTION,
    log_json: bool = LOG_JSON_OPTION,
) -> int:
    return run_local_prepared_command(locals(), runner=_run_skill_tune_weights)


@app.command(name='skill-tune-sync-policy')
def _skill_tune_sync_policy(
    ctx: typer.Context,
    output: Path = SKILL_SYNC_POLICY_OUTPUT_OPTION,
    check: bool = CHECK_SYNC_POLICY_OPTION,
    config_path: Optional[str] = CONFIG_OPTION,
    config_section: Optional[str] = CONFIG_SECTION_OPTION,
    log_json: bool = LOG_JSON_OPTION,
) -> int:
    return run_local_prepared_command(locals(), runner=_run_skill_tune_sync_policy)


@app.command(name='skill-sync')
def _skill_sync(
    ctx: typer.Context,
    opportunities: Path = SKILL_SYNC_OPPORTUNITIES_OPTION,
    output: Path = SKILL_TASKS_OUTPUT_OPTION,
    provider: str = SKILL_SYNC_PROVIDER_OPTION,
    apply: bool = APPLY_OPTION,
    check: bool = CHECK_TASKS_OPTION,
    config_path: Optional[str] = CONFIG_OPTION,
    config_section: Optional[str] = CONFIG_SECTION_OPTION,
    log_json: bool = LOG_JSON_OPTION,
) -> int:
    return run_local_prepared_command(locals(), runner=_run_skill_sync)


@app.command(name='refactor-scan')
def _refactor_scan(
    ctx: typer.Context,
    output: Path = REFACTOR_OPPORTUNITIES_OUTPUT_OPTION,
    markdown_output: Path = REFACTOR_OPPORTUNITIES_MARKDOWN_OUTPUT_OPTION,
    check: bool = CHECK_REFACTOR_REPORT_OPTION,
    config_path: Optional[str] = CONFIG_OPTION,
    config_section: Optional[str] = CONFIG_SECTION_OPTION,
    log_json: bool = LOG_JSON_OPTION,
) -> int:
    return run_local_prepared_command(locals(), runner=_run_refactor_scan)


@app.command(name='refactor-sync')
def _refactor_sync(
    ctx: typer.Context,
    opportunities: Path = REFACTOR_OPPORTUNITIES_INPUT_OPTION,
    output: Path = REFACTOR_TASKS_OUTPUT_OPTION,
    provider: str = SKILL_SYNC_PROVIDER_OPTION,
    apply: bool = APPLY_OPTION,
    check: bool = CHECK_REFACTOR_ARTIFACT_OPTION,
    config_path: Optional[str] = CONFIG_OPTION,
    config_section: Optional[str] = CONFIG_SECTION_OPTION,
    log_json: bool = LOG_JSON_OPTION,
) -> int:
    return run_local_prepared_command(locals(), runner=_run_refactor_sync)


@app.command(name='refactor-graph-index')
def _refactor_graph_index(
    ctx: typer.Context,
    opportunities: Path = REFACTOR_OPPORTUNITIES_INPUT_OPTION,
    output: Path = REFACTOR_GRAPH_INDEX_OUTPUT_OPTION,
    check: bool = CHECK_REFACTOR_ARTIFACT_OPTION,
    config_path: Optional[str] = CONFIG_OPTION,
    config_section: Optional[str] = CONFIG_SECTION_OPTION,
    log_json: bool = LOG_JSON_OPTION,
) -> int:
    return run_local_prepared_command(locals(), runner=_run_refactor_graph_index)


@app.command(name='refactor-recommendations')
def _refactor_recommendations(
    ctx: typer.Context,
    opportunities: Path = REFACTOR_OPPORTUNITIES_INPUT_OPTION,
    output: Path = REFACTOR_RECOMMENDATIONS_OUTPUT_OPTION,
    check: bool = CHECK_REFACTOR_ARTIFACT_OPTION,
    config_path: Optional[str] = CONFIG_OPTION,
    config_section: Optional[str] = CONFIG_SECTION_OPTION,
    log_json: bool = LOG_JSON_OPTION,
) -> int:
    return run_local_prepared_command(locals(), runner=_run_refactor_recommendations)


@app.command(name='refactor-destructive-lane')
def _refactor_destructive_lane(
    ctx: typer.Context,
    opportunities: Path = REFACTOR_OPPORTUNITIES_INPUT_OPTION,
    output: Path = REFACTOR_DESTRUCTIVE_LANE_OUTPUT_OPTION,
    check: bool = CHECK_REFACTOR_ARTIFACT_OPTION,
    config_path: Optional[str] = CONFIG_OPTION,
    config_section: Optional[str] = CONFIG_SECTION_OPTION,
    log_json: bool = LOG_JSON_OPTION,
) -> int:
    return run_local_prepared_command(locals(), runner=_run_refactor_destructive_lane)


@app.command(name='refactor-tune-weights')
def _refactor_tune_weights(
    ctx: typer.Context,
    output: Path = REFACTOR_WEIGHTS_OUTPUT_OPTION,
    check: bool = CHECK_REFACTOR_ARTIFACT_OPTION,
    config_path: Optional[str] = CONFIG_OPTION,
    config_section: Optional[str] = CONFIG_SECTION_OPTION,
    log_json: bool = LOG_JSON_OPTION,
) -> int:
    return run_local_prepared_command(locals(), runner=_run_refactor_tune_weights)


@app.command(name='refactor-tune-sync-policy')
def _refactor_tune_sync_policy(
    ctx: typer.Context,
    output: Path = REFACTOR_SYNC_POLICY_OUTPUT_OPTION,
    check: bool = CHECK_REFACTOR_ARTIFACT_OPTION,
    config_path: Optional[str] = CONFIG_OPTION,
    config_section: Optional[str] = CONFIG_SECTION_OPTION,
    log_json: bool = LOG_JSON_OPTION,
) -> int:
    return run_local_prepared_command(locals(), runner=_run_refactor_tune_sync_policy)


@app.command(name='learning-tune')
def _learning_tune(
    ctx: typer.Context,
    config_path: Optional[str] = CONFIG_OPTION,
    config_section: Optional[str] = CONFIG_SECTION_OPTION,
    log_json: bool = LOG_JSON_OPTION,
) -> int:
    return run_local_prepared_command(
        locals(),
        overrides={'name': 'learning-tune'},
        runner=_run_inactive_opportunity_command,
    )


@app.command(name='style-autopilot')
def _style_autopilot(
    ctx: typer.Context,
    config_path: Optional[str] = CONFIG_OPTION,
    config_section: Optional[str] = CONFIG_SECTION_OPTION,
    log_json: bool = LOG_JSON_OPTION,
) -> int:
    return run_local_prepared_command(
        locals(),
        overrides={'name': 'style-autopilot'},
        runner=_run_inactive_opportunity_command,
    )


# ============================================================================
# Public API
# ============================================================================


def build_skill_opportunity_report(*, root: Path, skills_root: Path) -> Dict[str, object]:
    """Build a deterministic skill opportunity report."""
    resolved_root = _resolve_repo_relative(root, skills_root)
    rows = []
    for skill_dir in sorted(path for path in resolved_root.iterdir() if path.is_dir()):
        skill_md = skill_dir / 'SKILL.md'
        if not skill_md.is_file():
            continue
        rows.extend(_skill_opportunities(root=root, skill_dir=skill_dir, skill_md=skill_md))
    return {
        'version': 1,
        'skills_root': _repo_rel(root, resolved_root),
        'opportunity_count': len(rows),
        'opportunities': rows,
    }


def render_skill_opportunity_markdown(payload: Mapping[str, object]) -> str:
    """Render the skill opportunity report as Markdown."""
    rows = payload.get('opportunities')
    opportunity_rows = rows if isinstance(rows, list) else []
    lines = [
        '# Skill Opportunities',
        '',
        f'- Opportunities: {len(opportunity_rows)}',
        '',
        '| Skill | Issue | Severity | Evidence |',
        '| --- | --- | --- | --- |',
    ]
    if not opportunity_rows:
        lines.append('| _none_ | _none_ | 0 | _portfolio clean_ |')
    for row in opportunity_rows:
        if not isinstance(row, MappingABC):
            continue
        row_mapping = mapping_or_empty(row)
        lines.append(
            '| `{}` | {} | {} | {} |'.format(
                _escape_table_cell(row_mapping.get('skill')),
                _escape_table_cell(row_mapping.get('issue')),
                _escape_table_cell(row_mapping.get('severity')),
                _escape_table_cell(row_mapping.get('evidence')),
            )
        )
    return '\n'.join(lines) + '\n'


def build_skill_task_projection(
    *,
    root: Path,
    opportunities_path: Path,
    provider: str,
) -> Dict[str, object]:
    """Build local task rows for skill opportunities."""
    payload = _load_mapping_output(root, opportunities_path)
    rows = payload.get('opportunities')
    opportunities = rows if isinstance(rows, list) else []
    tasks = []
    for row in opportunities:
        if not isinstance(row, MappingABC):
            continue
        row_mapping = mapping_or_empty(row)
        tasks.append(
            {
                'id': 'skill-opportunity:{}'.format(row_mapping.get('id')),
                'title': '{}: {}'.format(
                    row_mapping.get('skill'),
                    row_mapping.get('issue'),
                ),
                'provider': provider,
                'state': _DEFAULT_SYNC_POLICY['task_state'],
                'source_opportunity': row_mapping.get('id'),
                'severity': row_mapping.get('severity'),
                'evidence': row_mapping.get('evidence'),
            }
        )
    return {
        'version': 1,
        'provider': provider,
        'task_count': len(tasks),
        'tasks': tasks,
    }


# ============================================================================
# Private Helpers
# ============================================================================


def _run_skill_scan(args: RuntimeNamespace) -> int:
    root = repo_root()
    output = namespace_path(args, 'output')
    markdown_output = namespace_path(args, 'markdown_output')
    payload = build_skill_opportunity_report(
        root=root,
        skills_root=namespace_path(args, 'skills_root'),
    )
    markdown = render_skill_opportunity_markdown(payload)
    if namespace_bool(args, 'check'):
        return _check_outputs(root, output, payload, markdown_output, markdown)
    _write_mapping_output(root, output, payload)
    _write_text_output(root, markdown_output, markdown)
    emit_line(f'Wrote skill opportunities: {output.as_posix()}')
    return 0


def _run_skill_tune_weights(args: RuntimeNamespace) -> int:
    root = repo_root()
    output = namespace_path(args, 'output')
    payload = {'version': 1, 'weights': dict(_DEFAULT_WEIGHTS)}
    return _write_or_check_mapping(
        root,
        output,
        payload,
        check=namespace_bool(args, 'check'),
        label='skill weights',
    )


def _run_skill_tune_sync_policy(args: RuntimeNamespace) -> int:
    root = repo_root()
    output = namespace_path(args, 'output')
    payload = {'version': 1, 'policy': dict(_DEFAULT_SYNC_POLICY)}
    return _write_or_check_mapping(
        root,
        output,
        payload,
        check=namespace_bool(args, 'check'),
        label='skill sync policy',
    )


def _run_skill_sync(args: RuntimeNamespace) -> int:
    root = repo_root()
    opportunities = namespace_path(args, 'opportunities')
    output = namespace_path(args, 'output')
    payload = build_skill_task_projection(
        root=root,
        opportunities_path=opportunities,
        provider=namespace_str(args, 'provider', 'control_plane'),
    )
    if namespace_bool(args, 'check'):
        return _check_mapping(root, output, payload)
    if not namespace_bool(args, 'apply'):
        _emit_task_projection_summary(payload, preview=True)
        return 0
    _write_mapping_output(root, output, payload)
    _emit_task_projection_summary(payload, preview=False)
    return 0


def _run_refactor_scan(args: RuntimeNamespace) -> int:
    root = repo_root()
    output = namespace_path(args, 'output')
    markdown_output = namespace_path(args, 'markdown_output')
    payload = build_refactor_opportunity_report(root)
    markdown = render_refactor_opportunity_markdown(payload)
    if namespace_bool(args, 'check'):
        return _check_outputs(root, output, payload, markdown_output, markdown)
    _write_mapping_output(root, output, payload)
    _write_text_output(root, markdown_output, markdown)
    emit_line(
        'Wrote refactor opportunities: {} ({} opportunity rows)'.format(
            output.as_posix(),
            payload.get('opportunity_count', 0),
        )
    )
    return 0


def _run_refactor_recommendations(args: RuntimeNamespace) -> int:
    root = repo_root()
    opportunities = _refactor_opportunities(root, namespace_path(args, 'opportunities'))
    output = namespace_path(args, 'output')
    payload = build_refactor_recommendation_report(opportunities)
    return _write_or_check_mapping(
        root,
        output,
        payload,
        check=namespace_bool(args, 'check'),
        label='refactor recommendations',
    )


def _run_refactor_destructive_lane(args: RuntimeNamespace) -> int:
    root = repo_root()
    opportunities = _refactor_opportunities(root, namespace_path(args, 'opportunities'))
    output = namespace_path(args, 'output')
    payload = build_refactor_destructive_lane(opportunities)
    return _write_or_check_mapping(
        root,
        output,
        payload,
        check=namespace_bool(args, 'check'),
        label='refactor destructive lane',
    )


def _run_refactor_graph_index(args: RuntimeNamespace) -> int:
    root = repo_root()
    opportunities = _refactor_opportunities(root, namespace_path(args, 'opportunities'))
    output = namespace_path(args, 'output')
    payload = build_refactor_graph_index(opportunities)
    return _write_or_check_mapping(
        root,
        output,
        payload,
        check=namespace_bool(args, 'check'),
        label='refactor graph index',
    )


def _run_refactor_sync(args: RuntimeNamespace) -> int:
    root = repo_root()
    opportunities = _refactor_opportunities(root, namespace_path(args, 'opportunities'))
    output = namespace_path(args, 'output')
    payload = build_refactor_task_projection(
        opportunities,
        provider=namespace_str(args, 'provider', 'control_plane'),
    )
    if namespace_bool(args, 'check'):
        return _check_mapping(root, output, payload)
    if not namespace_bool(args, 'apply'):
        _emit_task_projection_summary(payload, preview=True, label='refactor')
        return 0
    _write_mapping_output(root, output, payload)
    _emit_task_projection_summary(payload, preview=False, label='refactor')
    return 0


def _run_refactor_tune_weights(args: RuntimeNamespace) -> int:
    root = repo_root()
    output = namespace_path(args, 'output')
    return _write_or_check_mapping(
        root,
        output,
        refactor_opportunity_weights(),
        check=namespace_bool(args, 'check'),
        label='refactor weights',
    )


def _run_refactor_tune_sync_policy(args: RuntimeNamespace) -> int:
    root = repo_root()
    output = namespace_path(args, 'output')
    return _write_or_check_mapping(
        root,
        output,
        refactor_sync_policy(),
        check=namespace_bool(args, 'check'),
        label='refactor sync policy',
    )


def _skill_opportunities(*, root: Path, skill_dir: Path, skill_md: Path) -> List[Dict[str, object]]:
    text, lines = read_text_lines(skill_md, encoding='utf-8')
    metadata = _parse_frontmatter(lines)
    skill_name = str(metadata.get('name') or skill_dir.name)
    rows = []
    if not str(metadata.get('description') or '').strip():
        rows.append(_row(skill_name, 'missing_description', 50, 'SKILL.md frontmatter'))
    if not (skill_dir / 'agents' / 'interface.yaml').is_file():
        rows.append(_row(skill_name, 'missing_interface', 30, 'agents/interface.yaml'))
    references = tuple((skill_dir / 'references').glob('*.md'))
    if len(lines) > _LONG_SKILL_LINE_THRESHOLD and not references:
        rows.append(_row(skill_name, 'missing_reference', 10, 'long SKILL.md without reference'))
    for token in _STALE_SKILL_TOKENS:
        if token in text:
            rows.append(_row(skill_name, 'stale_token', 40, token))
    for row in rows:
        row['path'] = _repo_rel(root, skill_md)
    return rows


def _row(skill: str, issue: str, severity: int, evidence: str) -> Dict[str, object]:
    return {
        'id': f'{skill}:{issue}'.replace(' ', '-'),
        'skill': skill,
        'issue': issue,
        'severity': severity,
        'evidence': evidence,
    }


def _parse_frontmatter(lines: Sequence[str]) -> Dict[str, object]:
    if len(lines) < _FRONTMATTER_MIN_LINES or lines[0].strip() != '---':
        return {}
    for index, line in enumerate(lines[1:], start=1):
        if line.strip() != '---':
            continue
        payload = _yaml_safe_load('\n'.join(lines[1:index])) or {}
        return mapping_or_empty(payload) if isinstance(payload, MappingABC) else {}
    return {}


def _resolve_repo_relative(root: Path, path: Path) -> Path:
    candidate = path if path.is_absolute() else root / path
    resolved = candidate.resolve()
    try:
        resolved.relative_to(root.resolve())
    except ValueError as exc:
        message = f'Path must stay inside the repository: {path}'
        raise ValueError(message) from exc
    return resolved


def _repo_rel(root: Path, path: Path) -> str:
    return path.resolve().relative_to(root.resolve()).as_posix()


def _write_or_check_mapping(
    root: Path,
    output: Path,
    payload: Mapping[str, object],
    *,
    check: bool,
    label: str,
) -> int:
    if check:
        return _check_mapping(root, output, payload)
    _write_mapping_output(root, output, payload)
    emit_line(f'Wrote {label}: {output.as_posix()}')
    return 0


def _check_outputs(
    root: Path,
    output: Path,
    payload: Mapping[str, object],
    markdown_output: Path,
    markdown: str,
) -> int:
    json_status = _check_mapping(root, output, payload)
    markdown_path = _resolve_repo_relative(root, markdown_output)
    projection = text_artifact_projection(root, markdown_path, markdown)
    if projection.is_mismatched():
        emit_line(f'Skill opportunity Markdown drift: {markdown_output.as_posix()}')
        return 1
    return json_status


def _check_mapping(root: Path, output: Path, payload: Mapping[str, object]) -> int:
    path = _resolve_repo_relative(root, output)
    if not path.is_file():
        emit_line(f'Missing artifact: {output.as_posix()}')
        return 1
    try:
        current = load_json_mapping(path)
    except (OSError, ValueError) as exc:
        emit_line(f'Invalid artifact {output.as_posix()}: {exc}')
        return 1
    if dict(current) != dict(payload):
        emit_line(f'Artifact drift: {output.as_posix()}')
        return 1
    emit_line(f'Artifact up to date: {output.as_posix()}')
    return 0


def _write_mapping_output(root: Path, output: Path, payload: Mapping[str, object]) -> None:
    write_json_mapping_path(
        _resolve_repo_relative(root, output),
        payload,
        ensure_parent=True,
        indent=2,
        sort_keys=True,
    )


def _write_text_output(root: Path, output: Path, text: str) -> None:
    text_artifact_projection(root, _resolve_repo_relative(root, output), text).write()


def _load_mapping_output(root: Path, path: Path) -> Mapping[str, object]:
    resolved = _resolve_repo_relative(root, path)
    if not resolved.is_file():
        return {}
    try:
        return load_json_mapping(resolved)
    except (OSError, ValueError):
        return {}


def _refactor_opportunities(root: Path, path: Path) -> Mapping[str, object]:
    payload = _load_mapping_output(root, path)
    if payload:
        return payload
    return build_refactor_opportunity_report(root)


def _emit_task_projection_summary(
    payload: Mapping[str, object],
    *,
    preview: bool,
    label: str = 'skill',
) -> None:
    mode = 'Previewed' if preview else 'Wrote'
    emit_line('{} {} opportunity tasks: {}'.format(mode, label, payload.get('task_count', 0)))


def _inactive_opportunity_command(name: str) -> int:
    emit_line(f'{name} is not active in the current opportunity catalog.')
    return 0


def _run_inactive_opportunity_command(args: object) -> int:
    return _inactive_opportunity_command(str(getattr(args, 'name', 'opportunity')))


def _yaml_safe_load(text: str) -> object:
    yaml_module = cast(Any, importlib.import_module('yaml'))
    return cast(object, yaml_module.safe_load(text))


def _escape_table_cell(value: object) -> str:
    return str(value or '').replace('|', '\\|')


# ============================================================================
# Main
# ============================================================================

main = typer_app_main(app)
