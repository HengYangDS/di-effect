"""Tests for scripts.checks.check_doc_redirect_mapping_duplication."""

# ============================================================================
# Imports
# ============================================================================

from types import SimpleNamespace

from scripts.checks import check_doc_redirect_mapping_duplication as module

# ============================================================================
# Tests
# ============================================================================


def test_check_flags_duplicate_exact_redirect_mapping(tmp_path, monkeypatch):
    redirects = tmp_path / 'docs' / '_meta' / 'redirects.toml'
    redirects.parent.mkdir(parents=True, exist_ok=True)
    redirects.write_text(
        '\n'.join(
            [
                '[[redirects]]',
                'from = "operations/blueprint/old-name.md"',
                'to = "operations/blueprint/new-name.md"',
                '',
            ]
        ),
        encoding='utf-8',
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
    redirects.write_text(
        '\n'.join(
            [
                '[[redirects]]',
                'from = "guides/design/01_DESIGN_STYLE_GUIDE/"',
                'to = "guides/design/design-style-guide.md"',
                'match = "prefix"',
                '',
            ]
        ),
        encoding='utf-8',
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
    redirects.write_text('', encoding='utf-8')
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
    monkeypatch.setattr(module, 'emit_line', emitted.append)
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
    assert emitted == ['Doc redirect mapping duplication: no relevant files changed.']
