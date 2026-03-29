"""Canonical catalog and target discovery for mature external quality tools."""

# ============================================================================
# Imports
# ============================================================================

import json
from pathlib import Path
from typing import Callable
from typing import Dict
from typing import List
from typing import Optional
from typing import Set
from typing import Tuple

from di_effect_tooling.process.commands import find_executable

# ============================================================================
# Config
# ============================================================================

QUALITY_EXTERNAL_TOOL_CATALOG = (
    {
        'name': 'actionlint',
        'category': 'linter',
        'target_kind': 'github-workflows',
        'target_selector': 'workflow',
        'auto_fix': False,
        'runtime_probe': True,
        'entrypoints': (
            'scripts.maintenance.style_opportunity_autopilot',
            'scripts.maintenance.hosted_ci_validation',
            'scripts.run.run_quality_advisory_audits',
            'scripts.maintenance.manage_autonomy_runtime',
        ),
        'skip_messages': {
            'no_targets': 'Advisory: GitHub workflow lint skipped (no workflow targets).',
            'unavailable': 'Advisory: GitHub workflow lint skipped (actionlint unavailable).',
        },
        'advisory': {
            'mode': 'aggregate_paths',
            'label': 'Advisory: GitHub workflow lint',
            'failure_name': 'actionlint',
            'command_prefix': ('actionlint',),
            'target_mode': 'absolute',
        },
    },
    {
        'name': 'glab',
        'category': 'validator',
        'target_kind': 'gitlab-pipelines',
        'target_selector': 'gitlab-ci',
        'auto_fix': False,
        'runtime_probe': True,
        'entrypoints': (
            'scripts.maintenance.gitlab_ci_validation',
            'scripts.maintenance.hosted_ci_validation',
            'scripts.run.run_gitlab_ci_local',
            'scripts.run.run_quality_advisory_audits',
        ),
        'skip_messages': {
            'no_targets': 'Advisory: GitLab CI validation skipped (no pipeline targets).',
            'unavailable': 'Advisory: GitLab CI validation skipped (glab unavailable).',
        },
        'advisory': {
            'mode': 'gitlab_validation',
            'label_template': 'Advisory: GitLab CI validation ({target})',
            'failure_name_template': 'gitlab-ci-validate:{target}',
            'validator': 'glab',
            'dry_run': True,
            'include_jobs': True,
            'ref': '',
            'extra_args': (),
        },
    },
    {
        'name': 'hadolint',
        'category': 'linter',
        'target_kind': 'dockerfiles',
        'target_selector': 'dockerfile',
        'auto_fix': False,
        'runtime_probe': True,
        'entrypoints': (
            'scripts.maintenance.style_opportunity_autopilot',
            'scripts.run.run_quality_advisory_audits',
            'scripts.maintenance.manage_autonomy_runtime',
        ),
        'skip_messages': {
            'no_targets': 'Advisory: Dockerfile lint skipped (no Dockerfile targets).',
            'unavailable': 'Advisory: Dockerfile lint skipped (hadolint unavailable).',
        },
        'advisory': {
            'mode': 'per_target_paths',
            'label_template': 'Advisory: Dockerfile lint ({target})',
            'failure_name_template': 'hadolint:{target}',
            'command_prefix': ('hadolint',),
            'target_mode': 'absolute',
        },
    },
    {
        'name': 'shfmt',
        'category': 'formatter',
        'target_kind': 'shell-scripts',
        'target_selector': 'shell',
        'auto_fix': True,
        'runtime_probe': True,
        'entrypoints': (
            'scripts.maintenance.style_opportunity_autopilot',
            'scripts.run.run_quality_advisory_audits',
            'scripts.maintenance.manage_autonomy_runtime',
        ),
        'skip_messages': {
            'no_targets': 'Advisory: shell format drift skipped (no shell targets).',
            'unavailable': 'Advisory: shell format drift skipped (shfmt unavailable).',
        },
        'advisory': {
            'mode': 'aggregate_paths',
            'label': 'Advisory: shell format drift',
            'failure_name': 'shfmt',
            'command_prefix': ('shfmt', '-d'),
            'target_mode': 'absolute',
        },
    },
)
DEFAULT_GITLAB_PIPELINE_FILES = (
    Path('.gitlab-ci.yml'),
    Path('.config/ci/gitlab-ci.local.yml'),
    Path('.config/ci/gitlab-ci.local.matrix.yml'),
)
GITLAB_VALIDATOR_TOOL_NAMES = ('glab',)

# ============================================================================
# Helpers
# ============================================================================


