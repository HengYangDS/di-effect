"""Bootstrap local agentic team workspace (provider-aware MCP + role templates)."""

# ============================================================================
# Imports
# ============================================================================

import copy
import json
import os
import socket
import sys
import time
from datetime import datetime
from datetime import timezone
from pathlib import Path
from types import SimpleNamespace
from typing import Dict
from typing import List
from typing import Optional
from typing import Sequence
from urllib.parse import urlparse

from di_effect_core.exceptions.config import ConfigError
from di_effect_stdlib.io.text import read_text
from di_effect_stdlib.io.text import write_text
from di_effect_tooling.cli.config import CONFIG_OPTION
from di_effect_tooling.cli.config import CONFIG_SECTION_OPTION
from di_effect_tooling.cli.config import LOG_JSON_OPTION
from di_effect_tooling.cli.config import apply_cli_options
from di_effect_tooling.cli.output import emit_line
from di_effect_tooling.cli.runtime import run_app
from di_effect_tooling.cli.runtime import typer
from di_effect_tooling.mcp.runtime.assembly import load_mcp_assembly
from di_effect_tooling.process.commands import find_executable
from di_effect_tooling.process.commands import run_command
from di_effect_tooling.repo.bootstrap import bootstrap_script
from di_effect_tooling.repo.env import TOOLS_ENV_LOCAL_REL
from di_effect_tooling.repo.env import load_env_file
from di_effect_tooling.repo.env import resolve_tools_env_cli_file
from di_effect_tooling.repo.root import repo_root
from di_effect_tooling.repo.tool_stack_defaults import YOUTRACK_COMPOSE_REL_PATH
from di_effect_tooling.work_tracking.env_contract import YOUTRACK_MCP_URL_ENV
from di_effect_tooling.work_tracking.env_contract import YOUTRACK_PORT_DEFAULT
from di_effect_tooling.work_tracking.env_contract import YOUTRACK_PORT_ENV
from di_effect_tooling.work_tracking.provider import resolve_work_provider_status

# ============================================================================
# Config
# ============================================================================

SCRIPT_ROOT = bootstrap_script(Path(__file__))
DEFAULT_ENV_FILE = TOOLS_ENV_LOCAL_REL
DEFAULT_COMPOSE_FILE = YOUTRACK_COMPOSE_REL_PATH
DEFAULT_ROLE_MATRIX_TEMPLATE = Path('.config/tooling/agents/team/role-matrix.template.json')
DEFAULT_ROLE_MATRIX_OUTPUT = Path('var/tools/agents/team/role-matrix.json')
DEFAULT_SKILL_LIST_FILE = Path('.config/requirements/skills.curated.txt')
AGENTIC_HUMAN_LOGIN_ENV = 'DI_EFFECT_AGENTIC_HUMAN_LOGIN'
DEFAULT_HUMAN_LOGIN = 'human'
DEFAULT_CURATED_SKILLS = (
    'linear',
    'gh-address-comments',
    'gh-fix-ci',
    'notion-knowledge-capture',
    'notion-spec-to-implementation',
    'security-best-practices',
)
DEFAULT_WORK_TRACKING_HOST = 'localhost'
DEFAULT_WORK_TRACKING_WAIT_SECONDS = 180

_WORK_TRACKING_TOKEN_SET = {'work-tracking', 'youtrack', 'gitlab'}

