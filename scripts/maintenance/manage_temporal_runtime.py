"""Manage Temporal runtime for autonomous scheduler execution."""

# ============================================================================
# Imports
# ============================================================================

import json
import math
import os
import re
import time
from datetime import datetime
from datetime import timezone
from importlib import import_module
from pathlib import Path
from types import SimpleNamespace
from typing import Dict
from typing import List
from typing import Mapping
from typing import Optional
from typing import Sequence
from typing import Tuple
from typing import cast

import di_effect_tooling.repo.chronicle_runtime as chronicle_runtime
from di_effect_stdlib.config.loaders.files import load_toml_mapping
from di_effect_stdlib.config.loaders.files import write_json_mapping
from di_effect_stdlib.io.text import read_lines
from di_effect_tooling.cli.config import CONFIG_OPTION
from di_effect_tooling.cli.config import CONFIG_SECTION_OPTION
from di_effect_tooling.cli.config import LOG_JSON_OPTION
from di_effect_tooling.cli.config import prepare_cli_args
from di_effect_tooling.cli.output import emit_line
from di_effect_tooling.cli.runtime import run_app
from di_effect_tooling.cli.runtime import typer
from di_effect_tooling.process.commands import find_executable
from di_effect_tooling.process.commands import run_command
from di_effect_tooling.repo.autonomy_defaults import AUTONOMY_TEMPORAL_RUNTIME_FACTS_JSONL
from di_effect_tooling.repo.autonomy_defaults import AUTONOMY_TEMPORAL_RUNTIME_REPORT_JSON
from di_effect_tooling.repo.bootstrap import bootstrap_script
from di_effect_tooling.repo.env import TOOLS_ENV_LOCAL_REL
from di_effect_tooling.repo.env import load_repo_env_values
from di_effect_tooling.repo.env import resolve_tools_env_cli_file
from di_effect_tooling.repo.paths.resolution import resolve_repo_path
from di_effect_tooling.repo.policy_loader import load_toml_pkgdata_profile_strict
from di_effect_tooling.repo.root import repo_root
from di_effect_tooling.repo.tool_stack.defaults import TEMPORAL_COMPOSE_PROJECT_NAME
from di_effect_tooling.repo.tool_stack.defaults import TEMPORAL_COMPOSE_REL
from di_effect_tooling.repo.tool_stack.defaults import TEMPORAL_REQUIRED_SERVICES
from di_effect_tooling.workflow.collections import dedupe_preserve_order

# ============================================================================
# Config
# ============================================================================


def _load_temporal_governance_module():
    """Load the Temporal governance module lazily for CLI execution."""
    return import_module('di_effect_governance.temporal_namespace')


def _load_temporal_domain_module():
    """Load the Temporal autonomy contract module lazily for CLI execution."""
    return import_module('di_effect_orchestration.temporal_autonomy')


SCRIPT_ROOT = bootstrap_script(Path(__file__))
_PROFILE_ENV = 'DI_EFFECT_MANAGE_TEMPORAL_RUNTIME_PROFILE_PATH'
_PROFILE_DEFAULT_REL = Path('.config/tooling/automation/manage_temporal_runtime.toml')
_PROFILE_PKGDATA_REL = (
    'pkgdata',
    'profiles',
    'automation',
    'manage_temporal_runtime.toml',
)
temporal_governance = _load_temporal_governance_module()
temporal_domain = _load_temporal_domain_module()
VALID_ACTIONS = frozenset({'start', 'stop', 'restart', 'status', 'doctor', 'recover'})
_TEMPORAL_ADDRESS_ENV = 'TEMPORAL_ADDRESS'
_TEMPORAL_WORKER_ADDRESS_ENV = 'TEMPORAL_WORKER_ADDRESS'
_TEMPORAL_NAMESPACE_ENV = 'TEMPORAL_NAMESPACE'
_TEMPORAL_TASK_QUEUE_ENV = 'TEMPORAL_TASK_QUEUE'
_TEMPORAL_NAMESPACE_RETENTION_ENV = 'TEMPORAL_NAMESPACE_RETENTION'
_TEMPORAL_NAMESPACE_DESCRIPTION_ENV = 'TEMPORAL_NAMESPACE_DESCRIPTION'
_TEMPORAL_NAMESPACE_OWNER_EMAIL_ENV = 'TEMPORAL_NAMESPACE_OWNER_EMAIL'
_TEMPORAL_NAMESPACE_DATA_ENV = 'TEMPORAL_NAMESPACE_DATA'
_DEFAULT_TEMPORAL_ADDRESS = 'temporal:7233'
_DEFAULT_TEMPORAL_TASK_QUEUE = 'di-effect-command'
_DEFAULT_TEMPORAL_NAMESPACE_RETENTION = '168h'
_DEFAULT_TEMPORAL_NAMESPACE_DESCRIPTION = 'di-effect autonomous runtime namespace'
_DEFAULT_TEMPORAL_NAMESPACE_OWNER_EMAIL = 'platform@di-effect.local'
_DEFAULT_TEMPORAL_NAMESPACE_DATA = 'managed_by:di-effect,runtime:autonomy,scope:service'
_PROFILE = load_toml_pkgdata_profile_strict(
    package='di_effect_tooling',
    pkgdata_rel=_PROFILE_PKGDATA_REL,
    default_rel=_PROFILE_DEFAULT_REL,
    env_key=_PROFILE_ENV,
)


def _optional_profile_text(value: object) -> Optional[str]:
    """Normalize one profile string field to ``None`` when blank."""
    text = str(value or '').strip()
    return text or None


def _load_repo_env_defaults() -> Dict[str, str]:
    """Load tracked repo env defaults for Temporal runtime fallbacks."""
    try:
        loaded = load_repo_env_values(repo_root())
    except Exception:
        return {}
    return {str(key): str(value) for key, value in loaded.items()}


def _resolve_profile_override_path() -> Optional[Path]:
    """Resolve the active runtime profile override path, if any."""
    raw = str(os.environ.get(_PROFILE_ENV, '')).strip()
    if raw:
        candidate = Path(raw).expanduser()
        if not candidate.is_absolute():
            candidate = Path.cwd().resolve() / candidate
        return candidate.resolve()
    candidate = (repo_root() / _PROFILE_DEFAULT_REL).resolve()
    return candidate if candidate.is_file() else None


def _load_profile_override_defaults() -> Dict[str, object]:
    """Load only the override defaults table for precedence decisions."""
    path = _resolve_profile_override_path()
    if path is None or not path.is_file():
        return {}
    try:
        payload = load_toml_mapping(path, encoding='utf-8')
    except Exception:
        return {}
    defaults = payload.get('defaults')
    return defaults if isinstance(defaults, dict) else {}


_REPO_ENV_DEFAULTS = _load_repo_env_defaults()
_PROFILE_OVERRIDE_DEFAULTS = _load_profile_override_defaults()


def _profile_override_has(name: str) -> bool:
    """Return whether the active override file explicitly sets one default key."""
    return str(name) in _PROFILE_OVERRIDE_DEFAULTS


def _env_default_value(
    *env_keys: Optional[str],
    repo_env: Optional[Dict[str, str]] = None,
) -> Optional[str]:
    """Resolve one env-backed default from process env or tracked repo env."""
    active_keys = [str(key) for key in env_keys if key]
    for env_key in active_keys:
        env_value = _optional_profile_text(os.environ.get(env_key))
        if env_value:
            return env_value
    active_repo_env = _REPO_ENV_DEFAULTS if repo_env is None else repo_env
    for env_key in active_keys:
        repo_value = _optional_profile_text(active_repo_env.get(env_key))
        if repo_value:
            return repo_value
    return None


def _resolve_profile_string_default(
    profile_key: str,
    *,
    env_keys: Sequence[Optional[str]],
    fallback: str,
) -> str:
    """Resolve one string default with profile override taking precedence."""
    if _profile_override_has(profile_key):
        return _optional_profile_text(_PROFILE['defaults'][profile_key]) or fallback
    env_value = _env_default_value(*env_keys)
    if env_value:
        return env_value
    return _optional_profile_text(_PROFILE['defaults'][profile_key]) or fallback