def _list_workflow_style_targets(root: Path) -> List[Path]:
    """List repo-relative GitHub workflow files for style/audit checks."""
    workflows_dir = root / '.github' / 'workflows'
    if not workflows_dir.exists():
        return []
    seen: Set[str] = set()
    targets: List[Path] = []
    for pattern in ('*.yml', '*.yaml'):
        for path in workflows_dir.glob(pattern):
            if not path.is_file():
                continue
            rel = path.resolve().relative_to(root)
            rel_text = rel.as_posix()
            if rel_text in seen:
                continue
            seen.add(rel_text)
            targets.append(rel)
    return sorted(targets)


def _list_shell_style_targets(root: Path) -> List[Path]:
    """List repo-relative shell-script targets for style/audit checks."""
    seen: Set[str] = set()
    targets: List[Path] = []
    for base in (root / 'scripts', root / 'tools'):
        if not base.exists():
            continue
        for path in base.rglob('*.sh'):
            if not path.is_file():
                continue
            rel = path.resolve().relative_to(root)
            rel_text = rel.as_posix()
            if not (
                rel_text.startswith('scripts/')
                or (rel_text.startswith('tools/') and '/scripts/' in rel_text)
            ):
                continue
            if rel_text in seen:
                continue
            seen.add(rel_text)
            targets.append(rel)
    return sorted(targets)


def _list_dockerfile_style_targets(root: Path) -> List[Path]:
    """List repo-relative Dockerfile targets for style/audit checks."""
    tools_dir = root / 'tools'
    if not tools_dir.exists():
        return []
    seen: Set[str] = set()
    targets: List[Path] = []
    for path in tools_dir.rglob('Dockerfile*'):
        if not path.is_file():
            continue
        rel = path.resolve().relative_to(root)
        rel_text = rel.as_posix()
        if rel_text in seen:
            continue
        seen.add(rel_text)
        targets.append(rel)
    return sorted(targets)


def _list_gitlab_ci_targets(root: Path) -> List[Path]:
    """List repo-relative GitLab CI pipeline targets that exist."""
    targets: List[Path] = []
    for rel in DEFAULT_GITLAB_PIPELINE_FILES:
        if (root / rel).exists():
            targets.append(rel)
    return targets


def _gitlab_validator_available(
    name: str,
    *,
    resolver: Optional[Callable[[str], Optional[str]]] = None,
) -> bool:
    """Return True when a GitLab validator backend executable is available."""
    normalized = str(name or '').strip().lower()
    if normalized not in GITLAB_VALIDATOR_TOOL_NAMES:
        return False
    resolve = find_executable if resolver is None else resolver
    return bool(resolve(normalized))


def _available_gitlab_validators(
    *,
    resolver: Optional[Callable[[str], Optional[str]]] = None,
) -> Tuple[str, ...]:
    """Return available GitLab validator backends in preference order."""
    available = []
    for name in GITLAB_VALIDATOR_TOOL_NAMES:
        if _gitlab_validator_available(name, resolver=resolver):
            available.append(name)
    return tuple(available)


def _selector_targets(root: Path, selector: str) -> List[Path]:
    """Return targets for one selector key."""
    if selector == 'workflow':
        return _list_workflow_style_targets(root)
    if selector == 'shell':
        return _list_shell_style_targets(root)
    if selector == 'dockerfile':
        return _list_dockerfile_style_targets(root)
    if selector == 'gitlab-ci':
        return _list_gitlab_ci_targets(root)
    return []


def _external_quality_tool_available(
    name: str,
    *,
    resolver: Optional[Callable[[str], Optional[str]]] = None,
) -> bool:
    """Return True when one external quality tool executable is available."""
    normalized = str(name or '').strip().lower()
    if not normalized:
        return False
    resolve = find_executable if resolver is None else resolver
    return bool(resolve(normalized))


def _external_quality_tool_names() -> Tuple[str, ...]:
    """Return stable external quality tool names."""
    return tuple(str(item['name']) for item in QUALITY_EXTERNAL_TOOL_CATALOG)


def _external_quality_tool_definition(name: str) -> Dict[str, object]:
    """Return one raw external quality tool definition by name."""
    normalized = str(name or '').strip().lower()
    for item in QUALITY_EXTERNAL_TOOL_CATALOG:
        if str(item.get('name') or '').strip().lower() == normalized:
            return dict(item)
    return {}


def _external_quality_tool_catalog(root: Optional[Path] = None) -> List[Dict[str, object]]:
    """Return external quality tool metadata, optionally enriched with target counts."""
    rows: List[Dict[str, object]] = []
    for item in QUALITY_EXTERNAL_TOOL_CATALOG:
        row = {
            'name': str(item.get('name') or ''),
            'category': str(item.get('category') or ''),
            'target_kind': str(item.get('target_kind') or ''),
            'target_selector': str(item.get('target_selector') or ''),
            'auto_fix': bool(item.get('auto_fix')),
            'runtime_probe': bool(item.get('runtime_probe')),
            'entrypoints': list(item.get('entrypoints') or ()),
        }
        if root is not None:
            targets = _selector_targets(root, row['target_selector'])
            row['targets'] = [path.as_posix() for path in targets]
            row['target_count'] = len(targets)
            row['sample_targets'] = [path.as_posix() for path in targets[:5]]
        rows.append(row)
    return rows