DEFAULT_ROLE_MATRIX = {
    '_meta': {
        'design_principles': [
            'MECE',
            'SSOT',
            'DRY',
        ],
        'seat_plan': {
            'free_seats_total': 10,
            'human_seat_count': 1,
            'coordinator_seat_count': 1,
            'worker_seat_capacity': 8,
            'core_worker_seats': 6,
            'optional_expansion_seats': 2,
            'human_login': DEFAULT_HUMAN_LOGIN,
        },
        'notes': [
            'Human interacts through IDE Agent surfaces; Human is not the default YouTrack front door.',
            'Coordinator is the only orchestration seat; there is no separate PM control loop.',
            'Stable closure seats are reused across Tech, Data, Research, ML, and Trade scenarios.',
        ],
    },
    'defaults': {
        'done_requires_common': [
            'owner',
            'scope_statement',
            'evidence_link',
            'review_status',
        ],
        'mcp_server_sets': {
            'coordination': [
                'youtrack',
                'di-effect-runbook',
                'memory',
            ],
            'engineering_core': [
                'di-effect-ssot',
                'filesystem',
                'local-skills',
                'memory-local',
            ],
            'quality_release': [
                'di-effect-agents',
                'di-effect-runbook',
                'memory-local',
            ],
            'knowledge': [
                'docs-mcp-server',
                'context7',
                'memory',
            ],
            'data_stack': [
                'duckdb',
                'mysql',
                'mssql-reader',
            ],
        },
        'skill_sets': {
            'planning': [
                'di-effect-control-plane-coordination',
                'di-effect-runbook',
            ],
            'delivery': [
                'di-effect-feature-delivery',
                'di-effect-quality-gate-triage',
            ],
            'governance': [
                'di-effect-ssot-doc-governance',
                'di-effect-skill-evolution-ops',
            ],
            'docs': [
                'notion-knowledge-capture',
                'notion-spec-to-implementation',
            ],
            'security': [
                'security-best-practices',
            ],
        },
    },
    'roles': {
        'coordinator': {
            'seat_type': 'agent',
            'login': 'agent-coordinator',
            'persona': 'Single orchestration owner',
            'primary_scope': 'Intent intake, sequencing, dispatch, escalation, and closeout',
            'scope_in': [
                'Translate Human intent into OpenSpec-first executable work',
                'Project executable work into YouTrack role-scoped tasks',
                'Own dispatch, escalation, and final closeout',
            ],
            'scope_out': [
                'No direct feature implementation ownership',
                'No direct verification or release closure ownership',
            ],
            'handoff_to': [
                'design',
                'build',
                'verify',
                'knowledge',
            ],
            'required_mcp_servers': [
                'youtrack',
                'di-effect-runbook',
                'memory',
            ],
            'preferred_skills': [
                'di-effect-control-plane-coordination',
            ],
            'done_requires': [
                'owner',
                'scope_statement',
                'evidence_link',
                'review_status',
                'dispatch_summary',
                'closeout_verdict',
            ],
        },
        'design': {
            'seat_type': 'agent',
            'login': 'agent-design',
            'persona': 'System and strategy design owner',
            'primary_scope': 'Boundary design, architecture decisions, and integration constraints',
            'scope_in': [
                'Design module boundaries and integration contracts',
                'Maintain ADRs and technical decision records',
                'Own migration and compatibility strategy',
            ],
            'scope_out': [
                'No backlog prioritization authority',
                'No final QA release sign-off',
            ],
            'handoff_to': [
                'build',
                'verify',
                'knowledge',
            ],
            'required_mcp_servers': [
                'youtrack',
                'di-effect-ssot',
                'context7',
                'local-skills',
                'memory',
            ],
            'preferred_skills': [
                'di-effect-feature-delivery',
                'di-effect-ssot-doc-governance',
            ],
            'done_requires': [
                'owner',
                'scope_statement',
                'evidence_link',
                'review_status',
                'decision_record',
                'boundary_check',
            ],
        },
        'build': {
            'seat_type': 'agent',
            'login': 'agent-build',
            'persona': 'Implementation owner',
            'primary_scope': 'Code, config, data pipeline, and execution implementation',
            'scope_in': [
                'Implement approved design changes',
                'Attach test evidence and failure analysis',
                'Resolve defects assigned by verify/guard',
            ],
            'scope_out': [
                'No architecture authority beyond approved design',
                'No production release approval',
            ],
            'handoff_to': [
                'verify',
                'knowledge',
                'run',
            ],
            'required_mcp_servers': [
                'youtrack',
                'filesystem',
                'di-effect-ssot',
                'memory-local',
            ],
            'preferred_skills': [
                'di-effect-feature-delivery',
                'di-effect-quality-gate-triage',
            ],
            'done_requires': [
                'owner',
                'scope_statement',
                'evidence_link',
                'review_status',
                'commit_or_patch_ref',
                'validation_result',
            ],
        },
        'verify': {
            'seat_type': 'agent',
            'login': 'agent-verify',
            'persona': 'Verification owner',
            'primary_scope': 'Acceptance validation, regression, and quality verdicts',
            'scope_in': [
                'Validate acceptance criteria against artifacts',
                'Own regression matrix and reopen policy',
                'Approve or block release readiness',
            ],
            'scope_out': [
                'No feature prioritization authority',
                'No long-term architecture design ownership',
            ],
            'handoff_to': [
                'coordinator',
                'run',
                'knowledge',
            ],
            'required_mcp_servers': [
                'youtrack',
                'di-effect-agents',
                'di-effect-runbook',
                'memory-local',
            ],
            'preferred_skills': [
                'di-effect-quality-gate-triage',
            ],
            'done_requires': [
                'owner',
                'scope_statement',
                'evidence_link',
                'review_status',
                'verification_notes',
                'release_readiness',
            ],
        },
        'run': {
            'seat_type': 'agent',
            'login': 'agent-run',
            'persona': 'Runtime evidence owner',
            'primary_scope': 'Runtime execution, operational evidence, and environment health',
            'scope_in': [
                'Maintain local and CI runtime health',
                'Own deploy/recover runbooks and SLO checks',
                'Track incident actions and postmortems',
            ],
            'scope_out': [
                'No product scope prioritization',
                'No feature correctness sign-off',
            ],
            'handoff_to': [
                'verify',
                'guard',
                'coordinator',
            ],
            'required_mcp_servers': [
                'youtrack',
                'docker',
                'di-effect-runbook',
                'memory-local',
            ],
            'preferred_skills': [
                'di-effect-quality-gate-triage',
            ],
            'done_requires': [
                'owner',
                'scope_statement',
                'evidence_link',
                'review_status',
                'runbook_update',
                'runtime_health_report',
            ],
        },
        'guard': {
            'seat_type': 'agent',
            'login': 'agent-guard',
            'persona': 'Risk, security, and compliance gatekeeper',
            'primary_scope': 'Risk controls, compliance checks, and policy acceptance',
            'scope_in': [
                'Own threat modeling and security risk triage',
                'Review dependency and supply-chain exposure',
                'Validate least-privilege and secret hygiene',
            ],
            'scope_out': [
                'No feature scope decisions',
                'No non-security test closure authority',
            ],
            'handoff_to': [
                'dev',
                'run',
                'coordinator',
            ],
            'required_mcp_servers': [
                'youtrack',
                'di-effect-ssot',
                'memory-local',
                'github',
            ],
            'preferred_skills': [
                'security-best-practices',
            ],
            'done_requires': [
                'owner',
                'scope_statement',
                'evidence_link',
                'review_status',
                'risk_register_update',
                'mitigation_status',
            ],
        },
        'knowledge': {
            'seat_type': 'agent',
            'login': 'agent-knowledge',
            'persona': 'Documentation and knowledge curator',
            'primary_scope': 'Knowledge capture, canonical doc sync, onboarding clarity',
            'scope_in': [
                'Capture decisions and process updates to docs',
                'Maintain SSOT links and cross-reference integrity',
                'Own release notes and change summaries',
            ],
            'scope_out': [
                'No implementation ownership',
                'No security risk approval authority',
            ],
            'handoff_to': [
                'coordinator',
                'build',
                'verify',
            ],
            'required_mcp_servers': [
                'youtrack',
                'di-effect-ssot',
                'docs-mcp-server',
                'memory',
            ],
            'preferred_skills': [
                'di-effect-ssot-doc-governance',
                'notion-knowledge-capture',
            ],
            'done_requires': [
                'owner',
                'scope_statement',
                'evidence_link',
                'review_status',
                'doc_diff_link',
                'ssot_reference_check',
            ],
        },
        'data_overlay': {
            'seat_type': 'agent',
            'login': 'agent-data-overlay',
            'persona': 'Data domain overlay specialist',
            'primary_scope': 'Data-domain constraints, schemas, and data quality contracts',
            'scope_in': [
                'Design and evolve data models and contracts',
                'Own ETL/ELT pipeline integrity and lineage checks',
                'Track data quality SLAs and incident causes',
            ],
            'scope_out': [
                'No ML model selection authority',
                'No product scope prioritization',
            ],
            'handoff_to': [
                'spec',
                'build',
                'verify',
            ],
            'required_mcp_servers': [
                'youtrack',
                'duckdb',
                'mysql',
                'mssql-reader',
                'di-effect-ssot',
            ],
            'preferred_skills': [
                'di-effect-feature-delivery',
            ],
            'done_requires': [
                'owner',
                'scope_statement',
                'evidence_link',
                'review_status',
                'schema_change_record',
                'data_quality_report',
            ],
        },
        'spec': {
            'seat_type': 'agent',
            'login': 'agent-spec',
            'persona': 'Specification and acceptance analyst',
            'primary_scope': 'Acceptance metrics, scope semantics, and decision support',
            'scope_in': [
                'Define measurable KPIs and acceptance metrics',
                'Analyze experiment outcomes and usage signals',
                'Produce decision briefs for coordinator and design',
            ],
            'scope_out': [
                'No raw pipeline implementation ownership',
                'No ML model training ownership',
            ],
            'handoff_to': [
                'coordinator',
                'design',
                'build',
            ],
            'required_mcp_servers': [
                'youtrack',
                'duckdb',
                'docs-mcp-server',
                'memory',
            ],
            'preferred_skills': [
                'notion-spec-to-implementation',
                'notion-knowledge-capture',
            ],
            'done_requires': [
                'owner',
                'scope_statement',
                'evidence_link',
                'review_status',
                'kpi_definition',
                'analysis_brief',
            ],
        },
        'ml_overlay': {
            'seat_type': 'agent',
            'login': 'agent-ml-overlay',
            'persona': 'ML domain overlay specialist',
            'primary_scope': 'Model-domain constraints, evaluation, and serving strategy',
            'scope_in': [
                'Own model selection, training, and evaluation protocol',
                'Define model quality and drift monitoring thresholds',
                'Coordinate deployment constraints with RUN and GUARD',
            ],
            'scope_out': [
                'No product prioritization authority',
                'No source data contract ownership',
            ],
            'handoff_to': [
                'run',
                'guard',
                'verify',
            ],
            'required_mcp_servers': [
                'youtrack',
                'di-effect-ssot',
                'context7',
                'memory-local',
            ],
            'preferred_skills': [
                'di-effect-feature-delivery',
                'security-best-practices',
            ],
            'done_requires': [
                'owner',
                'scope_statement',
                'evidence_link',
                'review_status',
                'evaluation_report',
                'model_risk_note',
            ],
        },
    },
}