_default_compose_file = (
    _optional_profile_text(_PROFILE['defaults']['compose_file']) or TEMPORAL_COMPOSE_REL
)
_default_env_file = _optional_profile_text(_PROFILE['defaults']['env_file']) or TOOLS_ENV_LOCAL_REL
_default_project_name = (
    _optional_profile_text(_PROFILE['defaults']['project_name']) or TEMPORAL_COMPOSE_PROJECT_NAME
)
_default_required_services = _optional_profile_text(
    _PROFILE['defaults']['required_services']
) or ','.join(TEMPORAL_REQUIRED_SERVICES)
_default_report_path = (
    _optional_profile_text(_PROFILE['defaults']['report_path'])
    or AUTONOMY_TEMPORAL_RUNTIME_REPORT_JSON
)
_default_runtime_fact_path = (
    _optional_profile_text(_PROFILE['defaults']['runtime_fact_path'])
    or AUTONOMY_TEMPORAL_RUNTIME_FACTS_JSONL
)
_default_temporal_address = _resolve_profile_string_default(
    'temporal_address',
    env_keys=(_TEMPORAL_ADDRESS_ENV, _TEMPORAL_WORKER_ADDRESS_ENV),
    fallback=_DEFAULT_TEMPORAL_ADDRESS,
)
_default_temporal_namespace = _resolve_profile_string_default(
    'temporal_namespace',
    env_keys=(_TEMPORAL_NAMESPACE_ENV,),
    fallback=temporal_governance.CANONICAL_NAMESPACE,
)
_default_temporal_task_queue = _resolve_profile_string_default(
    'temporal_task_queue',
    env_keys=(_TEMPORAL_TASK_QUEUE_ENV,),
    fallback=_DEFAULT_TEMPORAL_TASK_QUEUE,
)
_default_temporal_namespace_retention = _resolve_profile_string_default(
    'temporal_namespace_retention',
    env_keys=(_TEMPORAL_NAMESPACE_RETENTION_ENV,),
    fallback=_DEFAULT_TEMPORAL_NAMESPACE_RETENTION,
)
_default_temporal_namespace_description = _resolve_profile_string_default(
    'temporal_namespace_description',
    env_keys=(_TEMPORAL_NAMESPACE_DESCRIPTION_ENV,),
    fallback=_DEFAULT_TEMPORAL_NAMESPACE_DESCRIPTION,
)
_default_temporal_namespace_owner_email = _resolve_profile_string_default(
    'temporal_namespace_owner_email',
    env_keys=(_TEMPORAL_NAMESPACE_OWNER_EMAIL_ENV,),
    fallback=_DEFAULT_TEMPORAL_NAMESPACE_OWNER_EMAIL,
)
_default_temporal_namespace_data = _resolve_profile_string_default(
    'temporal_namespace_data',
    env_keys=(_TEMPORAL_NAMESPACE_DATA_ENV,),
    fallback=_DEFAULT_TEMPORAL_NAMESPACE_DATA,
)

_DEFAULTS = SimpleNamespace(
    action=str(_PROFILE['defaults']['action']),
    compose_file=_default_compose_file,
    env_file=_default_env_file,
    project_name=_default_project_name,
    required_services=_default_required_services,
    report_path=_default_report_path,
    runtime_fact_path=_default_runtime_fact_path,
    max_runtime_fact_rows=int(_PROFILE['defaults']['max_runtime_fact_rows']),
    max_runtime_fact_age_hours=int(_PROFILE['defaults']['max_runtime_fact_age_hours']),
    max_running_workflows=int(_PROFILE['defaults']['max_running_workflows']),
    max_timed_out_workflows=int(_PROFILE['defaults']['max_timed_out_workflows']),
    max_submission_failure_rate=float(_PROFILE['defaults']['max_submission_failure_rate']),
    temporal_address=_default_temporal_address,
    temporal_namespace=_default_temporal_namespace,
    temporal_task_queue=_default_temporal_task_queue,
    temporal_namespace_retention=_default_temporal_namespace_retention,
    temporal_namespace_description=_default_temporal_namespace_description,
    temporal_namespace_owner_email=_default_temporal_namespace_owner_email,
    temporal_namespace_data=_default_temporal_namespace_data,
    probe_task_queue_pollers=bool(_PROFILE['defaults']['probe_task_queue_pollers']),
    min_workflow_pollers=int(_PROFILE['defaults']['min_workflow_pollers']),
    min_activity_pollers=int(_PROFILE['defaults']['min_activity_pollers']),
    allow_noncanonical_namespace=bool(_PROFILE['defaults']['allow_noncanonical_namespace']),
    probe_default_namespace=bool(_PROFILE['defaults']['probe_default_namespace']),
    docker_timeout_seconds=int(_PROFILE['defaults']['docker_timeout_seconds']),
    require_running=bool(_PROFILE['defaults']['require_running']),
    require_healthy=bool(_PROFILE['defaults']['require_healthy']),
    probe_cluster_health=bool(_PROFILE['defaults']['probe_cluster_health']),
    probe_workflow_status=bool(_PROFILE['defaults']['probe_workflow_status']),
)
_ANSI_ESCAPE_RE = re.compile(r'\x1B\[[0-?]*[ -/]*[@-~]')

# ============================================================================
# CLI
# ============================================================================

app = typer.Typer(help='Manage Temporal runtime in Docker.', add_completion=False)


@app.command()
def run(
    ctx: typer.Context,
    action: str = typer.Argument(_DEFAULTS.action),
    compose_file: str = typer.Option(_DEFAULTS.compose_file, '--compose-file'),
    env_file: str = typer.Option(_DEFAULTS.env_file, '--env-file'),
    project_name: str = typer.Option(_DEFAULTS.project_name, '--project-name'),
    required_services: str = typer.Option(
        _DEFAULTS.required_services,
        '--required-services',
        help='Comma-separated services required for Temporal runtime.',
    ),
    report_path: str = typer.Option(_DEFAULTS.report_path, '--report-path'),
    runtime_fact_path: str = typer.Option(
        _DEFAULTS.runtime_fact_path,
        '--runtime-fact-path',
        help='Temporal runtime fact JSONL path used when chronicle facts are unavailable.',
    ),
    max_runtime_fact_rows: int = typer.Option(
        _DEFAULTS.max_runtime_fact_rows,
        '--max-runtime-fact-rows',
        min=1,
        help='Maximum runtime fact rows sampled for workflow status summary.',
    ),
    max_runtime_fact_age_hours: int = typer.Option(
        _DEFAULTS.max_runtime_fact_age_hours,
        '--max-runtime-fact-age-hours',
        min=0,
        help='Ignore runtime fact rows older than this many hours (0 disables age filter).',
    ),
    max_running_workflows: int = typer.Option(
        _DEFAULTS.max_running_workflows,
        '--max-running-workflows',
        min=0,
        help='Doctor fails when Running workflow count exceeds this threshold.',
    ),
    max_timed_out_workflows: int = typer.Option(
        _DEFAULTS.max_timed_out_workflows,
        '--max-timed-out-workflows',
        min=0,
        help='Doctor fails when TimedOut workflow count exceeds this threshold.',
    ),
    max_submission_failure_rate: float = typer.Option(
        _DEFAULTS.max_submission_failure_rate,
        '--max-submission-failure-rate',
        min=0.0,
        max=1.0,
        help='Doctor fails when submission failure ratio exceeds this threshold.',
    ),
    temporal_address: str = typer.Option(
        _DEFAULTS.temporal_address,
        '--temporal-address',
        help='Temporal address used by tctl probes.',
    ),
    temporal_namespace: str = typer.Option(
        _DEFAULTS.temporal_namespace,
        '--temporal-namespace',
        help='Temporal namespace used by probes and namespace reconciliation.',
    ),
    temporal_task_queue: str = typer.Option(
        _DEFAULTS.temporal_task_queue,
        '--temporal-task-queue',
        help='Task queue used by task queue poller probes.',
    ),
    temporal_namespace_retention: str = typer.Option(
        _DEFAULTS.temporal_namespace_retention,
        '--temporal-namespace-retention',
        help='Namespace retention window (for example 168h).',
    ),
    temporal_namespace_description: str = typer.Option(
        _DEFAULTS.temporal_namespace_description,
        '--temporal-namespace-description',
        help='Namespace description metadata.',
    ),
    temporal_namespace_owner_email: str = typer.Option(
        _DEFAULTS.temporal_namespace_owner_email,
        '--temporal-namespace-owner-email',
        help='Namespace owner email metadata.',
    ),
    temporal_namespace_data: str = typer.Option(
        _DEFAULTS.temporal_namespace_data,
        '--temporal-namespace-data',
        help='Namespace data metadata in k1:v1,k2:v2 format.',
    ),
    probe_task_queue_pollers: bool = typer.Option(
        _DEFAULTS.probe_task_queue_pollers,
        '--probe-task-queue-pollers/--no-probe-task-queue-pollers',
    ),
    min_workflow_pollers: int = typer.Option(
        _DEFAULTS.min_workflow_pollers,
        '--min-workflow-pollers',
        min=0,
        help='Doctor fails when workflow poller count is below this threshold.',
    ),
    min_activity_pollers: int = typer.Option(
        _DEFAULTS.min_activity_pollers,
        '--min-activity-pollers',
        min=0,
        help='Doctor fails when activity poller count is below this threshold.',
    ),
    allow_noncanonical_namespace: bool = typer.Option(
        _DEFAULTS.allow_noncanonical_namespace,
        '--allow-noncanonical-namespace/--require-canonical-namespace',
        help='Allow runtime actions against non-canonical namespace values.',
    ),
    probe_default_namespace: bool = typer.Option(
        _DEFAULTS.probe_default_namespace,
        '--probe-default-namespace/--no-probe-default-namespace',
        help='Doctor probe for accidental schedules/workflows in default namespace.',
    ),
    docker_timeout_seconds: int = typer.Option(
        _DEFAULTS.docker_timeout_seconds,
        '--docker-timeout-seconds',
        min=5,
    ),
    require_running: bool = typer.Option(_DEFAULTS.require_running, '--require-running'),
    require_healthy: bool = typer.Option(_DEFAULTS.require_healthy, '--require-healthy'),
    probe_cluster_health: bool = typer.Option(
        _DEFAULTS.probe_cluster_health,
        '--probe-cluster-health/--no-probe-cluster-health',
    ),
    probe_workflow_status: bool = typer.Option(
        _DEFAULTS.probe_workflow_status,
        '--probe-workflow-status/--no-probe-workflow-status',
    ),
    config_path: Optional[str] = CONFIG_OPTION,
    config_section: Optional[str] = CONFIG_SECTION_OPTION,
    log_json: bool = LOG_JSON_OPTION,
) -> int:
    """Run Temporal runtime action."""
    args = prepare_cli_args(
        ctx,
        action=action,
        compose_file=compose_file,
        env_file=env_file,
        project_name=project_name,
        required_services=required_services,
        report_path=report_path,
        runtime_fact_path=runtime_fact_path,
        max_runtime_fact_rows=max_runtime_fact_rows,
        max_runtime_fact_age_hours=max_runtime_fact_age_hours,
        max_running_workflows=max_running_workflows,
        max_timed_out_workflows=max_timed_out_workflows,
        max_submission_failure_rate=max_submission_failure_rate,
        temporal_address=temporal_address,
        temporal_namespace=temporal_namespace,
        temporal_task_queue=temporal_task_queue,
        temporal_namespace_retention=temporal_namespace_retention,
        temporal_namespace_description=temporal_namespace_description,
        temporal_namespace_owner_email=temporal_namespace_owner_email,
        temporal_namespace_data=temporal_namespace_data,
        probe_task_queue_pollers=probe_task_queue_pollers,
        min_workflow_pollers=min_workflow_pollers,
        min_activity_pollers=min_activity_pollers,
        allow_noncanonical_namespace=allow_noncanonical_namespace,
        probe_default_namespace=probe_default_namespace,
        docker_timeout_seconds=docker_timeout_seconds,
        require_running=require_running,
        require_healthy=require_healthy,
        probe_cluster_health=probe_cluster_health,
        probe_workflow_status=probe_workflow_status,
        config_path=config_path,
        config_section=config_section,
        log_json=log_json,
        script_path=Path(__file__),
    )
    return _run(args)


