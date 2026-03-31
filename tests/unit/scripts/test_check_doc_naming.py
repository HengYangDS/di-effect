"""Tests for scripts.checks.check_doc_naming."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from types import SimpleNamespace
from unittest.mock import ANY

import di_effect_tooling.cli.check_rendering as rendering_module
import di_effect_tooling.cli.check_reporting as reporting_module
from scripts.checks import check_doc_naming as module
from scripts.checks.check_doc_naming import _validate_naming

# ============================================================================
# Tests
# ============================================================================


def test_validate_naming_allows_readme_exception(tmp_path: Path) -> None:
    path = tmp_path / 'reference' / 'README.md'
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text('# Readme\n', encoding='utf-8')

    assert _validate_naming(path, tmp_path) == []


def test_validate_naming_allows_changelog_exception(tmp_path: Path) -> None:
    path = tmp_path / 'operations' / 'release' / 'CHANGELOG.md'
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text('# Changelog\n', encoding='utf-8')

    assert _validate_naming(path, tmp_path) == []


def test_validate_convention_inventory_flags_stale_exception(monkeypatch, tmp_path: Path) -> None:
    (tmp_path / 'guides').mkdir(parents=True, exist_ok=True)
    (tmp_path / 'guides' / 'README.md').write_text('# Guides\n', encoding='utf-8')
    monkeypatch.setattr(module, 'DOCS_CONVENTION_FILES', ('README.md', 'CHANGELOG.md'))

    errors = module._validate_convention_inventory(tmp_path, repo=tmp_path)  # noqa: SLF001

    assert errors == [
        'Configured docs convention filename not found under {0}: CHANGELOG.md'.format(
            tmp_path.as_posix()
        )
    ]


def test_validate_ordered_dir_inventory_flags_stale_exception(monkeypatch, tmp_path: Path) -> None:
    (tmp_path / 'guides').mkdir(parents=True, exist_ok=True)
    (tmp_path / 'guides' / 'overview.md').write_text('# Guides\n', encoding='utf-8')
    monkeypatch.setattr(module, 'ORDERED_DIRS', {'series'})

    errors = module._validate_ordered_dir_inventory(tmp_path, repo=tmp_path)  # noqa: SLF001

    assert errors == [
        'Configured ordered dir not found under {0}: series'.format(tmp_path.as_posix())
    ]


def test_validate_exempt_dir_inventory_flags_stale_exception(monkeypatch, tmp_path: Path) -> None:
    generated = tmp_path / '_generated'
    generated.mkdir(parents=True, exist_ok=True)
    (generated / 'index.md').write_text('# Generated\n', encoding='utf-8')
    monkeypatch.setattr(module, 'EXEMPT_DIRS', {'_generated', '_legacy'})

    errors = module._validate_exempt_dir_inventory(tmp_path, repo=tmp_path)  # noqa: SLF001

    assert errors == [
        'Configured exempt dir not found under {0}: _legacy'.format(tmp_path.as_posix())
    ]


def test_run_emits_failure_report_when_doc_names_violate_policy(
    monkeypatch, tmp_path: Path
) -> None:
    reports = []
    docs_root = tmp_path / 'docs'
    doc_path = docs_root / 'bad_name.md'
    issues = [
        'Configured ordered dir not found under {0}: series'.format(tmp_path.as_posix()),
        'docs/bad_name.md: filename must use lowercase-kebab-case',
    ]

    docs_root.mkdir()
    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)
    monkeypatch.setattr(module, '_validate_convention_inventory', lambda root, repo: [])
    monkeypatch.setattr(
        module,
        '_validate_ordered_dir_inventory',
        lambda root, repo: [issues[0]],
    )
    monkeypatch.setattr(module, '_validate_exempt_dir_inventory', lambda root, repo: [])
    monkeypatch.setattr(module, 'resolve_doc_paths', lambda *args, **kwargs: [doc_path])
    monkeypatch.setattr(module, 'is_translation_backup', lambda path: False)
    monkeypatch.setattr(module, '_validate_naming', lambda path, root: [issues[1]])
    monkeypatch.setattr(
        reporting_module,
        'emit_report',
        lambda report, **kwargs: reports.append((report, kwargs)),
    )

    exit_code = module._run(SimpleNamespace(root='docs', paths=[]))  # noqa: SLF001

    assert exit_code == 1
    assert reports == [
        (
            rendering_module.render_check_failure_report(
                'Doc naming',
                issues=issues,
                hint=(
                    'rename markdown files to governed kebab-case, ordered-series, '
                    'or ADR naming patterns'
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


def test_run_emits_success_when_doc_names_are_valid(monkeypatch, tmp_path: Path) -> None:
    messages = []
    docs_root = tmp_path / 'docs'
    doc_path = docs_root / 'guide.md'

    docs_root.mkdir()
    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)
    monkeypatch.setattr(module, '_validate_convention_inventory', lambda root, repo: [])
    monkeypatch.setattr(module, '_validate_ordered_dir_inventory', lambda root, repo: [])
    monkeypatch.setattr(module, '_validate_exempt_dir_inventory', lambda root, repo: [])
    monkeypatch.setattr(module, 'resolve_doc_paths', lambda *args, **kwargs: [doc_path])
    monkeypatch.setattr(module, 'is_translation_backup', lambda path: False)
    monkeypatch.setattr(module, '_validate_naming', lambda path, root: [])
    monkeypatch.setattr(reporting_module, 'emit_line', messages.append)

    exit_code = module._run(SimpleNamespace(root='docs', paths=[]))  # noqa: SLF001

    assert exit_code == 0
    assert messages == ['Doc naming passed.']
