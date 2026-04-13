"""Manage the single canonical host development environment.

Responsibility: detect, validate, and apply the tracked host env contract.
Usage: run before IDE/MCP/bootstrap commands so every worktree shares one host baseline.
Boundary: local subprocess and filesystem operations only.
"""

# ============================================================================
# Imports
# ============================================================================

import hashlib
import os
import shutil
import subprocess
import sys
import time
from contextlib import contextmanager
from contextlib import suppress
from pathlib import Path
from typing import NamedTuple
from typing import Optional
from typing import Sequence
from typing import Tuple

from di_effect_stdlib.config.loaders.files import load_optional_json_mapping
from di_effect_stdlib.config.loaders.files import write_json_mapping
from di_effect_tooling.cli.config import CONFIG_OPTION
from di_effect_tooling.cli.config import CONFIG_SECTION_OPTION
from di_effect_tooling.cli.config import LOG_JSON_OPTION
from di_effect_tooling.cli.config import prepare_cli_args
from di_effect_tooling.cli.runtime import run_app
from di_effect_tooling.cli.runtime import typer
from di_effect_tooling.repo.env_contract import HostEnvContract
from di_effect_tooling.repo.env_contract import load_conda_environment_baseline
from di_effect_tooling.repo.env_contract import load_host_env_contract
from di_effect_tooling.repo.env_contract import normalize_python_minor
from di_effect_tooling.repo.requirements_management import resolve_requirements_path
from di_effect_tooling.repo.root import resolve_primary_checkout_root

# ============================================================================
# Types and Constants
# ============================================================================

_HOST_ENV_TOOL_ENV = 'DI_EFFECT_HOST_ENV_TOOL'
_HOST_ENV_LOCK_TIMEOUT_SECONDS = 600.0
_HOST_ENV_LOCK_POLL_SECONDS = 0.2
_HOST_ENV_LOCK_STALE_SECONDS = 1800.0
_HOST_ENV_SYNC_PROOF_SCHEMA_VERSION = 1
_ACTIVE_HOST_ENV_LOCKS = set()

# ============================================================================
# Public API
# ============================================================================


class HostEnvStatus(NamedTuple):
    """Resolved status for the canonical host environment."""

    contract: HostEnvContract
    manager: str
    ready: bool
    env_exists: bool
    python_path: str
    python_version: str
    requirements_path: str
    requirements_synced: bool
    sync_proof_path: str
    requirements_hash: str
    issues: Tuple[str, ...]


def emit_host_env_status(status: HostEnvStatus) -> int:
    """Emit one human-readable host environment status report."""
    lines = [
        'manager={0}'.format(status.manager or '-'),
        'env_name={0}'.format(status.contract.env_name),
        'python_expected={0}'.format(status.contract.python_version),
        'python_actual={0}'.format(status.python_version or '-'),
        'python_path={0}'.format(status.python_path or '-'),
        'requirements={0}'.format(status.requirements_path or '-'),
        'requirements_hash={0}'.format(status.requirements_hash or '-'),
        'requirements_status={0}'.format('ready' if status.requirements_synced else 'not-ready'),
        'requirements_proof={0}'.format(status.sync_proof_path or '-'),
        'status={0}'.format('ready' if status.ready else 'not-ready'),
    ]
    for line in lines:
        sys.stdout.write(line + '\n')
    if status.issues:
        for issue in status.issues:
            sys.stderr.write(issue + '\n')
        return 1
    return 0


def doctor_host_env(root: Optional[Path] = None, manager_override: str = '') -> HostEnvStatus:
    """Inspect the canonical host environment without mutating it."""
    contract = load_host_env_contract(root)
    with _host_env_lock(contract):
        return _resolve_host_env_status(
            contract,
            manager_override=manager_override,
            ensure_env=False,
            require_requirements_sync=True,
            sync_requirements=False,
        )


def ensure_host_env_python(
    root: Optional[Path] = None, manager_override: str = ''
) -> HostEnvStatus:
    """Ensure the canonical env interpreter exists without replaying requirements sync."""
    contract = load_host_env_contract(root)
    with _host_env_lock(contract):
        return _resolve_host_env_status(
            contract,
            manager_override=manager_override,
            ensure_env=True,
            require_requirements_sync=False,
            sync_requirements=False,
        )


def apply_host_env(root: Optional[Path] = None, manager_override: str = '') -> HostEnvStatus:
    """Ensure the canonical host environment exists and matches the tracked contract."""
    contract = load_host_env_contract(root)
    with _host_env_lock(contract):
        return _resolve_host_env_status(
            contract,
            manager_override=manager_override,
            ensure_env=True,
            require_requirements_sync=True,
            sync_requirements=True,
        )