# ============================================================================
# Helpers
# ============================================================================


def _int_from_object(value: object, default: int = 0) -> int:
    """Convert one object to int with a safe default."""
    if isinstance(value, bool):
        return int(value)
    if isinstance(value, int):
        return value
    if isinstance(value, float):
        return int(value)
    if isinstance(value, str):
        text = value.strip()
        if not text:
            return default
        try:
            return int(text)
        except ValueError:
            return default
    return default


def _string_list_from_object(value: object) -> List[str]:
    """Normalize one object to a list of non-empty strings."""
    if isinstance(value, str):
        text = value.strip()
        return [text] if text else []
    if not isinstance(value, (list, tuple, set)):
        return []
    items: List[str] = []
    for item in value:
        token = str(item).strip()
        if token:
            items.append(token)
    return items


def _mapping_from_object(value: object) -> Dict[str, object]:
    """Normalize one mapping-like object to a string-keyed dict."""
    if not isinstance(value, Mapping):
        return {}
    return {str(key): cast(object, item) for key, item in value.items()}


def _run(args: SimpleNamespace) -> int:
    """Run selected action and write report."""
    action = str(args.action).strip().lower()
    if action not in VALID_ACTIONS:
        raise typer.BadParameter(
            'action must be one of: start, stop, restart, status, doctor, recover'
        )

    root = repo_root()
    compose_file = resolve_repo_path(root, str(args.compose_file))
    env_file = resolve_tools_env_cli_file(root, str(args.env_file))
    report_path = resolve_repo_path(root, str(args.report_path))
    runtime_fact_path = resolve_repo_path(
        root,
        str(getattr(args, 'runtime_fact_path', _DEFAULTS.runtime_fact_path)),
    )
    max_runtime_fact_rows = max(
        1, int(getattr(args, 'max_runtime_fact_rows', _DEFAULTS.max_runtime_fact_rows))
    )
    max_runtime_fact_age_hours = max(
        0,
        int(getattr(args, 'max_runtime_fact_age_hours', _DEFAULTS.max_runtime_fact_age_hours)),
    )
    max_running_workflows = max(
        0,
        int(getattr(args, 'max_running_workflows', _DEFAULTS.max_running_workflows)),
    )
    max_timed_out_workflows = max(
        0,
        int(getattr(args, 'max_timed_out_workflows', _DEFAULTS.max_timed_out_workflows)),
    )
    max_submission_failure_rate = float(
        getattr(args, 'max_submission_failure_rate', _DEFAULTS.max_submission_failure_rate)
    )
    max_submission_failure_rate = min(1.0, max(0.0, max_submission_failure_rate))
    temporal_address = str(getattr(args, 'temporal_address', _DEFAULTS.temporal_address)).strip()
    if not temporal_address:
        temporal_address = _DEFAULTS.temporal_address
    temporal_namespace = str(
        getattr(args, 'temporal_namespace', _DEFAULTS.temporal_namespace)
    ).strip()
    if not temporal_namespace:
        temporal_namespace = _DEFAULTS.temporal_namespace
    temporal_task_queue = str(
        getattr(args, 'temporal_task_queue', _DEFAULTS.temporal_task_queue)
    ).strip()
    if not temporal_task_queue:
        temporal_task_queue = _DEFAULTS.temporal_task_queue
    temporal_namespace_retention = str(
        getattr(args, 'temporal_namespace_retention', _DEFAULTS.temporal_namespace_retention)
    ).strip()
    if not temporal_namespace_retention:
        temporal_namespace_retention = _DEFAULTS.temporal_namespace_retention
    temporal_namespace_description = str(
        getattr(args, 'temporal_namespace_description', _DEFAULTS.temporal_namespace_description)
    ).strip()
    temporal_namespace_owner_email = str(
        getattr(args, 'temporal_namespace_owner_email', _DEFAULTS.temporal_namespace_owner_email)
    ).strip()
    temporal_namespace_data = str(
        getattr(args, 'temporal_namespace_data', _DEFAULTS.temporal_namespace_data)
    ).strip()
    probe_task_queue_pollers = bool(
        getattr(args, 'probe_task_queue_pollers', _DEFAULTS.probe_task_queue_pollers)
    )
    min_workflow_pollers = max(
        0, int(getattr(args, 'min_workflow_pollers', _DEFAULTS.min_workflow_pollers))
    )
    min_activity_pollers = max(
        0, int(getattr(args, 'min_activity_pollers', _DEFAULTS.min_activity_pollers))
    )
    allow_noncanonical_namespace = bool(
        getattr(args, 'allow_noncanonical_namespace', _DEFAULTS.allow_noncanonical_namespace)
    )
    probe_default_namespace = bool(
        getattr(args, 'probe_default_namespace', _DEFAULTS.probe_default_namespace)
    )
    required_services = _resolve_required_services(raw=getattr(args, 'required_services', ''))
    timeout_seconds = int(args.docker_timeout_seconds)

    docker_probe = _probe_docker(timeout_seconds=timeout_seconds)
    issues: List[str] = []
    details: Dict[str, object] = {}
    exit_code = 0
    namespace_policy = temporal_governance.evaluate_namespace_policy(
        temporal_namespace=temporal_namespace,
        allow_noncanonical=allow_noncanonical_namespace,
    )
    namespace_violation = bool(namespace_policy.get('violated'))

    if not bool(docker_probe.get('available')):
        issues.append('docker_unavailable')
        exit_code = 1
    elif not compose_file.exists():
        issues.append('compose_file_missing')
        exit_code = 1
    elif namespace_violation and action in {'start', 'restart', 'recover'}:
        issues.append('temporal_namespace_policy_violation')
        exit_code = 1
        details = {
            'exit_code': 1,
            'issues': ['temporal_namespace_policy_violation'],
            'details': {'namespace_policy': namespace_policy},
        }
    else:
        details = _dispatch_action(
            root=root,
            action=action,
            compose_file=compose_file,
            env_file=env_file,
            project_name=str(args.project_name),
            required_services=required_services,
            timeout_seconds=timeout_seconds,
            temporal_address=temporal_address,
            temporal_namespace=temporal_namespace,
            temporal_namespace_retention=temporal_namespace_retention,
            temporal_namespace_description=temporal_namespace_description,
            temporal_namespace_owner_email=temporal_namespace_owner_email,
            temporal_namespace_data=temporal_namespace_data,
        )
        exit_code = _int_from_object(details.get('exit_code', 1), 1)
        issues.extend(_string_list_from_object(details.get('issues')))
    if namespace_violation and action == 'doctor':
        issues.append('temporal_namespace_policy_violation')
        exit_code = max(exit_code, 1)

    status = {}
    cluster_health = {}
    runtime_fact_summary = {}
    poller_summary = {}
    default_namespace_probe = {}
    if compose_file.exists() and bool(docker_probe.get('available')):
        status = _collect_status(
            compose_file=compose_file,
            env_file=env_file,
            project_name=str(args.project_name),
            required_services=required_services,
            timeout_seconds=timeout_seconds,
        )
        if bool(getattr(args, 'probe_workflow_status', _DEFAULTS.probe_workflow_status)):
            runtime_fact_summary = _collect_runtime_fact_summary(
                compose_file=compose_file,
                env_file=env_file,
                project_name=str(args.project_name),
                timeout_seconds=timeout_seconds,
                runtime_fact_path=runtime_fact_path,
                max_rows=max_runtime_fact_rows,
                max_age_hours=max_runtime_fact_age_hours,
                temporal_address=temporal_address,
                temporal_namespace=temporal_namespace,
            )
        if bool(getattr(args, 'probe_cluster_health', True)):
            cluster_health = _probe_cluster_health(
                compose_file=compose_file,
                env_file=env_file,
                project_name=str(args.project_name),
                timeout_seconds=timeout_seconds,
                temporal_address=temporal_address,
            )
        if probe_task_queue_pollers and bool(status.get('all_required_running')):
            poller_summary = _probe_task_queue_pollers(
                compose_file=compose_file,
                env_file=env_file,
                project_name=str(args.project_name),
                timeout_seconds=timeout_seconds,
                temporal_address=temporal_address,
                temporal_namespace=temporal_namespace,
                task_queue=temporal_task_queue,
                min_workflow_pollers=min_workflow_pollers,
                min_activity_pollers=min_activity_pollers,
            )
        if bool(args.require_running) and not bool(status.get('all_required_running')):
            issues.append('temporal_required_services_not_running')
            exit_code = max(exit_code, 1)
        if bool(args.require_healthy) and not bool(status.get('all_required_healthy')):
            issues.append('temporal_required_services_unhealthy')
            exit_code = max(exit_code, 1)
        if (
            action == 'doctor'
            and bool(getattr(args, 'probe_cluster_health', True))
            and bool(cluster_health.get('checked'))
            and not bool(cluster_health.get('healthy'))
        ):
            issues.append('temporal_cluster_health_unhealthy')
            exit_code = max(exit_code, 1)
        if action == 'doctor':
            if probe_task_queue_pollers:
                if bool(poller_summary.get('checked')) and not bool(poller_summary.get('healthy')):
                    issues.append('temporal_task_queue_pollers_insufficient')
                    exit_code = max(exit_code, 1)
                if not bool(poller_summary.get('checked')) and not bool(
                    poller_summary.get('not_applicable')
                ):
                    issues.append('temporal_task_queue_poller_probe_failed')
                    exit_code = max(exit_code, 1)
            workflow_status_counts = runtime_fact_summary.get('workflow_status_counts')
            status_counts = (
                workflow_status_counts if isinstance(workflow_status_counts, dict) else {}
            )
            running_workflows = _int_from_object(status_counts.get('Running', 0), 0)
            if running_workflows > max_running_workflows:
                issues.append('temporal_running_workflows_exceeded')
                exit_code = max(exit_code, 1)
            timed_out_workflows = _int_from_object(
                runtime_fact_summary.get('timed_out_count', 0), 0
            )
            if timed_out_workflows > max_timed_out_workflows:
                issues.append('temporal_timed_out_workflows_exceeded')
                exit_code = max(exit_code, 1)

            submitted_count = _int_from_object(runtime_fact_summary.get('submitted_count', 0), 0)
            submission_failure_count = _int_from_object(
                runtime_fact_summary.get('submission_failure_count', 0), 0
            )
            submission_attempt_count = submitted_count + submission_failure_count
            submission_failure_rate = (
                float(submission_failure_count) / float(submission_attempt_count)
                if submission_attempt_count > 0
                else 0.0
            )
            runtime_fact_summary['submission_attempt_count'] = submission_attempt_count
            runtime_fact_summary['submission_failure_rate'] = submission_failure_rate
            if (
                submission_attempt_count > 0
                and submission_failure_rate > max_submission_failure_rate
            ):
                issues.append('temporal_submission_failure_rate_exceeded')
                exit_code = max(exit_code, 1)
            if (
                probe_default_namespace
                and bool(status.get('all_required_running'))
                and temporal_namespace != temporal_governance.DEFAULT_NAMESPACE
            ):
                default_namespace_probe = _probe_default_namespace_isolation(
                    compose_file=compose_file,
                    env_file=env_file,
                    project_name=str(args.project_name),
                    timeout_seconds=timeout_seconds,
                    temporal_address=temporal_address,
                )
                if bool(default_namespace_probe.get('checked')) and not bool(
                    default_namespace_probe.get('healthy')
                ):
                    issues.append('temporal_default_namespace_not_empty')
                    exit_code = max(exit_code, 1)

    issues = _dedupe_items(issues)
    payload = {
        'generated_at': _utc_now(),
        'action': action,
        'exit_code': int(exit_code),
        'issues': issues,
        'compose_file': str(compose_file),
        'project_name': str(args.project_name),
        'temporal_address': temporal_address,
        'temporal_namespace': temporal_namespace,
        'temporal_task_queue': temporal_task_queue,
        'namespace_guard': namespace_policy,
        'namespace_policy': {
            'retention': temporal_namespace_retention,
            'description': temporal_namespace_description,
            'owner_email': temporal_namespace_owner_email,
            'namespace_data': temporal_namespace_data,
        },
        'required_services': required_services,
        'runtime_fact_path': str(runtime_fact_path),
        'docker_probe': docker_probe,
        'details': details,
        'status': status,
        'cluster_health': cluster_health,
        'runtime_fact_summary': runtime_fact_summary,
        'poller_summary': poller_summary,
        'default_namespace_probe': default_namespace_probe,
        'doctor_thresholds': {
            'max_running_workflows': max_running_workflows,
            'max_timed_out_workflows': max_timed_out_workflows,
            'max_submission_failure_rate': max_submission_failure_rate,
            'min_workflow_pollers': min_workflow_pollers,
            'min_activity_pollers': min_activity_pollers,
            'probe_default_namespace': probe_default_namespace,
        },
    }
    write_json_mapping(report_path, payload, ensure_parent=True)
    emit_line(
        'Temporal action={0} exit_code={1} all_required_running={2} all_required_healthy={3} cluster_checked={4} cluster_healthy={5} runtime_fact_rows={6} running_workflows={7} timed_out_workflows={8} workflow_pollers={9} activity_pollers={10}'.format(
            action,
            exit_code,
            bool(status.get('all_required_running')),
            bool(status.get('all_required_healthy')),
            bool(cluster_health.get('checked')),
            bool(cluster_health.get('healthy')),
            _int_from_object(runtime_fact_summary.get('rows_analyzed', 0), 0),
            _int_from_object(
                _mapping_from_object(runtime_fact_summary.get('workflow_status_counts')).get(
                    'Running', 0
                ),
                0,
            ),
            _int_from_object(runtime_fact_summary.get('timed_out_count', 0), 0),
            _int_from_object(poller_summary.get('workflow_poller_count', 0), 0),
            _int_from_object(poller_summary.get('activity_poller_count', 0), 0),
        )
    )
    return int(exit_code)


