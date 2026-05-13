"""Package-owned gitlab-ci-local CLI and runtime.

Responsibility: expose the canonical local GitLab CI emulation CLI,
build gitlab-ci-local commands, and execute optional validation preflight.
Usage: invoke via `di-effect ci gitlab-local`
or call `run(args)` from package workflows/tests.
Boundary: CLI binding plus local GitLab lane execution only.
"""

# ============================================================================
# Imports
# ============================================================================

import os
import shutil
import subprocess
from pathlib import Path
from typing import Dict
from typing import List
from typing import Optional
from typing import Tuple

import di_effect_compat.runtime.attrs as attrs
from di_effect_stdlib.io.text import read_text
from di_effect_stdlib.io.text import write_text
from di_effect_tooling.cli.reporting.output import emit_line
from di_effect_tooling.cli.runtime_support.command import run_local_prepared_command
from di_effect_tooling.cli.runtime_support.config import CONFIG_OPTION
from di_effect_tooling.cli.runtime_support.config import CONFIG_SECTION_OPTION
from di_effect_tooling.cli.runtime_support.config import LOG_JSON_OPTION
from di_effect_tooling.cli.runtime_support.contracts.surface import dry_run_option
from di_effect_tooling.cli.runtime_support.entrypoint import typer
from di_effect_tooling.cli.runtime_support.entrypoint import typer_app_main
from di_effect_tooling.process.commands.execution.run import run_command
from di_effect_tooling.process.commands.results.access import command_exit_code
from di_effect_tooling.process.commands.results.access import command_ok
from di_effect_tooling.process.commands.results.access import command_stdout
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
from di_effect_tooling.repo.ci.gitlab_validation import resolve_gitlab_ci_local_command
from di_effect_tooling.repo.ci.gitlab_validation import run_gitlab_validation
from di_effect_tooling.repo.runtime.arguments.namespace import RuntimeNamespace
from di_effect_tooling.repo.runtime.arguments.namespace import require_runtime_namespace
from di_effect_tooling.repo.runtime.paths.root import repo_root
from di_effect_tooling.runtime.shape import string_sequence

# ============================================================================
# Types and Constants
# ============================================================================

DEFAULTS = RuntimeNamespace(
    pipeline_file='.config/ci/gitlab-ci.local.yml',
    job='',
    list_jobs=False,
    dry_run=False,
    extra_args=None,
    validate_backend='none',
    validate_dry_run=False,
    validate_include_jobs=False,
    validate_ref='',
    validate_extra_args=None,
)
_BOOL_TRUE = frozenset({'1', 'true', 'yes', 'y', 'on'})
_BOOL_FALSE = frozenset({'0', 'false', 'no', 'n', 'off'})
_VALIDATION_BACKENDS = frozenset({'none', 'auto', 'glab', 'gitlab-ci-local'})
_LOCAL_SCOPE_MANIFEST = Path('var') / 'tmp' / 'ci' / 'gitlab-local' / 'governance-facts.json'
_LOCAL_SCOPE_PAYLOAD_ENV = 'DI_EFFECT_GITLAB_LOCAL_GOVERNANCE_FACTS_JSON'
_LOCAL_EMULATOR_ENV = 'DI_EFFECT_GITLAB_LOCAL_EMULATOR'
_LOCAL_REQUIRED_MCP_SERVICES_ENV = 'DI_EFFECT_GITLAB_LOCAL_REQUIRED_MCP_SERVICES'
_GITLAB_LOCAL_RSYNC_SHIM_DIR = Path('var') / 'tmp' / 'ci' / 'gitlab-local' / 'bin'
_RSYNC_SHIM_NAME = 'rsync'
_GITLAB_LOCAL_VOLUME_OPTION = '--volume'
_UNTRACKED_PREVIEW_LIMIT = 12

# ============================================================================
# CLI
# ============================================================================

app = typer.Typer(help='Run GitLab CI locally with gitlab-ci-local.', add_completion=False)

EXTRA_ARGS_OPTION = typer.Option(
    DEFAULTS.extra_args,
    '--extra-arg',
    help='Additional gitlab-ci-local args (repeatable).',
)

VALIDATE_OPTION = typer.Option(
    None,
    '--validate',
    help=(
        'Validation setting (repeatable): '
        'none|auto|glab|gitlab-ci-local|dry-run|include-jobs|'
        'ref=<git-ref>|arg=<validator-arg>.'
    ),
)