# ============================================================================
# CLI
# ============================================================================


app = typer.Typer(help='Manage the canonical host development environment.', add_completion=False)


@app.command()
def apply(
    ctx: typer.Context,
    repo_root: str = typer.Option('', '--repo-root', help='Repository root override.'),
    manager: str = typer.Option('', '--manager', help='Explicit host env manager override.'),
    config_path: Optional[str] = CONFIG_OPTION,
    config_section: Optional[str] = CONFIG_SECTION_OPTION,
    log_json: bool = LOG_JSON_OPTION,
) -> int:
    """Create or reconcile the canonical host environment."""
    args = prepare_cli_args(
        ctx,
        repo_root=repo_root,
        manager=manager,
        config_path=config_path,
        config_section=config_section,
        log_json=log_json,
        script_path=Path(__file__),
    )
    status = apply_host_env(_cli_root(args.repo_root), manager_override=args.manager)
    return emit_host_env_status(status)


@app.command()
def doctor(
    ctx: typer.Context,
    repo_root: str = typer.Option('', '--repo-root', help='Repository root override.'),
    manager: str = typer.Option('', '--manager', help='Explicit host env manager override.'),
    config_path: Optional[str] = CONFIG_OPTION,
    config_section: Optional[str] = CONFIG_SECTION_OPTION,
    log_json: bool = LOG_JSON_OPTION,
) -> int:
    """Check the canonical host environment without mutating it."""
    args = prepare_cli_args(
        ctx,
        repo_root=repo_root,
        manager=manager,
        config_path=config_path,
        config_section=config_section,
        log_json=log_json,
        script_path=Path(__file__),
    )
    status = doctor_host_env(_cli_root(args.repo_root), manager_override=args.manager)
    return emit_host_env_status(status)


@app.command()
def python(
    ctx: typer.Context,
    repo_root: str = typer.Option('', '--repo-root', help='Repository root override.'),
    manager: str = typer.Option('', '--manager', help='Explicit host env manager override.'),
    ensure: bool = typer.Option(
        False,
        '--ensure',
        help='Ensure the canonical env interpreter exists before printing the path.',
    ),
    config_path: Optional[str] = CONFIG_OPTION,
    config_section: Optional[str] = CONFIG_SECTION_OPTION,
    log_json: bool = LOG_JSON_OPTION,
) -> int:
    """Print the canonical host-environment Python path."""
    args = prepare_cli_args(
        ctx,
        repo_root=repo_root,
        manager=manager,
        ensure=ensure,
        config_path=config_path,
        config_section=config_section,
        log_json=log_json,
        script_path=Path(__file__),
    )
    root = _cli_root(args.repo_root)
    status = (
        ensure_host_env_python(root, manager_override=args.manager)
        if args.ensure
        else doctor_host_env(root, manager_override=args.manager)
    )
    if not status.ready:
        return emit_host_env_status(status)
    sys.stdout.write('{0}\n'.format(status.python_path))
    return 0


def main() -> int:
    """CLI entrypoint."""
    return run_app(app)


# ============================================================================
# Helpers
# ============================================================================


def _cli_root(repo_root: str) -> Path:
    """Resolve the effective CLI repo root."""
    from di_effect_tooling.repo.env_contract import resolve_repo_root as _resolve_repo_root

    if repo_root:
        return _resolve_repo_root(Path(repo_root).expanduser())
    return _resolve_repo_root()