# ============================================================================
# CLI
# ============================================================================

app = typer.Typer(
    help='Bootstrap local agentic team workspace with provider-aware MCP + role templates.',
    add_completion=False,
)


@app.command()
def run(  # noqa: PLR0913
    ctx: typer.Context,
    repo_root_path: Optional[str] = typer.Option(
        None,
        '--repo-root',
        help='Repository root override (defaults to auto-detected).',
    ),
    env_file: str = typer.Option(
        DEFAULT_ENV_FILE,
        '--env-file',
        help='Env file used by docker compose and MCP placeholders.',
    ),
    compose_file: str = typer.Option(
        str(DEFAULT_COMPOSE_FILE),
        '--compose-file',
        help='Work-tracking docker compose file path (provider=youtrack).',
    ),
    work_provider: Optional[str] = typer.Option(
        None,
        '--work-provider',
        help='Work-tracking provider override (gitlab, youtrack, control_plane).',
    ),
    mcp_profile: Optional[str] = typer.Option(
        None,
        '--mcp-profile',
        help=(
            'MCP profile to install and validate (required; explicit CLI/config only). '
            'Use agentic-team for youtrack or agentic-team-gitlab for gitlab.'
        ),
    ),
    start_work_tracking: bool = typer.Option(
        True,
        '--start-work-tracking/--skip-work-tracking',
        help='Start local work-tracking service for provider=youtrack.',
    ),
    wait_for_work_tracking: bool = typer.Option(
        True,
        '--wait-work-tracking/--no-wait-work-tracking',
        help='Wait for provider work-tracking service after docker up.',
    ),
    work_tracking_wait_seconds: int = typer.Option(
        DEFAULT_WORK_TRACKING_WAIT_SECONDS,
        '--work-tracking-wait-seconds',
        help='Wait timeout in seconds for provider work-tracking reachability.',
    ),
    require_work_provider_ready: bool = typer.Option(
        True,
        '--require-work-provider-ready/--allow-work-provider-unready',
        help='Require provider environment readiness before continuing bootstrap.',
    ),
    enforce_single_master_lock: bool = typer.Option(
        True,
        '--enforce-single-master-lock/--allow-non-master-provider',
        help='Enforce single-master control-plane lock for the selected provider.',
    ),
    allow_adapter_work_provider: bool = typer.Option(
        False,
        '--allow-adapter-work-provider/--disallow-adapter-work-provider',
        help='Allow adapter-only providers in non-authoritative bootstrap modes.',
    ),
    run_provider_contract_gate: bool = typer.Option(
        True,
        '--run-provider-contract-gate/--skip-provider-contract-gate',
        help='Run provider guard and provider/adapter contract checks before bootstrap.',
    ),
    install_mcp: bool = typer.Option(
        True,
        '--install-mcp/--skip-install-mcp',
        help='Install MCP config for the selected profile.',
    ),
    run_mcp_gates: bool = typer.Option(
        True,
        '--run-mcp-gates/--skip-mcp-gates',
        help='Run MCP gate checks for plan/edit/validate/release stages.',
    ),
    write_role_matrix: bool = typer.Option(
        True,
        '--write-role-matrix/--skip-role-matrix',
        help='Write runtime role matrix to var/tools/agents/team.',
    ),
    role_matrix_template: str = typer.Option(
        str(DEFAULT_ROLE_MATRIX_TEMPLATE),
        '--role-matrix-template',
        help='Role matrix template JSON path.',
    ),
    role_matrix_output: str = typer.Option(
        str(DEFAULT_ROLE_MATRIX_OUTPUT),
        '--role-matrix-output',
        help='Role matrix output JSON path.',
    ),
    install_curated_skills: bool = typer.Option(
        False,
        '--install-curated-skills/--skip-curated-skills',
        help='Install curated skills from openai/skills.',
    ),
    curated_skills: str = typer.Option(
        '',
        '--curated-skills',
        help='Comma-separated curated skill names. Empty uses default skill list file/fallback set.',
    ),
    curated_skill_list_file: str = typer.Option(
        str(DEFAULT_SKILL_LIST_FILE),
        '--curated-skill-list-file',
        help='Optional text file with one skill name per line.',
    ),
    skill_installer_script: str = typer.Option(
        '',
        '--skill-installer-script',
        help='Path to install-skill-from-github.py (auto-discovered when omitted).',
    ),
    skills_dest: str = typer.Option(
        '',
        '--skills-dest',
        help='Optional destination directory for installed skills.',
    ),
    dry_run: bool = typer.Option(
        False,
        '--dry-run',
        help='Print planned commands without executing them.',
    ),
    config_path: Optional[str] = CONFIG_OPTION,
    config_section: Optional[str] = CONFIG_SECTION_OPTION,
    log_json: bool = LOG_JSON_OPTION,
) -> int:
    """Run workspace bootstrap steps."""
    args = SimpleNamespace(
        repo_root_path=repo_root_path,
        env_file=env_file,
        compose_file=compose_file,
        work_provider=work_provider,
        mcp_profile=mcp_profile,
        start_work_tracking=start_work_tracking,
        wait_for_work_tracking=wait_for_work_tracking,
        work_tracking_wait_seconds=work_tracking_wait_seconds,
        require_work_provider_ready=require_work_provider_ready,
        enforce_single_master_lock=enforce_single_master_lock,
        allow_adapter_work_provider=allow_adapter_work_provider,
        run_provider_contract_gate=run_provider_contract_gate,
        install_mcp=install_mcp,
        run_mcp_gates=run_mcp_gates,
        write_role_matrix=write_role_matrix,
        role_matrix_template=role_matrix_template,
        role_matrix_output=role_matrix_output,
        install_curated_skills=install_curated_skills,
        curated_skills=curated_skills,
        curated_skill_list_file=curated_skill_list_file,
        skill_installer_script=skill_installer_script,
        skills_dest=skills_dest,
        dry_run=dry_run,
    )
    apply_cli_options(
        ctx,
        args,
        config_path=config_path,
        config_section=config_section,
        log_json=log_json,
        script_path=Path(__file__),
    )
    repo_root_path = args.repo_root_path
    env_file = args.env_file
    compose_file = args.compose_file
    work_provider = args.work_provider
    mcp_profile = args.mcp_profile
    start_work_tracking = args.start_work_tracking
    wait_for_work_tracking = args.wait_for_work_tracking
    work_tracking_wait_seconds = args.work_tracking_wait_seconds
    require_work_provider_ready = args.require_work_provider_ready
    enforce_single_master_lock = args.enforce_single_master_lock
    allow_adapter_work_provider = args.allow_adapter_work_provider
    run_provider_contract_gate = args.run_provider_contract_gate
    install_mcp = args.install_mcp
    run_mcp_gates = args.run_mcp_gates
    write_role_matrix = args.write_role_matrix
    role_matrix_template = args.role_matrix_template
    role_matrix_output = args.role_matrix_output
    install_curated_skills = args.install_curated_skills
    curated_skills = args.curated_skills
    curated_skill_list_file = args.curated_skill_list_file
    skill_installer_script = args.skill_installer_script
    skills_dest = args.skills_dest
    dry_run = args.dry_run

    root = _resolve_repo_root(repo_root_path)
    emit_line(f'Repository root: {root}')
    resolved_mcp_profile = _resolve_mcp_profile(mcp_profile, root=root)
    provider_status = resolve_work_provider_status(work_provider)
    resolved_work_provider = str(provider_status['provider'])
    resolved_work_server = _resolve_work_tracking_server(resolved_work_provider)
    missing_env = list(provider_status.get('missing_env', []))
    emit_line(
        'Work provider: {0} (ready={1})'.format(
            resolved_work_provider,
            'yes' if bool(provider_status.get('ready')) else 'no',
        )
    )
    if missing_env:
        emit_line('Missing provider env: {0}'.format(', '.join(missing_env)))
    if require_work_provider_ready and missing_env and not dry_run:
        emit_line('Provider readiness requirement failed.')
        return 1
    if run_provider_contract_gate:
        provider_guard = _build_work_provider_guard_command(
            provider=resolved_work_provider,
            mcp_profile=resolved_mcp_profile,
            require_ready=require_work_provider_ready,
            enforce_single_master_lock=enforce_single_master_lock,
            allow_adapter_work_provider=allow_adapter_work_provider,
        )
        if (
            _run_step(
                label='work_provider_guard',
                command=provider_guard,
                cwd=root,
                dry_run=dry_run,
            )
            != 0
        ):
            return 1
        if (
            _run_step(
                label='work_provider_contract',
                command=_build_work_provider_contract_command(),
                cwd=root,
                dry_run=dry_run,
            )
            != 0
        ):
            return 1

    env_file_path = resolve_tools_env_cli_file(root, env_file)
    compose_path = _resolve_relative_path(root, compose_file)
    role_matrix_template_path = _resolve_relative_path(root, role_matrix_template)
    role_matrix_output_path = _resolve_relative_path(root, role_matrix_output)
    curated_skill_list_path = _resolve_relative_path(root, curated_skill_list_file)

    if start_work_tracking:
        if resolved_work_provider == 'youtrack':
            if not _check_executable('docker'):
                return 1
            if not compose_path.exists():
                emit_line(f'Compose file not found: {compose_path}')
                return 1
            compose_up = _build_compose_command(
                env_file_path=env_file_path
                if env_file_path is not None and env_file_path.exists()
                else None,
                compose_path=compose_path,
                subcommand=('up', '-d'),
            )
            if (
                _run_step(
                    label='work_tracking_up',
                    command=compose_up,
                    cwd=root,
                    dry_run=dry_run,
                )
                != 0
            ):
                return 1

            if wait_for_work_tracking and not dry_run:
                env_values = load_env_file(env_file_path) if env_file_path is not None else {}
                host = _resolve_work_tracking_host(resolved_work_provider, env_values)
                port = _resolve_work_tracking_port(resolved_work_provider, env_values)
                emit_line(
                    'Waiting for work-tracking service on {0}:{1} ({2}s)...'.format(
                        host,
                        port,
                        work_tracking_wait_seconds,
                    )
                )
                if not _wait_for_port(
                    host,
                    port,
                    work_tracking_wait_seconds,
                ):
                    emit_line('Work-tracking service did not become reachable before timeout.')
                    return 1
                emit_line('Work-tracking service is reachable.')
        else:
            emit_line(
                'Skipping local work-tracking startup for provider={0}.'.format(
                    resolved_work_provider
                )
            )

    if install_mcp:
        mcp_install = [
            sys.executable,
            '-m',
            'di_effect_tooling.mcp',
            'install',
            '--profile',
            resolved_mcp_profile,
            '--pycharm-servers',
            'all',
        ]
        if (
            _run_step(
                label='mcp_install',
                command=mcp_install,
                cwd=root,
                dry_run=dry_run,
            )
            != 0
        ):
            return 1

    if run_mcp_gates:
        for stage in ('plan', 'edit', 'validate', 'release'):
            gate_cmd = [
                sys.executable,
                '-m',
                'di_effect_tooling.mcp',
                'gate',
                '--profile',
                resolved_mcp_profile,
                '--stage',
                stage,
                '--strict',
                '--json',
            ]
            if (
                _run_step(
                    label=f'mcp_gate_{stage}',
                    command=gate_cmd,
                    cwd=root,
                    dry_run=dry_run,
                )
                != 0
            ):
                return 1

    if write_role_matrix and not _write_role_matrix(
        template_path=role_matrix_template_path,
        output_path=role_matrix_output_path,
        work_provider=resolved_work_provider,
        work_server=resolved_work_server,
        dry_run=dry_run,
    ):
        return 1

    if install_curated_skills:
        skills = _resolve_curated_skills(
            csv_value=curated_skills,
            list_file=curated_skill_list_path,
        )
        installer = _resolve_skill_installer_script(skill_installer_script)
        if installer is None:
            emit_line(
                'Could not locate install-skill-from-github.py. '
                'Provide --skill-installer-script or set DI_EFFECT_SKILL_INSTALLER_SCRIPT.'
            )
            return 1
        target_root = _resolve_skill_install_root(installer, skills_dest.strip() or None)
        for skill_name in skills:
            if target_root is not None and (target_root / skill_name).exists():
                emit_line(f'[install_curated_skill_{skill_name}] already installed; skipping.')
                continue
            install_cmd = _build_curated_skill_install_command(
                installer_script=installer,
                skill_names=[skill_name],
                skills_dest=skills_dest.strip() or None,
            )
            if (
                _run_step(
                    label=f'install_curated_skill_{skill_name}',
                    command=install_cmd,
                    cwd=root,
                    dry_run=dry_run,
                )
                != 0
            ):
                return 1
        emit_line('Curated skills installation requested. Restart Codex to pick up new skills.')

    emit_line('Agentic team workspace bootstrap completed.')
    emit_line(_build_provider_next_step_hint(resolved_work_provider))
    return 0