def _dispatch_action(  # noqa: PLR0913
    *,
    root: Path,
    action: str,
    compose_file: Path,
    env_file: Optional[Path],
    project_name: str,
    required_services: Sequence[str],
    timeout_seconds: int,
    temporal_address: str,
    temporal_namespace: str,
    temporal_namespace_retention: str,
    temporal_namespace_description: str,
    temporal_namespace_owner_email: str,
    temporal_namespace_data: str,
) -> Dict[str, object]:
    """Dispatch lifecycle action."""
    if action == 'start':
        up = _docker_up(
            root=root,
            compose_file=compose_file,
            env_file=env_file,
            project_name=project_name,
            service_names=required_services,
            timeout_seconds=timeout_seconds,
        )
        if _int_from_object(up.get('exit_code', 1), 1) != 0:
            return up
        ready = _wait_for_ready(
            compose_file=compose_file,
            env_file=env_file,
            project_name=project_name,
            required_services=required_services,
            timeout_seconds=timeout_seconds,
            require_healthy=True,
        )
        if not bool(ready.get('ready')):
            return {
                'exit_code': 1,
                'issues': ['temporal_start_not_ready'],
                'details': {'up': up, 'ready': ready},
            }
        namespace_sync = _ensure_temporal_namespace(
            compose_file=compose_file,
            env_file=env_file,
            project_name=project_name,
            timeout_seconds=timeout_seconds,
            temporal_address=temporal_address,
            temporal_namespace=temporal_namespace,
            retention=temporal_namespace_retention,
            description=temporal_namespace_description,
            owner_email=temporal_namespace_owner_email,
            namespace_data=temporal_namespace_data,
            create_if_missing=True,
        )
        if _int_from_object(namespace_sync.get('exit_code', 1), 1) != 0:
            return {
                'exit_code': 1,
                'issues': ['temporal_namespace_ensure_failed'],
                'details': {'up': up, 'ready': ready, 'namespace': namespace_sync},
            }
        return {
            'exit_code': 0,
            'issues': [],
            'details': {'up': up, 'ready': ready, 'namespace': namespace_sync},
        }

    if action == 'stop':
        return _docker_down(
            root=root,
            compose_file=compose_file,
            env_file=env_file,
            project_name=project_name,
            timeout_seconds=timeout_seconds,
        )

    if action == 'restart':
        down = _docker_down(
            root=root,
            compose_file=compose_file,
            env_file=env_file,
            project_name=project_name,
            timeout_seconds=timeout_seconds,
        )
        if _int_from_object(down.get('exit_code', 1), 1) != 0:
            return {
                'exit_code': 1,
                'issues': ['temporal_restart_down_failed'],
                'details': down,
            }
        up = _docker_up(
            root=root,
            compose_file=compose_file,
            env_file=env_file,
            project_name=project_name,
            service_names=required_services,
            timeout_seconds=timeout_seconds,
        )
        if _int_from_object(up.get('exit_code', 1), 1) != 0:
            return {'exit_code': 1, 'issues': ['temporal_restart_up_failed'], 'details': up}
        ready = _wait_for_ready(
            compose_file=compose_file,
            env_file=env_file,
            project_name=project_name,
            required_services=required_services,
            timeout_seconds=timeout_seconds,
            require_healthy=True,
        )
        if not bool(ready.get('ready')):
            return {
                'exit_code': 1,
                'issues': ['temporal_restart_not_ready'],
                'details': {'down': down, 'up': up, 'ready': ready},
            }
        namespace_sync = _ensure_temporal_namespace(
            compose_file=compose_file,
            env_file=env_file,
            project_name=project_name,
            timeout_seconds=timeout_seconds,
            temporal_address=temporal_address,
            temporal_namespace=temporal_namespace,
            retention=temporal_namespace_retention,
            description=temporal_namespace_description,
            owner_email=temporal_namespace_owner_email,
            namespace_data=temporal_namespace_data,
            create_if_missing=True,
        )
        if _int_from_object(namespace_sync.get('exit_code', 1), 1) != 0:
            return {
                'exit_code': 1,
                'issues': ['temporal_namespace_ensure_failed'],
                'details': {'down': down, 'up': up, 'ready': ready, 'namespace': namespace_sync},
            }
        return {
            'exit_code': 0,
            'issues': [],
            'details': {'down': down, 'up': up, 'ready': ready, 'namespace': namespace_sync},
        }

    if action == 'recover':
        down = _docker_down(
            root=root,
            compose_file=compose_file,
            env_file=env_file,
            project_name=project_name,
            timeout_seconds=timeout_seconds,
        )
        if _int_from_object(down.get('exit_code', 1), 1) != 0:
            return {
                'exit_code': 1,
                'issues': ['temporal_recover_down_failed'],
                'details': down,
            }
        up = _docker_up(
            root=root,
            compose_file=compose_file,
            env_file=env_file,
            project_name=project_name,
            service_names=required_services,
            timeout_seconds=timeout_seconds,
        )
        if _int_from_object(up.get('exit_code', 1), 1) != 0:
            return {'exit_code': 1, 'issues': ['temporal_recover_up_failed'], 'details': up}
        ready = _wait_for_ready(
            compose_file=compose_file,
            env_file=env_file,
            project_name=project_name,
            required_services=required_services,
            timeout_seconds=timeout_seconds,
            require_healthy=True,
        )
        if not bool(ready.get('ready')):
            return {
                'exit_code': 1,
                'issues': ['temporal_recover_not_ready'],
                'details': {'down': down, 'up': up, 'ready': ready},
            }
        namespace_sync = _ensure_temporal_namespace(
            compose_file=compose_file,
            env_file=env_file,
            project_name=project_name,
            timeout_seconds=timeout_seconds,
            temporal_address=temporal_address,
            temporal_namespace=temporal_namespace,
            retention=temporal_namespace_retention,
            description=temporal_namespace_description,
            owner_email=temporal_namespace_owner_email,
            namespace_data=temporal_namespace_data,
            create_if_missing=True,
        )
        if _int_from_object(namespace_sync.get('exit_code', 1), 1) != 0:
            return {
                'exit_code': 1,
                'issues': ['temporal_namespace_ensure_failed'],
                'details': {'down': down, 'up': up, 'ready': ready, 'namespace': namespace_sync},
            }
        return {
            'exit_code': 0,
            'issues': [],
            'details': {'down': down, 'up': up, 'ready': ready, 'namespace': namespace_sync},
        }

    status = _collect_status(
        compose_file=compose_file,
        env_file=env_file,
        project_name=project_name,
        required_services=required_services,
        timeout_seconds=timeout_seconds,
    )
    code = 0 if bool(status.get('all_required_running')) else 1
    issues = [] if code == 0 else ['temporal_required_services_not_running']
    if action == 'doctor' and not bool(status.get('all_required_healthy')):
        code = 1
        issues.append('temporal_required_services_unhealthy')
    details: Dict[str, object] = {'status': status}
    if action == 'doctor' and bool(status.get('all_required_running')):
        namespace_probe = _ensure_temporal_namespace(
            compose_file=compose_file,
            env_file=env_file,
            project_name=project_name,
            timeout_seconds=timeout_seconds,
            temporal_address=temporal_address,
            temporal_namespace=temporal_namespace,
            retention=temporal_namespace_retention,
            description=temporal_namespace_description,
            owner_email=temporal_namespace_owner_email,
            namespace_data=temporal_namespace_data,
            create_if_missing=False,
        )
        details['namespace'] = namespace_probe
        if _int_from_object(namespace_probe.get('exit_code', 1), 1) != 0:
            code = 1
            issues.append('temporal_namespace_unavailable')
    return {'exit_code': code, 'issues': _dedupe_items(issues), 'details': details}


