"""Package-owned CLI surface for deptry dependency audits.

Responsibility: expose the canonical deptry CLI and emit stable governed-package reports.
Usage: invoke via `di-effect repo check quality deptry`.
Boundary: CLI binding plus subprocess execution only.
"""

# ============================================================================
# Imports
# ============================================================================

import tempfile
from collections.abc import Iterable as IterableABC
from collections.abc import Mapping as MappingABC
from pathlib import Path
from typing import Dict
from typing import Iterable
from typing import List
from typing import Optional
from typing import Set
from typing import Tuple

from di_effect_compat.typing.dynamic import DynamicValue
from di_effect_core.runtime.fingerprints.content import fingerprint_tokens
from di_effect_core.runtime.fingerprints.filesystem import append_path_stat_tokens
from di_effect_stdlib.config.loaders.formats.json.load import load_json_document
from di_effect_stdlib.io.path_scan import iter_repo_paths_by_suffix
from di_effect_stdlib.io.paths import safe_resolve
from di_effect_tooling.cli.metadata.package import PACKAGE_METADATA_ERROR_EXIT_CODE
from di_effect_tooling.cli.metadata.package import collect_package_records_or_emit_check_error
from di_effect_tooling.cli.metadata.package import resolve_package_records_or_emit_check_error
from di_effect_tooling.cli.reporting.checks.report import emit_check_notice
from di_effect_tooling.cli.reporting.checks.report import emit_check_skip
from di_effect_tooling.cli.reporting.checks.result.cache import run_fingerprint_check
from di_effect_tooling.cli.reporting.checks.result.issues import emit_issue_check_outcome
from di_effect_tooling.cli.runtime_support.command import run_local_prepared_command
from di_effect_tooling.cli.runtime_support.config import CONFIG_OPTION
from di_effect_tooling.cli.runtime_support.config import CONFIG_SECTION_OPTION
from di_effect_tooling.cli.runtime_support.config import LOG_JSON_OPTION
from di_effect_tooling.cli.runtime_support.contracts.changed_scope import BASE_OPTION
from di_effect_tooling.cli.runtime_support.contracts.changed_scope import HEAD_OPTION
from di_effect_tooling.cli.runtime_support.contracts.changed_scope import changed_only_option
from di_effect_tooling.cli.runtime_support.entrypoint import typer
from di_effect_tooling.cli.runtime_support.entrypoint import typer_app_main
from di_effect_tooling.git.commands.changes import git_changed_files
from di_effect_tooling.git.commands.changes import resolve_diff_base
from di_effect_tooling.process.commands.discovery import require_executable
from di_effect_tooling.process.commands.execution.run import run_command
from di_effect_tooling.process.commands.results.access import EXTERNAL_TEXT_ERRORS
from di_effect_tooling.process.commands.results.access import command_exit_code
from di_effect_tooling.process.commands.results.access import command_stderr
from di_effect_tooling.process.commands.results.access import command_stdout
from di_effect_tooling.repo.package.inventory.records import PackageRecord
from di_effect_tooling.repo.paths.strings import normalize_slash_path
from di_effect_tooling.repo.policy.checks.quality.deptry import DEPTRY_ENFORCED_ISSUE_CODES
from di_effect_tooling.repo.policy.checks.quality.deptry import DEPTRY_GLOBAL_TRIGGER_PATHS
from di_effect_tooling.repo.policy.checks.quality.deptry import DEPTRY_IGNORE_ISSUE_CODES
from di_effect_tooling.repo.policy.checks.quality.deptry import DEPTRY_IGNORE_NOTEBOOKS
from di_effect_tooling.repo.policy.checks.quality.deptry import DEPTRY_KNOWN_FIRST_PARTY_MODULES
from di_effect_tooling.repo.policy.checks.quality.deptry import DEPTRY_PACKAGE_MODULE_NAME_MAP
from di_effect_tooling.repo.policy.checks.quality.deptry import DEPTRY_PACKAGE_ROOT
from di_effect_tooling.repo.policy.checks.quality.deptry import DEPTRY_PYPROJECT_FILENAME
from di_effect_tooling.repo.policy.checks.quality.deptry import DEPTRY_SRC_DIR_NAME
from di_effect_tooling.repo.policy.checks.quality.deptry import deptry_rule_ignores_for_package
from di_effect_tooling.repo.runtime.paths.root import repo_root

