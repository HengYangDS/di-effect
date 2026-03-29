"""Tests for scripts.checks.check_doc_uniqueness."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from types import SimpleNamespace

import di_effect_tooling.cli.check_reporting as reporting_module
from scripts.checks import check_doc_uniqueness as module

# ============================================================================
# Tests
# ============================================================================


def test_run_skips_when_no_markdown_files(monkeypatch, tmp_path: Path):
    messages = []

    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)
    monkeypatch.setattr(module, 'resolve_repo_path', lambda root, value: tmp_path / 'docs')
    monkeypatch.setattr(module, 'resolve_doc_paths', lambda *args, **kwargs: [])
    monkeypatch.setattr(reporting_module, 'emit_line', messages.append)

    exit_code = module._run(
        SimpleNamespace(root='docs', threshold=0.9, warn_only=False, max_pairs=10, paths=[])
    )  # noqa: SLF001

    assert exit_code == 0
    assert messages == ['Doc uniqueness skipped: no markdown files to check.']


def test_run_emits_failure_report_when_duplicate_findings_exist(monkeypatch, tmp_path: Path):
    reports = []
    doc_path = tmp_path / 'docs' / 'guide.md'

    doc_path.parent.mkdir(parents=True, exist_ok=True)
    doc_path.write_text('', encoding='utf-8')
    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)
    monkeypatch.setattr(module, 'resolve_repo_path', lambda root, value: tmp_path / 'docs')
    monkeypatch.setattr(module, 'resolve_doc_paths', lambda *args, **kwargs: [doc_path])
    monkeypatch.setattr(module, '_is_candidate', lambda path: True)
    monkeypatch.setattr(
        module,
        '_build_candidate',
        lambda root, path: {
            'path': 'docs/guide.md',
            'signature': 'a',
            'normalized': 'text',
            'length': 4,
        },
    )
    monkeypatch.setattr(
        module,
        '_scan',
        lambda candidates, threshold, max_pairs: (
            [['docs/guide.md', 'docs/guide-copy.md']],
            [('docs/guide.md', 'docs/guide-near.md', 0.932)],
        ),
    )
    monkeypatch.setattr(
        module,
        'emit_report',
        lambda report, **kwargs: reports.append((report, kwargs)),
    )

    exit_code = module._run(
        SimpleNamespace(root='docs', threshold=0.9, warn_only=False, max_pairs=10, paths=[])
    )  # noqa: SLF001

    findings = [
        'exact duplicate group: docs/guide-copy.md, docs/guide.md',
        'near duplicate (0.932): docs/guide.md <-> docs/guide-near.md',
    ]
    assert exit_code == 1
    assert reports == [
        (
            module._render_findings_report(  # noqa: SLF001
                findings=findings,
                threshold=0.9,
                warn_only=False,
                exact_count=1,
                near_count=1,
            ),
            {'level': 'error'},
        )
    ]


def test_run_emits_warning_report_when_warn_only_is_enabled(monkeypatch, tmp_path: Path):
    reports = []
    doc_path = tmp_path / 'docs' / 'guide.md'

    doc_path.parent.mkdir(parents=True, exist_ok=True)
    doc_path.write_text('', encoding='utf-8')
    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)
    monkeypatch.setattr(module, 'resolve_repo_path', lambda root, value: tmp_path / 'docs')
    monkeypatch.setattr(module, 'resolve_doc_paths', lambda *args, **kwargs: [doc_path])
    monkeypatch.setattr(module, '_is_candidate', lambda path: True)
    monkeypatch.setattr(
        module,
        '_build_candidate',
        lambda root, path: {
            'path': 'docs/guide.md',
            'signature': 'a',
            'normalized': 'text',
            'length': 4,
        },
    )
    monkeypatch.setattr(
        module,
        '_scan',
        lambda candidates, threshold, max_pairs: (
            [],
            [('docs/guide.md', 'docs/guide-near.md', 0.932)],
        ),
    )
    monkeypatch.setattr(
        module,
        'emit_report',
        lambda report, **kwargs: reports.append((report, kwargs)),
    )

    exit_code = module._run(
        SimpleNamespace(root='docs', threshold=0.9, warn_only=True, max_pairs=10, paths=[])
    )  # noqa: SLF001

    findings = ['near duplicate (0.932): docs/guide.md <-> docs/guide-near.md']
    assert exit_code == 0
    assert reports == [
        (
            module._render_findings_report(  # noqa: SLF001
                findings=findings,
                threshold=0.9,
                warn_only=True,
                exact_count=0,
                near_count=1,
            ),
            {'level': 'warning'},
        )
    ]


def test_run_emits_success_when_uniqueness_scan_is_clean(monkeypatch, tmp_path: Path):
    messages = []
    doc_path = tmp_path / 'docs' / 'guide.md'

    doc_path.parent.mkdir(parents=True, exist_ok=True)
    doc_path.write_text('', encoding='utf-8')
    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)
    monkeypatch.setattr(module, 'resolve_repo_path', lambda root, value: tmp_path / 'docs')
    monkeypatch.setattr(module, 'resolve_doc_paths', lambda *args, **kwargs: [doc_path])
    monkeypatch.setattr(module, '_is_candidate', lambda path: True)
    monkeypatch.setattr(
        module,
        '_build_candidate',
        lambda root, path: {
            'path': 'docs/guide.md',
            'signature': 'a',
            'normalized': 'text',
            'length': 4,
        },
    )
    monkeypatch.setattr(module, '_scan', lambda candidates, threshold, max_pairs: ([], []))
    monkeypatch.setattr(reporting_module, 'emit_line', messages.append)

    exit_code = module._run(
        SimpleNamespace(root='docs', threshold=0.9, warn_only=False, max_pairs=10, paths=[])
    )  # noqa: SLF001

    assert exit_code == 0
    assert messages == ['Doc uniqueness passed.']