def _ensure_temporal_namespace(  # noqa: PLR0913
    *,
    compose_file: Path,
    env_file: Optional[Path],
    project_name: str,
    timeout_seconds: int,
    temporal_address: str,
    temporal_namespace: str,
    retention: str,
    description: str,
    owner_email: str,
    namespace_data: str,
    create_if_missing: bool,
) -> Dict[str, object]:
    """Ensure namespace exists and metadata is converged."""
    metadata_args = _namespace_metadata_args(
        retention=retention,
        description=description,
        owner_email=owner_email,
        namespace_data=namespace_data,
    )
    describe_command = [
        *_compose_base_args(
            compose_file=compose_file,
            env_file=env_file,
            project_name=project_name,
        ),
        'exec',
        '-T',
        'temporal',
        'tctl',
        '--address',
        temporal_address,
        '--ns',
        temporal_namespace,
        'namespace',
        'describe',
    ]
    describe = _safe_run_command(describe_command, timeout_seconds=timeout_seconds)
    describe_code = _int_from_object(describe.get('returncode', 1), 1)
    describe_stdout = str(describe.get('stdout') or '').strip()
    describe_stderr = str(describe.get('stderr') or '').strip()
    describe_text = '{0}\n{1}'.format(describe_stdout, describe_stderr)

    if describe_code == 0:
        update_command = [
            *_compose_base_args(
                compose_file=compose_file,
                env_file=env_file,
                project_name=project_name,
            ),
            'exec',
            '-T',
            'temporal',
            'tctl',
            '--address',
            temporal_address,
            '--ns',
            temporal_namespace,
            'namespace',
            'update',
            *metadata_args,
        ]
        update = _safe_run_command(update_command, timeout_seconds=timeout_seconds)
        update_code = _int_from_object(update.get('returncode', 1), 1)
        if update_code == 0:
            return {
                'exit_code': 0,
                'created': False,
                'updated': True,
                'namespace': temporal_namespace,
                'command': update_command,
                'describe_stdout': describe_stdout,
                'describe_stderr': describe_stderr,
                'stdout': str(update.get('stdout') or '').strip(),
                'stderr': str(update.get('stderr') or '').strip(),
            }
        return {
            'exit_code': 1,
            'created': False,
            'updated': False,
            'namespace': temporal_namespace,
            'command': update_command,
            'describe_stdout': describe_stdout,
            'describe_stderr': describe_stderr,
            'stdout': str(update.get('stdout') or '').strip(),
            'stderr': str(update.get('stderr') or '').strip(),
            'reason': 'namespace_update_failed',
        }

    if not _looks_like_namespace_not_found(describe_text):
        return {
            'exit_code': 1,
            'created': False,
            'updated': False,
            'namespace': temporal_namespace,
            'command': describe_command,
            'stdout': describe_stdout,
            'stderr': describe_stderr,
            'reason': 'namespace_describe_failed',
        }

    if not create_if_missing:
        return {
            'exit_code': 1,
            'created': False,
            'updated': False,
            'namespace': temporal_namespace,
            'command': describe_command,
            'stdout': describe_stdout,
            'stderr': describe_stderr,
            'reason': 'namespace_missing',
        }

    register_command = [
        *_compose_base_args(
            compose_file=compose_file,
            env_file=env_file,
            project_name=project_name,
        ),
        'exec',
        '-T',
        'temporal',
        'tctl',
        '--address',
        temporal_address,
        '--ns',
        temporal_namespace,
        'namespace',
        'register',
        *metadata_args,
    ]
    register = _safe_run_command(register_command, timeout_seconds=timeout_seconds)
    register_code = _int_from_object(register.get('returncode', 1), 1)
    if register_code == 0:
        return {
            'exit_code': 0,
            'created': True,
            'updated': False,
            'namespace': temporal_namespace,
            'command': register_command,
            'stdout': str(register.get('stdout') or '').strip(),
            'stderr': str(register.get('stderr') or '').strip(),
        }
    return {
        'exit_code': 1,
        'created': False,
        'updated': False,
        'namespace': temporal_namespace,
        'command': register_command,
        'stdout': str(register.get('stdout') or '').strip(),
        'stderr': str(register.get('stderr') or '').strip(),
        'reason': 'namespace_register_failed',
    }


def _namespace_metadata_args(
    *,
    retention: str,
    description: str,
    owner_email: str,
    namespace_data: str,
) -> List[str]:
    """Build namespace metadata args for tctl register/update."""
    args: List[str] = []
    if str(description).strip():
        args.extend(['--description', str(description).strip()])
    if str(owner_email).strip():
        args.extend(['--owner_email', str(owner_email).strip()])
    if str(retention).strip():
        args.extend(['--retention', str(retention).strip()])
    if str(namespace_data).strip():
        args.extend(['--namespace_data', str(namespace_data).strip()])
    return args


def _looks_like_namespace_not_found(text: str) -> bool:
    """Return True when namespace describe output indicates missing namespace."""
    raw = str(text or '').strip().lower()
    if not raw:
        return False
    needles = (
        'namespace does not exist',
        'namespace not found',
        'statuscode.not_found',
        'code=not_found',
    )
    return any(token in raw for token in needles)


