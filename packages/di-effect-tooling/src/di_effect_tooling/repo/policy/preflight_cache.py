"""Policy preflight cache helpers for expensive read-only steps."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import Dict
from typing import List
from typing import Optional
from typing import cast

import di_effect_tooling.repo.compat_import_policy_state as compat_imports_state
import di_effect_tooling.repo.module_dependency_policy_state as module_dependency_contracts_state
import di_effect_tooling.repo.package_import_policy_state as package_import_contracts_state
import di_effect_tooling.repo.policy.compat_imports as compat_imports_logic
import di_effect_tooling.repo.policy.module_dependency_contracts as module_dependency_contracts_logic
import di_effect_tooling.repo.policy.package_import_contracts as package_import_contracts_logic
from di_effect_tooling.evidence.session import EvidenceSession
from di_effect_tooling.repo.packages import package_src_paths
from di_effect_tooling.workflow.cache import load_cache_entries

# ============================================================================
# Constants
# ============================================================================

_COMMAND_SCRIPT_INDEX = 1
_COMMAND_FLAG_INDEX = 2
_COMMAND_VALUE_INDEX = 3

# ============================================================================
# Helpers
# ============================================================================


def _env_mapping_enabled(env: Dict[str, str], name: str, *, default: bool = False) -> bool:
    """Return normalized boolean flag from one env mapping.

    Args:
        env (Dict[str, str]): Environment mapping.
        name (str): Variable name.
        default (bool): Default value.

    Returns:
        bool: True if flag is enabled.
    """
    raw = str(env.get(name, '') or '').strip().lower()
    if not raw:
        return default
    return raw in {'1', 'true', 'yes', 'on'}


def _resolve_cache_path_from_env(
    root: Path,
    env: Dict[str, str],
    *,
    env_name: str,
    default_path: Path,
) -> Path:
    """Resolve one cache path from step env override or default repo path.

    Args:
        root (Path): Repository root.
        env (Dict[str, str]): Environment mapping.
        env_name (str): Environment variable name.
        default_path (Path): Default repository path.

    Returns:
        Path: Resolved cache path.
    """
    raw = str(env.get(env_name, '') or '').strip()
    if raw:
        return Path(raw).expanduser().resolve()
    return (root / default_path).resolve()


def _command_matches(
    command: List[str], *, expected: str, index: int = _COMMAND_SCRIPT_INDEX
) -> bool:
    """Return whether one command contains the expected token at one fixed index."""
    return len(command) > index and command[index] == expected


def _command_slice_matches(
    command: List[str],
    *,
    expected: List[str],
    start_index: int = _COMMAND_SCRIPT_INDEX,
) -> bool:
    """Return whether one command matches an expected token slice."""
    stop_index = start_index + len(expected)
    return command[start_index:stop_index] == expected


def _resolve_existing_command_path(root: Path, raw_path: str) -> Optional[Path]:
    """Return one existing command path resolved relative to the repo root."""
    candidate = Path(raw_path)
    if not candidate.is_absolute():
        candidate = root / candidate
    if not candidate.exists():
        return None
    return candidate.resolve()


def _cache_entry_mapping(value: object) -> Dict[str, object]:
    """Return one string-key cache entry mapping when the loaded value is a dict."""
    if isinstance(value, dict):
        return cast(Dict[str, object], value)
    return {}


def _resolve_package_import_contract_dirs(root: Path, raw_paths: List[str]) -> List[Path]:
    """Return package directories selected by one package-import-contract command."""
    from di_effect_tooling.cli.package_metadata_runtime import collect_package_records_or_raise

    package_records = collect_package_records_or_raise(root)
    if not raw_paths:
        return [package.directory for package in package_records]

    package_dirs: List[Path] = []
    seen = set()
    for raw_path in raw_paths:
        resolved = _resolve_existing_command_path(root, raw_path)
        if resolved is None:
            continue
        for package in package_records:
            package_dir = package.directory.resolve()
            try:
                resolved.relative_to(package_dir)
            except ValueError:
                continue
            if package_dir not in seen:
                seen.add(package_dir)
                package_dirs.append(package.directory)
            break
    return package_dirs


def _compat_imports_preflight_cache_hit(root: Path, step: dict, step_env: Dict[str, str]) -> bool:
    """Return whether compat-import cache can skip this step before spawning a process.

    Args:
        root (Path): Repository root.
        step (dict): Step configuration.
        step_env (Dict[str, str]): Step environment.

    Returns:
        bool: True if cache hit.
    """
    if not _env_mapping_enabled(step_env, compat_imports_state.CACHE_ENV, default=False):
        return False
    command = [str(part) for part in step.get('command', [])]
    if not _command_matches(command, expected='scripts/checks/check_compat_imports.py'):
        return False
    requested_paths = [Path(item) for item in command[_COMMAND_FLAG_INDEX:]]
    package_targets = [(src.resolve(), src.parent.resolve()) for src in package_src_paths(root)]
    targets = compat_imports_logic.resolve_scan_targets(root, requested_paths or None)
    cache_path = _resolve_cache_path_from_env(
        root,
        step_env,
        env_name=compat_imports_state.CACHE_PATH_ENV,
        default_path=compat_imports_state.DEFAULT_CACHE_PATH,
    )
    cache_entries = load_cache_entries(
        cache_path, expected_version=compat_imports_state.CACHE_VERSION
    )
    cached = _cache_entry_mapping(cache_entries.get(compat_imports_logic.cache_key(targets), {}))
    if cached:
        repo_state = compat_imports_logic.compute_compat_repo_state(
            root,
            targets,
            package_targets,
            script_path=root / 'scripts/checks/check_compat_imports.py',
            env=step_env,
        )
        if repo_state is not None and cached.get('repo_state') == repo_state:
            return True
    fingerprint = compat_imports_logic.compute_fingerprint(
        root,
        targets,
        package_targets,
        script_path=root / 'scripts/checks/check_compat_imports.py',
    )
    if not fingerprint:
        return False
    return cached.get('fingerprint') == fingerprint


def _module_dependency_contracts_preflight_cache_hit(
    root: Path,
    step: dict,
    step_env: Dict[str, str],
) -> bool:
    """Return whether module-dependency cache can skip this step before spawning a process.

    Args:
        root (Path): Repository root.
        step (dict): Step configuration.
        step_env (Dict[str, str]): Step environment.

    Returns:
        bool: True if cache hit.
    """
    if not _env_mapping_enabled(
        step_env, module_dependency_contracts_state.CACHE_ENV, default=False
    ):
        return False
    command = [str(part) for part in step.get('command', [])]
    if not _command_matches(
        command, expected='scripts/checks/check_module_dependency_contracts.py'
    ):
        return False
    requested_paths = [Path(item) for item in command[_COMMAND_FLAG_INDEX:]]
    governed_files = list(
        module_dependency_contracts_logic.iter_governed_python_files(
            root,
            requested_paths or None,
        )
    )
    cache_path = _resolve_cache_path_from_env(
        root,
        step_env,
        env_name=module_dependency_contracts_state.CACHE_PATH_ENV,
        default_path=module_dependency_contracts_state.DEFAULT_CACHE_PATH,
    )
    cache_entries = load_cache_entries(
        cache_path,
        expected_version=module_dependency_contracts_state.CACHE_VERSION,
    )
    fingerprint = module_dependency_contracts_logic.compute_fingerprint(
        root,
        governed_files,
        input_paths=module_dependency_contracts_state.MODULE_DEPENDENCY_CONTRACTS_CACHE_INPUT_PATHS,
        script_path=root / 'scripts/checks/check_module_dependency_contracts.py',
    )
    if not fingerprint:
        return False
    cached = _cache_entry_mapping(
        cache_entries.get(module_dependency_contracts_logic.cache_key(governed_files), {})
    )
    return cached.get('fingerprint') == fingerprint


def _package_import_contracts_preflight_cache_hit(
    root: Path,
    step: dict,
    step_env: Dict[str, str],
) -> bool:
    """Return whether package-import-contract cache can skip this step before spawn.

    Args:
        root (Path): Repository root.
        step (dict): Policy step configuration.
        step_env (Dict[str, str]): Step environment variables.

    Returns:
        bool: True if cache hit.
    """
    if not _env_mapping_enabled(step_env, package_import_contracts_state.CACHE_ENV, default=False):
        return False
    command = [str(part) for part in step.get('command', [])]
    if not _command_matches(command, expected='scripts/checks/check_package_import_contracts.py'):
        return False

    try:
        package_dirs = _resolve_package_import_contract_dirs(root, command[_COMMAND_FLAG_INDEX:])
    except (OSError, TypeError, ValueError):
        return False

    cache_path = _resolve_cache_path_from_env(
        root,
        step_env,
        env_name=package_import_contracts_state.CACHE_PATH_ENV,
        default_path=package_import_contracts_state.DEFAULT_CACHE_PATH,
    )
    cache_entries = load_cache_entries(
        cache_path,
        expected_version=package_import_contracts_state.CACHE_VERSION,
    )
    fingerprint = package_import_contracts_logic.compute_fingerprint(
        root,
        package_dirs,
        input_paths=package_import_contracts_state.PACKAGE_IMPORT_CONTRACTS_CACHE_INPUT_PATHS,
        script_path=root / 'scripts/checks/check_package_import_contracts.py',
    )
    if not fingerprint:
        return False
    cached = _cache_entry_mapping(
        cache_entries.get(package_import_contracts_logic.cache_key(package_dirs), {})
    )
    return cached.get('fingerprint') == fingerprint


def _import_boundary_contracts_preflight_cache_hit(
    root: Path,
    step: dict,
    step_env: Dict[str, str],
) -> bool:
    """Return whether import-boundary cache can skip this step before spawn.

    Args:
        root (Path): Repository root.
        step (dict): Policy step configuration.
        step_env (Dict[str, str]): Step environment variables.

    Returns:
        bool: True if cache hit.
    """
    from scripts.checks import check_import_boundary_contracts as import_boundary_contracts

    if not _env_mapping_enabled(step_env, import_boundary_contracts.CACHE_ENV, default=False):
        return False
    command = [str(part) for part in step.get('command', [])]
    if not _command_matches(command, expected='scripts/checks/check_import_boundary_contracts.py'):
        return False
    boundary_files = import_boundary_contracts._resolve_boundary_files(
        root,
        env=step_env,
    )
    cache_path = _resolve_cache_path_from_env(
        root,
        step_env,
        env_name=import_boundary_contracts.CACHE_PATH_ENV,
        default_path=import_boundary_contracts.DEFAULT_CACHE_PATH,
    )
    cache_entries = load_cache_entries(
        cache_path,
        expected_version=import_boundary_contracts.CACHE_VERSION,
    )
    fingerprint = import_boundary_contracts._compute_fingerprint(root, boundary_files)
    if not fingerprint:
        return False
    cached = _cache_entry_mapping(
        cache_entries.get(import_boundary_contracts._cache_key(boundary_files), {})
    )
    return cached.get('fingerprint') == fingerprint


def _pydoclint_preflight_cache_hit(root: Path, step: dict, step_env: Dict[str, str]) -> bool:
    """Return whether pydoclint cache can skip this step before spawning a process.

    Args:
        root (Path): Repository root.
        step (dict): Policy step configuration.
        step_env (Dict[str, str]): Step environment variables.

    Returns:
        bool: True if cache hit.
    """
    from scripts.run import run_pydoclint

    if not _env_mapping_enabled(step_env, run_pydoclint.CACHE_ENV, default=False):
        return False
    command = [str(part) for part in step.get('command', [])]
    if not _command_matches(command, expected='scripts/run/run_pydoclint.py'):
        return False
    targets = list(command[_COMMAND_FLAG_INDEX:])
    if not run_pydoclint._can_cache_targets(root, targets):
        return False
    cache_path = _resolve_cache_path_from_env(
        root,
        step_env,
        env_name=run_pydoclint.CACHE_PATH_ENV,
        default_path=run_pydoclint.DEFAULT_CACHE_PATH,
    )
    cache_entries = load_cache_entries(cache_path, expected_version=run_pydoclint.CACHE_VERSION)
    return run_pydoclint._all_batches_cached(root, targets, cache_entries)


def _mypy_preflight_cache_hit(root: Path, step: dict, step_env: Dict[str, str]) -> bool:
    """Return whether mypy cache can skip this step before spawning a process.

    Args:
        root (Path): Repository root.
        step (dict): Policy step configuration.
        step_env (Dict[str, str]): Step environment variables.

    Returns:
        bool: True if cache hit.
    """
    from scripts.run import run_mypy

    if not _env_mapping_enabled(step_env, run_mypy.CACHE_ENV, default=False):
        return False
    if run_mypy.MYPY_ENV_OVERRIDE in step_env or run_mypy.MYPY_CONDA_ENVS_ENV in step_env:
        return False
    command = [str(part) for part in step.get('command', [])]
    if not _command_matches(command, expected='scripts/run/run_mypy.py'):
        return False
    targets = list(command[_COMMAND_FLAG_INDEX:])
    if not run_mypy._can_cache_targets(root, targets):
        return False
    target = run_mypy._parse_python_version(run_mypy._load_target(root))
    effective_target = target
    python_exe = run_mypy._select_python_exe()
    allow_typed_ast_fallback = _env_mapping_enabled(
        step_env,
        run_mypy.MYPY_TYPED_AST_FALLBACK_ENV,
        default=True,
    )
    if run_mypy._requires_typed_ast(target) and not run_mypy._has_typed_ast(python_exe):
        if not allow_typed_ast_fallback:
            return False
        effective_target = run_mypy._typed_ast_fallback_target(target)
    if not run_mypy._can_cache_context(
        python_exe,
        target,
        effective_target,
        allow_typed_ast_fallback=allow_typed_ast_fallback,
    ):
        return False
    env = run_mypy.apply_pythonpath()
    run_mypy._add_warning_filter(env, 'ignore::DeprecationWarning')
    run_mypy._ensure_mypy_path(env)
    cache_path = _resolve_cache_path_from_env(
        root,
        step_env,
        env_name=run_mypy.CACHE_PATH_ENV,
        default_path=run_mypy.DEFAULT_CACHE_PATH,
    )
    cache_entries = load_cache_entries(cache_path, expected_version=run_mypy.CACHE_VERSION)
    return run_mypy._all_batches_cached(
        root,
        targets,
        cache_entries,
        python_exe=python_exe,
        python_version=effective_target,
        env=env,
        use_daemon=False,
    )


def _docstring_coverage_preflight_cache_hit(
    root: Path,
    step: dict,
    step_env: Dict[str, str],
) -> bool:
    """Return whether docstring-coverage cache can skip this step before spawning a process.

    Args:
        root (Path): Repository root.
        step (dict): Policy step configuration.
        step_env (Dict[str, str]): Step environment variables.

    Returns:
        bool: True if cache hit.
    """
    from scripts.run import run_docstr_coverage

    if not _env_mapping_enabled(
        step_env,
        run_docstr_coverage.DOCSTR_COVERAGE_CACHE_ENABLE_ENV,
        default=False,
    ):
        return False
    command = [str(part) for part in step.get('command', [])]
    has_docstr_config = (
        _command_matches(command, expected='scripts/run/run_docstr_coverage.py')
        and len(command) > _COMMAND_VALUE_INDEX
        and command[_COMMAND_FLAG_INDEX] == '--docstr-config'
    )
    if not has_docstr_config:
        return False
    config_file = run_docstr_coverage.resolve_config_path(
        Path(command[_COMMAND_VALUE_INDEX]),
        root=root,
    )
    paths = [Path(item) for item in command[_COMMAND_VALUE_INDEX + 1 :]] if config_file else []
    if not config_file or not paths:
        return False
    cache_path = _resolve_cache_path_from_env(
        root,
        step_env,
        env_name=run_docstr_coverage.DOCSTR_COVERAGE_CACHE_PATH_ENV,
        default_path=run_docstr_coverage.DOCSTR_COVERAGE_DEFAULT_CACHE_PATH,
    )
    cache_entries = load_cache_entries(
        cache_path,
        expected_version=run_docstr_coverage.DOCSTR_COVERAGE_CACHE_VERSION,
    )
    fingerprint = run_docstr_coverage._compute_fingerprint(
        config_file,
        paths,
        run_docstr_coverage.SCRIPT_ROOT,
    )
    output_path = run_docstr_coverage.ensure_output_file(run_docstr_coverage.DEFAULT_OUTPUT)
    cached = _cache_entry_mapping(
        cache_entries.get(run_docstr_coverage._cache_key(config_file, paths), {})
    )
    if not cached:
        cached = _cache_entry_mapping(
            cache_entries.get(run_docstr_coverage._cache_key(config_file), {})
        )
    return bool(fingerprint) and output_path.exists() and cached.get('fingerprint') == fingerprint


def _openspec_artifact_paths_preflight_cache_hit(
    root: Path,
    step: dict,
    step_env: Dict[str, str],
) -> bool:
    """Return whether OpenSpec artifact-path cache can skip this step before spawn.

    Args:
        root (Path): Repository root.
        step (dict): Policy step configuration.
        step_env (Dict[str, str]): Step environment variables.

    Returns:
        bool: True if cache hit.
    """
    from scripts.checks import check_openspec_artifact_paths as openspec_artifact_paths

    if not _env_mapping_enabled(step_env, openspec_artifact_paths.CACHE_ENV, default=False):
        return False
    command = [str(part) for part in step.get('command', [])]
    if not _command_matches(command, expected='scripts/checks/check_openspec_artifact_paths.py'):
        return False
    cache_path = _resolve_cache_path_from_env(
        root,
        step_env,
        env_name=openspec_artifact_paths.CACHE_PATH_ENV,
        default_path=openspec_artifact_paths.DEFAULT_CACHE_PATH,
    )
    cache_entries = load_cache_entries(
        cache_path,
        expected_version=openspec_artifact_paths.CACHE_VERSION,
    )
    fingerprint = openspec_artifact_paths._compute_fingerprint(root)
    if not fingerprint:
        return False
    cached = _cache_entry_mapping(cache_entries.get(openspec_artifact_paths._CACHE_KEY, {}))
    return cached.get('fingerprint') == fingerprint


def _governance_mapping_preflight_cache_hit(
    root: Path,
    step: dict,
    step_env: Dict[str, str],
) -> bool:
    """Return whether governance-mapping cache can skip this step before spawning a process.

    Args:
        root (Path): Repository root.
        step (dict): Policy step configuration.
        step_env (Dict[str, str]): Step environment variables.

    Returns:
        bool: True if cache hit.
    """
    from scripts.generate import generate_governance_mapping

    if not _env_mapping_enabled(step_env, generate_governance_mapping.CACHE_ENV, default=False):
        return False
    command = [str(part) for part in step.get('command', [])]
    if not _command_matches(command, expected='scripts/generate/generate_governance_mapping.py'):
        return False
    if '--check' not in command[_COMMAND_FLAG_INDEX:]:
        return False
    output_json = generate_governance_mapping._abs_output_path(
        root,
        Path(str(generate_governance_mapping.GOVERNANCE_MAPPING_OUTPUT_JSON_PATH)),
    )
    output_md = generate_governance_mapping._abs_output_path(
        root,
        Path(str(generate_governance_mapping.GOVERNANCE_MAPPING_OUTPUT_MD_PATH)),
    )
    docs_output = generate_governance_mapping._abs_output_path(
        root,
        Path(str(generate_governance_mapping.GOVERNANCE_MAPPING_DOCS_OUTPUT_PATH)),
    )
    cache_path = _resolve_cache_path_from_env(
        root,
        step_env,
        env_name=generate_governance_mapping.CACHE_PATH_ENV,
        default_path=generate_governance_mapping.DEFAULT_CACHE_PATH,
    )
    cache_entries = load_cache_entries(
        cache_path,
        expected_version=generate_governance_mapping.CACHE_VERSION,
    )
    fingerprint = generate_governance_mapping._compute_fingerprint(root)
    output_fingerprints = generate_governance_mapping._compute_output_fingerprints(
        [output_json, output_md, docs_output]
    )
    if not fingerprint or output_fingerprints is None:
        return False
    cached = _cache_entry_mapping(
        cache_entries.get(
            generate_governance_mapping._cache_key(output_json, output_md, docs_output),
            {},
        )
    )
    return cached.get('fingerprint') == fingerprint and cached.get('outputs') == output_fingerprints


def _doc_registry_sync_preflight_cache_hit(
    root: Path,
    step: dict,
    step_env: Dict[str, str],
) -> bool:
    """Return whether doc-registry sync cache can skip this step before spawning a process.

    Args:
        root (Path): Repository root.
        step (dict): Policy step configuration.
        step_env (Dict[str, str]): Step environment variables.

    Returns:
        bool: True if cache hit.
    """
    import di_effect_tooling.docs.registry_sync_cache as docs_registry_sync_cache
    from scripts.docs import generate_ssot_views

    if not _env_mapping_enabled(
        step_env,
        docs_registry_sync_cache.DOC_REGISTRY_SYNC_CACHE_ENV,
        default=False,
    ):
        return False
    command = [str(part) for part in step.get('command', [])]
    if not _command_slice_matches(
        command,
        expected=['-m', 'scripts.docs.generate_ssot_views'],
    ):
        return False
    if '--check' not in command[_COMMAND_VALUE_INDEX:]:
        return False
    targets = [Path(item) for item in command[_COMMAND_VALUE_INDEX + 1 :]]
    ssot_root = generate_ssot_views.resolve_repo_path(root, generate_ssot_views.DEFAULT_SSOT_ROOT)
    taxonomy_path = generate_ssot_views.resolve_repo_path(
        root, generate_ssot_views.DEFAULT_TAXONOMY
    )
    registry_path = generate_ssot_views.resolve_repo_path(
        root, generate_ssot_views.DEFAULT_REGISTRY
    )
    registry_md_path = generate_ssot_views.resolve_repo_path(
        root,
        generate_ssot_views.DEFAULT_REGISTRY_MD,
    )
    redirects_path = generate_ssot_views.resolve_repo_path(
        root, generate_ssot_views.DEFAULT_REDIRECTS
    )
    scope = generate_ssot_views._resolve_scope(root, ssot_root, targets or None)
    if scope is None:
        current_paths = generate_ssot_views._collect_paths(ssot_root)
        scope_rel_paths: List[str] = []
        current_rel_paths = {path.relative_to(ssot_root).as_posix() for path in current_paths}
    else:
        current_paths, scope_rel_paths = scope
        current_rel_paths = generate_ssot_views._collect_existing_scope_rel_paths(
            ssot_root,
            scope_rel_paths,
        )
    cache_path = _resolve_cache_path_from_env(
        root,
        step_env,
        env_name='DI_EFFECT_DOC_REGISTRY_SYNC_CACHE_PATH',
        default_path=Path('var/cache/docs/doc_registry_sync.json'),
    )
    cache_entries = docs_registry_sync_cache.load_entries(cache_path)
    fingerprint = docs_registry_sync_cache.compute_fingerprint(
        root,
        current_paths=current_paths,
        scope_rel_paths=scope_rel_paths,
        current_rel_paths=current_rel_paths,
        taxonomy_path=taxonomy_path,
        redirects_path=redirects_path,
        registry_md_input_path=None,
        source='filesystem',
        prune=True,
    )
    output_fingerprints = docs_registry_sync_cache.compute_output_fingerprints(
        [registry_path, registry_md_path]
    )
    if not fingerprint or output_fingerprints is None:
        return False
    cached = _cache_entry_mapping(
        cache_entries.get(
            docs_registry_sync_cache.cache_key(
                registry_path=registry_path,
                registry_md_path=registry_md_path,
                source='filesystem',
                prune=True,
                scope_rel_paths=scope_rel_paths,
            ),
            {},
        )
    )
    return cached.get('fingerprint') == fingerprint and cached.get('outputs') == output_fingerprints


def _maybe_emit_preflight_cache_skip(
    *,
    label: str,
    step: dict,
    step_env: Dict[str, str],
    root: Path,
    evidence: EvidenceSession,
) -> bool:
    """Emit cache-hit skip for selected expensive checks before child-process spawn.

    Args:
        label (str): Step label.
        step (dict): Step configuration.
        step_env (Dict[str, str]): Step environment variables.
        root (Path): Repository root.
        evidence (EvidenceSession): Evidence session.

    Returns:
        bool: True if cache skip was emitted.
    """
    handlers = (
        (
            'Check compat imports',
            _compat_imports_preflight_cache_hit,
            ('Compat import check skipped: cache hit.',),
        ),
        (
            'Check module dependency contracts',
            _module_dependency_contracts_preflight_cache_hit,
            ('Module dependency contracts skipped: cache hit.',),
        ),
        (
            'Check package import contracts',
            _package_import_contracts_preflight_cache_hit,
            ('Package import contract skipped: cache hit.',),
        ),
        (
            'Check import boundary contracts',
            _import_boundary_contracts_preflight_cache_hit,
            ('Import boundary contracts skipped: cache hit.',),
        ),
        (
            'Check pydoclint',
            _pydoclint_preflight_cache_hit,
            ('Pydoclint skipped: cache hit.',),
        ),
        (
            'Check mypy',
            _mypy_preflight_cache_hit,
            ('Mypy skipped: cache hit.',),
        ),
        (
            'Check docstring coverage',
            _docstring_coverage_preflight_cache_hit,
            (
                'Docstring coverage skipped: cache hit.',
                'Output: var/reports/quality/docstr-coverage.txt',
            ),
        ),
        (
            'Check OpenSpec artifact path contract',
            _openspec_artifact_paths_preflight_cache_hit,
            ('OpenSpec artifact path contract skipped: cache hit.',),
        ),
        (
            'Check governance mapping',
            _governance_mapping_preflight_cache_hit,
            ('Governance mapping skipped: cache hit.',),
        ),
        (
            'Check doc registry sync',
            _doc_registry_sync_preflight_cache_hit,
            ('DocOS registry sync skipped: cache hit.',),
        ),
    )
    for expected_label, checker, messages in handlers:
        if label != expected_label:
            continue
        if not checker(root, step, step_env):
            return False
        for message in messages:
            evidence.emit(message)
        return True
    return False