# ============================================================================
# Types and Constants
# ============================================================================

CHECK_TITLE = 'deptry dependency hygiene'
_PACKAGE_PATH_PART_COUNT = 3
CACHE_ENV = 'DI_EFFECT_DEPTRY_CACHE'
CACHE_PATH_ENV = 'DI_EFFECT_DEPTRY_CACHE_PATH'
CACHE_VERSION = 1
DEFAULT_CACHE_PATH = Path('var/cache/quality/deptry.json')
CACHE_KEY = 'deptry'

# ============================================================================
# CLI
# ============================================================================

app = typer.Typer(help='Run deptry dependency audits with repo defaults.', add_completion=False)

PACKAGE_OPTION = typer.Option(
    None,
    '--package',
    '-p',
    help='Package name or package path to audit (repeatable).',
)

CHANGED_ONLY_OPTION = changed_only_option('Audit only packages touched in the current diff scope.')


@app.command('run')
def command(
    ctx: typer.Context,
    package: Optional[List[str]] = PACKAGE_OPTION,
    changed_only: bool = CHANGED_ONLY_OPTION,
    base: Optional[str] = BASE_OPTION,
    head: Optional[str] = HEAD_OPTION,
    config_path: Optional[str] = CONFIG_OPTION,
    config_section: Optional[str] = CONFIG_SECTION_OPTION,
    log_json: bool = LOG_JSON_OPTION,
) -> int:
    """Run deptry dependency audits."""
    return run_local_prepared_command(
        locals(),
        runner=run,
    )


# ============================================================================
# Public API
# ============================================================================


def run(args: DynamicValue) -> int:
    """Run deptry against the resolved governed package set."""
    root = repo_root()
    packages = _resolve_package_records(
        root,
        requested_packages=list(args.package or []),
        changed_only=bool(args.changed_only),
        base=getattr(args, 'base', None),
        head=getattr(args, 'head', None),
    )
    if packages is None:
        return PACKAGE_METADATA_ERROR_EXIT_CODE
    if not packages:
        emit_check_skip(CHECK_TITLE, reason='no governed package dependency changes in scope')
        return 0

    executable = require_executable(
        'deptry',
        install_hint='Install deptry first (for example via the repo dev requirements).',
    )
    if not executable:
        return 1

    return run_fingerprint_check(
        title=CHECK_TITLE,
        root=root,
        cache_env=CACHE_ENV,
        cache_path_env=CACHE_PATH_ENV,
        default_path=DEFAULT_CACHE_PATH,
        cache_version=CACHE_VERSION,
        cache_key=CACHE_KEY,
        fingerprint_provider=lambda: compute_deptry_fingerprint(
            root,
            packages=packages,
            executable=executable,
        ),
        run_check=lambda _cache_state: _run_deptry_scan(
            root=root,
            packages=packages,
            executable=executable,
        ),
    )


def compute_deptry_fingerprint(
    root: Path,
    *,
    packages: List[PackageRecord],
    executable: str,
) -> Optional[str]:
    """Return a stat fingerprint for one deptry package set."""
    tokens = [
        f'{CACHE_KEY}:v{CACHE_VERSION}',
        'packages:' + '\0'.join(package.directory_name for package in packages),
        'rules:' + '\0'.join(_string_tuple(DEPTRY_ENFORCED_ISSUE_CODES)),
        'ignored:' + '\0'.join(_string_tuple(DEPTRY_IGNORE_ISSUE_CODES)),
        'first_party:' + '\0'.join(_string_tuple(DEPTRY_KNOWN_FIRST_PARTY_MODULES)),
        f'ignore_notebooks:{bool(DEPTRY_IGNORE_NOTEBOOKS)}',
        'module_map:' + _package_module_name_map_arg(),
    ]
    inputs = [
        Path(executable),
        Path(__file__).resolve(),
        root / '.config/tooling/repo/deptry.toml',
        root / 'pyproject.toml',
    ]
    for package in packages:
        inputs.append(package.pyproject_path)
        inputs.extend(iter_repo_paths_by_suffix(package.src_path, suffixes=['.py', '.pyi']))
    if not append_path_stat_tokens(tokens, _unique_paths(inputs)):
        return None
    return fingerprint_tokens(tokens)


