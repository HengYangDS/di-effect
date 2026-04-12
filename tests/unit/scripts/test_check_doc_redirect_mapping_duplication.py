"""Tests for scripts.checks.check_doc_redirect_mapping_duplication."""

# ============================================================================
# Imports
# ============================================================================

from types import SimpleNamespace

import di_effect_tooling.cli.check_rendering as rendering_module
import di_effect_tooling.cli.check_reporting as reporting_module
from scripts.checks import check_doc_redirect_mapping_duplication as module
from tests._toml import write_toml_mapping_file

# ============================================================================
# Tests
# ============================================================================


def test_check_flags_duplicate_exact_redirect_mapping(tmp_path, monkeypatch):
    redirects = tmp_path / 'docs' / '_meta' / 'redirects.toml'
    redirects.parent.mkdir(parents=True, exist_ok=True)
    write_toml_mapping_file(
        redirects,
        {
            'redirects': [
                {
                    'from': 'operations/blueprint/old-name.md',
                    'to': 'operations/blueprint/new-name.md',
                }
            ]
        },
    )
    monkeypatch.setattr(
        module,
        'MAPPING_SOURCES',
        (
            module.CompatibilityMappingSource(
                label='fake.MAPPINGS',
                module='fake.module',
                attribute='MAPPINGS',
                file_path='scripts/fake.py',
            ),
        ),
    )
    monkeypatch.setattr(
        module,
        'import_module',
        lambda _name: SimpleNamespace(
            MAPPINGS=(
                ('docs/operations/blueprint/old-name.md', 'docs/operations/blueprint/new-name.md'),
            )
        ),
    )

    issues = module._check_doc_redirect_mapping_duplication(  # noqa: SLF001
        tmp_path,
        redirects_file=redirects.relative_to(tmp_path),
        mapping_sources=module.MAPPING_SOURCES,
    )

    assert issues == [
        'fake.MAPPINGS: explicit mapping duplicates redirect SSOT: '
        'docs/operations/blueprint/old-name.md -> docs/operations/blueprint/new-name.md'
    ]


def test_check_flags_conflicting_prefix_redirect_mapping(tmp_path, monkeypatch):
    redirects = tmp_path / 'docs' / '_meta' / 'redirects.toml'
    redirects.parent.mkdir(parents=True, exist_ok=True)
    write_toml_mapping_file(
        redirects,
        {
            'redirects': [
                {
                    'from': 'guides/design/01_DESIGN_STYLE_GUIDE/',
                    'to': 'guides/design/design-style-guide.md',
                    'match': 'prefix',
                }
            ]
        },
    )
    monkeypatch.setattr(
        module,
        'MAPPING_SOURCES',
        (
            module.CompatibilityMappingSource(
                label='fake.MAPPINGS',
                module='fake.module',
                attribute='MAPPINGS',
                file_path='scripts/fake.py',
            ),
        ),
    )
    monkeypatch.setattr(
        module,
        'import_module',
        lambda _name: SimpleNamespace(
            MAPPINGS=(
                (
                    'docs/guides/design/01_DESIGN_STYLE_GUIDE/02_PAGE.md',
                    'docs/guides/design/other.md',
                ),
            )
        ),
    )

    issues = module._check_doc_redirect_mapping_duplication(  # noqa: SLF001
        tmp_path,
        redirects_file=redirects.relative_to(tmp_path),
        mapping_sources=module.MAPPING_SOURCES,
    )

    assert issues == [
        'fake.MAPPINGS: explicit mapping conflicts with redirect SSOT for '
        'docs/guides/design/01_DESIGN_STYLE_GUIDE/02_PAGE.md: '
        'redirect=docs/guides/design/design-style-guide.md, '
        'explicit=docs/guides/design/other.md'
    ]


def test_check_ignores_non_docs_and_uncovered_paths(tmp_path, monkeypatch):
    redirects = tmp_path / 'docs' / '_meta' / 'redirects.toml'
    redirects.parent.mkdir(parents=True, exist_ok=True)
    write_toml_mapping_file(redirects, {})
    monkeypatch.setattr(
        module,
        'MAPPING_SOURCES',
        (
            module.CompatibilityMappingSource(
                label='fake.MAPPINGS',
                module='fake.module',
                attribute='MAPPINGS',
                file_path='scripts/fake.py',
            ),
        ),
    )
    monkeypatch.setattr(
        module,
        'import_module',
        lambda _name: SimpleNamespace(
            MAPPINGS=(
                ('scripts/old.py', 'scripts/new.py'),
                ('docs/guides/reference/plain.md', 'docs/guides/reference/plain.md'),
            )
        ),
    )

    issues = module._check_doc_redirect_mapping_duplication(  # noqa: SLF001
        tmp_path,
        redirects_file=redirects.relative_to(tmp_path),
        mapping_sources=module.MAPPING_SOURCES,
    )

    assert issues == []


