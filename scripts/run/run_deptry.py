"""Run deptry dependency audits with repository defaults.

Responsibility: Execute deptry per governed package with tracked repo policy and stable reporting.
Usage: python -m scripts.run.run_deptry [--changed-only] [--package <name>]
Boundary: Audit governed package dependency hygiene only; no dependency mutation.
"""

# ============================================================================
# Imports
# ============================================================================

import tempfile
from pathlib import Path
from types import SimpleNamespace
from typing import Dict
from typing import Iterable
from typing import List
from typing import Optional
from typing import Tuple

from di_effect_stdlib.config.loaders.files import load_json_document
from di_effect_tooling.cli.check_reporting import emit_check_failure_report
from di_effect_tooling.cli.check_reporting import emit_check_notice
from di_effect_tooling.cli.check_reporting import emit_check_skip
from di_effect_tooling.cli.check_reporting import emit_check_success
from di_effect_tooling.cli.config import CONFIG_OPTION
from di_effect_tooling.cli.config import CONFIG_SECTION_OPTION
from di_effect_tooling.cli.config import LOG_JSON_OPTION
from di_effect_tooling.cli.config import prepare_cli_args
from di_effect_tooling.cli.package_metadata_runtime import PACKAGE_METADATA_ERROR_EXIT_CODE
from di_effect_tooling.cli.package_metadata_runtime import (
    collect_package_records_or_emit_check_error,
)
from di_effect_tooling.cli.package_metadata_runtime import (
    resolve_package_records_or_emit_check_error,
)
from di_effect_tooling.cli.runtime import run_app
from di_effect_tooling.cli.runtime import typer
from di_effect_tooling.git.commands import git_changed_files
from di_effect_tooling.git.commands import resolve_diff_base
from di_effect_tooling.process.commands import EXTERNAL_TEXT_ERRORS
from di_effect_tooling.process.commands import require_executable
from di_effect_tooling.process.commands import run_command
from di_effect_tooling.repo.bootstrap import bootstrap_script
from di_effect_tooling.repo.deptry_policy import DEPTRY_ENFORCED_ISSUE_CODES
from di_effect_tooling.repo.deptry_policy import DEPTRY_GLOBAL_TRIGGER_PATHS
from di_effect_tooling.repo.deptry_policy import DEPTRY_IGNORE_ISSUE_CODES
from di_effect_tooling.repo.deptry_policy import DEPTRY_IGNORE_NOTEBOOKS
from di_effect_tooling.repo.deptry_policy import DEPTRY_PACKAGE_MODULE_NAME_MAP
from di_effect_tooling.repo.deptry_policy import DEPTRY_PACKAGE_ROOT
from di_effect_tooling.repo.deptry_policy import DEPTRY_PYPROJECT_FILENAME
from di_effect_tooling.repo.deptry_policy import DEPTRY_SRC_DIR_NAME
from di_effect_tooling.repo.deptry_policy import deptry_rule_ignores_for_package
from di_effect_tooling.repo.package_catalog import PackageRecord
from di_effect_tooling.repo.root import repo_root

# ============================================================================
# Config
# ============================================================================

SCRIPT_ROOT = bootstrap_script(Path(__file__))
CHECK_TITLE = 'deptry dependency hygiene'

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
CHANGED_ONLY_OPTION = typer.Option(
    False,
    '--changed-only',
    help='Audit only packages touched in the current diff scope.',
)
BASE_OPTION = typer.Option(None, '--base', help='Base git ref for --changed-only.')
HEAD_OPTION = typer.Option(None, '--head', help='Head git ref for --changed-only.')


@app.command()
def run(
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
    args = prepare_cli_args(
        ctx,
        config_path=config_path,
        config_section=config_section,
        log_json=log_json,
        script_path=Path(__file__),
        package=package,
        changed_only=changed_only,
        base=base,
        head=head,
    )
    return _run(args)


# ============================================================================
# Helpers
# ============================================================================


def _run(args: SimpleNamespace) -> int:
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
        ('Rules', ', '.join(DEPTRY_ENFORCED_ISSUE_CODES)),
    ]
    if runtime_errors:
        emit_check_failure_report(
            CHECK_TITLE,
            rows=rows,
            issues=runtime_errors,
            hint='fix the deptry runner inputs or install the declared dependency backend',
            issue_title='Runner issues',
        )
        return 1
    if findings:
        emit_check_failure_report(
            CHECK_TITLE,
            rows=rows,
            issues=findings,
            hint=(
                'declare direct runtime dependencies, remove transitive imports, or record a '
                'bounded package rule waiver in .config/tooling/repo/deptry.toml'
            ),
            issue_title='Dependency findings',
        )
        return 1

    emit_check_success(CHECK_TITLE, detail='packages={0}'.format(len(packages)))
    return 0