def _resolve_host_env_status(
    contract: HostEnvContract,
    *,
    manager_override: str,
    ensure_env: bool,
    require_requirements_sync: bool,
    sync_requirements: bool,
) -> HostEnvStatus:
    """Resolve one canonical host-env status, optionally ensuring env state first."""
    requirements_path, sync_proof_path, requirements_hash, issues = _resolve_host_env_preconditions(
        contract
    )
    if issues:
        return _build_host_env_status(
            contract=contract,
            manager='',
            python_path='',
            python_version='',
            requirements_path=requirements_path,
            requirements_synced=False,
            sync_proof_path=sync_proof_path,
            requirements_hash=requirements_hash,
            issues=issues,
        )
    manager, manager_issue = _resolve_host_env_manager_state(
        contract,
        manager_override=manager_override,
    )
    if manager_issue:
        return _build_host_env_status(
            contract=contract,
            manager='',
            python_path='',
            python_version='',
            requirements_path=requirements_path,
            requirements_synced=False,
            sync_proof_path=sync_proof_path,
            requirements_hash=requirements_hash,
            issues=(manager_issue,),
        )
    python_path, python_version, python_issues = _resolve_host_env_python_state(
        contract,
        manager=manager,
        ensure_env=ensure_env,
    )
    if python_issues:
        return _build_host_env_status(
            contract=contract,
            manager=manager,
            python_path=python_path,
            python_version=python_version,
            requirements_path=requirements_path,
            requirements_synced=False,
            sync_proof_path=sync_proof_path,
            requirements_hash=requirements_hash,
            issues=python_issues,
        )
    requirements_synced, sync_issues = _resolve_host_env_requirements_state(
        contract,
        python_path=python_path,
        python_version=python_version,
        requirements_hash=requirements_hash,
        sync_proof_path=sync_proof_path,
        sync_requirements=sync_requirements,
        require_requirements_sync=require_requirements_sync,
    )
    return _build_host_env_status(
        contract=contract,
        manager=manager,
        python_path=python_path,
        python_version=python_version,
        requirements_path=requirements_path,
        requirements_synced=requirements_synced,
        sync_proof_path=sync_proof_path,
        requirements_hash=requirements_hash,
        issues=sync_issues,
    )


def _build_host_env_status(
    *,
    contract: HostEnvContract,
    manager: str,
    python_path: str,
    python_version: str,
    requirements_path: str,
    requirements_synced: bool,
    sync_proof_path: str,
    requirements_hash: str,
    issues: Tuple[str, ...],
) -> HostEnvStatus:
    """Build one canonical host-env status payload."""
    return HostEnvStatus(
        contract=contract,
        manager=manager,
        ready=not issues,
        env_exists=bool(python_path),
        python_path=python_path,
        python_version=python_version,
        requirements_path=requirements_path,
        requirements_synced=requirements_synced,
        sync_proof_path=sync_proof_path,
        requirements_hash=requirements_hash,
        issues=issues,
    )


def _create_host_env(contract: HostEnvContract, manager: str) -> None:
    """Create the canonical host env from the tracked environment baseline."""
    _run_checked(
        [
            manager,
            'env',
            'create',
            '--yes',
            '--name',
            contract.env_name,
            '--file',
            str(contract.environment_file),
        ],
        cwd=contract.root,
    )


def _repair_host_env_python(contract: HostEnvContract, manager: str) -> None:
    """Repair Python minor-version drift inside the canonical host env."""
    _run_checked(
        [
            manager,
            'install',
            '--yes',
            '--name',
            contract.env_name,
            'pip',
            'python={0}'.format(contract.python_version),
        ],
        cwd=contract.root,
    )


def _sync_host_env_requirements(contract: HostEnvContract, python_path: str) -> None:
    """Reinstall the tracked locked requirements into the canonical host env."""
    _run_checked(
        [
            python_path,
            '-m',
            'scripts.env.install_requirements',
            '--group',
            contract.requirements_group,
            '--require-lock',
            '--python',
            python_path,
        ],
        cwd=contract.root,
    )


def _resolve_host_env_preconditions(
    contract: HostEnvContract,
) -> Tuple[str, str, str, Tuple[str, ...]]:
    """Resolve static requirements metadata and contract issues."""
    requirements_path = _resolve_requirements_path(contract)
    sync_proof_path = str(_host_env_sync_proof_path(contract))
    requirements_hash = ''
    issues = list(_collect_contract_issues(contract, requirements_path=requirements_path))
    if requirements_path:
        try:
            requirements_hash = _hash_file(Path(requirements_path))
        except RuntimeError as exc:
            issues.append(str(exc))
    return requirements_path, sync_proof_path, requirements_hash, tuple(issues)


def _resolve_host_env_manager_state(
    contract: HostEnvContract,
    *,
    manager_override: str,
) -> Tuple[str, str]:
    """Resolve the active host-env manager or return one diagnostic issue."""
    try:
        return _resolve_host_env_manager(contract, override=manager_override), ''
    except RuntimeError as exc:
        return '', str(exc)