def _probe_default_namespace_isolation(  # noqa: PLR0913
    *,
    compose_file: Path,
    env_file: Optional[Path],
    project_name: str,
    timeout_seconds: int,
    temporal_address: str,
) -> Dict[str, object]:
    """Probe default namespace to prevent schedule/workflow drift."""
    schedule_command = [
        *_compose_base_args(
            compose_file=compose_file,
            env_file=env_file,
            project_name=project_name,
        ),
        'exec',
        '-T',
        'temporal',
        'tctl',
        '--address',
        str(temporal_address),
        '--ns',
        temporal_governance.DEFAULT_NAMESPACE,
        'schedule',
        'list',
    ]
    workflow_command = [
        *_compose_base_args(
            compose_file=compose_file,
            env_file=env_file,
            project_name=project_name,
        ),
        'exec',
        '-T',
        'temporal',
        'tctl',
        '--address',
        str(temporal_address),
        '--ns',
        temporal_governance.DEFAULT_NAMESPACE,
        'wf',
        'listall',
        '--open',
        '--print_json',
    ]
    schedule_result = _safe_run_command(schedule_command, timeout_seconds=timeout_seconds)
    workflow_result = _safe_run_command(workflow_command, timeout_seconds=timeout_seconds)
    schedule_stdout = str(schedule_result.get('stdout') or '').strip()
    schedule_stderr = str(schedule_result.get('stderr') or '').strip()
    workflow_stdout = str(workflow_result.get('stdout') or '').strip()
    workflow_stderr = str(workflow_result.get('stderr') or '').strip()
    schedule_code = _int_from_object(schedule_result.get('returncode', 1), 1)
    workflow_code = _int_from_object(workflow_result.get('returncode', 1), 1)
    schedule_ids = (
        temporal_governance.parse_schedule_list_ids(schedule_stdout) if schedule_code == 0 else []
    )
    open_workflow_ids = (
        temporal_governance.parse_open_workflow_ids_json(workflow_stdout)
        if workflow_code == 0
        else []
    )
    checked = schedule_code == 0 and workflow_code == 0
    healthy = checked and not schedule_ids and not open_workflow_ids
    return {
        'checked': checked,
        'healthy': healthy,
        'not_applicable': False,
        'default_namespace': temporal_governance.DEFAULT_NAMESPACE,
        'schedule_count': len(schedule_ids),
        'schedule_ids': schedule_ids,
        'open_workflow_count': len(open_workflow_ids),
        'open_workflow_ids': open_workflow_ids,
        'schedule_command': schedule_command,
        'schedule_returncode': schedule_code,
        'schedule_stdout': schedule_stdout,
        'schedule_stderr': schedule_stderr,
        'workflow_command': workflow_command,
        'workflow_returncode': workflow_code,
        'workflow_stdout': workflow_stdout,
        'workflow_stderr': workflow_stderr,
    }


def _collect_status(
    *,
    compose_file: Path,
    env_file: Optional[Path],
    project_name: str,
    required_services: Sequence[str],
    timeout_seconds: int,
) -> Dict[str, object]:
    """Collect aggregate status for Temporal services."""
    service_statuses: Dict[str, Dict[str, object]] = {}
    for service_name in required_services:
        service_statuses[service_name] = _collect_service_status(
            service_name=service_name,
            compose_file=compose_file,
            env_file=env_file,
            project_name=project_name,
            timeout_seconds=timeout_seconds,
        )
    missing = [name for name, row in service_statuses.items() if not bool(row.get('exists'))]
    non_running = [name for name, row in service_statuses.items() if not bool(row.get('running'))]
    unhealthy = [name for name, row in service_statuses.items() if not bool(row.get('healthy'))]
    return {
        'required_services': list(required_services),
        'service_statuses': service_statuses,
        'missing_required_services': missing,
        'non_running_required_services': non_running,
        'unhealthy_required_services': unhealthy,
        'all_required_running': bool(service_statuses) and not non_running,
        'all_required_healthy': bool(service_statuses) and not unhealthy,
    }


def _collect_service_status(  # noqa: PLR0913
    *,
    service_name: str,
    compose_file: Path,
    env_file: Optional[Path],
    project_name: str,
    timeout_seconds: int,
) -> Dict[str, object]:
    """Collect per-service compose status."""
    status = {
        'service_name': service_name,
        'container_id': '',
        'container_name': '',
        'exists': False,
        'running': False,
        'healthy': False,
        'state_status': 'missing',
        'health_status': 'unknown',
    }
    probe = _safe_run_command(
        [
            *_compose_base_args(
                compose_file=compose_file,
                env_file=env_file,
                project_name=project_name,
            ),
            'ps',
            '--all',
            '-q',
            service_name,
        ],
        timeout_seconds=timeout_seconds,
    )
    if _int_from_object(probe.get('returncode', 1), 1) != 0:
        return status
    container_ids = [
        line.strip() for line in str(probe.get('stdout') or '').splitlines() if line.strip()
    ]
    if not container_ids:
        return status
    container_id = container_ids[0]
    status['container_id'] = container_id

    name_probe = _safe_run_command(
        ['docker', 'inspect', container_id, '--format', '{{.Name}}'],
        timeout_seconds=timeout_seconds,
    )
    if _int_from_object(name_probe.get('returncode', 1), 1) == 0:
        status['container_name'] = str(name_probe.get('stdout') or '').strip().lstrip('/')

    inspect = _safe_run_command(
        ['docker', 'inspect', container_id, '--format', '{{json .State}}'],
        timeout_seconds=timeout_seconds,
    )
    if _int_from_object(inspect.get('returncode', 1), 1) != 0:
        return status
    raw = str(inspect.get('stdout') or '').strip()
    try:
        payload = json.loads(raw) if raw else {}
    except ValueError:
        payload = {}
    running = bool(payload.get('Running'))
    health = payload.get('Health') or {}
    health_status = str(health.get('Status') or 'none')
    status.update(
        {
            'exists': True,
            'running': running,
            'healthy': running and health_status in {'healthy', 'none'},
            'state_status': str(payload.get('Status') or ('running' if running else 'unknown')),
            'health_status': health_status,
        }
    )
    return status


def _probe_cluster_health(  # noqa: PLR0913
    *,
    compose_file: Path,
    env_file: Optional[Path],
    project_name: str,
    timeout_seconds: int,
    temporal_address: str,
) -> Dict[str, object]:
    """Probe Temporal cluster health via CLI with tolerant fallback."""
    command = [
        *_compose_base_args(
            compose_file=compose_file, env_file=env_file, project_name=project_name
        ),
        'exec',
        '-T',
        'temporal',
        'tctl',
        '--address',
        str(temporal_address),
        'cluster',
        'health',
    ]
    result = _safe_run_command(command, timeout_seconds=timeout_seconds)
    stdout = str(result.get('stdout') or '').strip()
    stderr = str(result.get('stderr') or '').strip()
    combined = '{0}\n{1}'.format(stdout, stderr).lower()
    code = _int_from_object(result.get('returncode', 1), 1)
    if code == 0:
        return {
            'checked': True,
            'healthy': 'serving' in combined or not bool(stderr),
            'not_applicable': False,
            'reason': '',
            'command': command,
            'stdout': stdout,
            'stderr': stderr,
            'returncode': code,
        }

    missing_cli = (
        ('not found' in combined)
        or ('no such file' in combined)
        or ('executable file not found' in combined)
    )
    if missing_cli:
        return {
            'checked': False,
            'healthy': False,
            'not_applicable': True,
            'reason': 'tctl_unavailable',
            'command': command,
            'stdout': stdout,
            'stderr': stderr,
            'returncode': code,
        }
    return {
        'checked': True,
        'healthy': False,
        'not_applicable': False,
        'reason': 'cluster_health_check_failed',
        'command': command,
        'stdout': stdout,
        'stderr': stderr,
        'returncode': code,
    }


def _probe_task_queue_pollers(  # noqa: PLR0913
    *,
    compose_file: Path,
    env_file: Optional[Path],
    project_name: str,
    timeout_seconds: int,
    temporal_address: str,
    temporal_namespace: str,
    task_queue: str,
    min_workflow_pollers: int,
    min_activity_pollers: int,
) -> Dict[str, object]:
    """Probe workflow/activity task queue pollers for Temporal worker readiness."""
    workflow_command = [
        *_compose_base_args(
            compose_file=compose_file, env_file=env_file, project_name=project_name
        ),
        'exec',
        '-T',
        'temporal',
        'tctl',
        '--address',
        temporal_address,
        '--ns',
        temporal_namespace,
        'taskqueue',
        'describe',
        '--taskqueue',
        task_queue,
        '--taskqueuetype',
        'workflow',
    ]
    activity_command = [
        *_compose_base_args(
            compose_file=compose_file, env_file=env_file, project_name=project_name
        ),
        'exec',
        '-T',
        'temporal',
        'tctl',
        '--address',
        temporal_address,
        '--ns',
        temporal_namespace,
        'taskqueue',
        'describe',
        '--taskqueue',
        task_queue,
        '--taskqueuetype',
        'activity',
    ]
    workflow_result = _safe_run_command(workflow_command, timeout_seconds=timeout_seconds)
    activity_result = _safe_run_command(activity_command, timeout_seconds=timeout_seconds)
    workflow_stdout = str(workflow_result.get('stdout') or '').strip()
    workflow_stderr = str(workflow_result.get('stderr') or '').strip()
    activity_stdout = str(activity_result.get('stdout') or '').strip()
    activity_stderr = str(activity_result.get('stderr') or '').strip()
    workflow_code = _int_from_object(workflow_result.get('returncode', 1), 1)
    activity_code = _int_from_object(activity_result.get('returncode', 1), 1)
    checked = workflow_code == 0 and activity_code == 0
    workflow_count = _count_task_queue_pollers(workflow_stdout) if workflow_code == 0 else 0
    activity_count = _count_task_queue_pollers(activity_stdout) if activity_code == 0 else 0
    combined = '\n'.join(
        [
            workflow_stdout,
            workflow_stderr,
            activity_stdout,
            activity_stderr,
        ]
    ).lower()
    missing_cli = _looks_like_missing_tctl(combined)
    healthy = (
        checked
        and workflow_count >= int(min_workflow_pollers)
        and activity_count >= int(min_activity_pollers)
    )
    reason = ''
    if not checked:
        reason = 'tctl_unavailable' if missing_cli else 'task_queue_probe_failed'
    elif not healthy:
        reason = 'insufficient_pollers'
    return {
        'checked': checked,
        'healthy': healthy,
        'not_applicable': bool(missing_cli and not checked),
        'reason': reason,
        'task_queue': str(task_queue),
        'temporal_address': str(temporal_address),
        'temporal_namespace': str(temporal_namespace),
        'workflow_poller_count': int(workflow_count),
        'activity_poller_count': int(activity_count),
        'min_workflow_pollers': int(min_workflow_pollers),
        'min_activity_pollers': int(min_activity_pollers),
        'workflow_command': workflow_command,
        'workflow_returncode': workflow_code,
        'workflow_stdout': workflow_stdout,
        'workflow_stderr': workflow_stderr,
        'activity_command': activity_command,
        'activity_returncode': activity_code,
        'activity_stdout': activity_stdout,
        'activity_stderr': activity_stderr,
    }


