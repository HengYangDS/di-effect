"""Canonical GitLab CI validation runtime helpers.

Responsibility: Resolve validator backends and build executable GitLab CI commands.
Usage: Import from CLI command sources and advisory planners that need GitLab validation logic.
Boundary: Read local tool availability and run validator commands; no CLI surface ownership.
"""

# ============================================================================
# Imports
# ============================================================================

import os
from pathlib import Path
from typing import Callable
from typing import List
from typing import Optional
from typing import Sequence
from typing import Tuple
from urllib.parse import urlsplit

from di_effect_tooling.process.commands.discovery import find_executable
from di_effect_tooling.process.commands.discovery import resolve_npx_command
from di_effect_tooling.process.commands.execution.run import run_command
from di_effect_tooling.process.commands.results.access import command_exit_code
from di_effect_tooling.process.commands.results.access import command_stderr
from di_effect_tooling.process.commands.results.access import command_stdout
from di_effect_tooling.repo.ci.catalog import DEFAULT_GITLAB_PIPELINE_FILES
from di_effect_tooling.repo.env.hosted_ci import is_hosted_ci_environment
from di_effect_tooling.repo.runtime.paths.root import repo_root

# ============================================================================
# Types and Constants
# ============================================================================

_LOCAL_GITLAB_VALIDATOR = 'gitlab-ci-local'
GITLAB_VALIDATOR_TOOL_NAMES = ('glab',)
_VALID_GITLAB_VALIDATORS = frozenset({'auto', 'glab', _LOCAL_GITLAB_VALIDATOR, 'none'})
_GIT_REMOTE_URL_PARTS_MIN = 2

# ============================================================================
# Public API
# ============================================================================


def gitlab_validator_available(
    name: str,
    *,
    resolver: Optional[Callable[[str], Optional[str]]] = None,
    npx_resolver: Optional[Callable[..., Optional[Sequence[str]]]] = None,
) -> bool:
    """Return whether one GitLab validation backend is available."""
    normalized = str(name or '').strip().lower()
    if normalized == _LOCAL_GITLAB_VALIDATOR:
        return gitlab_ci_local_available(resolver=resolver, npx_resolver=npx_resolver)
    if normalized not in GITLAB_VALIDATOR_TOOL_NAMES:
        return False
    resolve = find_executable if resolver is None else resolver
    return bool(resolve(normalized))


def available_gitlab_validators(
    *,
    resolver: Optional[Callable[[str], Optional[str]]] = None,
    npx_resolver: Optional[Callable[..., Optional[Sequence[str]]]] = None,
) -> Tuple[str, ...]:
    """Return available GitLab validation backends in preference order."""
    available = []
    if gitlab_validator_available('glab', resolver=resolver, npx_resolver=npx_resolver):
        available.append('glab')
    if gitlab_validator_available(
        _LOCAL_GITLAB_VALIDATOR,
        resolver=resolver,
        npx_resolver=npx_resolver,
    ):
        available.append(_LOCAL_GITLAB_VALIDATOR)
    return tuple(available)


def gitlab_ci_local_available(
    *,
    resolver: Optional[Callable[[str], Optional[str]]] = None,
    npx_resolver: Optional[Callable[..., Optional[Sequence[str]]]] = None,
) -> bool:
    """Return whether ``gitlab-ci-local`` can be launched."""
    resolve = find_executable if resolver is None else resolver
    if resolve(_LOCAL_GITLAB_VALIDATOR) or resolve('glci'):
        return True
    if npx_resolver is None:
        return (
            resolve_npx_command(
                _LOCAL_GITLAB_VALIDATOR,
                install_hint='Install with `npm i -g gitlab-ci-local`.',
                required=False,
            )
            is not None
        )
    return (
        npx_resolver(
            _LOCAL_GITLAB_VALIDATOR,
            install_hint='Install with `npm i -g gitlab-ci-local`.',
            required=False,
        )
        is not None
    )


