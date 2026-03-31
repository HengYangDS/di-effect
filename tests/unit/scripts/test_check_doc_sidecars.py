"""Test doc sidecar checker.

Responsibility: Verify check_doc_sidecars detects missing/invalid sidecars.
Usage: Run under pytest as part of DocOS unit validation.
Boundary: Uses temporary files only; no network, subprocess, or repo writes.
"""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from types import SimpleNamespace
from typing import Dict
from typing import List
from unittest.mock import ANY

import di_effect_tooling.cli.check_rendering as rendering_module
import di_effect_tooling.cli.check_reporting as reporting_module
from scripts.checks import check_doc_sidecars as module

# ============================================================================
# Helpers
# ============================================================================


def _registry(tmp_path: Path, entries: List[Dict[str, str]]) -> Path:
    """Write a minimal registry.toml and return root."""
    root = tmp_path
    meta = root / 'docs' / '_meta'
    meta.mkdir(parents=True)
    lines = []
    for e in entries:
        lines.append('[[documents]]')
        for k, v in e.items():
            lines.append(f'{k} = "{v}"')
        lines.append('')
    (meta / 'registry.toml').write_text('\n'.join(lines), encoding='utf-8')
    return root


# ============================================================================
# Tests
# ============================================================================


def test_valid_sidecar_passes(tmp_path: Path):
    skill_dir = tmp_path / 'skills' / 'test' / 'agents'
    skill_dir.mkdir(parents=True)
    (skill_dir / 'interface.yaml').write_text(
        'interface:\n  display_name: test\n',
        encoding='utf-8',
    )
    (skill_dir / 'interface.yaml.meta.toml').write_text(
        'owner = "team-a"\ndescription = "Test skill."\ndoc_type = "machine-config"\n',
        encoding='utf-8',
    )
    root = _registry(
        tmp_path,
        [
            {'path': 'skills/test/agents/interface.yaml', 'type': 'machine-config'},
        ],
    )
    violations = module._check_doc_sidecars(root=root)
    assert violations == []


def test_missing_sidecar_reports_violation(tmp_path: Path):
    cfg_dir = tmp_path / '.config' / 'tooling' / 'repo'
    cfg_dir.mkdir(parents=True)
    (cfg_dir / 'bom.toml').write_text(
        '[meta]\nversion = 1\nowner = "x"\n',
        encoding='utf-8',
    )
    root = _registry(
        tmp_path,
        [
            {'path': '.config/tooling/repo/bom.toml', 'type': 'machine-policy'},
        ],
    )
    violations = module._check_doc_sidecars(root=root)
    assert len(violations) == 1
    assert 'missing sidecar' in violations[0]


def test_sidecar_missing_field_reports_violation(tmp_path: Path):
    cfg_dir = tmp_path / '.config' / 'tooling' / 'repo'
    cfg_dir.mkdir(parents=True)
    (cfg_dir / 'bom.toml').write_text(
        '[meta]\nversion = 1\nowner = "x"\n',
        encoding='utf-8',
    )
    # Sidecar missing description and doc_type
    (cfg_dir / 'bom.toml.meta.toml').write_text(
        'owner = "team-a"\n',
        encoding='utf-8',
    )
    root = _registry(
        tmp_path,
        [
            {'path': '.config/tooling/repo/bom.toml', 'type': 'machine-policy'},
        ],
    )
    violations = module._check_doc_sidecars(root=root)
    assert len(violations) == 2
    assert any('description' in v for v in violations)
    assert any('doc_type' in v for v in violations)


def test_non_machine_entries_skipped(tmp_path: Path):
    root = _registry(
        tmp_path,
        [
            {'path': 'docs/README.md', 'type': 'guide'},
        ],
    )
    violations = module._check_doc_sidecars(root=root)
    assert violations == []


def test_run_emits_failure_report_when_sidecar_violations_exist(monkeypatch):
    reports = []
    violations = ['skills/test/agents/interface.yaml: missing sidecar interface.yaml.meta.toml']

    monkeypatch.setattr(module, 'repo_root', lambda: Path('/repo'))
    monkeypatch.setattr(module, '_check_doc_sidecars', lambda **kwargs: violations)
    monkeypatch.setattr(
        reporting_module,
        'emit_report',
        lambda report, **kwargs: reports.append((report, kwargs)),
    )

    exit_code = module._run(SimpleNamespace(registry='docs/_meta/registry.toml'))  # noqa: SLF001

    assert exit_code == 1
    assert reports == [
        (
            rendering_module.render_check_failure_report(
                'Doc sidecars',
                issues=violations,
                hint=(
                    'add sidecar metadata files with owner, description, and doc_type '
                    'for each machine document'
                ),
            ),
            {
                'level': 'error',
                'report_type': 'check_failure',
                'report_title': ANY,
                'report_sections': ANY,
            },
        )
    ]


def test_run_emits_success_when_sidecars_are_valid(monkeypatch):
    messages = []

    monkeypatch.setattr(module, 'repo_root', lambda: Path('/repo'))
    monkeypatch.setattr(module, '_check_doc_sidecars', lambda **kwargs: [])
    monkeypatch.setattr(reporting_module, 'emit_line', messages.append)

    exit_code = module._run(SimpleNamespace(registry='docs/_meta/registry.toml'))  # noqa: SLF001

    assert exit_code == 0
    assert messages == ['Doc sidecars passed.']


def test_run_emits_error_when_registry_read_fails(monkeypatch):
    messages = []

    def _capture(message, **kwargs):
        messages.append(message)

    monkeypatch.setattr(module, 'repo_root', lambda: Path('/repo'))
    monkeypatch.setattr(
        module,
        '_check_doc_sidecars',
        lambda **kwargs: (_ for _ in ()).throw(FileNotFoundError('registry missing')),
    )
    monkeypatch.setattr(reporting_module, 'emit_line', _capture)

    exit_code = module._run(SimpleNamespace(registry='docs/_meta/registry.toml'))  # noqa: SLF001

    assert exit_code == 2
    assert messages == ['Doc sidecars error: registry missing.']