def _resolve_package_records(
    root: Path,
    *,
    requested_packages: List[str],
    changed_only: bool,
    base: Optional[str],
    head: Optional[str],
) -> Optional[List[PackageRecord]]:
    """Resolve the governed package records to audit."""
    if requested_packages:
        return _resolve_requested_package_records(root, requested_packages)
    if changed_only:
        return _resolve_changed_package_records(root, base=base, head=head)
    return _governed_package_records(root)


def _resolve_requested_package_records(
    root: Path,
    requested_packages: List[str],
) -> Optional[List[PackageRecord]]:
    """Resolve explicit package selections into governed package records."""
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
    """Resolve changed governed package records from git scope."""
    governed_packages = _governed_package_records(root)
    if governed_packages is None:
        return None
    resolved_base = resolve_diff_base(root, base) if (base or head) else None
    changed = git_changed_files(
        root,
        resolved_base,
        head,
        include_untracked=resolved_base is None,
    )
    if changed is None:
        emit_check_notice(
            CHECK_TITLE,
            notice='unable to resolve git changed files; falling back to full governed package scan',
        )
        return governed_packages

    normalized: List[str] = []
    for path in changed:
        token = _normalize_rel_path(path)
        if token:
            normalized.append(token)
    if any(path in DEPTRY_GLOBAL_TRIGGER_PATHS for path in normalized):
        return governed_packages

    package_directory_names = []
    package_prefix = DEPTRY_PACKAGE_ROOT.rstrip('/') + '/'
    src_prefix = DEPTRY_SRC_DIR_NAME.rstrip('/') + '/'
    for rel_path in normalized:
        if not rel_path.startswith(package_prefix):
            continue
        parts = rel_path.split('/', 2)
        if len(parts) < 3:
            continue
        package_directory_name = parts[1]
        package_rel = parts[2]
        if package_rel == DEPTRY_PYPROJECT_FILENAME or package_rel.startswith(src_prefix):
            package_directory_names.append(package_directory_name)

    available = {package.directory_name: package for package in governed_packages}
    ordered: List[PackageRecord] = []
    seen = set()
    for package_directory_name in package_directory_names:
        package = available.get(package_directory_name)
        if package is None:
            continue
        rel = package.directory.relative_to(root).as_posix()
        if rel in seen:
            continue
        seen.add(rel)
        ordered.append(package)
    return ordered


def _governed_package_records(root: Path) -> Optional[List[PackageRecord]]:
    """Return the governed package records in stable order."""
    packages = collect_package_records_or_emit_check_error(CHECK_TITLE, root=root)
    if packages is None:
        return None
    return [package for package in packages if _is_governed_package_dir(package)]


def _normalize_requested_package_token(
    root: Path,
    packages: List[PackageRecord],
    token: str,
) -> str:
    """Normalize one requested package token to a canonical package selection."""
    candidate = Path(token)
    if not candidate.is_absolute():
        candidate = root / candidate
    if not candidate.exists():
        return token

    matched = _match_package_record_for_path(candidate.resolve(), packages)
    if matched is None:
        return token
    return matched.directory_name


def _match_package_record_for_path(
    path: Path,
    packages: List[PackageRecord],
) -> Optional[PackageRecord]:
    """Return the package record that owns one path."""
    for package in packages:
        try:
            path.relative_to(package.directory.resolve())
            return package
        except ValueError:
            continue
    return None


