"""Package-owned act CLI and runtime.

Responsibility: expose the canonical local GitHub Actions emulation CLI,
build act commands, and execute them with repo defaults.
Usage: invoke via `di-effect ci act`
or call `run(args)` from package workflows/tests.
Boundary: CLI binding plus act-specific command normalization and execution only.
"""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import Dict
from typing import List
from typing import Optional
from typing import Tuple

import di_effect_compat.runtime.attrs as attrs
from di_effect_tooling.cli.reporting.output import emit_line
from di_effect_tooling.cli.runtime_support.command import run_local_prepared_command
from di_effect_tooling.cli.runtime_support.config import CONFIG_OPTION
from di_effect_tooling.cli.runtime_support.config import CONFIG_SECTION_OPTION
from di_effect_tooling.cli.runtime_support.config import LOG_JSON_OPTION
from di_effect_tooling.cli.runtime_support.entrypoint import typer
from di_effect_tooling.cli.runtime_support.entrypoint import typer_app_main
from di_effect_tooling.process.commands.discovery import find_executable
from di_effect_tooling.process.commands.execution.run import run_command
from di_effect_tooling.process.commands.results.access import command_exit_code
from di_effect_tooling.repo.ci.emulation.local_changed_scope import (
    cleanup_local_changed_scope_files,
)
from di_effect_tooling.repo.ci.emulation.local_changed_scope import (
    local_changed_scope_manifest_env_bindings,
)
from di_effect_tooling.repo.ci.emulation.local_changed_scope import (
    local_changed_scope_manifest_env_key,
)
from di_effect_tooling.repo.ci.emulation.local_changed_scope import (
    local_changed_scope_manifest_mount,
)
from di_effect_tooling.repo.ci.emulation.local_changed_scope import (
    local_changed_scope_manifest_path,
)
from di_effect_tooling.repo.ci.emulation.local_changed_scope import (
    materialize_local_changed_scope_facts,
)
from di_effect_tooling.repo.runtime.arguments.namespace import RuntimeNamespace
from di_effect_tooling.repo.runtime.arguments.namespace import require_runtime_namespace
from di_effect_tooling.repo.runtime.paths.root import repo_root
from di_effect_tooling.runtime.shape import string_sequence

# ============================================================================
# Types and Constants
# ============================================================================

DEFAULTS = RuntimeNamespace(
    event='push',
    workflow='.config/ci/act.local.yml',
    job='',
    dry_run=False,
    verbose=False,
    actor='',
    pull=False,
    platform_image='ubuntu-latest=ghcr.io/catthehacker/ubuntu:act-latest',
    extra_args=None,
)
_BOOL_TRUE = frozenset({'1', 'true', 'yes', 'y', 'on'})
_BOOL_FALSE = frozenset({'0', 'false', 'no', 'n', 'off'})
_LOCAL_SCOPE_MANIFEST = Path('var') / 'tmp' / 'ci' / 'act' / 'governance-facts.json'
_LOCAL_SCOPE_PAYLOAD_ENV = 'DI_EFFECT_ACT_LOCAL_GOVERNANCE_FACTS_JSON'
_LOCAL_REQUIRED_MCP_SERVICES_ENV = 'DI_EFFECT_ACT_LOCAL_REQUIRED_MCP_SERVICES'
_ACT_CONTAINER_OPTIONS = '--container-options'

# ============================================================================
# CLI
# ============================================================================

app = typer.Typer(help='Run GitHub Actions locally with act.', add_completion=False)

EXTRA_ARGS_OPTION = typer.Option(
    DEFAULTS.extra_args,
    '--extra-arg',
    help='Additional act args (repeatable).',
)

RUNTIME_OPTION = typer.Option(
    None,
    '--runtime',
    help=(
        'Execution setting (repeatable): dry-run, verbose, pull, '
        'actor=<name>, platform-image=<mapping>.'
    ),
)


@app.command('run')
def command(
    ctx: typer.Context,
    event: str = typer.Option(
        DEFAULTS.event,
        '--event',
        help='GitHub event name passed to act (for example: push, pull_request, workflow_dispatch).',
    ),
    workflow: str = typer.Option(
        DEFAULTS.workflow,
        '--workflow',
        help='Workflow file path passed to act -W.',
    ),
    job: str = typer.Option(
        DEFAULTS.job,
        '--job',
        help='Optional job id passed to act -j.',
    ),
    runtime: Optional[List[str]] = RUNTIME_OPTION,
    extra_args: Optional[List[str]] = EXTRA_ARGS_OPTION,
    config_path: Optional[str] = CONFIG_OPTION,
    config_section: Optional[str] = CONFIG_SECTION_OPTION,
    log_json: bool = LOG_JSON_OPTION,
) -> int:
    """Run act with repository defaults."""
    return run_local_prepared_command(
        locals(),
        runner=run,
        post_prepare=_normalize_runtime_args,
    )