def _resolve_host_env_python_state(
    contract: HostEnvContract,
    *,
    manager: str,
    ensure_env: bool,
) -> Tuple[str, str, Tuple[str, ...]]:
    """Resolve canonical host-env interpreter state, optionally repairing drift."""
    python_path = _query_env_python_path(contract, manager)
    if ensure_env and not python_path:
        _create_host_env(contract, manager)
        python_path = _query_env_python_path(contract, manager)
    if not python_path:
        return (
            '',
            '',
            (
                'Canonical host env is missing: {0} (manager={1})'.format(
                    contract.env_name,
                    manager,
                ),
            ),
        )
    python_version = _query_python_version(python_path)
    if normalize_python_minor(python_version) == normalize_python_minor(contract.python_version):
        return python_path, python_version, ()
    if ensure_env:
        _repair_host_env_python(contract, manager)
        python_path = _query_env_python_path(contract, manager)
        if not python_path:
            return (
                '',
                '',
                (
                    'Unable to resolve canonical host env Python after create/repair: {0}'.format(
                        contract.env_name
                    ),
                ),
            )
        python_version = _query_python_version(python_path)
    if normalize_python_minor(python_version) == normalize_python_minor(contract.python_version):
        return python_path, python_version, ()
    return (
        python_path,
        python_version,
        (
            'Canonical host env Python drifted: expected={0} actual={1}'.format(
                contract.python_version,
                python_version,
            ),
        ),
    )


def _resolve_host_env_requirements_state(
    contract: HostEnvContract,
    *,
    python_path: str,
    python_version: str,
    requirements_hash: str,
    sync_proof_path: str,
    sync_requirements: bool,
    require_requirements_sync: bool,
) -> Tuple[bool, Tuple[str, ...]]:
    """Resolve requirements-sync state for the canonical host env."""
    if sync_requirements:
        _sync_host_env_requirements(contract, python_path)
        _write_host_env_sync_proof(
            contract,
            python_path=python_path,
            python_version=python_version,
            requirements_hash=requirements_hash,
        )
    issues = []
    try:
        requirements_synced = _host_env_sync_proof_matches(
            contract,
            python_path=python_path,
            python_version=python_version,
            requirements_hash=requirements_hash,
        )
    except RuntimeError as exc:
        issues.append(str(exc))
        requirements_synced = False
    if require_requirements_sync and not requirements_synced:
        issues.append(
            'Canonical host env requirements are not converged for the current lock/interpreter. '
            'Run `python -m scripts.env.manage_host_env apply` to refresh {0}.'.format(
                sync_proof_path
            )
        )
    return requirements_synced, tuple(issues)


def _write_host_env_sync_proof(
    contract: HostEnvContract,
    *,
    python_path: str,
    python_version: str,
    requirements_hash: str,
) -> None:
    """Write one shared proof that locked requirements were synced into the host env."""
    proof_path = _host_env_sync_proof_path(contract)
    payload = {
        'schema_version': _HOST_ENV_SYNC_PROOF_SCHEMA_VERSION,
        'env_name': contract.env_name,
        'requirements_group': contract.requirements_group,
        'requirements_hash': requirements_hash,
        'python_path': python_path,
        'python_version': python_version,
        'python_fingerprint': _python_fingerprint(python_path),
        'updated_at': int(time.time()),
    }
    write_json_mapping(proof_path, payload, indent=2, sort_keys=True)


def _host_env_sync_proof_matches(
    contract: HostEnvContract,
    *,
    python_path: str,
    python_version: str,
    requirements_hash: str,
) -> bool:
    """Return whether the shared requirements-sync proof matches current env state."""
    payload = _load_host_env_sync_proof(_host_env_sync_proof_path(contract))
    if not payload:
        return False
    return all(
        (
            str(payload.get('schema_version') or '') == str(_HOST_ENV_SYNC_PROOF_SCHEMA_VERSION),
            str(payload.get('env_name') or '') == contract.env_name,
            str(payload.get('requirements_group') or '') == contract.requirements_group,
            str(payload.get('requirements_hash') or '') == requirements_hash,
            str(payload.get('python_path') or '') == python_path,
            normalize_python_minor(str(payload.get('python_version') or ''))
            == normalize_python_minor(python_version),
            str(payload.get('python_fingerprint') or '') == _python_fingerprint(python_path),
        )
    )


def _load_host_env_sync_proof(path: Path) -> dict:
    """Load one host-env requirements-sync proof payload."""
    return load_optional_json_mapping(path)


def _resolve_host_env_manager(contract: HostEnvContract, override: str = '') -> str:
    """Resolve the active conda-compatible tool for the host environment."""
    explicit = str(override or os.environ.get(_HOST_ENV_TOOL_ENV, '') or '').strip()
    if explicit:
        if shutil.which(explicit):
            return explicit
        message = 'Requested host env manager is not available: {0}'.format(explicit)
        raise RuntimeError(message)
    for candidate in contract.manager_candidates:
        if shutil.which(candidate):
            return candidate
    message = 'No supported host env manager found. Tried: {0}'.format(
        ', '.join(contract.manager_candidates)
    )
    raise RuntimeError(message)