# ============================================================================
# Helpers
# ============================================================================


def _resolve_relative_path(root: Path, raw_path: str) -> Path:
    """Resolve repo-relative paths while preserving absolute paths."""
    path = Path(raw_path).expanduser()
    return path.resolve() if path.is_absolute() else (root / path).resolve()


def _build_work_provider_guard_command(  # noqa: PLR0913
    *,
    provider: str,
    mcp_profile: str,
    require_ready: bool,
    enforce_single_master_lock: bool,
    allow_adapter_work_provider: bool,
) -> List[str]:
    """Build provider guard command for bootstrap preflight."""
    command = [
        sys.executable,
        'scripts/run/run_work_tracking_provider.py',
        '--provider',
        provider,
        '--mcp-profile',
        mcp_profile,
        '--json-output',
    ]
    if require_ready:
        command.append('--require-ready')
    if enforce_single_master_lock:
        command.append('--enforce-single-master')
    else:
        command.append('--allow-non-master')
    if allow_adapter_work_provider:
        command.append('--allow-adapter-mode')
    else:
        command.append('--disallow-adapter-mode')
    return command


def _build_work_provider_contract_command() -> List[str]:
    """Build provider contract completeness command."""
    return [
        sys.executable,
        '-m',
        'scripts.checks.check_work_tracking_provider_contract',
    ]