def build_gitlab_validation_command(
    *,
    root: Path,
    validator: str,
    pipeline_file: str,
    dry_run: bool = False,
    include_jobs: bool = False,
    ref: str = '',
    extra_args: Optional[Sequence[str]] = None,
    resolver: Optional[Callable[[str], Optional[str]]] = None,
    npx_resolver: Optional[Callable[..., Optional[Sequence[str]]]] = None,
    auth_checker: Optional[Callable[[Optional[Path]], bool]] = None,
) -> List[str]:
    """Build a GitLab CI validation command for the selected backend."""
    backend = _resolve_gitlab_validator_backend(
        validator,
        root=root,
        dry_run=dry_run,
        include_jobs=include_jobs,
        ref=ref,
        resolver=resolver,
        npx_resolver=npx_resolver,
        auth_checker=auth_checker,
    )
    pipeline = str(Path(str(pipeline_file).strip() or DEFAULT_GITLAB_PIPELINE_FILES[0].as_posix()))
    args = _normalized_extra_args(extra_args)
    resolve = find_executable if resolver is None else resolver
    if backend == 'glab':
        executable = resolve('glab')
        if not executable:
            raise SystemExit(127)
        command = [executable, 'ci', 'lint']
        repo_target = _resolve_glab_repo_target(root, resolver=resolver)
        if repo_target:
            command.extend(['--repo', repo_target])
        command.append(pipeline)
        if dry_run:
            command.append('--dry-run')
        if include_jobs:
            command.append('--include-jobs')
        ref_token = str(ref or '').strip()
        if ref_token:
            command.extend(['--ref', ref_token])
        command.extend(args)
        return command
    command = [
        *resolve_gitlab_ci_local_command(resolver=resolver, npx_resolver=npx_resolver),
        '--file',
        pipeline,
        '--list',
    ]
    command.extend(args)
    return command


def run_gitlab_validation(
    *,
    root: Path,
    validator: str,
    pipeline_file: str,
    dry_run: bool = False,
    include_jobs: bool = False,
    ref: str = '',
    extra_args: Optional[Sequence[str]] = None,
) -> int:
    """Execute GitLab CI validation via the selected backend."""
    command = build_gitlab_validation_command(
        root=root,
        validator=validator,
        pipeline_file=pipeline_file,
        dry_run=dry_run,
        include_jobs=include_jobs,
        ref=ref,
        extra_args=extra_args,
    )
    result = run_command(command, cwd=root, check=False)
    return command_exit_code(result)


def resolve_gitlab_ci_local_command(
    *,
    resolver: Optional[Callable[[str], Optional[str]]] = None,
    npx_resolver: Optional[Callable[..., Optional[Sequence[str]]]] = None,
) -> List[str]:
    """Resolve the ``gitlab-ci-local`` launcher command."""
    resolve = find_executable if resolver is None else resolver
    primary = resolve(_LOCAL_GITLAB_VALIDATOR)
    if primary:
        return [primary]
    alias = resolve('glci')
    if alias:
        return [alias]
    if npx_resolver is None:
        resolved = resolve_npx_command(
            _LOCAL_GITLAB_VALIDATOR,
            install_hint='Install with `npm i -g gitlab-ci-local`.',
            required=False,
        )
    else:
        resolved = npx_resolver(
            _LOCAL_GITLAB_VALIDATOR,
            install_hint='Install with `npm i -g gitlab-ci-local`.',
            required=False,
        )
    if resolved is None:
        raise SystemExit(127)
    return list(resolved)


# ============================================================================
# Private Helpers
# ============================================================================


def _resolve_glab_repo_target(
    root: Path,
    *,
    resolver: Optional[Callable[[str], Optional[str]]] = None,
) -> Optional[str]:
    base = _resolve_glab_host_base(root, resolver=resolver)
    if not base:
        return None
    project_path = _resolve_gitlab_project_path(root, resolver=resolver)
    if not project_path:
        return None
    return '{}/{}'.format(base.rstrip('/'), project_path)