def _run_deptry_scan(
    *,
    root: Path,
    packages: List[PackageRecord],
    executable: str,
) -> int:
    findings: List[str] = []
    runtime_errors: List[str] = []
    with tempfile.TemporaryDirectory(prefix='di-effect-deptry-') as temp_dir:
        report_root = Path(temp_dir)
        for package in packages:
            package_findings, runtime_error = _audit_package(
                executable=executable,
                root=root,
                package=package,
                report_root=report_root,
            )
            findings.extend(package_findings)
            if runtime_error:
                runtime_errors.append(runtime_error)

    rows = [
        ('Packages', len(packages)),
        ('Rules', ', '.join(_string_tuple(DEPTRY_ENFORCED_ISSUE_CODES))),
    ]
    issues = runtime_errors or findings
    return emit_issue_check_outcome(
        CHECK_TITLE,
        rows=rows,
        issues=issues,
        hint=(
            'fix the deptry runner inputs or install the declared dependency backend'
            if runtime_errors
            else (
                'declare direct runtime dependencies, classify repo-local first-party modules, '
                'or remove transitive imports'
            )
        ),
        issue_title='Runner issues' if runtime_errors else 'Dependency findings',
        success_detail=f'packages={len(packages)}',
    )


def build_deptry_command(
    *,
    executable: str,
    package_name: str,
    report_path: Path,
) -> List[str]:
    """Build the deptry command for one package."""
    command = [
        executable,
        _deptry_src_dir_name(),
        '--config',
        _deptry_pyproject_filename(),
        '--no-ansi',
        '--json-output',
        str(report_path),
    ]
    if DEPTRY_IGNORE_NOTEBOOKS:
        command.append('--ignore-notebooks')
    ignored_issue_codes = _string_tuple(DEPTRY_IGNORE_ISSUE_CODES)
    if ignored_issue_codes:
        command.extend(['--ignore', ','.join(ignored_issue_codes)])
    for module_name in _string_tuple(DEPTRY_KNOWN_FIRST_PARTY_MODULES):
        command.extend(['--known-first-party', module_name])
    module_name_map = _package_module_name_map_arg()
    if module_name_map:
        command.extend(['--package-module-name-map', module_name_map])
    per_rule_ignores = _package_rule_ignores_arg(package_name)
    if per_rule_ignores:
        command.extend(['--per-rule-ignores', per_rule_ignores])
    return command


# ============================================================================
# Private Helpers
# ============================================================================


def _resolve_package_records(
    root: Path,
    *,
    requested_packages: List[str],
    changed_only: bool,
    base: Optional[str],
    head: Optional[str],
) -> Optional[List[PackageRecord]]:
    if requested_packages:
        return _resolve_requested_package_records(root, requested_packages)
    if changed_only:
        return _resolve_changed_package_records(root, base=base, head=head)
    return _governed_package_records(root)


def _resolve_requested_package_records(
    root: Path,
    requested_packages: List[str],
) -> Optional[List[PackageRecord]]:
    governed_packages = _governed_package_records(root)
    if governed_packages is None:
        return None
    normalized_tokens: List[str] = []
    for raw in requested_packages:
        token = str(raw or '').strip()
        if not token:
            continue
        normalized_tokens.append(_normalize_requested_package_token(root, governed_packages, token))
    return resolve_package_records_or_emit_check_error(
        CHECK_TITLE,
        governed_packages,
        normalized_tokens,
    )


def _resolve_changed_package_records(
    root: Path,
    *,
    base: Optional[str],
    head: Optional[str],
) -> Optional[List[PackageRecord]]:
    governed_packages = _governed_package_records(root)
    if governed_packages is None:
        return None

    changed = _load_changed_paths(root, base=base, head=head)
    if changed is None:
        emit_check_notice(
            CHECK_TITLE,
            notice='unable to resolve git changed files; falling back to full governed package scan',
        )
        return governed_packages

    normalized = _normalize_changed_paths(changed)
    if any(path in _string_set(DEPTRY_GLOBAL_TRIGGER_PATHS) for path in normalized):
        return governed_packages

    package_directory_names = _collect_changed_package_directory_names(normalized)
    return _order_packages_by_directory_name(governed_packages, package_directory_names)