def test_run_skips_when_no_relevant_files_changed(monkeypatch):
    emitted = []
    monkeypatch.setattr(reporting_module, 'emit_line', emitted.append)
    monkeypatch.setattr(
        module,
        '_resolve_scope_paths',
        lambda *_args, **_kwargs: (),
    )

    exit_code = module._run(  # noqa: SLF001
        SimpleNamespace(
            changed_only=True,
            base='origin/main',
            head='HEAD',
            redirects=module.DEFAULT_REDIRECTS_PATH,
            paths=[],
        )
    )

    assert exit_code == 0
    assert emitted == ['Doc redirect mapping duplication skipped: no relevant files changed.']


def test_run_skips_when_no_relevant_files_in_scope(monkeypatch):
    emitted = []
    monkeypatch.setattr(reporting_module, 'emit_line', emitted.append)
    monkeypatch.setattr(
        module,
        '_resolve_scope_paths',
        lambda *_args, **_kwargs: ('docs/guides/demo.md',),
    )
    monkeypatch.setattr(module, '_mapping_sources_for_scope', lambda *args, **kwargs: ())

    exit_code = module._run(  # noqa: SLF001
        SimpleNamespace(
            changed_only=False,
            base=None,
            head=None,
            redirects=module.DEFAULT_REDIRECTS_PATH,
            paths=['docs/guides/demo.md'],
        )
    )

    assert exit_code == 0
    assert emitted == ['Doc redirect mapping duplication skipped: no relevant files in scope.']


def test_run_emits_failure_report_when_duplications_are_found(monkeypatch):
    reports = []

    monkeypatch.setattr(module, '_resolve_scope_paths', lambda *_args, **_kwargs: None)
    monkeypatch.setattr(module, '_mapping_sources_for_scope', lambda *_args, **_kwargs: ())
    monkeypatch.setattr(
        module,
        '_check_doc_redirect_mapping_duplication',
        lambda *_args, **_kwargs: ['source.py: explicit mapping duplicates redirect SSOT'],
    )
    monkeypatch.setattr(
        reporting_module,
        'emit_report',
        lambda report, **kwargs: reports.append((report, kwargs)),
    )

    exit_code = module._run(  # noqa: SLF001
        SimpleNamespace(
            changed_only=False,
            base=None,
            head=None,
            redirects=module.DEFAULT_REDIRECTS_PATH,
            paths=[],
        )
    )

    assert exit_code == 1
    assert len(reports) == 1
    report, kwargs = reports[0]
    assert report == rendering_module.render_check_failure_report(
        'Doc redirect mapping duplication',
        issues=['source.py: explicit mapping duplicates redirect SSOT'],
    )
    assert kwargs['level'] == 'error'
    assert kwargs['report_type'] == 'check_failure'
    assert kwargs['report_title'] == 'Doc redirect mapping duplication'
    assert isinstance(kwargs['report_sections'], list)
    assert kwargs['report_sections']


def test_run_emits_success_when_no_duplications_are_found(monkeypatch):
    messages = []

    monkeypatch.setattr(module, '_resolve_scope_paths', lambda *_args, **_kwargs: None)
    monkeypatch.setattr(module, '_mapping_sources_for_scope', lambda *_args, **_kwargs: ())
    monkeypatch.setattr(
        module,
        '_check_doc_redirect_mapping_duplication',
        lambda *_args, **_kwargs: [],
    )
    monkeypatch.setattr(reporting_module, 'emit_line', messages.append)

    exit_code = module._run(  # noqa: SLF001
        SimpleNamespace(
            changed_only=False,
            base=None,
            head=None,
            redirects=module.DEFAULT_REDIRECTS_PATH,
            paths=[],
        )
    )

    assert exit_code == 0
    assert messages == [
        'Doc redirect mapping duplication passed: no duplicated explicit mappings found.'
    ]
