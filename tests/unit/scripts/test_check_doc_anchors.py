"""Tests for scripts.checks.check_doc_anchors."""

# ============================================================================
# Imports
# ============================================================================

import sys
from pathlib import Path
from types import ModuleType
from types import SimpleNamespace

import di_effect_tooling.cli.check_rendering as rendering_module
import di_effect_tooling.cli.check_reporting as reporting_module
from scripts.checks import check_doc_anchors as module
from tests._toml import write_toml_text_file

# ============================================================================
# Helpers
# ============================================================================


def _install_fake_myst_slugify(monkeypatch) -> None:
    """Install minimal myst_parser modules needed by the check."""
    myst_module = ModuleType('myst_parser')
    mdit_module = ModuleType('myst_parser.mdit_to_docutils')
    base_module = ModuleType('myst_parser.mdit_to_docutils.base')
    base_module.default_slugify = lambda value: str(value).strip().lower().replace(' ', '-')  # type: ignore[attr-defined]
    monkeypatch.setitem(sys.modules, 'myst_parser', myst_module)
    monkeypatch.setitem(sys.modules, 'myst_parser.mdit_to_docutils', mdit_module)
    monkeypatch.setitem(sys.modules, 'myst_parser.mdit_to_docutils.base', base_module)


# ============================================================================
# Tests
# ============================================================================


def test_run_emits_failure_report_for_broken_anchor_references(monkeypatch, tmp_path: Path):
    reports = []
    docs_root = tmp_path / 'docs'
    redirects_path = tmp_path / 'docs' / '_meta' / 'redirects.toml'
    doc_path = docs_root / 'guide.md'
    docs_root.mkdir(parents=True, exist_ok=True)
    redirects_path.parent.mkdir(parents=True, exist_ok=True)
    write_toml_text_file(redirects_path, '')
    doc_path.write_text('# Guide\n', encoding='utf-8')
    _install_fake_myst_slugify(monkeypatch)

    monkeypatch.setattr(module, 'resolve_docs_root', lambda raw, repo_root=None: Path(raw))  # noqa: SLF001
    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)  # noqa: SLF001
    monkeypatch.setattr(module, 'load_redirect_entries', lambda _path: [])  # noqa: SLF001
    monkeypatch.setattr(module, '_iter_md_files', lambda *args, **kwargs: [doc_path])  # noqa: SLF001
    monkeypatch.setattr(module, '_build_heading_slugs', lambda _md_files, _slugify: {})  # noqa: SLF001
    monkeypatch.setattr(
        module,
        '_find_broken_links',
        lambda *args, **kwargs: [(doc_path, 'guide.md#missing', 'missing anchor in guide.md')],
    )  # noqa: SLF001
    monkeypatch.setattr(
        reporting_module,
        'emit_report',
        lambda report, **kwargs: reports.append((report, kwargs)),
    )

    exit_code = module._run(  # noqa: SLF001
        SimpleNamespace(
            root=str(docs_root),
            include_archive=False,
            include_translation_backup=False,
            exclude_dirs='',
            only_readmes=False,
            redirects=str(redirects_path),
            paths=[],
        )
    )

    assert exit_code == 1
    assert len(reports) == 1
    report, kwargs = reports[0]
    assert report == rendering_module.render_check_failure_report(
        'Doc anchors',
        issues=['{0} -> guide.md#missing (missing anchor in guide.md)'.format(doc_path)],
        hint='update links or headings so markdown anchor targets resolve within the selected docs root',
    )
    assert kwargs['level'] == 'error'
    assert kwargs['report_type'] == 'check_failure'
    assert kwargs['report_title'] == 'Doc anchors'
    assert isinstance(kwargs['report_sections'], list)
    assert kwargs['report_sections']