@app.command('run')
def command(
    ctx: typer.Context,
    pipeline_file: str = typer.Option(
        DEFAULTS.pipeline_file,
        '--pipeline-file',
        help='Path to .gitlab-ci.yml file.',
    ),
    job: str = typer.Option(
        DEFAULTS.job,
        '--job',
        help='Optional job name to run.',
    ),
    list_jobs: bool = typer.Option(
        DEFAULTS.list_jobs,
        '--list-jobs',
        help='List jobs and exit.',
    ),
    dry_run: bool = dry_run_option(
        default=DEFAULTS.dry_run,
        help_text='Run in dry-run mode.',
    ),
    extra_args: Optional[List[str]] = EXTRA_ARGS_OPTION,
    validate: Optional[List[str]] = VALIDATE_OPTION,
    config_path: Optional[str] = CONFIG_OPTION,
    config_section: Optional[str] = CONFIG_SECTION_OPTION,
    log_json: bool = LOG_JSON_OPTION,
) -> int:
    """Run gitlab-ci-local using repository defaults."""
    return run_local_prepared_command(
        locals(),
        runner=run,
        post_prepare=_normalize_validate_args,
    )


# ============================================================================
# Public API
# ============================================================================


def run(args: RuntimeNamespace) -> int:
    """Execute gitlab-ci-local with optional validation preflight."""
    root = repo_root()
    validate_backend = str(
        getattr(args, 'validate_backend', DEFAULTS.validate_backend) or DEFAULTS.validate_backend
    ).strip().lower() or str(DEFAULTS.validate_backend)
    if validate_backend != 'none':
        try:
            validate_code = run_gitlab_validation(
                root=root,
                validator=validate_backend,
                pipeline_file=str(getattr(args, 'pipeline_file', DEFAULTS.pipeline_file)),
                dry_run=bool(getattr(args, 'validate_dry_run', False)),
                include_jobs=bool(getattr(args, 'validate_include_jobs', False)),
                ref=str(getattr(args, 'validate_ref', '') or ''),
                extra_args=list(getattr(args, 'validate_extra_args', []) or []),
            )
        except ValueError as exc:
            message = str(exc)
            raise typer.BadParameter(message) from exc
        if validate_code != 0:
            return validate_code
    untracked_issue = _local_worktree_materialization_issue(root=root, args=args)
    if untracked_issue:
        emit_line(untracked_issue)
        return 1
    prepared_args, cleanup_paths = _with_local_changed_scope_variables(args, root=root)
    command = build_command(args=prepared_args)
    env = _gitlab_local_command_env(root=root)
    try:
        result = run_command(command, cwd=root, env=env, check=False)
        return command_exit_code(result)
    finally:
        cleanup_local_changed_scope_files(root=root, paths=cleanup_paths)


def build_command(*, args: RuntimeNamespace) -> List[str]:
    """Build one gitlab-ci-local command argv payload."""
    executable = list(resolve_gitlab_ci_local_command())
    pipeline_file = Path(
        str(getattr(args, 'pipeline_file', DEFAULTS.pipeline_file)).strip()
        or str(DEFAULTS.pipeline_file)
    )
    command = [*executable, '--file', str(pipeline_file)]
    if bool(getattr(args, 'list_jobs', False)):
        command.append('--list')
    if bool(getattr(args, 'dry_run', False)):
        command.append('--dry-run')
    job = str(getattr(args, 'job', '')).strip()
    if job:
        command.append(job)
    for item in list(getattr(args, 'extra_args', []) or []):
        token = str(item).strip()
        if token:
            command.append(token)
    return command


# ============================================================================
# Private Helpers
# ============================================================================


def _local_worktree_materialization_issue(
    *,
    root: Path,
    args: RuntimeNamespace,
) -> str:
    if bool(getattr(args, 'list_jobs', False)) or bool(getattr(args, 'dry_run', False)):
        return ''
    untracked = _repo_untracked_paths(root)
    if not untracked:
        return ''
    preview = ', '.join(untracked[:_UNTRACKED_PREVIEW_LIMIT])
    suffix = ''
    if len(untracked) > _UNTRACKED_PREVIEW_LIMIT:
        suffix = f', ... (+{len(untracked) - _UNTRACKED_PREVIEW_LIMIT} more)'
    return (
        'GitLab local refused to run: gitlab-ci-local container materialization '
        'copies tracked/staged files and excludes untracked files. Stage or commit '
        f'untracked files before running hosted CI emulation. Untracked paths: {preview}{suffix}'
    )


def _repo_untracked_paths(root: Path) -> Tuple[str, ...]:
    result = run_command(
        ['git', 'ls-files', '--others', '--exclude-standard'],
        cwd=root,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        encoding='utf-8',
        check=False,
    )
    if not command_ok(result):
        return ()
    paths: List[str] = []
    seen = set()
    for raw in command_stdout(result).splitlines():
        path = str(raw or '').strip().replace('\\', '/')
        if not path or path in seen:
            continue
        seen.add(path)
        paths.append(path)
    return tuple(paths)