def _resolve_repo_root(raw_path: Optional[str]) -> Path:
    """Resolve repository root from optional override."""
    if raw_path:
        return Path(raw_path).expanduser().resolve()
    return Path(repo_root()).resolve()


def _resolve_mcp_profile(raw_profile: Optional[str], *, root: Path) -> str:
    """Resolve explicit MCP profile from assembly and fail fast on missing values."""
    candidate = str(raw_profile or '').strip()
    if not candidate:
        raise typer.BadParameter(
            '--mcp-profile is required; no implicit default mapping is allowed.'
        )
    try:
        assembly = load_mcp_assembly(root=root)
        return assembly.canonical_profile(candidate)
    except ConfigError as exc:
        raise typer.BadParameter(str(exc)) from exc


def _check_executable(name: str) -> bool:
    """Return whether an executable exists; emit a diagnostic when missing."""
    if find_executable(name):
        return True
    emit_line(f'Required executable is not available: {name}')
    return False


def _build_compose_command(
    *,
    env_file_path: Optional[Path],
    compose_path: Path,
    subcommand: Sequence[str],
) -> List[str]:
    """Build a docker compose command with optional env-file."""
    command = ['docker', 'compose']
    if env_file_path is not None:
        command.extend(['--env-file', str(env_file_path)])
    command.extend(['-f', str(compose_path)])
    command.extend(list(subcommand))
    return command