# ============================================================================
# Public API
# ============================================================================


def run(args: RuntimeNamespace) -> int:
    """Execute act with canonical repository defaults."""
    executable = find_executable('act')
    if not executable:
        emit_line('act is not available. Install from https://github.com/nektos/act.')
        emit_line('Container mode suggestion: run inside tools/autonomy runtime image.')
        return 127

    root = repo_root()
    prepared_args, cleanup_paths = _with_local_changed_scope_env(args, root=root)
    command = build_command(executable=executable, root=root, args=prepared_args)
    try:
        result = run_command(command, cwd=root, check=False)
        return command_exit_code(result)
    finally:
        cleanup_local_changed_scope_files(root=root, paths=cleanup_paths)


def build_command(*, executable: str, root: Path, args: RuntimeNamespace) -> List[str]:
    """Build one act command argv payload."""
    command = [executable, str(getattr(args, 'event', '')).strip() or str(DEFAULTS.event)]
    workflow = Path(str(getattr(args, 'workflow', '')).strip() or str(DEFAULTS.workflow))
    if not workflow.is_absolute():
        workflow = (root / workflow).resolve()
    command.extend(['-W', str(workflow)])
    job = str(getattr(args, 'job', '')).strip()
    if job:
        command.extend(['-j', job])
    actor = str(getattr(args, 'actor', '')).strip()
    if actor:
        command.extend(['--actor', actor])
    if bool(getattr(args, 'pull', False)):
        command.append('--pull')
    platform_image = str(getattr(args, 'platform_image', '')).strip()
    if platform_image:
        command.extend(['-P', platform_image])
    if bool(getattr(args, 'dry_run', False)):
        command.append('-n')
    if bool(getattr(args, 'verbose', False)):
        command.append('-v')
    for item in list(getattr(args, 'extra_args', []) or []):
        token = str(item).strip()
        if token:
            command.append(token)
    return command


# ============================================================================
# Private Helpers
# ============================================================================


@attrs.define(frozen=True, slots=False)
class _ActRuntimeSettings:
    dry_run: bool = False
    verbose: bool = False
    actor: str = ''
    pull: bool = False
    platform_image: str = 'ubuntu-latest=ghcr.io/catthehacker/ubuntu:act-latest'


def _with_local_changed_scope_env(
    args: RuntimeNamespace,
    *,
    root: Path,
) -> Tuple[RuntimeNamespace, Tuple[Path, ...]]:
    namespace = require_runtime_namespace(args)
    if bool(getattr(namespace, 'dry_run', False)):
        return namespace, ()
    existing_args = list(getattr(namespace, 'extra_args', []) or [])
    injected_args, cleanup_paths = _local_changed_scope_env_args(
        root=root,
        existing_args=existing_args,
    )
    if not injected_args:
        return namespace, cleanup_paths
    prepared = RuntimeNamespace(**vars(namespace))
    prepared.extra_args = [*injected_args, *existing_args]
    return prepared, cleanup_paths


def _local_changed_scope_env_args(
    *,
    root: Path,
    existing_args: List[str],
) -> Tuple[List[str], Tuple[Path, ...]]:
    if _has_act_env_arg(existing_args, _LOCAL_SCOPE_PAYLOAD_ENV) or _has_act_env_arg(
        existing_args, local_changed_scope_manifest_env_key()
    ):
        return [], ()
    facts = materialize_local_changed_scope_facts(
        root,
        output_path=_LOCAL_SCOPE_MANIFEST,
    )
    manifest_path = local_changed_scope_manifest_path(
        root=root,
        manifest_rel=facts.manifest_rel,
    )
    env_bindings = local_changed_scope_manifest_env_bindings(manifest_path=manifest_path)
    variables = (
        *env_bindings,
        (_LOCAL_REQUIRED_MCP_SERVICES_ENV, ' '.join(facts.required_mcp_services)),
    )
    args: List[str] = _act_manifest_container_args(
        existing_args=existing_args,
        manifest_path=manifest_path,
    )
    for key, value in variables:
        if not value or _has_act_env_arg(existing_args, key):
            continue
        args.extend(['--env', f'{key}={value}'])
    return args, facts.cleanup_paths


def _act_manifest_container_args(
    *,
    existing_args: List[str],
    manifest_path: Path,
) -> List[str]:
    mount = local_changed_scope_manifest_mount(manifest_path)
    if _has_act_container_mount(existing_args, mount):
        return []
    return [_ACT_CONTAINER_OPTIONS, f'-v {mount}']


