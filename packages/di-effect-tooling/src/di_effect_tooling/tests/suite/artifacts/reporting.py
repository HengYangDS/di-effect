"""Default test-suite report path helpers.

Responsibility: configure writable report-output paths and environment variables for suite execution.
Usage: import from suite runtime orchestration before launching the managed test process.
Boundary: report-path normalization and environment shaping only; suite execution stays elsewhere.
"""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import Optional

from di_effect_compat.stdlib.pathlib import unlink_missing_ok
from di_effect_tooling.repo.runtime.arguments.access import namespace_bool
from di_effect_tooling.repo.runtime.arguments.access import namespace_str
from di_effect_tooling.repo.runtime.arguments.namespace import require_runtime_namespace
from di_effect_tooling.repo.runtime.artifacts.writing.text import write_text_path

# ============================================================================
# Types and Constants
# ============================================================================

REPORT_DIR_FALLBACK_REL = Path('var') / 'tmp' / 'reports' / 'tests'

# ============================================================================
# Public API
# ============================================================================


def configure_test_report(args: object, env: dict, root: Path) -> Optional[Path]:
    """Configure report-output environment variables for one suite run."""
    runtime_args = require_runtime_namespace(args)
    if namespace_bool(runtime_args, 'no_report'):
        return None
    report_dir_value = namespace_str(runtime_args, 'report_dir')
    report_dir = Path(report_dir_value) if report_dir_value else root / 'var' / 'reports' / 'tests'
    fallback_dir = root / REPORT_DIR_FALLBACK_REL
    if not report_dir.is_absolute():
        report_dir = root / report_dir
    if not _is_writable_dir(report_dir):
        if not _is_writable_dir(fallback_dir):
            raise OSError(
                'Unable to write test reports to either '
                f'{report_dir.as_posix()} or {fallback_dir.as_posix()}'
            )
        report_dir = fallback_dir
    env['DI_EFFECT_TEST_REPORT'] = '1'
    env['DI_EFFECT_TEST_REPORT_DIR'] = str(report_dir)
    report_name = namespace_str(runtime_args, 'report_name')
    if report_name:
        env['DI_EFFECT_TEST_REPORT_NAME'] = report_name
    if not namespace_bool(runtime_args, 'no_coverage'):
        env.setdefault('COVERAGE_FILE', str(report_dir / '.coverage'))
    env.pop('COVERAGE_PROCESS_START', None)
    return report_dir


# ============================================================================
# Private Helpers
# ============================================================================


def _is_writable_dir(path: Path) -> bool:
    try:
        path.mkdir(parents=True, exist_ok=True)
        probe = path / '.write-probe'
        write_text_path(probe, 'probe', encoding='utf-8')
        unlink_missing_ok(probe)
    except OSError:
        return False
    return True