def _count_task_queue_pollers(raw_stdout: str) -> int:
    """Count task queue poller rows from tctl taskqueue describe output."""
    count = 0
    for raw_line in str(raw_stdout or '').splitlines():
        line = _ANSI_ESCAPE_RE.sub('', raw_line).strip()
        if not line:
            continue
        upper = line.upper()
        if 'POLLER IDENTITY' in upper or 'LAST ACCESS TIME' in upper:
            continue
        if '|' not in line:
            continue
        left = line.split('|', 1)[0].strip()
        if left:
            count += 1
    return count


def _looks_like_missing_tctl(text: str) -> bool:
    """Return True when command output indicates missing Temporal CLI."""
    token = str(text or '').lower()
    return (
        ('not found' in token)
        or ('no such file' in token)
        or ('executable file not found' in token)
    )


def _collect_runtime_fact_summary(  # noqa: PLR0913
    *,
    compose_file: Path,
    env_file: Optional[Path],
    project_name: str,
    timeout_seconds: int,
    runtime_fact_path: Path,
    max_rows: int,
    max_age_hours: int,
    temporal_address: str,
    temporal_namespace: str,
) -> Dict[str, object]:
    """Collect recent temporal runtime facts and workflow status summary."""
    rows, runtime_facts = _load_runtime_rows(path=runtime_fact_path, max_rows=max_rows)
    summary: Dict[str, object] = {
        'available': bool(runtime_facts.get('available')),
        'requested_runtime_fact_path': str(runtime_fact_path),
        'runtime_fact_source': str(runtime_facts.get('source') or '').strip(),
        'runtime_fact_path': str(runtime_facts.get('path') or runtime_fact_path),
        'chronicle_path': str(runtime_facts.get('chronicle_path') or ''),
        'fallback_used': bool(runtime_facts.get('fallback_used')),
        'rows_analyzed': len(rows),
        'rows_filtered_by_age': 0,
        'submitted_count': 0,
        'submission_failure_count': 0,
        'submission_failure_reasons': {},
        'workflow_status_counts': {},
        'workflow_status_counts_by_job': {},
        'timed_out_count': 0,
        'timed_out_workflow_ids': [],
        'workflow_duration_seconds': {'count': 0},
        'workflow_duration_seconds_by_job': {},
        'workflows': [],
    }
    if not rows:
        return summary

    if int(max_age_hours) > 0:
        fresh_rows: List[Dict[str, object]] = []
        dropped = 0
        now = datetime.now(timezone.utc)
        max_age_seconds = int(max_age_hours) * 3600
        for row in rows:
            row_ts = _extract_runtime_fact_row_timestamp(row)
            if row_ts is None:
                fresh_rows.append(row)
                continue
            age_seconds = (now - row_ts).total_seconds()
            if age_seconds <= float(max_age_seconds):
                fresh_rows.append(row)
            else:
                dropped += 1
        rows = fresh_rows
        summary['rows_filtered_by_age'] = dropped
        summary['rows_analyzed'] = len(rows)
        if not rows:
            return summary

    reason_counts: Dict[str, int] = {}
    workflow_ids: List[str] = []
    workflow_sources: Dict[str, str] = {}
    submitted = 0
    submit_failures = 0
    for row in rows:
        runtime_fact_row = temporal_domain.normalize_runtime_fact_row(row)
        if not bool(runtime_fact_row.get('submitted')):
            submit_failures += 1
            reason = str(runtime_fact_row.get('reason') or 'unknown')
            reason_counts[reason] = int(reason_counts.get(reason, 0)) + 1
            continue
        submitted += 1
        workflow_id = str(runtime_fact_row.get('workflow_id') or '').strip()
        if workflow_id and workflow_id not in workflow_ids:
            workflow_ids.append(workflow_id)
        source_job_name = str(runtime_fact_row.get('source_job_name') or '').strip()
        if workflow_id and source_job_name and workflow_id not in workflow_sources:
            workflow_sources[workflow_id] = source_job_name

    status_counts: Dict[str, int] = {}
    status_counts_by_job: Dict[str, Dict[str, int]] = {}
    timed_out_workflow_ids: List[str] = []
    workflow_duration_values: List[float] = []
    workflow_duration_values_by_job: Dict[str, List[float]] = {}
    workflows: List[Dict[str, object]] = []
    for workflow_id in workflow_ids:
        workflow = _probe_workflow_execution(
            compose_file=compose_file,
            env_file=env_file,
            project_name=project_name,
            timeout_seconds=timeout_seconds,
            temporal_address=temporal_address,
            workflow_id=workflow_id,
            temporal_namespace=temporal_namespace,
        )
        source_job_name = str(workflow_sources.get(workflow_id) or '').strip()
        if source_job_name:
            workflow['source_job_name'] = source_job_name
        status = str(workflow.get('status') or 'unknown')
        status_counts[status] = int(status_counts.get(status, 0)) + 1
        job_name = source_job_name or 'unknown'
        if job_name not in status_counts_by_job:
            status_counts_by_job[job_name] = {}
        job_counts = status_counts_by_job[job_name]
        job_counts[status] = int(job_counts.get(status, 0)) + 1
        if _is_timed_out_status(status):
            timed_out_workflow_ids.append(str(workflow.get('workflow_id') or workflow_id))
        duration_seconds = _workflow_duration_seconds(workflow)
        if duration_seconds is not None:
            workflow['duration_seconds'] = duration_seconds
            workflow_duration_values.append(duration_seconds)
            workflow_duration_values_by_job.setdefault(job_name, []).append(duration_seconds)
        workflows.append(workflow)

    summary['submitted_count'] = submitted
    summary['submission_failure_count'] = submit_failures
    summary['submission_failure_reasons'] = reason_counts
    summary['workflow_status_counts'] = status_counts
    summary['workflow_status_counts_by_job'] = status_counts_by_job
    summary['timed_out_count'] = len(timed_out_workflow_ids)
    summary['timed_out_workflow_ids'] = timed_out_workflow_ids
    summary['workflow_duration_seconds'] = _summarize_duration_seconds(workflow_duration_values)
    summary['workflow_duration_seconds_by_job'] = {
        job: _summarize_duration_seconds(values)
        for job, values in workflow_duration_values_by_job.items()
    }
    summary['workflows'] = workflows
    return summary


def _extract_runtime_fact_row_timestamp(row: Dict[str, object]) -> Optional[datetime]:
    """Return UTC timestamp for one runtime fact row when available."""
    return cast(Optional[datetime], temporal_domain.runtime_fact_row_timestamp(row))


def _parse_utc_timestamp(raw: object) -> Optional[datetime]:
    """Parse supported UTC timestamp strings."""
    text = str(raw or '').strip()
    if not text:
        return None
    formats = ('%Y-%m-%dT%H:%M:%SZ', '%Y-%m-%dT%H:%M:%S.%fZ')
    for fmt in formats:
        try:
            return datetime.strptime(text, fmt).replace(tzinfo=timezone.utc)
        except ValueError:
            continue
    return None


def _extract_source_job_name(row: Dict[str, object]) -> str:
    """Extract source job name from one runtime fact row."""
    runtime_fact_row = temporal_domain.normalize_runtime_fact_row(row)
    return str(runtime_fact_row.get('source_job_name') or '').strip()


def _is_timed_out_status(status: str) -> bool:
    """Return True when workflow status indicates timeout."""
    token = ''.join(ch for ch in str(status or '').strip().lower() if ch.isalnum())
    return token in {'timedout', 'timeout'}


def _workflow_duration_seconds(workflow: Dict[str, object]) -> Optional[float]:
    """Return workflow duration seconds when both start/close timestamps exist."""
    started_at = _parse_utc_timestamp(workflow.get('start_time'))
    closed_at = _parse_utc_timestamp(workflow.get('close_time'))
    if started_at is None or closed_at is None:
        return None
    duration = (closed_at - started_at).total_seconds()
    if duration < 0:
        return None
    return round(float(duration), 3)


