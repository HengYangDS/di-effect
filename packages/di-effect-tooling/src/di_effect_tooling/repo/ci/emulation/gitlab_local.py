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

from pathlib import Path
from typing import Dict
from typing import List
from typing import Optional
from typing import Tuple

import di_effect_compat.runtime.attrs as attrs
from di_effect_tooling.cli.runtime_support.command import run_local_prepared_command
from di_effect_tooling.cli.runtime_support.config import CONFIG_OPTION
from di_effect_tooling.cli.runtime_support.config import CONFIG_SECTION_OPTION
from di_effect_tooling.cli.runtime_support.config import LOG_JSON_OPTION
from di_effect_tooling.cli.runtime_support.contracts.surface import dry_run_option
from di_effect_tooling.cli.runtime_support.entrypoint import typer
from di_effect_tooling.cli.runtime_support.entrypoint import typer_app_main
from di_effect_tooling.process.commands.execution.run import run_command
from di_effect_tooling.process.commands.results.access import command_exit_code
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
    command = build_command(args=args)
    result = run_command(command, cwd=root, check=False)
    return command_exit_code(result)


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


@attrs.define(frozen=True, slots=False)
class _ValidationSettings:
    """Normalized validation settings parsed from the compact CLI surface."""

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