def _collect_contract_issues(
    contract: HostEnvContract,
    *,
    requirements_path: str,
) -> Tuple[str, ...]:
    """Return contract drift issues for the canonical host environment."""
    issues = []
    try:
        baseline = load_conda_environment_baseline(contract)
    except RuntimeError as exc:
        issues.append(str(exc))
    else:
        if baseline.name != contract.env_name:
            issues.append(
                'Conda environment name drifted from host env contract: expected={0} actual={1}'.format(
                    contract.env_name,
                    baseline.name,
                )
            )
        if normalize_python_minor(baseline.python_version) != normalize_python_minor(
            contract.python_version
        ):
            issues.append(
                'Conda environment Python drifted from host env contract: expected={0} actual={1}'.format(
                    contract.python_version,
                    baseline.python_version,
                )
            )
    for forbidden_path in contract.forbidden_local_env_paths:
        if forbidden_path.exists():
            issues.append(
                'Remove deprecated repo-local env path and keep only the canonical host env: {0}'.format(
                    forbidden_path
                )
            )
    if not requirements_path:
        issues.append(
            'Required locked requirements group is missing: {0}'.format(contract.requirements_group)
        )
    return tuple(issues)


def _host_env_lock_path(contract: HostEnvContract) -> Path:
    """Return the shared host-env lock path for the contract."""
    return _host_env_lock_root() / '{0}.lock'.format(contract.env_name)


def _host_env_lock_root() -> Path:
    """Return the cross-worktree lock root for host-env mutations."""
    if os.name == 'nt':
        appdata = str(os.environ.get('LOCALAPPDATA') or os.environ.get('APPDATA') or '').strip()
        if appdata:
            return Path(appdata).expanduser().resolve() / 'di-effect' / 'locks' / 'host-env'
    xdg_state = str(os.environ.get('XDG_STATE_HOME') or '').strip()
    if xdg_state:
        return Path(xdg_state).expanduser().resolve() / 'di-effect' / 'locks' / 'host-env'
    xdg_cache = str(os.environ.get('XDG_CACHE_HOME') or '').strip()
    if xdg_cache:
        return Path(xdg_cache).expanduser().resolve() / 'di-effect' / 'locks' / 'host-env'
    return Path.home().resolve() / '.cache' / 'di-effect' / 'locks' / 'host-env'


def _host_env_state_root() -> Path:
    """Return the cross-worktree state root for shared host-env proof artifacts."""
    if os.name == 'nt':
        appdata = str(os.environ.get('LOCALAPPDATA') or os.environ.get('APPDATA') or '').strip()
        if appdata:
            return Path(appdata).expanduser().resolve() / 'di-effect' / 'state' / 'host-env'
    xdg_state = str(os.environ.get('XDG_STATE_HOME') or '').strip()
    if xdg_state:
        return Path(xdg_state).expanduser().resolve() / 'di-effect' / 'host-env'
    if sys.platform == 'darwin':
        return Path.home().resolve() / 'Library' / 'Application Support' / 'di-effect' / 'host-env'
    return Path.home().resolve() / '.local' / 'state' / 'di-effect' / 'host-env'


def _host_env_sync_proof_path(contract: HostEnvContract) -> Path:
    """Return the shared requirements-sync proof path for one host env."""
    repo_key = _host_env_repo_key(contract)
    return (
        _host_env_state_root()
        / repo_key
        / contract.env_name
        / '{0}.json'.format(contract.requirements_group)
    )


def _host_env_repo_key(contract: HostEnvContract) -> str:
    """Return one stable namespace key shared by linked worktrees of the same checkout family."""
    primary_root = resolve_primary_checkout_root(contract.root)
    normalized_root = os.path.normcase(str(primary_root))
    return hashlib.sha256(normalized_root.encode('utf-8')).hexdigest()[:16]


def _lock_is_stale(path: Path) -> bool:
    """Return whether the lock file is older than the stale threshold."""
    try:
        age = time.time() - path.stat().st_mtime
    except OSError:
        return False
    return age > _HOST_ENV_LOCK_STALE_SECONDS