def _is_governed_package_dir(package: PackageRecord) -> bool:
    """Return whether one package record is in governed deptry scope."""
    if package.directory.parent.name != DEPTRY_PACKAGE_ROOT:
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
    """Run deptry for one package and return findings plus optional runtime error."""
    package_name = package.name
    report_path = report_root / '{0}.json'.format(package.directory_name)
    command = _build_deptry_command(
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
    if result.returncode in (0, 1):
        if result.returncode == 1 and not findings:
            return [], _runtime_error_message(package_name, result.stdout, result.stderr)
        return findings, None
    return [], _runtime_error_message(package_name, result.stdout, result.stderr)


def _build_deptry_command(
    *,
    executable: str,
    package_name: str,
    report_path: Path,
) -> List[str]:
    """Build the deptry command for one package."""
    command = [
        executable,
        DEPTRY_SRC_DIR_NAME,
        '--config',
        DEPTRY_PYPROJECT_FILENAME,
        '--no-ansi',
        '--json-output',
        str(report_path),
    ]
    if DEPTRY_IGNORE_NOTEBOOKS:
        command.append('--ignore-notebooks')
    if DEPTRY_IGNORE_ISSUE_CODES:
        command.extend(['--ignore', ','.join(DEPTRY_IGNORE_ISSUE_CODES)])
    module_name_map = _package_module_name_map_arg()
    if module_name_map:
        command.extend(['--package-module-name-map', module_name_map])
    per_rule_ignores = _package_rule_ignores_arg(package_name)
    if per_rule_ignores:
        command.extend(['--per-rule-ignores', per_rule_ignores])
    return command


def _package_module_name_map_arg() -> str:
    """Render the shared package-module-name-map CLI argument."""
    items = []
    for package_name, modules in sorted(DEPTRY_PACKAGE_MODULE_NAME_MAP.items()):
        if not modules:
            continue
        items.append('{0}={1}'.format(package_name, '|'.join(modules)))
    return ','.join(items)


def _package_rule_ignores_arg(package_name: str) -> str:
    """Render one package-scoped per-rule-ignores CLI argument."""
    items = []
    for rule, modules in sorted(deptry_rule_ignores_for_package(package_name).items()):
        if not modules:
            continue
        items.append('{0}={1}'.format(rule, '|'.join(modules)))
    return ','.join(items)


def _load_findings(report_path: Path, *, root: Path, package_dir: Path) -> List[str]:
    """Load deptry JSON findings and normalize them to repo-relative messages."""
    if not report_path.is_file():
        return []
    try:
        payload = load_json_document(report_path)
    except (OSError, UnicodeDecodeError, ValueError):
        return []
    if not isinstance(payload, list):
        return []
    findings: List[str] = []
    for item in payload:
        if not isinstance(item, dict):
            continue
        finding = _format_finding(item, root=root, package_dir=package_dir)
        if finding:
            findings.append(finding)
    return findings


def _format_finding(item: Dict[str, object], *, root: Path, package_dir: Path) -> str:
    """Format one deptry finding as a stable repo-relative message."""
    error = item.get('error')
    location = item.get('location')
    if not isinstance(error, dict) or not isinstance(location, dict):
        return ''
    code = str(error.get('code') or '').strip()
    message = str(error.get('message') or '').strip()
    file_token = str(location.get('file') or '').strip()
    if not code or not message or not file_token:
        return ''
    path = (package_dir / file_token).resolve()
    try:
        rel = path.relative_to(root).as_posix()
    except ValueError:
        rel = path.as_posix()
    line = _coerce_positive_int(location.get('line'))
    column = _coerce_positive_int(location.get('column'))
    return '{0}:{1}:{2}: {3} {4}'.format(rel, line, column, code, message)


def _runtime_error_message(package_name: str, stdout: str, stderr: str) -> str:
    """Render one stable deptry runtime error message."""
    detail = _first_non_empty_line([stderr, stdout]) or 'deptry exited without JSON findings'
    return '{0}: {1}'.format(package_name, detail)


def _first_non_empty_line(chunks: Iterable[str]) -> str:
    """Return the first non-empty line from one or more output chunks."""
    for chunk in chunks:
        for line in str(chunk or '').splitlines():
            text = line.strip()
            if text:
                return text
    return ''


def _coerce_positive_int(raw: object) -> int:
    """Coerce one JSON location field into a positive integer fallback."""
    try:
        value = int(raw or 1)
    except (TypeError, ValueError):
        return 1
    return value if value > 0 else 1


def _normalize_rel_path(raw: str) -> str:
    """Normalize one repo-relative git path token."""
    return str(raw or '').strip().replace('\\', '/')


# ============================================================================
# Main
# ============================================================================


def main() -> int:
    """CLI entrypoint."""
    return run_app(app)


if __name__ == '__main__':
    raise SystemExit(main())
