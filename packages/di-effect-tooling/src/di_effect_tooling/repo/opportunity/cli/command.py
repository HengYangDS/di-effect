"""Opportunity command-plane CLI.

Responsibility: expose local opportunity discovery, tuning, and sync workflows.
Usage: invoked through ``di-effect repo opportunity ...`` command-plane bindings.
Boundary: local artifact production only; provider mutation stays in work-tracking adapters.
"""

# ============================================================================
# Imports
# ============================================================================

from collections.abc import Callable
from collections.abc import Mapping
from collections.abc import Mapping as MappingABC
from pathlib import Path

import di_effect_tooling.repo.opportunity._skill_convergence as _skill_convergence
import di_effect_tooling.repo.opportunity.evidence.storage as skill_storage
import di_effect_tooling.repo.opportunity.skill_coverage_matrix as skill_cov
import di_effect_tooling.repo.opportunity.skill_projection_freshness as skill_projection
import di_effect_tooling.repo.runtime.artifacts.refactor_opportunities as refactor_paths
import di_effect_tooling.repo.runtime.artifacts.skill_opportunities as skill_paths
from di_effect_stdlib.config.loaders.formats.json.load import load_json_mapping
from di_effect_tooling.cli.reporting.output import emit_line
from di_effect_tooling.cli.runtime.command import run_local_prepared_command
from di_effect_tooling.cli.runtime.config import CONFIG_OPTION
from di_effect_tooling.cli.runtime.config import CONFIG_SECTION_OPTION
from di_effect_tooling.cli.runtime.config import LOG_JSON_OPTION
from di_effect_tooling.cli.runtime.contracts.options import false_option
from di_effect_tooling.cli.runtime.contracts.options import true_option
from di_effect_tooling.cli.runtime.contracts.surface import check_option
from di_effect_tooling.cli.runtime.entrypoint import typer
from di_effect_tooling.cli.runtime.entrypoint import typer_app_main
from di_effect_tooling.repo.opportunity.collaboration_hardening import run_collaboration_hardening
from di_effect_tooling.repo.opportunity.refactor import build_refactor_destructive_lane
from di_effect_tooling.repo.opportunity.refactor import build_refactor_graph_index
from di_effect_tooling.repo.opportunity.refactor import build_refactor_opportunity_report
from di_effect_tooling.repo.opportunity.refactor import build_refactor_recommendation_report
from di_effect_tooling.repo.opportunity.refactor import build_refactor_task_projection
from di_effect_tooling.repo.opportunity.refactor import refactor_opportunity_weights
from di_effect_tooling.repo.opportunity.refactor import refactor_sync_policy
from di_effect_tooling.repo.opportunity.refactor import render_refactor_opportunity_markdown
from di_effect_tooling.repo.opportunity.skill_evidence import collect_skill_evidence_opportunities
from di_effect_tooling.repo.opportunity.skill_proof.report import build_skill_proof_report
from di_effect_tooling.repo.opportunity.skill_proof.report import render_skill_proof_markdown
from di_effect_tooling.repo.opportunity.skill_proof.sync import build_skill_proof_task_projection
from di_effect_tooling.repo.opportunity.skill_scan import collect_skill_opportunities
from di_effect_tooling.repo.opportunity.skill_task_projection import build_skill_task_projection
from di_effect_tooling.repo.runtime.arguments.access import namespace_bool
from di_effect_tooling.repo.runtime.arguments.access import namespace_path
from di_effect_tooling.repo.runtime.arguments.access import namespace_str
from di_effect_tooling.repo.runtime.arguments.namespace import RuntimeNamespace
from di_effect_tooling.repo.runtime.artifacts.sync import ArtifactCheckReport
from di_effect_tooling.repo.runtime.artifacts.sync import ArtifactProjection
from di_effect_tooling.repo.runtime.artifacts.sync import check_artifact_projections
from di_effect_tooling.repo.runtime.artifacts.sync import json_document_artifact_projection
from di_effect_tooling.repo.runtime.artifacts.sync import run_artifact_sync
from di_effect_tooling.repo.runtime.artifacts.sync import text_artifact_projection
from di_effect_tooling.repo.runtime.artifacts.writing.publication import write_history_snapshot
from di_effect_tooling.repo.runtime.paths.root import repo_root
from di_effect_tooling.repo.runtime.skill_activation.model.contracts import POLICY_PATH
from di_effect_tooling.repo.runtime.skill_activation.model.contracts import collect_contract_report
from di_effect_tooling.runtime.shape import int_value
from di_effect_tooling.runtime.shape import mapping_or_empty