def _run_step(*, label: str, command: Sequence[str], cwd: Path, dry_run: bool) -> int:
    """Run one bootstrap step and emit compact diagnostics."""
    printable = ' '.join(command)
    emit_line(f'[{label}] {printable}')
    if dry_run:
        return 0
    result = run_command(command, cwd=cwd, capture_output=True, check=False)
    stdout = (result.stdout or '').strip()
    stderr = (result.stderr or '').strip()
    if result.returncode != 0:
        if stdout:
            emit_line(stdout)
        if stderr:
            emit_line(stderr)
        emit_line(f'[{label}] failed with exit code {result.returncode}.')
    return int(result.returncode)


def _resolve_work_tracking_server(provider: str) -> str:
    """Resolve MCP server token for the active provider."""
    token = provider.strip().lower()
    if token == 'control_plane':
        return ''
    if token in ('gitlab', 'youtrack'):
        return token
    return ''


def _resolve_work_tracking_port(provider: str, env_values: Dict[str, str]) -> int:
    """Resolve work-tracking host port from env values with safe fallback."""
    if provider.strip().lower() != 'youtrack':
        return 0
    parsed = _parse_work_tracking_mcp_url(env_values)
    url_port = parsed.port
    if url_port is not None and url_port > 0:
        return url_port
    if parsed.scheme == 'https':
        return 443
    if parsed.scheme == 'http':
        return 80
    raw = env_values.get(YOUTRACK_PORT_ENV, str(YOUTRACK_PORT_DEFAULT))
    try:
        value = int(raw)
    except ValueError:
        return YOUTRACK_PORT_DEFAULT
    return value if value > 0 else YOUTRACK_PORT_DEFAULT


def _resolve_work_tracking_host(provider: str, env_values: Dict[str, str]) -> str:
    """Resolve work-tracking host from MCP URL when present."""
    if provider.strip().lower() != 'youtrack':
        return ''
    parsed = _parse_work_tracking_mcp_url(env_values)
    return parsed.hostname or DEFAULT_WORK_TRACKING_HOST


