"""Tests for registry-orphans governance runtime."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

import pytest

import di_effect_tooling.docs.governance.registry.orphans as module
from tests._namespace import TestNamespace
from tests._toml import write_toml_text_file
from tests.unit.di_effect_tooling.docs.reporting.checks import assert_structured_report
from tests.unit.di_effect_tooling.docs.reporting.checks import capture_reports
from tests.unit.di_effect_tooling.support.reporting import capture_emit_calls

# ============================================================================
# Tests
# ============================================================================


def test_run_emits_skip_when_registry_is_missing(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    messages = capture_emit_calls(monkeypatch, module, attr='emit_check_skip')

    exit_code = module.run(TestNamespace(registry=str(tmp_path / 'no.toml'), zones=None))

    assert exit_code == 0
    assert messages == [
        (('Doc orphan check',), {'reason': f'registry not found at {tmp_path / "no.toml"}'})
    ]


def test_run_emits_success_when_all_markdown_files_are_registered(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    registry_path = tmp_path / 'registry.toml'
    write_toml_text_file(registry_path, '')
    monkeypatch.setattr(module, 'load_registry_paths', lambda _path: {'docs/README.md'})
    monkeypatch.setattr(module, 'find_orphans', lambda _zones, _registered: [])
    messages = capture_emit_calls(monkeypatch, module, attr='emit_check_success')

    exit_code = module.run(TestNamespace(registry=str(registry_path), zones=['docs']))

    assert exit_code == 0
    assert messages == [
        (('Doc orphan check',), {'detail': 'all markdown files are registered (1 entries)'})
    ]


def test_run_emits_failure_report_when_orphans_are_found(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    reports = capture_reports(monkeypatch)
    registry_path = tmp_path / 'registry.toml'
    write_toml_text_file(registry_path, '')
    monkeypatch.setattr(module, 'load_registry_paths', lambda _path: {'docs/README.md'})
    monkeypatch.setattr(module, 'find_orphans', lambda _zones, _registered: ['docs/orphan.md'])

    exit_code = module.run(TestNamespace(registry=str(registry_path), zones=['docs']))

    assert exit_code == 1
    assert_structured_report(
        reports,
        'Doc Orphan Check',
        level='error',
        report_type='doc_orphan',
        sections=module.orphan_report_sections(
            zones=('docs',),
            registered={'docs/README.md'},
            orphans=['docs/orphan.md'],
        ),
    )