# ============================================================================
# Types and Constants
# ============================================================================

_DEFAULT_WEIGHTS = {
    'missing_interface': 30,
    'missing_description': 50,
    'missing_name': 50,
    'frontmatter_name_mismatch': 45,
    'missing_trigger_guidance': 35,
    'missing_references_section': 35,
    'missing_inline_reference_marker': 25,
    'missing_reference_link': 25,
    'nested_reference': 25,
    'reference_missing_contents': 20,
    'interface_prompt_mismatch': 35,
    'interface_foreign_skill_token': 35,
    'missing_interface_meta': 25,
    'interface_meta_schema_mismatch': 25,
    'external_skill_without_trust_boundary': 35,
    'legacy_skill_eval_yaml': 35,
    'missing_skill_proof_suite': 30,
    'proof_version_mismatch': 25,
    'proof_missing_cases': 30,
    'proof_missing_required_case_kind': 30,
    'proof_case_invalid': 25,
    'proof_case_missing_id': 20,
    'proof_case_missing_prompt': 25,
    'proof_case_kind_invalid': 25,
    'proof_case_missing_expected_skill': 30,
    'proof_case_missing_forbidden_skill': 30,
    'proof_case_missing_expectation': 25,
    'proof_case_missing_validation': 25,
    'proof_case_missing_primary_skill': 25,
    'proof_case_missing_supporting_skill': 25,
    'unmapped_skill_invocation': 45,
    'uncovered_path_evidence': 30,
    'meta_skill_evidence': 50,
    'subject_contract': 40,
    'overlap_contract': 35,
    'retired_skill_name_residue': 45,
    skill_projection.STALE_SKILL_PROOF_PROJECTION_ISSUE: 35,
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
_ARTIFACT_CHECK_REPORT = ArtifactCheckReport(
    failure_message='Artifact drift: {label}',
    match_message='Artifact up to date: {label}',
)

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

SKILL_PROOF_OUTPUT_OPTION = typer.Option(
    skill_paths.SKILLS_PROOF_REPORT_JSON, '--output', help='JSON skill proof report output.'
)

SKILL_PROOF_MARKDOWN_OUTPUT_OPTION = typer.Option(
    skill_paths.SKILLS_PROOF_REPORT_MARKDOWN,
    '--markdown-output',
    help='Markdown skill proof report output.',
)

SKILL_PROOF_SYNC_REPORT_OPTION = typer.Option(
    skill_paths.SKILLS_PROOF_REPORT_JSON,
    '--proof-report',
    help='Input skill proof JSON report.',
)

SKILL_PROOF_TASKS_OUTPUT_OPTION = typer.Option(
    skill_paths.SKILLS_PROOF_TASKS_JSON,
    '--output',
    help='Behavior proof coverage task projection output.',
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

APPLY_OPTION = false_option('--apply', help='Write the task projection.')

CHECK_REPORT_OPTION = check_option(help_text='Verify report without writing.')

CHECK_WEIGHTS_OPTION = check_option(help_text='Verify weights without writing.')

CHECK_SYNC_POLICY_OPTION = check_option(help_text='Verify sync policy without writing.')

CHECK_TASKS_OPTION = check_option(help_text='Verify task projection without writing.')

CHECK_REFACTOR_REPORT_OPTION = check_option(help_text='Verify refactor report without writing.')

CHECK_REFACTOR_ARTIFACT_OPTION = check_option(help_text='Verify refactor artifact without writing.')

FAIL_ON_FINDINGS_OPTION = false_option(
    '--fail-on-findings',
    help='Exit non-zero when failing skill proof findings remain.',
)


@app.command(name='collaboration-hardening')
def _collaboration_hardening(
    ctx: typer.Context,
    *,
    apply: bool = false_option('--apply', help='Apply safe collaboration hardening fixes.'),
    refresh_cli_metadata: bool = true_option(
        '--refresh-cli-metadata/--no-refresh-cli-metadata',
        help='Retain compatibility with the historical hardening command surface.',
    ),
    fail_on_open: bool = false_option(
        '--fail-on-open',
        help='Exit non-zero when open hardening findings remain.',
    ),
    config_path: str | None = CONFIG_OPTION,
    config_section: str | None = CONFIG_SECTION_OPTION,
    log_json: bool = LOG_JSON_OPTION,
) -> int:
    return run_local_prepared_command(locals(), runner=run_collaboration_hardening)


@app.command(name='skill-scan')
def _skill_scan(
    ctx: typer.Context,
    skills_root: Path = SKILLS_ROOT_OPTION,
    output: Path = SKILL_OPPORTUNITIES_OUTPUT_OPTION,
    markdown_output: Path = SKILL_OPPORTUNITIES_MARKDOWN_OUTPUT_OPTION,
    check: bool = CHECK_REPORT_OPTION,
    config_path: str | None = CONFIG_OPTION,
    config_section: str | None = CONFIG_SECTION_OPTION,
    log_json: bool = LOG_JSON_OPTION,
) -> int:
    return run_local_prepared_command(locals(), runner=_run_skill_scan)


@app.command(name='skill-proof')
def _skill_proof(
    ctx: typer.Context,
    skills_root: Path = SKILLS_ROOT_OPTION,
    output: Path = SKILL_PROOF_OUTPUT_OPTION,
    markdown_output: Path = SKILL_PROOF_MARKDOWN_OUTPUT_OPTION,
    *,
    check: bool = CHECK_REPORT_OPTION,
    fail_on_findings: bool = FAIL_ON_FINDINGS_OPTION,
    config_path: str | None = CONFIG_OPTION,
    config_section: str | None = CONFIG_SECTION_OPTION,
    log_json: bool = LOG_JSON_OPTION,
) -> int:
    return run_local_prepared_command(locals(), runner=_run_skill_proof)


@app.command(name='skill-proof-sync')
def _skill_proof_sync(
    ctx: typer.Context,
    proof_report: Path = SKILL_PROOF_SYNC_REPORT_OPTION,
    output: Path = SKILL_PROOF_TASKS_OUTPUT_OPTION,
    provider: str = SKILL_SYNC_PROVIDER_OPTION,
    *,
    apply: bool = APPLY_OPTION,
    check: bool = CHECK_TASKS_OPTION,
    config_path: str | None = CONFIG_OPTION,
    config_section: str | None = CONFIG_SECTION_OPTION,
    log_json: bool = LOG_JSON_OPTION,
) -> int:
    return run_local_prepared_command(locals(), runner=_run_skill_proof_sync)


@app.command(name='skill-tune-weights')
def _skill_tune_weights(
    ctx: typer.Context,
    output: Path = SKILL_WEIGHTS_OUTPUT_OPTION,
    check: bool = CHECK_WEIGHTS_OPTION,
    config_path: str | None = CONFIG_OPTION,
    config_section: str | None = CONFIG_SECTION_OPTION,
    log_json: bool = LOG_JSON_OPTION,
) -> int:
    return run_local_prepared_command(locals(), runner=_run_skill_tune_weights)


@app.command(name='skill-tune-sync-policy')
def _skill_tune_sync_policy(
    ctx: typer.Context,
    output: Path = SKILL_SYNC_POLICY_OUTPUT_OPTION,
    check: bool = CHECK_SYNC_POLICY_OPTION,
    config_path: str | None = CONFIG_OPTION,
    config_section: str | None = CONFIG_SECTION_OPTION,
    log_json: bool = LOG_JSON_OPTION,
) -> int:
    return run_local_prepared_command(locals(), runner=_run_skill_tune_sync_policy)


@app.command(name='skill-sync')
def _skill_sync(
    ctx: typer.Context,
    opportunities: Path = SKILL_SYNC_OPPORTUNITIES_OPTION,
    output: Path = SKILL_TASKS_OUTPUT_OPTION,
    provider: str = SKILL_SYNC_PROVIDER_OPTION,
    *,
    apply: bool = APPLY_OPTION,
    check: bool = CHECK_TASKS_OPTION,
    config_path: str | None = CONFIG_OPTION,
    config_section: str | None = CONFIG_SECTION_OPTION,
    log_json: bool = LOG_JSON_OPTION,
) -> int:
    return run_local_prepared_command(locals(), runner=_run_skill_sync)


@app.command(name='refactor-scan')
def _refactor_scan(
    ctx: typer.Context,
    output: Path = REFACTOR_OPPORTUNITIES_OUTPUT_OPTION,
    markdown_output: Path = REFACTOR_OPPORTUNITIES_MARKDOWN_OUTPUT_OPTION,
    check: bool = CHECK_REFACTOR_REPORT_OPTION,
    config_path: str | None = CONFIG_OPTION,
    config_section: str | None = CONFIG_SECTION_OPTION,
    log_json: bool = LOG_JSON_OPTION,
) -> int:
    return run_local_prepared_command(locals(), runner=_run_refactor_scan)


@app.command(name='refactor-sync')
def _refactor_sync(
    ctx: typer.Context,
    opportunities: Path = REFACTOR_OPPORTUNITIES_INPUT_OPTION,
    output: Path = REFACTOR_TASKS_OUTPUT_OPTION,
    provider: str = SKILL_SYNC_PROVIDER_OPTION,
    *,
    apply: bool = APPLY_OPTION,
    check: bool = CHECK_REFACTOR_ARTIFACT_OPTION,
    config_path: str | None = CONFIG_OPTION,
    config_section: str | None = CONFIG_SECTION_OPTION,
    log_json: bool = LOG_JSON_OPTION,
) -> int:
    return run_local_prepared_command(locals(), runner=_run_refactor_sync)


@app.command(name='refactor-graph-index')
def _refactor_graph_index(
    ctx: typer.Context,
    opportunities: Path = REFACTOR_OPPORTUNITIES_INPUT_OPTION,
    output: Path = REFACTOR_GRAPH_INDEX_OUTPUT_OPTION,
    check: bool = CHECK_REFACTOR_ARTIFACT_OPTION,
    config_path: str | None = CONFIG_OPTION,
    config_section: str | None = CONFIG_SECTION_OPTION,
    log_json: bool = LOG_JSON_OPTION,
) -> int:
    return run_local_prepared_command(locals(), runner=_run_refactor_graph_index)


@app.command(name='refactor-recommendations')
def _refactor_recommendations(
    ctx: typer.Context,
    opportunities: Path = REFACTOR_OPPORTUNITIES_INPUT_OPTION,
    output: Path = REFACTOR_RECOMMENDATIONS_OUTPUT_OPTION,
    check: bool = CHECK_REFACTOR_ARTIFACT_OPTION,
    config_path: str | None = CONFIG_OPTION,
    config_section: str | None = CONFIG_SECTION_OPTION,
    log_json: bool = LOG_JSON_OPTION,
) -> int:
    return run_local_prepared_command(locals(), runner=_run_refactor_recommendations)


@app.command(name='refactor-destructive-lane')
def _refactor_destructive_lane(
    ctx: typer.Context,
    opportunities: Path = REFACTOR_OPPORTUNITIES_INPUT_OPTION,
    output: Path = REFACTOR_DESTRUCTIVE_LANE_OUTPUT_OPTION,
    check: bool = CHECK_REFACTOR_ARTIFACT_OPTION,
    config_path: str | None = CONFIG_OPTION,
    config_section: str | None = CONFIG_SECTION_OPTION,
    log_json: bool = LOG_JSON_OPTION,
) -> int:
    return run_local_prepared_command(locals(), runner=_run_refactor_destructive_lane)


@app.command(name='refactor-tune-weights')
def _refactor_tune_weights(
    ctx: typer.Context,
    output: Path = REFACTOR_WEIGHTS_OUTPUT_OPTION,
    *,
    check: bool = CHECK_REFACTOR_ARTIFACT_OPTION,
    config_path: str | None = CONFIG_OPTION,
    config_section: str | None = CONFIG_SECTION_OPTION,
    log_json: bool = LOG_JSON_OPTION,
) -> int:
    return run_local_prepared_command(locals(), runner=_run_refactor_tune_weights)


@app.command(name='refactor-tune-sync-policy')
def _refactor_tune_sync_policy(
    ctx: typer.Context,
    output: Path = REFACTOR_SYNC_POLICY_OUTPUT_OPTION,
    *,
    check: bool = CHECK_REFACTOR_ARTIFACT_OPTION,
    config_path: str | None = CONFIG_OPTION,
    config_section: str | None = CONFIG_SECTION_OPTION,
    log_json: bool = LOG_JSON_OPTION,
) -> int:
    return run_local_prepared_command(locals(), runner=_run_refactor_tune_sync_policy)


@app.command(name='learning-tune')
def _learning_tune(
    ctx: typer.Context,
    config_path: str | None = CONFIG_OPTION,
    config_section: str | None = CONFIG_SECTION_OPTION,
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
    config_path: str | None = CONFIG_OPTION,
    config_section: str | None = CONFIG_SECTION_OPTION,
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


def build_skill_opportunity_report(*, root: Path, skills_root: Path) -> dict[str, object]:
    """Build a deterministic skill opportunity report."""
    resolved_root = _resolve_repo_relative(root, skills_root)
    evidence_storage = skill_storage.build_skill_evidence_storage_audit(root)
    coverage_matrix = skill_cov.build_skill_coverage_matrix(root=root, skills_root=skills_root)
    proof_report = build_skill_proof_report(root=root, skills_root=skills_root)
    rows = []
    for skill_dir in sorted(path for path in resolved_root.iterdir() if path.is_dir()):
        skill_md = skill_dir / 'SKILL.md'
        if not skill_md.is_file():
            continue
        rows.extend(collect_skill_opportunities(root=root, skill_dir=skill_dir, skill_md=skill_md))
    rows.extend(_activation_contract_opportunities(root))
    rows.extend(
        skill_projection.collect_skill_projection_freshness_opportunities(
            root=root,
            skills_root=skills_root,
            severity=_DEFAULT_WEIGHTS[skill_projection.STALE_SKILL_PROOF_PROJECTION_ISSUE],
            proof_report=proof_report,
        )
    )
    rows.extend(collect_skill_evidence_opportunities(root=root, skills_root=skills_root))
    rows.extend(skill_storage.collect_skill_evidence_storage_opportunities(evidence_storage))
    return {
        'version': 1,
        'skills_root': _repo_rel(root, resolved_root),
        'coverage_matrix': coverage_matrix,
        'evidence_storage': evidence_storage,
        'skill_system_convergence': _skill_convergence.build_skill_system_convergence(
            opportunities=rows,
            coverage_matrix=coverage_matrix,
            evidence_storage=evidence_storage,
            proof_report=proof_report,
        ),
        'opportunity_count': len(rows),
        'opportunities': rows,
    }


def _activation_contract_opportunities(root: Path) -> list[dict[str, object]]:
    if not (root / POLICY_PATH).is_file():
        return []
    report = collect_contract_report(root, enforce_repo_closure=False)
    rows: list[dict[str, object]] = []
    for index, entry in enumerate(report.issues, start=1):
        if not str(entry.code).startswith('skill_activation_contract.'):
            continue
        rows.append(
            {
                'id': f'activation-contract:{entry.key}:{index}',
                'skill': 'activation-contract',
                'issue': entry.key,
                'severity': _DEFAULT_WEIGHTS.get(str(entry.key), 35),
                'evidence': entry.message,
                'path': POLICY_PATH.as_posix(),
                'category': 'portfolio_contract',
            }
        )
    return rows


def render_skill_opportunity_markdown(payload: Mapping[str, object]) -> str:
    """Render the skill opportunity report as Markdown."""
    rows = payload.get('opportunities')
    opportunity_rows = rows if isinstance(rows, list) else []
    coverage_matrix = mapping_or_empty(payload.get('coverage_matrix'))
    coverage_summary = mapping_or_empty(coverage_matrix.get('summary'))
    lines = [
        '# Skill Opportunities',
        '',
        f'- Opportunities: {len(opportunity_rows)}',
        f'- Skill coverage rows: {coverage_summary.get("skill_count", 0)}',
        f'- Primary subjects: {coverage_summary.get("primary_subject_count", 0)}',
        f'- Required scope rows: {coverage_summary.get("required_scope_count", 0)}',
        f'- Uncovered required scope rows: {coverage_summary.get("uncovered_required_scope_count", 0)}',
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
    lines.extend(
        _skill_convergence.render_skill_system_convergence_markdown_lines(
            payload.get('skill_system_convergence')
        )
    )
    lines.extend(
        skill_storage.render_skill_evidence_storage_markdown_lines(payload.get('evidence_storage'))
    )
    lines.extend(skill_cov.render_skill_coverage_matrix_markdown_lines(coverage_matrix))
    return '\n'.join(lines) + '\n'


# ============================================================================
# Private Helpers
# ============================================================================


def _run_skill_scan(args: RuntimeNamespace) -> int:
    root = repo_root()
    output = namespace_path(args, 'output')
    markdown_output = namespace_path(args, 'markdown_output')
    output_path = _resolve_repo_relative(root, output)
    payload = build_skill_opportunity_report(
        root=root,
        skills_root=namespace_path(args, 'skills_root'),
    )
    markdown = render_skill_opportunity_markdown(payload)
    return _write_or_check_outputs(
        root,
        output_path,
        payload,
        markdown_output,
        markdown,
        check=namespace_bool(args, 'check'),
        write_message=f'Wrote skill opportunities: {output.as_posix()}',
        after_write=lambda: write_history_snapshot(
            output_path,
            dict(payload),
            stem='opportunities',
            max_snapshots=skill_paths.SKILLS_HISTORY_MAX_SNAPSHOTS,
        ),
    )


def _run_skill_proof(args: RuntimeNamespace) -> int:
    root = repo_root()
    output = namespace_path(args, 'output')
    markdown_output = namespace_path(args, 'markdown_output')
    payload = build_skill_proof_report(
        root=root,
        skills_root=namespace_path(args, 'skills_root'),
    )
    markdown = render_skill_proof_markdown(payload)
    exit_code = _write_or_check_outputs(
        root,
        _resolve_repo_relative(root, output),
        payload,
        markdown_output,
        markdown,
        check=namespace_bool(args, 'check'),
        write_message=f'Wrote skill proof report: {output.as_posix()}',
    )
    if exit_code != 0:
        return exit_code
    summary = mapping_or_empty(payload.get('summary'))
    failing_findings = int_value(summary.get('failing_finding_count'), default=0)
    if namespace_bool(args, 'fail_on_findings') and failing_findings > 0:
        emit_line(f'Behavior proof findings failed: {failing_findings}')
        return 1
    return 0


def _run_skill_proof_sync(args: RuntimeNamespace) -> int:
    root = repo_root()
    proof_report = _load_mapping_output(root, namespace_path(args, 'proof_report'))
    output = namespace_path(args, 'output')
    payload = build_skill_proof_task_projection(
        proof_report,
        provider=namespace_str(args, 'provider', 'control_plane'),
    )
    if namespace_bool(args, 'check'):
        return _check_mapping_output(root, output, payload)
    if not namespace_bool(args, 'apply'):
        _emit_task_projection_summary(payload, preview=True, label='skill proof coverage')
        return 0
    _mapping_projection(root, output, payload).write()
    _emit_task_projection_summary(payload, preview=False, label='skill proof coverage')
    return 0


def _run_skill_tune_weights(args: RuntimeNamespace) -> int:
    return _run_static_mapping(
        args, {'version': 1, 'weights': dict(_DEFAULT_WEIGHTS)}, 'skill weights'
    )


def _run_skill_tune_sync_policy(args: RuntimeNamespace) -> int:
    return _run_static_mapping(
        args,
        {'version': 1, 'policy': dict(_DEFAULT_SYNC_POLICY)},
        'skill sync policy',
    )


def _run_skill_sync(args: RuntimeNamespace) -> int:
    root = repo_root()
    opportunities = namespace_path(args, 'opportunities')
    output = namespace_path(args, 'output')
    opportunity_payload = _load_mapping_output(root, opportunities)
    payload = build_skill_task_projection(
        opportunity_payload,
        provider=namespace_str(args, 'provider', 'control_plane'),
    )
    if namespace_bool(args, 'check'):
        return _check_mapping_output(root, output, payload)
    if not namespace_bool(args, 'apply'):
        _emit_task_projection_summary(payload, preview=True)
        return 0
    _mapping_projection(root, output, payload).write()
    _emit_task_projection_summary(payload, preview=False)
    return 0


def _run_refactor_scan(args: RuntimeNamespace) -> int:
    root = repo_root()
    output = namespace_path(args, 'output')
    markdown_output = namespace_path(args, 'markdown_output')
    payload = build_refactor_opportunity_report(root)
    markdown = render_refactor_opportunity_markdown(payload)
    return _write_or_check_outputs(
        root,
        output,
        payload,
        markdown_output,
        markdown,
        check=namespace_bool(args, 'check'),
        write_message='Wrote refactor opportunities: {} ({} opportunity rows)'.format(
            output.as_posix(), payload.get('opportunity_count', 0)
        ),
    )


def _run_refactor_recommendations(args: RuntimeNamespace) -> int:
    return _run_refactor_artifact(
        args,
        build_refactor_recommendation_report,
        'refactor recommendations',
    )


def _run_refactor_destructive_lane(args: RuntimeNamespace) -> int:
    return _run_refactor_artifact(
        args,
        build_refactor_destructive_lane,
        'refactor destructive lane',
    )


def _run_refactor_graph_index(args: RuntimeNamespace) -> int:
    return _run_refactor_artifact(args, build_refactor_graph_index, 'refactor graph index')


def _run_refactor_sync(args: RuntimeNamespace) -> int:
    root = repo_root()
    opportunities = _refactor_opportunities(root, namespace_path(args, 'opportunities'))
    output = namespace_path(args, 'output')
    payload = build_refactor_task_projection(
        opportunities,
        provider=namespace_str(args, 'provider', 'control_plane'),
    )
    if namespace_bool(args, 'check'):
        return _check_mapping_output(root, output, payload)
    if not namespace_bool(args, 'apply'):
        _emit_task_projection_summary(payload, preview=True, label='refactor')
        return 0
    _mapping_projection(root, output, payload).write()
    _emit_task_projection_summary(payload, preview=False, label='refactor')
    return 0


def _run_refactor_tune_weights(args: RuntimeNamespace) -> int:
    return _run_static_mapping(args, refactor_opportunity_weights(), 'refactor weights')


def _run_refactor_tune_sync_policy(args: RuntimeNamespace) -> int:
    return _run_static_mapping(args, refactor_sync_policy(), 'refactor sync policy')


def _run_static_mapping(
    args: RuntimeNamespace,
    payload: Mapping[str, object],
    label: str,
) -> int:
    root = repo_root()
    return _write_or_check_mapping(
        root,
        namespace_path(args, 'output'),
        payload,
        check=namespace_bool(args, 'check'),
        label=label,
    )


def _run_refactor_artifact(
    args: RuntimeNamespace,
    builder: Callable[[Mapping[str, object]], Mapping[str, object]],
    label: str,
) -> int:
    root = repo_root()
    opportunities = _refactor_opportunities(root, namespace_path(args, 'opportunities'))
    return _write_or_check_mapping(
        root,
        namespace_path(args, 'output'),
        builder(opportunities),
        check=namespace_bool(args, 'check'),
        label=label,
    )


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
    return run_artifact_sync(
        [_mapping_projection(root, output, payload)],
        check=check,
        report=_ARTIFACT_CHECK_REPORT,
        write_message=f'Wrote {label}: {{label}}',
    )


def _write_or_check_outputs(
    root: Path,
    output: Path,
    payload: Mapping[str, object],
    markdown_output: Path,
    markdown: str,
    *,
    check: bool,
    write_message: str,
    after_write: Callable[[], object] | None = None,
) -> int:
    return run_artifact_sync(
        (
            _mapping_projection(root, output, payload),
            text_artifact_projection(
                root,
                _resolve_repo_relative(root, markdown_output),
                markdown,
                label=markdown_output.as_posix(),
            ),
        ),
        check=check,
        report=_ARTIFACT_CHECK_REPORT,
        after_write=lambda: _after_write_outputs(write_message, after_write=after_write),
    )


def _after_write_outputs(
    write_message: str,
    *,
    after_write: Callable[[], object] | None,
) -> None:
    if after_write is not None:
        after_write()
    emit_line(write_message)


def _check_mapping_output(root: Path, output: Path, payload: Mapping[str, object]) -> int:
    return check_artifact_projections(
        [_mapping_projection(root, output, payload)], report=_ARTIFACT_CHECK_REPORT
    )


def _mapping_projection(
    root: Path, output: Path, payload: Mapping[str, object]
) -> ArtifactProjection:
    return json_document_artifact_projection(
        root,
        output,
        payload,
        indent=2,
        sort_keys=True,
        label=output.as_posix(),
    )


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


def _escape_table_cell(value: object) -> str:
    if value is None:
        return ''
    return str(value).replace('|', '\\|')


# ============================================================================
# Main
# ============================================================================

main = typer_app_main(app)
