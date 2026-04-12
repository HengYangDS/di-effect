"""Test stable path integrity checker.

Responsibility: Verify check_stable_path_integrity detects missing paths.
Usage: Run under pytest as part of DocOS unit validation.
Boundary: Uses temporary files only; no network, subprocess, or repo writes.
"""

from pathlib import Path
from types import SimpleNamespace

import di_effect_tooling.cli.check_rendering as rendering_module
import di_effect_tooling.cli.check_reporting as reporting_module
from scripts.checks.check_stable_path_integrity import _check_stable_path_integrity
from scripts.checks.check_stable_path_integrity import _run
from tests._toml import write_toml_mapping_file


def test_all_paths_exist_passes(tmp_path: Path):
    root = tmp_path
    (root / 'rules' / 'agents').mkdir(parents=True)
    (root / 'rules' / 'agents' / 'agents.md').write_text('# Agents\n', encoding='utf-8')
    sp = root / 'docs' / '_meta' / 'stable_paths.toml'
    sp.parent.mkdir(parents=True)
    write_toml_mapping_file(
        sp,
        {
            'metadata': {'version': 1},
            'stable_path': [
                {
                    'path': 'rules/agents/agents.md',
                    'freeze_level': 'hard',
                }
            ],
        },
    )
    assert _check_stable_path_integrity(root) == []


def test_missing_file_detected(tmp_path: Path):
    root = tmp_path
    sp = root / 'docs' / '_meta' / 'stable_paths.toml'
    sp.parent.mkdir(parents=True)
    write_toml_mapping_file(
        sp,
        {
            'metadata': {'version': 1},
            'stable_path': [
                {
                    'path': 'nonexistent.md',
                    'freeze_level': 'hard',
                }
            ],
        },
    )
    violations = _check_stable_path_integrity(root)
    assert len(violations) == 1
    assert 'nonexistent.md' in violations[0]
    assert 'freeze_level=hard' in violations[0]


def test_directory_path_passes(tmp_path: Path):
    root = tmp_path
    (root / 'openspec' / 'specs').mkdir(parents=True)
    sp = root / 'docs' / '_meta' / 'stable_paths.toml'
    sp.parent.mkdir(parents=True)
    write_toml_mapping_file(
        sp,
        {
            'metadata': {'version': 1},
            'stable_path': [
                {
                    'path': 'openspec/specs',
                    'freeze_level': 'hard',
                }
            ],
        },
    )
    assert _check_stable_path_integrity(root) == []


def test_missing_stable_paths_file(tmp_path: Path):
    violations = _check_stable_path_integrity(tmp_path)
    assert len(violations) == 1
    assert 'not found' in violations[0]


def test_run_emits_failure_report_for_missing_stable_paths(monkeypatch, tmp_path: Path):
    reports = []
    issues = ['stable_paths file not found: docs/_meta/stable_paths.toml']
    hint = 'restore missing stable paths or update the stable path registry only through approved governance'
    report_sections = reporting_module._check_failure_sections(  # noqa: SLF001
        rows=[('Stable paths file', 'docs/_meta/stable_paths.toml')],
        issues=issues,
        hint=hint,
    )
    monkeypatch.chdir(tmp_path)
    monkeypatch.setattr(
        reporting_module,
        'emit_report',
        lambda report, **kwargs: reports.append((report, kwargs)),
    )

    exit_code = _run(SimpleNamespace(stable_paths='docs/_meta/stable_paths.toml'))

    assert exit_code == 1
    assert reports == [
        (
            rendering_module.render_check_failure_report(
                'Stable path integrity',
                rows=[('Stable paths file', 'docs/_meta/stable_paths.toml')],
                issues=issues,
                hint=hint,
            ),
            {
                'level': 'error',
                'report_type': 'check_failure',
                'report_title': 'Stable path integrity',
                'report_sections': report_sections,
            },
        )
    ]


def test_run_emits_success_when_all_stable_paths_exist(monkeypatch, tmp_path: Path):
    messages = []
    root = tmp_path
    (root / 'rules' / 'agents').mkdir(parents=True)
    (root / 'rules' / 'agents' / 'agents.md').write_text('# Agents\n', encoding='utf-8')
    sp = root / 'docs' / '_meta' / 'stable_paths.toml'
    sp.parent.mkdir(parents=True)
    write_toml_mapping_file(
        sp,
        {
            'metadata': {'version': 1},
            'stable_path': [
                {
                    'path': 'rules/agents/agents.md',
                    'freeze_level': 'hard',
                }
            ],
        },
    )
    monkeypatch.chdir(root)
    monkeypatch.setattr(reporting_module, 'emit_line', messages.append)

    exit_code = _run(SimpleNamespace(stable_paths='docs/_meta/stable_paths.toml'))

    assert exit_code == 0
    assert messages == ['Stable path integrity passed: all declared stable paths exist.']