def _parse_work_tracking_mcp_url(env_values: Dict[str, str]):
    """Parse the configured YouTrack MCP URL, if any."""
    raw = str(env_values.get(YOUTRACK_MCP_URL_ENV, '') or '').strip()
    if not raw:
        return urlparse('')
    parsed = urlparse(raw)
    if not parsed.scheme or not parsed.netloc:
        return urlparse('')
    return parsed


def _wait_for_port(host: str, port: int, timeout_seconds: int) -> bool:
    """Wait until TCP port becomes reachable or timeout expires."""
    deadline = time.time() + float(max(timeout_seconds, 1))
    while time.time() < deadline:
        try:
            with socket.create_connection((host, int(port)), timeout=1.0):
                return True
        except OSError:
            pass
        time.sleep(1.0)
    return False


def _load_role_matrix_template(path: Path) -> Dict[str, object]:
    """Load role matrix template from JSON file or fall back to defaults."""
    if not path.exists():
        fallback_template = repo_root() / DEFAULT_ROLE_MATRIX_TEMPLATE
        if fallback_template.exists():
            payload = json.loads(read_text(fallback_template, encoding='utf-8-sig'))
            if not isinstance(payload, dict):
                raise TypeError(f'Role matrix template must be a JSON object: {fallback_template}')
            return payload
        return copy.deepcopy(DEFAULT_ROLE_MATRIX)
    payload = json.loads(read_text(path, encoding='utf-8-sig'))
    if not isinstance(payload, dict):
        raise TypeError(f'Role matrix template must be a JSON object: {path}')
    return payload


def _resolve_role_matrix_human_login(payload: Dict[str, object]) -> str:
    """Resolve the human login for one generated role matrix payload."""
    explicit = str(os.environ.get(AGENTIC_HUMAN_LOGIN_ENV, '') or '').strip()
    if explicit:
        return explicit

    template_login = ''
    meta = payload.get('_meta')
    if isinstance(meta, dict):
        seat_plan = meta.get('seat_plan')
        if isinstance(seat_plan, dict):
            template_login = str(seat_plan.get('human_login') or '').strip()
    if not template_login:
        control_plane = payload.get('control_plane')
        if isinstance(control_plane, dict):
            human_admin = control_plane.get('human_admin')
            if isinstance(human_admin, dict):
                template_login = str(human_admin.get('login') or '').strip()

    if template_login and template_login != DEFAULT_HUMAN_LOGIN:
        return template_login

    process_user = str(os.environ.get('USERNAME') or os.environ.get('USER') or '').strip()
    if process_user:
        return process_user
    if template_login:
        return template_login
    return DEFAULT_HUMAN_LOGIN


def _apply_role_matrix_identity_overrides(payload: Dict[str, object]) -> Dict[str, object]:
    """Inject portable human identity defaults into one role matrix payload."""
    human_login = _resolve_role_matrix_human_login(payload)
    meta = payload.get('_meta')
    if isinstance(meta, dict):
        seat_plan = meta.get('seat_plan')
        if isinstance(seat_plan, dict):
            seat_plan['human_login'] = human_login
    control_plane = payload.get('control_plane')
    if isinstance(control_plane, dict):
        human_admin = control_plane.get('human_admin')
        if isinstance(human_admin, dict):
            human_admin['login'] = human_login
    return payload


def _write_role_matrix(  # noqa: PLR0913
    *,
    template_path: Path,
    output_path: Path,
    work_provider: str,
    work_server: str,
    dry_run: bool,
) -> bool:
    """Write runtime role matrix with bootstrap metadata."""
    try:
        payload = _load_role_matrix_template(template_path)
    except Exception as exc:  # pragma: no cover - defensive
        emit_line(f'Failed to load role matrix template: {exc}')
        return False
    payload = _apply_role_matrix_provider_overrides(payload, work_server=work_server)
    payload = _apply_role_matrix_identity_overrides(payload)
    existing_meta = payload.get('_meta')
    meta_payload = dict(existing_meta) if isinstance(existing_meta, dict) else {}
    meta_payload.update(
        {
            'generated_by': 'scripts.ops.bootstrap_agentic_team_workspace',
            'generated_at_utc': datetime.now(timezone.utc).isoformat(),
            'template_path': str(template_path),
            'work_provider': work_provider,
            'work_tracking_server': work_server or 'none',
        }
    )
    payload['_meta'] = meta_payload
    rendered = '{0}\n'.format(json.dumps(payload, indent=2, ensure_ascii=True))
    emit_line(f'[role_matrix] write -> {output_path}')
    if dry_run:
        return True
    output_path.parent.mkdir(parents=True, exist_ok=True)
    write_text(output_path, rendered, encoding='utf-8', newline='\n')
    return True


def _apply_role_matrix_provider_overrides(
    payload: Dict[str, object],
    *,
    work_server: str,
) -> Dict[str, object]:
    """Rewrite work-tracking tokens in role-matrix payload for active provider."""
    rendered = _rewrite_node(payload, work_server=work_server)
    if not isinstance(rendered, dict):
        raise TypeError('Role matrix payload must remain a mapping after provider rewrite')
    return rendered