def _summarize_duration_seconds(values: Sequence[float]) -> Dict[str, object]:
    """Summarize duration samples with robust percentiles."""
    numbers = sorted(float(value) for value in values if float(value) >= 0.0)
    if not numbers:
        return {'count': 0}
    count = len(numbers)
    p50_index = int(math.ceil(0.50 * count) - 1)
    p95_index = int(math.ceil(0.95 * count) - 1)
    p50_index = min(max(p50_index, 0), count - 1)
    p95_index = min(max(p95_index, 0), count - 1)
    average = sum(numbers) / float(count)
    return {
        'count': count,
        'min': round(numbers[0], 3),
        'p50': round(numbers[p50_index], 3),
        'p95': round(numbers[p95_index], 3),
        'max': round(numbers[-1], 3),
        'avg': round(average, 3),
    }


def _load_runtime_rows(
    *,
    path: Path,
    max_rows: int,
) -> Tuple[List[Dict[str, object]], Dict[str, object]]:
    """Load Temporal runtime facts from chronicle first, then runtime fact fallback."""
    return cast(
        Tuple[List[Dict[str, object]], Dict[str, object]],
        chronicle_runtime.resolve_runtime_fact_rows(
            root=repo_root(),
            runtime='temporal',
            fallback_path=path,
            max_rows=max_rows,
            fallback_loader=_load_runtime_fact_fallback_rows,
            fallback_source='runtime_fact',
        ),
    )


def _load_runtime_fact_fallback_rows(path: Path, max_rows: int) -> List[Dict[str, object]]:
    """Load legacy runtime fact rows from JSONL fallback."""
    return cast(
        List[Dict[str, object]],
        temporal_domain.load_runtime_fact_rows(
            path=path,
            max_rows=max_rows,
            read_lines_fn=read_lines,
        ),
    )


def _probe_workflow_execution(  # noqa: PLR0913
    *,
    compose_file: Path,
    env_file: Optional[Path],
    project_name: str,
    timeout_seconds: int,
    temporal_address: str,
    workflow_id: str,
    temporal_namespace: str,
) -> Dict[str, object]:
    """Probe one workflow execution status by workflow id."""
    command = [
        *_compose_base_args(
            compose_file=compose_file,
            env_file=env_file,
            project_name=project_name,
        ),
        'exec',
        '-T',
        'temporal',
        'tctl',
        '--address',
        str(temporal_address),
        '--ns',
        temporal_namespace,
        'workflow',
        'describe',
        '-w',
        str(workflow_id),
    ]
    result = _safe_run_command(command, timeout_seconds=timeout_seconds)
    code = _int_from_object(result.get('returncode', 1), 1)
    stdout = str(result.get('stdout') or '').strip()
    stderr = str(result.get('stderr') or '').strip()
    if code != 0:
        return {
            'workflow_id': str(workflow_id),
            'status': 'unknown',
            'error': stderr or stdout or 'describe_failed',
        }
    try:
        payload = json.loads(stdout) if stdout else {}
    except ValueError:
        payload = {}
    info = payload.get('workflowExecutionInfo') if isinstance(payload, dict) else {}
    if not isinstance(info, dict):
        info = {}
    execution = info.get('execution')
    if not isinstance(execution, dict):
        execution = {}
    return {
        'workflow_id': str(execution.get('workflowId') or workflow_id),
        'run_id': str(execution.get('runId') or ''),
        'status': str(info.get('status') or 'unknown'),
        'start_time': str(info.get('startTime') or ''),
        'close_time': str(info.get('closeTime') or ''),
        'history_length': str(info.get('historyLength') or ''),
        'error': '',
    }


def _wait_for_ready(  # noqa: PLR0913
    *,
    compose_file: Path,
    env_file: Optional[Path],
    project_name: str,
    required_services: Sequence[str],
    timeout_seconds: int,
    require_healthy: bool,
) -> Dict[str, object]:
    """Poll until required services are ready."""
    timeout = max(1, int(timeout_seconds))
    deadline = time.monotonic() + float(timeout)
    last_status: Dict[str, object] = {}
    while True:
        last_status = _collect_status(
            compose_file=compose_file,
            env_file=env_file,
            project_name=project_name,
            required_services=required_services,
            timeout_seconds=timeout,
        )
        if bool(last_status.get('all_required_running')) and (
            not require_healthy or bool(last_status.get('all_required_healthy'))
        ):
            return {'ready': True, 'status': last_status}
        if time.monotonic() >= deadline:
            break
        time.sleep(2.0)
    return {'ready': False, 'status': last_status}


def _docker_up(  # noqa: PLR0913
    *,
    root: Path,
    compose_file: Path,
    env_file: Optional[Path],
    project_name: str,
    service_names: Sequence[str],
    timeout_seconds: int,
) -> Dict[str, object]:
    """Run docker compose up for Temporal stack."""
    services = [str(item).strip() for item in service_names if str(item).strip()]
    if not services:
        return {'exit_code': 1, 'issues': ['temporal_services_missing']}
    command = [
        *_compose_base_args(
            compose_file=compose_file, env_file=env_file, project_name=project_name
        ),
        'up',
        '-d',
        '--remove-orphans',
        *services,
    ]
    result = _safe_run_command(command, cwd=root, timeout_seconds=timeout_seconds)
    code = _int_from_object(result.get('returncode', 1), 1)
    return {
        'exit_code': code,
        'issues': [] if code == 0 else ['temporal_compose_up_failed'],
        'command': command,
        'stdout': result.get('stdout', ''),
        'stderr': result.get('stderr', ''),
    }


def _docker_down(
    *,
    root: Path,
    compose_file: Path,
    env_file: Optional[Path],
    project_name: str,
    timeout_seconds: int,
) -> Dict[str, object]:
    """Run docker compose down for Temporal stack."""
    command = [
        *_compose_base_args(
            compose_file=compose_file, env_file=env_file, project_name=project_name
        ),
        'down',
        '--remove-orphans',
    ]
    result = _safe_run_command(command, cwd=root, timeout_seconds=timeout_seconds)
    code = _int_from_object(result.get('returncode', 1), 1)
    return {
        'exit_code': code,
        'issues': [] if code == 0 else ['temporal_compose_down_failed'],
        'command': command,
        'stdout': result.get('stdout', ''),
        'stderr': result.get('stderr', ''),
    }


def _probe_docker(*, timeout_seconds: int) -> Dict[str, object]:
    """Probe docker daemon and compose availability."""
    docker_path = find_executable('docker')
    if not docker_path:
        return {'available': False, 'compose_available': False, 'reason': 'docker_not_found'}
    compose = _safe_run_command(['docker', 'compose', 'version'], timeout_seconds=timeout_seconds)
    info = _safe_run_command(['docker', 'info'], timeout_seconds=timeout_seconds)
    compose_available = _int_from_object(compose.get('returncode', 1), 1) == 0
    daemon_ready = _int_from_object(info.get('returncode', 1), 1) == 0
    return {
        'available': compose_available and daemon_ready,
        'compose_available': compose_available,
        'reason': '' if compose_available and daemon_ready else 'docker_unavailable',
        'docker_path': docker_path,
    }


def _resolve_required_services(*, raw: object) -> List[str]:
    """Resolve required service list with defaults."""
    candidates: List[str] = []
    if isinstance(raw, str):
        candidates.extend(token.strip() for token in raw.split(','))
    elif isinstance(raw, (list, tuple, set)):
        for item in raw:
            candidates.extend(str(item).strip().split(','))
    if not candidates:
        candidates = list(TEMPORAL_REQUIRED_SERVICES)
    ordered: List[str] = []
    for candidate in candidates:
        normalized = str(candidate).strip()
        if normalized and normalized not in ordered:
            ordered.append(normalized)
    for service in TEMPORAL_REQUIRED_SERVICES:
        if service not in ordered:
            ordered.append(service)
    return ordered


def _compose_base_args(
    *,
    compose_file: Path,
    env_file: Optional[Path],
    project_name: str,
) -> List[str]:
    """Build docker compose base arguments."""
    args = ['docker', 'compose', '--project-name', project_name, '-f', str(compose_file)]
    if env_file is not None and env_file.exists():
        args.extend(['--env-file', str(env_file)])
    return args


def _safe_run_command(
    command: List[str],
    *,
    cwd: Optional[Path] = None,
    timeout_seconds: int,
) -> Dict[str, object]:
    """Run subprocess safely and capture output."""
    try:
        result = run_command(
            command,
            cwd=cwd,
            capture_output=True,
            check=False,
            timeout=float(timeout_seconds),
        )
    except OSError as exc:
        return {'returncode': 127, 'stdout': '', 'stderr': str(exc)}
    except Exception as exc:  # pragma: no cover - defensive
        return {'returncode': 1, 'stdout': '', 'stderr': str(exc)}
    return {
        'returncode': int(result.returncode),
        'stdout': str(result.stdout or ''),
        'stderr': str(result.stderr or ''),
    }


def _dedupe_items(items: Sequence[str]) -> List[str]:
    """Return stable deduplicated list."""
    return cast(List[str], dedupe_preserve_order(items))


def _utc_now() -> str:
    """Return UTC timestamp."""
    return datetime.now(timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ')


# ============================================================================
# Main
# ============================================================================


def main() -> int:
    """Run CLI app."""
    return cast(int, run_app(app))


if __name__ == '__main__':
    raise SystemExit(main())