def _has_act_container_mount(args: List[str], mount: str) -> bool:
    for index, arg in enumerate(args):
        token = str(arg)
        if (
            token == _ACT_CONTAINER_OPTIONS
            and index + 1 < len(args)
            and mount in str(args[index + 1])
        ):
            return True
        prefix = f'{_ACT_CONTAINER_OPTIONS}='
        if token.startswith(prefix) and mount in token[len(prefix) :]:
            return True
    return False


def _has_act_env_arg(args: List[str], key: str) -> bool:
    for index, arg in enumerate(args):
        if (
            arg == '--env'
            and index + 1 < len(args)
            and _act_env_arg_matches(str(args[index + 1]), key)
        ):
            return True
        prefix = '--env='
        if str(arg).startswith(prefix) and _act_env_arg_matches(str(arg)[len(prefix) :], key):
            return True
    return False


def _act_env_arg_matches(value: str, key: str) -> bool:
    return value == key or value.startswith(f'{key}=')


def _normalize_runtime_args(args: object) -> object:
    namespace = require_runtime_namespace(args)
    try:
        settings = _parse_runtime_settings(getattr(namespace, 'runtime', None))
    except ValueError as exc:
        raise typer.BadParameter(str(exc)) from exc
    namespace.dry_run = settings.dry_run
    namespace.verbose = settings.verbose
    namespace.actor = settings.actor
    namespace.pull = settings.pull
    namespace.platform_image = settings.platform_image
    return namespace


def _parse_runtime_settings(raw: object) -> _ActRuntimeSettings:
    state: Dict[str, object] = {
        'dry_run': bool(DEFAULTS.dry_run),
        'verbose': bool(DEFAULTS.verbose),
        'actor': str(DEFAULTS.actor),
        'pull': bool(DEFAULTS.pull),
        'platform_image': str(DEFAULTS.platform_image),
    }
    seen: Dict[str, object] = {}
    for token in _iter_setting_tokens(raw):
        name, value = _split_setting_token(token)
        if name in {'dry-run', 'pull', 'verbose'}:
            _set_setting_value(
                state,
                seen,
                field=name.replace('-', '_'),
                value=_parse_optional_bool(name=name, raw=value),
                label=name,
            )
            continue
        if name == 'actor':
            actor = _require_setting_value(name=name, raw=value)
            _set_setting_value(state, seen, field='actor', value=actor, label=name)
            continue
        if name == 'platform-image':
            if value is None:
                raise ValueError(
                    'platform-image requires platform-image=<mapping> '
                    '(use platform-image= to disable it)'
                )
            platform_image = value.strip()
            _set_setting_value(
                state,
                seen,
                field='platform_image',
                value=platform_image,
                label=name,
            )
            continue
        raise ValueError(
            'runtime must use one of: dry-run, verbose, pull, '
            'actor=<name>, platform-image=<mapping>'
        )
    return _ActRuntimeSettings(
        dry_run=bool(state['dry_run']),
        verbose=bool(state['verbose']),
        actor=str(state['actor']),
        pull=bool(state['pull']),
        platform_image=str(state['platform_image']),
    )


def _iter_setting_tokens(raw: object) -> List[str]:
    tokens: List[str] = []
    for item in string_sequence(raw):
        for part in str(item).replace(';', ',').split(','):
            token = part.strip()
            if token:
                tokens.append(token)
    return tokens


def _split_setting_token(token: str) -> Tuple[str, Optional[str]]:
    name, separator, value = token.partition('=')
    normalized_name = name.strip().lower()
    if not normalized_name:
        raise ValueError('runtime tokens must be non-empty')
    if not separator:
        return normalized_name, None
    return normalized_name, value.strip()


def _parse_optional_bool(*, name: str, raw: Optional[str]) -> bool:
    if raw is None:
        return True
    normalized = raw.strip().lower()
    if normalized in _BOOL_TRUE:
        return True
    if normalized in _BOOL_FALSE:
        return False
    raise ValueError(f'{name}=<value> must use a boolean token')


def _require_setting_value(*, name: str, raw: Optional[str]) -> str:
    value = str(raw or '').strip()
    if value:
        return value
    raise ValueError(f'{name} requires {name}=<value>')


def _set_setting_value(
    state: Dict[str, object],
    seen: Dict[str, object],
    *,
    field: str,
    value: object,
    label: str,
) -> None:
    existing = seen.get(field)
    if existing is not None and existing != value:
        raise ValueError(f'conflicting runtime setting for {label}')
    seen[field] = value
    state[field] = value


# ============================================================================
# Main
# ============================================================================

main = typer_app_main(app)