def _gitlab_local_command_env(*, root: Path) -> Dict[str, str]:
    env = dict(os.environ)
    shim_dir = _ensure_gitlab_local_rsync_shim(root=root)
    if shim_dir is None:
        return env
    current_path = env.get('PATH', '')
    env['PATH'] = str(shim_dir) if not current_path else f'{shim_dir}{os.pathsep}{current_path}'
    return env


def _ensure_gitlab_local_rsync_shim(*, root: Path) -> Optional[Path]:
    real_rsync = shutil.which(_RSYNC_SHIM_NAME)
    if not real_rsync:
        return None
    shim_dir = root / _GITLAB_LOCAL_RSYNC_SHIM_DIR
    shim_dir.mkdir(parents=True, exist_ok=True)
    shim_path = shim_dir / _RSYNC_SHIM_NAME
    content = _render_rsync_shim(real_rsync=Path(real_rsync))
    if not shim_path.exists() or read_text(shim_path) != content:
        write_text(shim_path, content)
    shim_path.chmod(0o755)
    return shim_dir


def _render_rsync_shim(*, real_rsync: Path) -> str:
    return (
        '#!/bin/sh\n'
        f'exec {_shell_quote(str(real_rsync))} '
        "--exclude '/.git/' --exclude '/.git' \"$@\"\n"
    )


def _shell_quote(value: str) -> str:
    return "'" + value.replace("'", "'\"'\"'") + "'"


def _with_local_changed_scope_variables(
    args: RuntimeNamespace,
    *,
    root: Path,
) -> Tuple[RuntimeNamespace, Tuple[Path, ...]]:
    namespace = require_runtime_namespace(args)
    if bool(getattr(namespace, 'list_jobs', False)) or bool(getattr(namespace, 'dry_run', False)):
        return namespace, ()
    existing_args = list(getattr(namespace, 'extra_args', []) or [])
    injected_args, cleanup_paths = _local_changed_scope_variable_args(
        root=root,
        existing_args=existing_args,
    )
    if not injected_args:
        return namespace, cleanup_paths
    prepared = RuntimeNamespace(**vars(namespace))
    prepared.extra_args = [*injected_args, *existing_args]
    return prepared, cleanup_paths


def _local_changed_scope_variable_args(
    *,
    root: Path,
    existing_args: List[str],
) -> Tuple[List[str], Tuple[Path, ...]]:
    required_mcp_services = ''
    env_bindings: Tuple[Tuple[str, str], ...] = ()
    volume_args: List[str] = []
    cleanup_paths: Tuple[Path, ...] = ()
    if not (
        _has_gitlab_variable_arg(existing_args, _LOCAL_SCOPE_PAYLOAD_ENV)
        or _has_gitlab_variable_arg(existing_args, local_changed_scope_manifest_env_key())
    ):
        facts = materialize_local_changed_scope_facts(
            root,
            output_path=_LOCAL_SCOPE_MANIFEST,
        )
        manifest_path = local_changed_scope_manifest_path(
            root=root,
            manifest_rel=facts.manifest_rel,
        )
        env_bindings = local_changed_scope_manifest_env_bindings(manifest_path=manifest_path)
        volume_args = _gitlab_local_manifest_volume_args(
            existing_args=existing_args,
            manifest_path=manifest_path,
        )
        required_mcp_services = ' '.join(facts.required_mcp_services)
        cleanup_paths = facts.cleanup_paths
    variables = (
        (_LOCAL_EMULATOR_ENV, '1'),
        *env_bindings,
        (_LOCAL_REQUIRED_MCP_SERVICES_ENV, required_mcp_services),
    )
    args: List[str] = list(volume_args)
    for key, value in variables:
        if not value or _has_gitlab_variable_arg(existing_args, key):
            continue
        args.extend(['--variable', f'{key}={value}'])
    return args, cleanup_paths


def _gitlab_local_manifest_volume_args(
    *,
    existing_args: List[str],
    manifest_path: Path,
) -> List[str]:
    mount = local_changed_scope_manifest_mount(manifest_path)
    if _has_gitlab_option_value(existing_args, _GITLAB_LOCAL_VOLUME_OPTION, mount):
        return []
    return [_GITLAB_LOCAL_VOLUME_OPTION, mount]


def _has_gitlab_option_value(args: List[str], option: str, value: str) -> bool:
    prefix = f'{option}='
    for index, arg in enumerate(args):
        token = str(arg)
        if token == option and index + 1 < len(args) and str(args[index + 1]) == value:
            return True
        if token.startswith(prefix) and token[len(prefix) :] == value:
            return True
    return False