def _normalize_gitlab_host_base(raw_host: Optional[str]) -> Optional[str]:
    token = str(raw_host or '').strip().rstrip('/')
    if not token:
        return None
    candidate = token if '://' in token else f'https://{token}'
    parsed = urlsplit(candidate)
    if not parsed.netloc:
        return None
    prefix = parsed.path.rstrip('/')
    return f'{parsed.scheme or "https"}://{parsed.netloc}{prefix}'


def _resolve_glab_host_base(
    root: Path,
    *,
    resolver: Optional[Callable[[str], Optional[str]]] = None,
) -> Optional[str]:
    env_base = _normalize_gitlab_host_base(os.environ.get('GITLAB_HOST'))
    if env_base:
        return env_base
    status_text = _read_glab_auth_status(root, resolver=resolver)
    if not status_text:
        return None
    return _extract_glab_auth_host_base(status_text)


def _extract_glab_auth_host_base(status_text: str) -> Optional[str]:
    primary_host: Optional[str] = None
    for raw_line in str(status_text or '').splitlines():
        line = raw_line.strip()
        if not line:
            continue
        if primary_host is None and not line.startswith('✓'):
            primary_host = line
        if 'REST API Endpoint:' not in line:
            continue
        endpoint = line.split('REST API Endpoint:', 1)[1].strip()
        base = _normalize_gitlab_api_endpoint_base(endpoint)
        if base:
            return base
    return _normalize_gitlab_host_base(primary_host)


def _normalize_gitlab_api_endpoint_base(endpoint: str) -> Optional[str]:
    token = str(endpoint or '').strip()
    if not token:
        return None
    parsed = urlsplit(token)
    if not parsed.netloc:
        return None
    prefix = parsed.path
    for suffix in ('/api/v4/', '/api/v4'):
        if prefix.endswith(suffix):
            prefix = prefix[: -len(suffix)]
            break
    prefix = prefix.rstrip('/')
    return f'{parsed.scheme or "https"}://{parsed.netloc}{prefix}'


def _resolve_gitlab_project_path(
    root: Path,
    *,
    resolver: Optional[Callable[[str], Optional[str]]] = None,
) -> Optional[str]:
    for remote_url in _list_git_remote_urls(root, resolver=resolver):
        project_path = _extract_gitlab_project_path(remote_url)
        if project_path:
            return project_path
    return None


def _list_git_remote_urls(
    root: Path,
    *,
    resolver: Optional[Callable[[str], Optional[str]]] = None,
) -> Tuple[str, ...]:
    resolve = find_executable if resolver is None else resolver
    git = resolve('git')
    if not git:
        return ()
    discovered: List[str] = []
    seen = set()
    commands = (
        [git, 'config', '--get', 'remote.origin.url'],
        [git, 'remote', '-v'],
    )
    for command in commands:
        result = run_command(
            command,
            cwd=root,
            check=False,
            capture_output=True,
        )
        if command_exit_code(result) != 0:
            continue
        for line in command_stdout(result).splitlines():
            remote_url = _extract_git_remote_url(line)
            if not remote_url or remote_url in seen:
                continue
            seen.add(remote_url)
            discovered.append(remote_url)
        if discovered:
            break
    return tuple(discovered)


def _extract_git_remote_url(raw_line: str) -> Optional[str]:
    token = str(raw_line or '').strip()
    if not token:
        return None
    if ' ' not in token and '\t' not in token:
        return token
    parts = token.split()
    if len(parts) >= _GIT_REMOTE_URL_PARTS_MIN:
        return str(parts[1]).strip()
    return None