def _external_audit_skip_message(name: str, *, no_targets: bool) -> str:
    """Return the canonical skip message for one external advisory audit."""
    definition = _external_quality_tool_definition(name)
    skip_messages = definition.get('skip_messages')
    if isinstance(skip_messages, dict):
        key = 'no_targets' if no_targets else 'unavailable'
        message = str(skip_messages.get(key) or '').strip()
        if message:
            return message
    suffix = 'no targets' if no_targets else 'tool unavailable'
    return 'Advisory: external quality audit skipped ({0}: {1}).'.format(name or 'unknown', suffix)


def _external_quality_tool_target_tokens(
    *,
    root: Path,
    targets: List[Path],
    target_mode: str,
) -> List[str]:
    """Return target command tokens for one advisory command shape."""
    if target_mode == 'relative':
        return [path.as_posix() for path in targets]
    return [str(root / path) for path in targets]


def _format_external_quality_tool_template(template: str, target: Path) -> str:
    """Format one advisory template with a stable target token."""
    return str(template or '').format(target=target.as_posix())


def _build_external_quality_tool_audits(
    *,
    root: Path,
    name: str,
    targets: List[Path],
) -> List[Tuple[str, List[str], str]]:
    """Build advisory audit rows for one external quality tool."""
    definition = _external_quality_tool_definition(name)
    advisory = definition.get('advisory')
    if not isinstance(advisory, dict):
        return []
    mode = str(advisory.get('mode') or '').strip().lower()
    target_mode = str(advisory.get('target_mode') or 'absolute').strip().lower() or 'absolute'
    command_prefix = [
        str(token).strip()
        for token in list(advisory.get('command_prefix') or ())
        if str(token).strip()
    ]
    if mode == 'aggregate_paths':
        label = str(advisory.get('label') or '').strip()
        failure_name = str(advisory.get('failure_name') or '').strip()
        if not label or not failure_name or not command_prefix:
            return []
        return [
            (
                label,
                [
                    *command_prefix,
                    *_external_quality_tool_target_tokens(
                        root=root, targets=targets, target_mode=target_mode
                    ),
                ],
                failure_name,
            )
        ]
    if mode == 'per_target_paths':
        label_template = str(advisory.get('label_template') or '').strip()
        failure_name_template = str(advisory.get('failure_name_template') or '').strip()
        if not label_template or not failure_name_template or not command_prefix:
            return []
        return [
            (
                _format_external_quality_tool_template(label_template, rel),
                [
                    *command_prefix,
                    *_external_quality_tool_target_tokens(
                        root=root, targets=[rel], target_mode=target_mode
                    ),
                ],
                _format_external_quality_tool_template(failure_name_template, rel),
            )
            for rel in targets
        ]
    if mode == 'gitlab_validation':
        from scripts.maintenance import gitlab_ci_validation

        label_template = str(advisory.get('label_template') or '').strip()
        failure_name_template = str(advisory.get('failure_name_template') or '').strip()
        validator = str(advisory.get('validator') or '').strip()
        if not label_template or not failure_name_template or not validator:
            return []
        return [
            (
                _format_external_quality_tool_template(label_template, rel),
                gitlab_ci_validation.build_gitlab_validation_command(
                    root=root,
                    validator=validator,
                    pipeline_file=rel.as_posix(),
                    dry_run=bool(advisory.get('dry_run')),
                    include_jobs=bool(advisory.get('include_jobs')),
                    ref=str(advisory.get('ref') or ''),
                    extra_args=tuple(advisory.get('extra_args') or ()),
                ),
                _format_external_quality_tool_template(failure_name_template, rel),
            )
            for rel in targets
        ]
    return []


def _plan_external_quality_tool_audits(
    root: Path,
    *,
    availability_checker: Optional[Callable[[str], bool]] = None,
) -> Tuple[List[Tuple[str, List[str], str]], List[str]]:
    """Plan advisory audits and skip messages from the shared external tool catalog."""
    audits: List[Tuple[str, List[str], str]] = []
    skipped: List[str] = []
    checker = (
        _external_quality_tool_available if availability_checker is None else availability_checker
    )
    for tool in _external_quality_tool_catalog(root):
        if not isinstance(tool, dict):
            continue
        name = str(tool.get('name') or '').strip().lower()
        targets = [Path(item) for item in tool.get('targets', []) if isinstance(item, str)]
        if not targets:
            skipped.append(_external_audit_skip_message(name, no_targets=True))
            continue
        if not checker(name):
            skipped.append(_external_audit_skip_message(name, no_targets=False))
            continue
        audits.extend(_build_external_quality_tool_audits(root=root, name=name, targets=targets))
    return audits, skipped