def _load_changed_paths(
    root: Path,
    *,
    base: Optional[str],
    head: Optional[str],
) -> Optional[List[str]]:
    resolved_base = resolve_diff_base(root, base) if (base or head) else None
    return git_changed_files(
        root,
        resolved_base,
        head,
        include_untracked=resolved_base is None,
    )


def _normalize_changed_paths(paths: List[str]) -> List[str]:
    normalized: List[str] = []
    for path in paths:
        token = _normalize_rel_path(path)
        if token:
            normalized.append(token)
    return normalized


def _collect_changed_package_directory_names(paths: List[str]) -> List[str]:
    package_prefix = _deptry_package_root().rstrip('/') + '/'
    src_prefix = _deptry_src_dir_name().rstrip('/') + '/'
    package_directory_names: List[str] = []
    for rel_path in paths:
        if not rel_path.startswith(package_prefix):
            continue
        parts = rel_path.split('/', _PACKAGE_PATH_PART_COUNT - 1)
        if len(parts) < _PACKAGE_PATH_PART_COUNT:
            continue
        package_directory_name = parts[1]
        package_rel = parts[2]
        if package_rel == _deptry_pyproject_filename() or package_rel.startswith(src_prefix):
            package_directory_names.append(package_directory_name)
    return package_directory_names


def _order_packages_by_directory_name(
    packages: List[PackageRecord],
    package_directory_names: List[str],
) -> List[PackageRecord]:
    available = {package.directory_name: package for package in packages}
    ordered: List[PackageRecord] = []
    seen: Set[Path] = set()
    for package_directory_name in package_directory_names:
        package = available.get(package_directory_name)
        if package is None:
            continue
        package_key = safe_resolve(package.directory)
        if package_key in seen:
            continue
        seen.add(package_key)
        ordered.append(package)
    return ordered


def _unique_paths(paths: Iterable[Path]) -> List[Path]:
    ordered: List[Path] = []
    seen: Set[Path] = set()
    for path in paths:
        resolved = safe_resolve(path)
        if resolved in seen:
            continue
        seen.add(resolved)
        ordered.append(resolved)
    return ordered


def _governed_package_records(root: Path) -> Optional[List[PackageRecord]]:
    packages = collect_package_records_or_emit_check_error(CHECK_TITLE, root=root)
    if packages is None:
        return None
    return [package for package in packages if _is_governed_package_dir(package)]


def _normalize_requested_package_token(
    root: Path,
    packages: List[PackageRecord],
    token: str,
) -> str:
    candidate = Path(token)
    if not candidate.is_absolute():
        candidate = root / candidate
    if not candidate.exists():
        return token

    matched = _match_package_record_for_path(safe_resolve(candidate), packages)
    if matched is None:
        return token
    return matched.directory_name


def _match_package_record_for_path(
    path: Path,
    packages: List[PackageRecord],
) -> Optional[PackageRecord]:
    for package in packages:
        try:
            path.relative_to(safe_resolve(package.directory))
            return package
        except ValueError:
            continue
    return None


def _is_governed_package_dir(package: PackageRecord) -> bool:
    if package.directory.parent.name != _deptry_package_root():
        return False
    return (
        package.directory.is_dir()
        and package.pyproject_path.is_file()
        and package.src_path.is_dir()
    )


def _audit_package(
    *,
    executable: str,
    root: Path,
    package: PackageRecord,
    report_root: Path,
) -> Tuple[List[str], Optional[str]]:
    package_name = package.name
    report_path = report_root / f'{package.directory_name}.json'
    command = build_deptry_command(
        executable=executable,
        package_name=package_name,
        report_path=report_path,
    )
    result = run_command(
        command,
        cwd=package.directory,
        capture_output=True,
        check=False,
        encoding='utf-8',
        errors=EXTERNAL_TEXT_ERRORS,
    )
    findings = _load_findings(report_path, root=root, package_dir=package.directory)
    if command_exit_code(result) in (0, 1):
        if command_exit_code(result) == 1 and not findings:
            return [], _runtime_error_message(
                package_name, command_stdout(result), command_stderr(result)
            )
        return findings, None
    return [], _runtime_error_message(package_name, command_stdout(result), command_stderr(result))