@contextmanager
def _host_env_lock(contract: HostEnvContract):
    """Serialize shared host-env reads and writes across local worktrees."""
    lock_path = _host_env_lock_path(contract)
    lock_key = str(lock_path)
    if lock_key in _ACTIVE_HOST_ENV_LOCKS:
        yield
        return
    lock_path.parent.mkdir(parents=True, exist_ok=True)
    deadline = time.time() + _HOST_ENV_LOCK_TIMEOUT_SECONDS
    while True:
        try:
            fd = os.open(str(lock_path), os.O_CREAT | os.O_EXCL | os.O_WRONLY)
        except FileExistsError:
            if _lock_is_stale(lock_path):
                with suppress(FileNotFoundError):
                    lock_path.unlink()
                continue
            if time.time() >= deadline:
                message = 'Timed out waiting for canonical host env lock: {0}'.format(lock_path)
                raise RuntimeError(message) from None
            time.sleep(_HOST_ENV_LOCK_POLL_SECONDS)
            continue
        try:
            payload = 'pid={0}\nstarted_at={1}\n'.format(os.getpid(), int(time.time()))
            os.write(fd, payload.encode('utf-8'))
        except Exception:
            try:
                os.close(fd)
            finally:
                with suppress(OSError):
                    lock_path.unlink()
            raise
        else:
            os.close(fd)
        break
    _ACTIVE_HOST_ENV_LOCKS.add(lock_key)
    try:
        yield
    finally:
        _ACTIVE_HOST_ENV_LOCKS.discard(lock_key)
        with suppress(FileNotFoundError):
            lock_path.unlink()


def _resolve_requirements_path(contract: HostEnvContract) -> str:
    """Return the locked requirements path for the host environment, if available."""
    try:
        return str(
            resolve_requirements_path(
                root=contract.root,
                group=contract.requirements_group,
                require_lock=True,
            )
        )
    except (FileNotFoundError, KeyError):
        return ''


def _hash_file(path: Path) -> str:
    """Return one SHA-256 digest for a file."""
    try:
        return hashlib.sha256(path.read_bytes()).hexdigest()
    except OSError as exc:
        message = 'Failed to read host env requirements file: {0}'.format(path)
        raise RuntimeError(message) from exc


def _python_fingerprint(python_path: str) -> str:
    """Return one stable fingerprint for the resolved host-env interpreter."""
    candidate = Path(python_path).expanduser()
    try:
        resolved = candidate.resolve(strict=True)
        stat = resolved.stat()
    except OSError as exc:
        message = 'Failed to fingerprint host env Python: {0}'.format(python_path)
        raise RuntimeError(message) from exc
    return '{0}:{1}:{2}'.format(resolved, stat.st_size, stat.st_mtime_ns)


def _query_env_python_path(contract: HostEnvContract, manager: str) -> str:
    """Return the canonical environment Python path when the env exists."""
    result = subprocess.run(  # noqa: S603
        [
            manager,
            'run',
            '--name',
            contract.env_name,
            'python',
            '-c',
            'import sys; print(sys.executable)',
        ],
        cwd=str(contract.root),
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        universal_newlines=True,
        check=False,
    )
    if result.returncode != 0:
        return ''
    return str(result.stdout or '').strip().splitlines()[-1].strip() if result.stdout else ''


def _query_python_version(python_path: str) -> str:
    """Return the interpreter version string for one Python executable."""
    result = subprocess.run(  # noqa: S603
        [python_path, '-c', 'import sys; print(sys.version.split()[0])'],
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        universal_newlines=True,
        check=False,
    )
    if result.returncode != 0:
        message = 'Failed to query Python version: {0}'.format(python_path)
        raise RuntimeError(message)
    return str(result.stdout or '').strip()


def _run_checked(command: Sequence[str], *, cwd: Path) -> None:
    """Run one command and raise when it fails."""
    completed = subprocess.run(  # noqa: S603
        [str(part) for part in command],
        cwd=str(cwd),
        check=False,
    )
    if completed.returncode != 0:
        message = 'Host env command failed ({0}): {1}'.format(
            completed.returncode,
            _shell_join(command),
        )
        raise RuntimeError(message)


def _shell_join(parts: Sequence[str]) -> str:
    """Return one display-safe shell command string."""
    return ' '.join(_quote_shell(str(part)) for part in parts)


def _quote_shell(value: str) -> str:
    """Return one shell-quoted token."""
    if not value:
        return "''"
    safe = set('abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789._-/=:')
    if all(char in safe for char in value):
        return value
    return "'" + value.replace("'", "'\\''") + "'"