def _collect_docker_ci_toolchain_status(
    *,
    root: Path,
    runtime_selected: str,
    docker_status: Dict[str, object],
    compose_file: Path,
    env_file: Optional[Path],
    project_name: str,
    service_name: str,
    timeout_seconds: int,
    compose_base_args: Callable[..., List[str]],
    safe_run_command: Callable[..., Dict[str, object]],
    not_checked: Callable[..., Dict[str, object]],
    dedupe_order: Callable[[List[str]], List[str]],
) -> Dict[str, object]:
    """Collect docker CI-emulation readiness using the external tool catalog."""
    if runtime_selected != 'docker':
        return not_checked(reason='runtime_not_docker')
    runtime_service = {}
    service_statuses = docker_status.get('service_statuses')
    if isinstance(service_statuses, dict):
        runtime_service = service_statuses.get(service_name) or {}
    runtime_running = bool(runtime_service.get('running')) or bool(docker_status.get('running'))
    if not runtime_running:
        return not_checked(reason='runtime_container_not_running')

    base_tools = [
        'act',
        'docker',
        'just',
        'node',
        'npm',
        'npx',
        'gitlab-ci-local',
        'glci',
        'yq',
        'fd',
        'mypy',
        'ty',
    ]
    external_tools = list(_external_quality_tool_names())
    gitlab_validator_tools = list(GITLAB_VALIDATOR_TOOL_NAMES)
    probe_tools = dedupe_order(base_tools + external_tools + gitlab_validator_tools)
    probe_code = ''.join(
        [
            'import json, os, shutil;',
            'tools={0};'.format(json.dumps(probe_tools, ensure_ascii=True)),
            'external_quality_tools={0};'.format(json.dumps(external_tools, ensure_ascii=True)),
            'availability={name: bool(shutil.which(name)) for name in tools};',
            "sock='/var/run/docker.sock';",
            'socket_exists=os.path.exists(sock);',
            'socket_rw=os.access(sock, os.R_OK | os.W_OK);',
            "gitlab_available=availability.get('gitlab-ci-local') or availability.get('glci') or availability.get('npx');",
            "data={'checked': True, 'availability': availability, 'docker_socket_path': sock, 'docker_socket_exists': socket_exists, 'docker_socket_rw': socket_rw, 'gitlab_ci_local_available': bool(gitlab_available)};",
            "data['act_ready']=bool(availability.get('act') and availability.get('docker') and socket_rw);",
            "data['gitlab_ready']=bool(data['gitlab_ci_local_available'] and availability.get('docker') and socket_rw);",
            "data['type_gates_ready']=bool(availability.get('mypy') and availability.get('ty'));",
            "data['external_quality_tools']=external_quality_tools;",
            "data['external_quality_tools_ready']=bool(all(availability.get(name) for name in external_quality_tools));",
            "data['ci_emulation_ready']=bool(data['act_ready'] and data['gitlab_ready']);",
            'print(json.dumps(data, ensure_ascii=True))',
        ]
    )
    command = [
        *compose_base_args(
            compose_file=compose_file,
            env_file=env_file,
            project_name=project_name,
        ),
        'exec',
        '-T',
        service_name,
        'python',
        '-c',
        probe_code,
    ]
    result = safe_run_command(command, cwd=root, timeout_seconds=timeout_seconds)
    if int(result.get('returncode', 1)) != 0:
        return not_checked(
            reason='docker_compose_exec_failed',
            extras={
                'command': command,
                'stderr': result.get('stderr', ''),
                'stdout': result.get('stdout', ''),
            },
        )
    raw = str(result.get('stdout') or '').strip()
    if not raw:
        return not_checked(reason='empty_probe_output', extras={'command': command})
    try:
        payload = json.loads(raw.splitlines()[-1])
    except ValueError:
        return not_checked(
            reason='invalid_probe_json',
            extras={'command': command, 'stdout': raw},
        )
    if not isinstance(payload, dict):
        return not_checked(reason='invalid_probe_payload', extras={'command': command})
    availability = payload.get('availability')
    if not isinstance(availability, dict):
        availability = {}
    payload['gitlab_validator_backends'] = [
        name for name in GITLAB_VALIDATOR_TOOL_NAMES if bool(availability.get(name))
    ]
    payload['gitlab_validator_available'] = bool(payload['gitlab_validator_backends'])
    payload['command'] = command
    return payload
