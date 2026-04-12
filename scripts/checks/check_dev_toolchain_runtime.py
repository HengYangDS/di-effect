"""Validate and repair the baseline Python dev toolchain for the current interpreter."""

# ============================================================================
# Imports
# ============================================================================

import argparse
import importlib.util
import sys
from pathlib import Path
from typing import List
from typing import Optional
from typing import Sequence
from typing import Tuple

from di_effect_tooling.cli.check_reporting import emit_check_failure_report
from di_effect_tooling.cli.check_reporting import emit_check_notice
from di_effect_tooling.cli.check_reporting import emit_check_success
from di_effect_tooling.docs.mdformat import format_markdown
from di_effect_tooling.docs.mdformat import resolve_mdformat_config_dir
from di_effect_tooling.process.commands import run_command
from di_effect_tooling.repo.bootstrap import bootstrap_script
from di_effect_tooling.repo.root import repo_root

# ============================================================================
# Config
# ============================================================================

SCRIPT_ROOT = bootstrap_script(Path(__file__))

CHECK_TITLE = 'Dev toolchain runtime'
DEV_REQUIREMENTS_LOCK = Path('.config/requirements/requirements-dev.lock')
DEV_REQUIREMENTS_TXT = Path('.config/requirements/requirements-dev.txt')
REQUIRED_MODULES: Tuple[Tuple[str, str], ...] = (
    ('build', 'build'),
    ('pytest', 'pytest'),
    ('ruff', 'ruff'),
    ('mypy', 'mypy'),
    ('pre_commit', 'pre_commit'),
)

# ============================================================================
# Helpers
# ============================================================================


def _module_available(name: str) -> bool:
    """Return True when a Python module can be imported in the current interpreter."""
    try:
        return importlib.util.find_spec(name) is not None
    except (ImportError, ValueError):
        return False


def _check_mdformat_runtime(root: Path) -> Optional[str]:
    """Return one issue when the canonical markdown formatter runtime is unavailable."""
    try:
        format_markdown(
            root / 'docs' / '_toolchain_probe.md',
            '# Toolchain Probe\n',
            config_dir=resolve_mdformat_config_dir(root),
        )
    except Exception as exc:  # pragma: no cover - defensive path
        return 'mdformat runtime unavailable: {0}'.format(exc)
    return None


def _collect_issues(root: Path) -> List[str]:
    """Collect missing or broken dev toolchain entries for the active interpreter."""
    issues: List[str] = []
    for label, module_name in REQUIRED_MODULES:
        if _module_available(module_name):
            continue
        issues.append('missing module for {0}: {1}'.format(label, module_name))
    mdformat_issue = _check_mdformat_runtime(root)
    if mdformat_issue:
        issues.append(mdformat_issue)
    return issues


def _resolve_requirements_source(root: Path) -> Path:
    """Return the canonical requirements source used to repair the active interpreter."""
    lock_path = root / DEV_REQUIREMENTS_LOCK
    if lock_path.is_file():
        return lock_path
    txt_path = root / DEV_REQUIREMENTS_TXT
    if txt_path.is_file():
        return txt_path
    message = 'missing canonical requirements source: {0} or {1}'.format(
        DEV_REQUIREMENTS_LOCK.as_posix(),
        DEV_REQUIREMENTS_TXT.as_posix(),
    )
    raise FileNotFoundError(message)


def _build_repair_command(root: Path) -> Sequence[str]:
    """Build the repair command for the current interpreter."""
    requirements_path = _resolve_requirements_source(root)
    return [
        sys.executable,
        '-m',
        'pip',
        'install',
        '-r',
        requirements_path.relative_to(root).as_posix(),
    ]


def _render_rows(issues: Sequence[str]) -> List[Tuple[str, object]]:
    """Render stable summary rows for failure reporting."""
    return [
        ('Python', sys.version.split()[0]),
        ('Interpreter', sys.executable),
        ('Broken entries', len(issues)),
    ]


def _render_repair_failure(issue: str, result) -> List[str]:
    """Return the issue list for a failed repair attempt."""
    issues = [issue, 'repair command failed with exit code {0}'.format(result.returncode)]
    stderr = (result.stderr or '').strip()
    stdout = (result.stdout or '').strip()
    if stderr:
        issues.append('stderr: {0}'.format(stderr.splitlines()[-1]))
    elif stdout:
        issues.append('stdout: {0}'.format(stdout.splitlines()[-1]))
    return issues


# ============================================================================
# Main
# ============================================================================


def main(argv: Optional[Sequence[str]] = None) -> int:
    """CLI entrypoint."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        '--repair',
        action='store_true',
        help='repair the active interpreter from the canonical dev requirements surface',
    )
    args = parser.parse_args(list(argv) if argv is not None else None)

    root = repo_root()
    issues = _collect_issues(root)
    if not issues:
        emit_check_success(CHECK_TITLE, detail='active interpreter is ready')
        return 0

    if not args.repair:
        emit_check_failure_report(
            CHECK_TITLE,
            rows=_render_rows(issues),
            issues=issues,
            hint=(
                'run "python -m scripts.checks.check_dev_toolchain_runtime --repair" '
                'inside the active environment, or recreate the environment from '
                'the canonical requirements lock'
            ),
            issue_title='Broken entries',
        )
        return 1

    try:
        command = list(_build_repair_command(root))
    except FileNotFoundError as exc:
        all_issues = list(issues)
        all_issues.append(str(exc))
        emit_check_failure_report(
            CHECK_TITLE,
            rows=_render_rows(all_issues),
            issues=all_issues,
            hint='restore the generated dev requirements files before retrying repair',
            issue_title='Broken entries',
        )
        return 1

    emit_check_notice(CHECK_TITLE, notice='repairing active interpreter toolchain')
    result = run_command(command, cwd=root, capture_output=True)
    if result.returncode != 0:
        failure_issues = _render_repair_failure(
            'repair command: {0}'.format(' '.join(command)),
            result,
        )
        emit_check_failure_report(
            CHECK_TITLE,
            rows=_render_rows(failure_issues),
            issues=failure_issues,
            hint='repair the interpreter manually, then rerun this check',
            issue_title='Broken entries',
        )
        return result.returncode or 1

    remaining_issues = _collect_issues(root)
    if remaining_issues:
        emit_check_failure_report(
            CHECK_TITLE,
            rows=_render_rows(remaining_issues),
            issues=remaining_issues,
            hint='repair completed but the active interpreter is still incomplete; recreate it',
            issue_title='Broken entries',
        )
        return 1

    emit_check_success(CHECK_TITLE, detail='active interpreter repaired')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
