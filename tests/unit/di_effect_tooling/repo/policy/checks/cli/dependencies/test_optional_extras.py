"""Tests for optional-extras CLI behavior."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from types import SimpleNamespace

import pytest

import di_effect_tooling.cli.reporting.output as output_module
import di_effect_tooling.repo.policy.checks.cli.dependencies.optional.extras as module
from tests._policy_check_cli_reporting_support import assert_failure_report
from tests._policy_check_cli_reporting_support import capture_lines
from tests._policy_check_cli_reporting_support import capture_reports
from tests._toml import write_toml_text_file

# ============================================================================
# Private Helpers
# ============================================================================


def _write_pyproject(root: Path, text: str) -> Path:
    path = root / 'pyproject.toml'
    write_toml_text_file(path, text)
    return path


# ============================================================================
# Tests
# ============================================================================


def test_run_emits_success_for_clean_optional_extras(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    messages = capture_lines(monkeypatch)
    _write_pyproject(
        tmp_path,
        """
[project]
name = "demo"

[project.optional-dependencies]
cli = ["cyclopts>=3.0"]
docs = ["markdown-it-py>=3.0"]
all = ["demo[cli]", "demo[docs]"]
""".lstrip(),
    )

    monkeypatch.delenv(output_module.LOG_JSON_ENV, raising=False)

    exit_code = module._run_optional_extras_check(SimpleNamespace(root=str(tmp_path)))  # noqa: SLF001

    assert exit_code == 0
    assert messages == [
        'Optional extras passed: all optional-dependencies groups satisfy SSOT/MECE rules.'
    ]


def test_run_reports_optional_group_mece_and_all_extra_errors(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    reports = capture_reports(monkeypatch)
    _write_pyproject(
        tmp_path,
        """
[project]
name = "demo"

[project.optional-dependencies]
cli = ["rich>=13.0", "rich>=13.0"]
docs = ["rich>=13.0"]
all = ["demo[docs]", "other[cli]"]
""".lstrip(),
    )
    expected = [
        "pyproject.toml: optional group 'cli' has duplicate entries: ['rich>=13.0']",
        "pyproject.toml: optional dependency overlaps across groups: rich=['cli', 'docs']",
        'pyproject.toml: optional group "all" must reference demo[<extra>]: \'other[cli]\'',
        'pyproject.toml: optional group "all" missing extras: [\'cli\']',
    ]

    monkeypatch.delenv(output_module.LOG_JSON_ENV, raising=False)

    exit_code = module._run_optional_extras_check(SimpleNamespace(root=str(tmp_path)))  # noqa: SLF001

    assert exit_code == 1
    assert_failure_report(
        reports,
        module,
        expected,
        hint=module.CHECK_HINT,
        issue_title='Validation errors',
        rows=[('Projects', 1)],
    )


def test_run_reports_all_extra_order_errors(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    reports = capture_reports(monkeypatch)
    _write_pyproject(
        tmp_path,
        """
[project]
name = "demo"

[project.optional-dependencies]
cli = ["cyclopts>=3.0"]
docs = ["markdown-it-py>=3.0"]
all = ["demo[docs]", "demo[cli]"]
""".lstrip(),
    )

    monkeypatch.delenv(output_module.LOG_JSON_ENV, raising=False)

    exit_code = module._run_optional_extras_check(SimpleNamespace(root=str(tmp_path)))  # noqa: SLF001

    assert exit_code == 1
    assert_failure_report(
        reports,
        module,
        [
            'pyproject.toml: optional group "all" must list extras in declared order: '
            "['cli', 'docs']"
        ],
        hint=module.CHECK_HINT,
        issue_title='Validation errors',
        rows=[('Projects', 1)],
    )