def _has_gitlab_variable_arg(args: List[str], key: str) -> bool:
    for index, arg in enumerate(args):
        if (
            arg == '--variable'
            and index + 1 < len(args)
            and str(args[index + 1]).startswith(f'{key}=')
        ):
            return True
        prefix = '--variable='
        if str(arg).startswith(prefix) and str(arg)[len(prefix) :].startswith(f'{key}='):
            return True
    return False


@attrs.define(frozen=True, slots=False)
class _ValidationSettings:
    backend: str = 'none'
    dry_run: bool = False
    include_jobs: bool = False
    ref: str = ''
    extra_args: Tuple[str, ...] = ()


def _normalize_validate_args(args: object) -> object:
    namespace = require_runtime_namespace(args)
    try:
        settings = _parse_validation_settings(getattr(namespace, 'validate', None))
    except ValueError as exc:
        raise typer.BadParameter(str(exc)) from exc
    namespace.validate_backend = settings.backend
    namespace.validate_dry_run = settings.dry_run
    namespace.validate_include_jobs = settings.include_jobs
    namespace.validate_ref = settings.ref
    namespace.validate_extra_args = list(settings.extra_args)
    return namespace


def _parse_validation_settings(raw: object) -> _ValidationSettings:
    state = _default_validation_state()
    seen: Dict[str, object] = {}
    extra_args: List[str] = []
    explicit_backend = False
    for token in _iter_setting_tokens(raw):
        explicit_backend = (
            _apply_validation_token(
                state=state,
                seen=seen,
                extra_args=extra_args,
                token=token,
            )
            or explicit_backend
        )
    _finalize_validation_backend(
        state=state,
        extra_args=extra_args,
        explicit_backend=explicit_backend,
    )
    return _ValidationSettings(
        backend=str(state['backend']),
        dry_run=bool(state['dry_run']),
        include_jobs=bool(state['include_jobs']),
        ref=str(state['ref']),
        extra_args=tuple(extra_args),
    )


def _default_validation_state() -> Dict[str, object]:
    return {
        'backend': str(DEFAULTS.validate_backend),
        'dry_run': bool(DEFAULTS.validate_dry_run),
        'include_jobs': bool(DEFAULTS.validate_include_jobs),
        'ref': str(DEFAULTS.validate_ref),
    }


def _apply_validation_token(
    *,
    state: Dict[str, object],
    seen: Dict[str, object],
    extra_args: List[str],
    token: str,
) -> bool:
    name, value = _split_setting_token(token)
    backend = _resolve_validation_backend(name=name, value=value)
    if backend is not None:
        _set_setting_value(state, seen, field='backend', value=backend, label='backend')
        return True
    if name == 'dry-run':
        _set_setting_value(
            state,
            seen,
            field='dry_run',
            value=_parse_optional_bool(name=name, raw=value),
            label=name,
        )
        return False
    if name == 'include-jobs':
        _set_setting_value(
            state,
            seen,
            field='include_jobs',
            value=_parse_optional_bool(name=name, raw=value),
            label=name,
        )
        return False
    if name == 'ref':
        ref = _require_setting_value(name=name, raw=value)
        _set_setting_value(state, seen, field='ref', value=ref, label=name)
        return False
    if name == 'arg':
        extra_args.append(_require_setting_value(name=name, raw=value))
        return False
    raise ValueError(
        'validate must use one of: none, auto, glab, gitlab-ci-local, '
        'dry-run, include-jobs, ref=<git-ref>, arg=<validator-arg>'
    )


def _resolve_validation_backend(*, name: str, value: Optional[str]) -> Optional[str]:
    if name in _VALIDATION_BACKENDS and value is None:
        return name
    if name != 'backend':
        return None
    backend = _require_setting_value(name=name, raw=value).lower()
    if backend not in _VALIDATION_BACKENDS:
        raise ValueError('validate backend must be one of: auto, glab, gitlab-ci-local, none')
    return backend


def _finalize_validation_backend(
    *,
    state: Dict[str, object],
    extra_args: List[str],
    explicit_backend: bool,
) -> None:
    if state['backend'] != 'none':
        return
    if not (state['dry_run'] or state['include_jobs'] or state['ref'] or extra_args):
        return
    if explicit_backend:
        raise ValueError('validate=none cannot be combined with other validation settings')
    state['backend'] = 'auto'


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
        raise ValueError('validate tokens must be non-empty')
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
        raise ValueError(f'conflicting validate setting for {label}')
    seen[field] = value
    state[field] = value


# ============================================================================
# Main
# ============================================================================

main = typer_app_main(app)
