"""Tests for scripts.checks.check_adr_metadata."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from types import SimpleNamespace
from unittest.mock import ANY

import di_effect_tooling.cli.check_rendering as rendering_module
import di_effect_tooling.cli.check_reporting as reporting_module
from scripts.checks import check_adr_metadata as module

# ============================================================================
# Tests
# ============================================================================


def test_run_emits_failure_report_for_metadata_mismatches(monkeypatch, tmp_path: Path):
    reports = []
    adr_file = tmp_path / 'docs' / 'ssot' / 'adr' / 'ADR-001-demo.md'

    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)
    monkeypatch.setattr(module, '_collect_adr_files', lambda _root, _adr_root, _paths: [adr_file])  # noqa: SLF001
    monkeypatch.setattr(
        module,
        '_validate_adr_files',
        lambda _paths: ['docs/ssot/adr/ADR-001-demo.md: missing Latest Version metadata'],
    )  # noqa: SLF001
    monkeypatch.setattr(
        reporting_module,
        'emit_report',
        lambda report, **kwargs: reports.append((report, kwargs)),
    )

    exit_code = module._run(SimpleNamespace(paths=[]))  # noqa: SLF001

    assert exit_code == 1
    assert reports == [
        (
            rendering_module.render_check_failure_report(
                'ADR metadata',
                issues=['docs/ssot/adr/ADR-001-demo.md: missing Latest Version metadata'],
                hint='keep Latest Version and Updated metadata aligned with Version History table data',
            ),
            {
                'level': 'error',
                'report_type': 'check_failure',
                'report_title': ANY,
                'report_sections': ANY,
            },
        )
    ]


def test_run_emits_success_when_metadata_is_consistent(monkeypatch, tmp_path: Path):
    messages = []
    adr_file = tmp_path / 'docs' / 'ssot' / 'adr' / 'ADR-001-demo.md'

    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)
    monkeypatch.setattr(module, '_collect_adr_files', lambda _root, _adr_root, _paths: [adr_file])  # noqa: SLF001
    monkeypatch.setattr(module, '_validate_adr_files', lambda _paths: [])  # noqa: SLF001
    monkeypatch.setattr(reporting_module, 'emit_line', messages.append)

    exit_code = module._run(SimpleNamespace(paths=[]))  # noqa: SLF001

    assert exit_code == 0
    assert messages == ['ADR metadata passed.']