def _extract_gitlab_project_path(remote_url: str) -> Optional[str]:
    token = str(remote_url or '').strip()
    if not token:
        return None
    if '://' in token:
        path = urlsplit(token).path
    elif ':' in token:
        path = token.split(':', 1)[1]
    else:
        return None
    normalized = str(path or '').strip().lstrip('/').rstrip('/')
    if not normalized:
        return None
    if normalized.endswith('.git'):
        normalized = normalized[:-4]
    return normalized or None


def _read_glab_auth_status(
    root: Optional[Path] = None,
    *,
    resolver: Optional[Callable[[str], Optional[str]]] = None,
) -> Optional[str]:
    resolve = find_executable if resolver is None else resolver
    executable = resolve('glab')
    if not executable:
        return None
    try:
        result = run_command(
            [executable, 'auth', 'status'],
            cwd=root if root is not None else repo_root(),
            check=False,
            capture_output=True,
        )
    except OSError:
        return None
    if command_exit_code(result) != 0:
        return None
    text = command_stdout(result).strip() or command_stderr(result).strip()
    return text or None


def _glab_auth_usable(
    root: Optional[Path] = None,
    *,
    resolver: Optional[Callable[[str], Optional[str]]] = None,
) -> bool:
    return _read_glab_auth_status(root, resolver=resolver) is not None


def _resolve_gitlab_validator_backend(
    requested: str,
    *,
    root: Optional[Path] = None,
    dry_run: bool = False,
    include_jobs: bool = False,
    ref: str = '',
    resolver: Optional[Callable[[str], Optional[str]]] = None,
    npx_resolver: Optional[Callable[..., Optional[Sequence[str]]]] = None,
    auth_checker: Optional[Callable[[Optional[Path]], bool]] = None,
) -> str:
    normalized = str(requested or '').strip().lower() or 'auto'
    if normalized not in _VALID_GITLAB_VALIDATORS:
        raise ValueError('validator must be one of: auto, glab, gitlab-ci-local, none')
    _ = (dry_run, include_jobs, ref)
    if normalized == 'none':
        return 'none'
    if normalized == 'auto':
        if gitlab_validator_available(
            'glab',
            resolver=resolver,
            npx_resolver=npx_resolver,
        ) and (auth_checker(root) if auth_checker is not None else _glab_auth_usable(root)):
            return 'glab'
        if _gitlab_ci_local_auto_usable(
            root=root,
            resolver=resolver,
            npx_resolver=npx_resolver,
        ):
            return _LOCAL_GITLAB_VALIDATOR
        raise SystemExit(127)
    if normalized == 'glab':
        if not gitlab_validator_available(
            'glab',
            resolver=resolver,
            npx_resolver=npx_resolver,
        ):
            raise SystemExit(127)
        return 'glab'
    if not gitlab_validator_available(
        _LOCAL_GITLAB_VALIDATOR,
        resolver=resolver,
        npx_resolver=npx_resolver,
    ):
        raise SystemExit(127)
    return _LOCAL_GITLAB_VALIDATOR


def _gitlab_ci_local_auto_usable(
    *,
    root: Optional[Path] = None,
    resolver: Optional[Callable[[str], Optional[str]]] = None,
    npx_resolver: Optional[Callable[..., Optional[Sequence[str]]]] = None,
) -> bool:
    if not gitlab_validator_available(
        _LOCAL_GITLAB_VALIDATOR,
        resolver=resolver,
        npx_resolver=npx_resolver,
    ):
        return False
    if not is_hosted_ci_environment():
        return True
    resolve = find_executable if resolver is None else resolver
    if resolve(_LOCAL_GITLAB_VALIDATOR) or resolve('glci'):
        return True
    docker = resolve('docker')
    if not docker:
        return False
    result = run_command(
        [docker, 'info'],
        cwd=root if root is not None else repo_root(),
        check=False,
        capture_output=True,
    )
    return command_exit_code(result) == 0


def _normalized_extra_args(extra_args: Optional[Sequence[str]]) -> List[str]:
    args = []
    for item in list(extra_args or []):
        token = str(item).strip()
        if token:
            args.append(token)
    return args