def _package_module_name_map_arg() -> str:
    items: List[str] = []
    module_map = (
        DEPTRY_PACKAGE_MODULE_NAME_MAP
        if isinstance(DEPTRY_PACKAGE_MODULE_NAME_MAP, MappingABC)
        else {}
    )
    for package_name, modules in sorted(module_map.items()):
        if not modules:
            continue
        items.append('{}={}'.format(str(package_name), '|'.join(_string_tuple(modules))))
    return ','.join(items)


def _package_rule_ignores_arg(package_name: str) -> str:
    items = []
    for rule, modules in sorted(deptry_rule_ignores_for_package(package_name).items()):
        if not modules:
            continue
        items.append('{}={}'.format(rule, '|'.join(_string_tuple(modules))))
    return ','.join(items)


def _load_findings(report_path: Path, *, root: Path, package_dir: Path) -> List[str]:
    if not report_path.is_file():
        return []
    try:
        payload = load_json_document(report_path)
    except (OSError, UnicodeDecodeError, ValueError):
        return []
    findings: List[str] = []
    for item in _mapping_sequence(payload):
        finding = _format_finding(item, root=root, package_dir=package_dir)
        if finding:
            findings.append(finding)
    return findings


def _format_finding(item: Dict[str, object], *, root: Path, package_dir: Path) -> str:
    error = item.get('error')
    location = item.get('location')
    error_mapping = _string_key_mapping(error)
    location_mapping = _string_key_mapping(location)
    if not error_mapping or not location_mapping:
        return ''
    code = str(error_mapping.get('code') or '').strip()
    message = str(error_mapping.get('message') or '').strip()
    file_token = str(location_mapping.get('file') or '').strip()
    if not code or not message or not file_token:
        return ''
    path = safe_resolve(package_dir / file_token)
    try:
        rel = path.relative_to(root).as_posix()
    except ValueError:
        rel = path.as_posix()
    line = _coerce_positive_int(location_mapping.get('line'))
    column = _coerce_positive_int(location_mapping.get('column'))
    return f'{rel}:{line}:{column}: {code} {message}'


def _runtime_error_message(package_name: str, stdout: str, stderr: str) -> str:
    detail = _first_non_empty_line([stderr, stdout]) or 'deptry exited without JSON findings'
    return f'{package_name}: {detail}'


def _first_non_empty_line(chunks: Iterable[str]) -> str:
    for chunk in chunks:
        for line in str(chunk or '').splitlines():
            text = line.strip()
            if text:
                return text
    return ''


def _coerce_positive_int(raw: object) -> int:
    if raw in (None, ''):
        return 1
    try:
        value = raw if isinstance(raw, int) and not isinstance(raw, bool) else int(str(raw))
    except (TypeError, ValueError):
        return 1
    return value if value > 0 else 1


def _normalize_rel_path(raw: str) -> str:
    return normalize_slash_path(str(raw or '').strip())


def _deptry_package_root() -> str:
    return str(DEPTRY_PACKAGE_ROOT).strip()


def _deptry_src_dir_name() -> str:
    return str(DEPTRY_SRC_DIR_NAME).strip()


def _deptry_pyproject_filename() -> str:
    return str(DEPTRY_PYPROJECT_FILENAME).strip()


def _string_tuple(value: object) -> Tuple[str, ...]:
    if isinstance(value, str):
        return (value,)
    if not isinstance(value, IterableABC) or isinstance(value, MappingABC):
        return ()
    return tuple(str(item) for item in value)


def _string_set(value: object) -> Set[str]:
    return set(_string_tuple(value))


def _mapping_sequence(value: object) -> List[Dict[str, object]]:
    if not isinstance(value, list):
        return []
    return [_string_key_mapping(item) for item in value if isinstance(item, MappingABC)]


def _string_key_mapping(value: object) -> Dict[str, object]:
    if not isinstance(value, MappingABC):
        return {}
    return {str(key): item for key, item in value.items()}


# ============================================================================
# Main
# ============================================================================

main = typer_app_main(app)