def _rewrite_node(node: object, *, work_server: str) -> object:
    """Recursively rewrite work-tracking marker tokens in nested payloads."""
    if isinstance(node, dict):
        return {key: _rewrite_node(value, work_server=work_server) for key, value in node.items()}
    if isinstance(node, list):
        rewritten: List[object] = []
        seen_tokens = set()
        for item in node:
            value = _rewrite_node(item, work_server=work_server)
            if isinstance(value, str):
                token = value.strip()
                if token in _WORK_TRACKING_TOKEN_SET:
                    if not work_server:
                        continue
                    token = work_server
                    value = token
                if token and token not in seen_tokens:
                    rewritten.append(value)
                    seen_tokens.add(token)
                continue
            rewritten.append(value)
        return rewritten
    return node


def _build_provider_next_step_hint(provider: str) -> str:
    """Render provider-specific next-step guidance after bootstrap completes."""
    if provider == 'youtrack':
        return (
            'Next: set YOUTRACK_MCP_AUTH_HEADER in your env file, then run '
            '"python -m di_effect_tooling.mcp smoke --use-ai-config".'
        )
    if provider == 'gitlab':
        return (
            'Next: ensure bootstrap used --mcp-profile agentic-team-gitlab and set '
            'DI_EFFECT_GITLAB_URL, DI_EFFECT_GITLAB_TOKEN, and '
            'DI_EFFECT_GITLAB_PROJECT_ID, then run '
            '"python -m di_effect_tooling.mcp smoke --use-ai-config".'
        )
    return (
        'Next: verify control-plane local state and run '
        '"python -m di_effect_tooling.mcp smoke --use-ai-config".'
    )


def _read_skill_names_from_file(path: Path) -> List[str]:
    """Read curated skill names from text file."""
    if not path.exists():
        return []
    raw = read_text(path, encoding='utf-8-sig')
    return _normalize_skill_name_rows(raw.splitlines(), allow_comments=True)


def _parse_csv_skills(value: str) -> List[str]:
    """Parse comma-separated skill names."""
    return _normalize_skill_name_rows(value.split(','), allow_comments=False)


def _normalize_skill_name_rows(rows: Sequence[str], *, allow_comments: bool) -> List[str]:
    """Normalize candidate skill-name rows by trimming and filtering empties/comments."""
    names: List[str] = []
    for raw in rows:
        candidate = str(raw or '').strip()
        if not candidate:
            continue
        if allow_comments and candidate.startswith('#'):
            continue
        names.append(candidate)
    return names


def _resolve_curated_skills(*, csv_value: str, list_file: Path) -> List[str]:
    """Resolve curated skill list from CLI override, file, or fallback defaults."""
    from_csv = _parse_csv_skills(csv_value)
    if from_csv:
        return from_csv
    from_file = _read_skill_names_from_file(list_file)
    if from_file:
        return from_file
    return list(DEFAULT_CURATED_SKILLS)


def _resolve_skill_installer_script(raw_override: str) -> Optional[Path]:
    """Resolve install-skill-from-github.py path."""
    override = raw_override.strip()
    if override:
        path = Path(override).expanduser().resolve()
        return path if path.exists() else None

    env_override = os.environ.get('DI_EFFECT_SKILL_INSTALLER_SCRIPT', '').strip()
    if env_override:
        path = Path(env_override).expanduser().resolve()
        if path.exists():
            return path

    pattern = (
        'PyCharm*/aia/codex/skills/.system/skill-installer/scripts/install-skill-from-github.py'
    )
    candidates: List[Path] = []
    for base in _jetbrains_data_roots():
        candidates.extend(path.resolve() for path in base.glob(pattern) if path.exists())
    if not candidates:
        return None
    candidates.sort(key=lambda item: item.stat().st_mtime, reverse=True)
    return candidates[0]


def _jetbrains_data_roots() -> List[Path]:
    """Return existing JetBrains data roots across supported host platforms."""
    candidates: List[Path] = []

    def _add(path: Path) -> None:
        try:
            resolved = path.expanduser().resolve()
        except OSError:
            return
        if resolved.exists() and resolved not in candidates:
            candidates.append(resolved)

    for env_key in ('LOCALAPPDATA', 'APPDATA', 'XDG_DATA_HOME'):
        raw = os.environ.get(env_key, '').strip()
        if raw:
            _add(Path(raw) / 'JetBrains')

    home = Path.home()
    _add(home / 'AppData' / 'Local' / 'JetBrains')
    _add(home / 'Library' / 'Application Support' / 'JetBrains')
    _add(home / '.local' / 'share' / 'JetBrains')
    _add(home / '.config' / 'JetBrains')
    return candidates


def _build_curated_skill_install_command(
    *,
    installer_script: Path,
    skill_names: Sequence[str],
    skills_dest: Optional[str],
) -> List[str]:
    """Build command for installing curated skills from openai/skills."""
    command = [
        sys.executable,
        str(installer_script),
        '--repo',
        'openai/skills',
    ]
    for name in skill_names:
        command.extend(['--path', f'skills/.curated/{name}'])
    if skills_dest:
        command.extend(['--dest', skills_dest])
    return command


def _resolve_skill_install_root(
    installer_script: Path, skills_dest: Optional[str]
) -> Optional[Path]:
    """Resolve destination root used by skill installer."""
    if skills_dest:
        return Path(skills_dest).expanduser().resolve()
    if len(installer_script.parents) < 4:
        return None
    skills_root = installer_script.parents[3]
    return skills_root.resolve() if skills_root.exists() else None


# ============================================================================
# Main
# ============================================================================


def main() -> int:
    """CLI entrypoint."""
    return run_app(app)


if __name__ == '__main__':
    raise SystemExit(main())