def test_run_emits_success_when_all_anchor_references_resolve(monkeypatch, tmp_path: Path):
    messages = []
    docs_root = tmp_path / 'docs'
    redirects_path = tmp_path / 'docs' / '_meta' / 'redirects.toml'
    doc_path = docs_root / 'guide.md'
    docs_root.mkdir(parents=True, exist_ok=True)
    redirects_path.parent.mkdir(parents=True, exist_ok=True)
    write_toml_text_file(redirects_path, '')
    doc_path.write_text('# Guide\n', encoding='utf-8')
    _install_fake_myst_slugify(monkeypatch)

    monkeypatch.setattr(module, 'resolve_docs_root', lambda raw, repo_root=None: Path(raw))  # noqa: SLF001
    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)  # noqa: SLF001
    monkeypatch.setattr(module, 'load_redirect_entries', lambda _path: [])  # noqa: SLF001
    monkeypatch.setattr(module, '_iter_md_files', lambda *args, **kwargs: [doc_path])  # noqa: SLF001
    monkeypatch.setattr(module, '_build_heading_slugs', lambda _md_files, _slugify: {})  # noqa: SLF001
    monkeypatch.setattr(module, '_find_broken_links', lambda *args, **kwargs: [])  # noqa: SLF001
    monkeypatch.setattr(reporting_module, 'emit_line', messages.append)

    exit_code = module._run(  # noqa: SLF001
        SimpleNamespace(
            root=str(docs_root),
            include_archive=False,
            include_translation_backup=False,
            exclude_dirs='',
            only_readmes=False,
            redirects=str(redirects_path),
            paths=[],
        )
    )

    assert exit_code == 0
    assert messages == ['Doc anchors passed.']


def test_run_falls_back_from_legacy_ssot_root_to_current_domain_root(monkeypatch, tmp_path: Path):
    messages = []
    captured = {}
    architecture_root = tmp_path / 'docs' / 'architecture'
    redirects_path = tmp_path / 'docs' / '_meta' / 'redirects.toml'
    doc_path = architecture_root / 'framework-overview.md'
    architecture_root.mkdir(parents=True, exist_ok=True)
    redirects_path.parent.mkdir(parents=True, exist_ok=True)
    write_toml_text_file(redirects_path, '')
    doc_path.write_text('# Framework Overview\n', encoding='utf-8')
    _install_fake_myst_slugify(monkeypatch)

    def _resolve_docs_root(raw, repo_root=None):  # noqa: ANN001
        candidate = Path(raw)
        return candidate if candidate.is_absolute() else (tmp_path / candidate)

    def _capture_iter_md_files(root, *args, **kwargs):  # noqa: ANN001
        captured['root'] = root
        return [doc_path]

    monkeypatch.setattr(module, 'resolve_docs_root', _resolve_docs_root)  # noqa: SLF001
    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)  # noqa: SLF001
    monkeypatch.setattr(module, 'resolve_ssot_roots', lambda repo_root=None: (architecture_root,))  # noqa: SLF001
    monkeypatch.setattr(module, 'load_redirect_entries', lambda _path: [])  # noqa: SLF001
    monkeypatch.setattr(module, '_iter_md_files', _capture_iter_md_files)  # noqa: SLF001
    monkeypatch.setattr(module, '_build_heading_slugs', lambda _md_files, _slugify: {})  # noqa: SLF001
    monkeypatch.setattr(module, '_find_broken_links', lambda *args, **kwargs: [])  # noqa: SLF001
    monkeypatch.setattr(
        reporting_module,
        'emit_line',
        lambda message, **kwargs: messages.append(message),
    )

    exit_code = module._run(  # noqa: SLF001
        SimpleNamespace(
            root='docs/ssot',
            include_archive=False,
            include_translation_backup=False,
            exclude_dirs='',
            only_readmes=False,
            redirects='docs/_meta/redirects.toml',
            paths=[Path('docs/architecture/framework-overview.md')],
        )
    )

    assert exit_code == 0
    assert captured['root'] == architecture_root
    assert messages == ['Doc anchors passed.']
