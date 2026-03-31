"""Test registry completeness checker.

Responsibility: Verify check_doc_registry_completeness detects missing fields.
Usage: Run under pytest as part of DocOS unit validation.
Boundary: Uses temporary files only; no network, subprocess, or repo writes.
"""

from pathlib import Path
from types import SimpleNamespace

import di_effect_tooling.cli.check_rendering as rendering_module
import di_effect_tooling.cli.check_reporting as reporting_module
from scripts.checks import check_doc_registry_completeness as module
from scripts.checks.check_doc_registry_completeness import _check_registry_completeness


def test_complete_passes(tmp_path: Path):
    reg = tmp_path / 'registry.toml'
    reg.write_text(
        '[[documents]]\npath = "a.md"\n'
        'knowledge_class = "reference"\nauthority = "canonical"\n'
        'render = "sphinx"\nportal = true\n',
        encoding='utf-8',
    )
    assert _check_registry_completeness(reg) == []


def test_missing_fields_detected(tmp_path: Path):
    reg = tmp_path / 'registry.toml'
    reg.write_text(
        '[[documents]]\npath = "a.md"\nknowledge_class = "reference"\n',
        encoding='utf-8',
    )
    violations = _check_registry_completeness(reg)
    assert len(violations) == 1
    assert 'authority' in violations[0]
    assert 'render' in violations[0]
    assert 'portal' in violations[0]


def test_legacy_entries_key(tmp_path: Path):
    """Backward compat: [[entries]] key is also checked."""
    reg = tmp_path / 'registry.toml'
    reg.write_text(
        '[[entries]]\npath = "b.md"\n',
        encoding='utf-8',
    )
    violations = _check_registry_completeness(reg)
    assert len(violations) == 1
    assert 'knowledge_class' in violations[0]


def test_run_emits_failure_report_when_registry_entries_are_incomplete(monkeypatch):
    reports = []
    issues = ["a.md: missing fields ['authority', 'render', 'portal']"]

    monkeypatch.setattr(module, '_check_registry_completeness', lambda path: issues)
    monkeypatch.setattr(
        reporting_module,
        'emit_report',
        lambda report, **kwargs: reports.append((report, kwargs)),
    )

    exit_code = module._run(SimpleNamespace(registry='docs/_meta/registry.toml'))  # noqa: SLF001

    assert exit_code == 1
    assert len(reports) == 1
    report, kwargs = reports[0]
    assert report == rendering_module.render_check_failure_report(
        'Registry completeness',
        rows=[('Registry', 'docs/_meta/registry.toml')],
        issues=issues,
        hint='add knowledge_class, authority, render, and portal to every registry entry',
    )
    assert kwargs['level'] == 'error'
    assert kwargs['report_type'] == 'check_failure'
    assert kwargs['report_title'] == 'Registry completeness'
    assert isinstance(kwargs['report_sections'], list)
    assert kwargs['report_sections']


def test_run_emits_success_when_registry_entries_are_complete(monkeypatch):
    messages = []

    monkeypatch.setattr(module, '_check_registry_completeness', lambda path: [])
    monkeypatch.setattr(reporting_module, 'emit_line', messages.append)

    exit_code = module._run(SimpleNamespace(registry='docs/_meta/registry.toml'))  # noqa: SLF001

    assert exit_code == 0
    assert messages == ['Registry completeness passed.']
