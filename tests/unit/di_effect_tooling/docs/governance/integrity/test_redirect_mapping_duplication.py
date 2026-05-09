"""Tests for redirect-mapping duplication governance runtime."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

import pytest

import di_effect_tooling.docs.governance.integrity.redirect_mapping_duplication as module
from tests._namespace import TestNamespace
from tests._toml import write_toml_mapping_file
from tests.unit.di_effect_tooling.docs.reporting.checks import assert_check_skip
from tests.unit.di_effect_tooling.docs.reporting.checks import assert_check_success
from tests.unit.di_effect_tooling.docs.reporting.checks import assert_failure_report
from tests.unit.di_effect_tooling.docs.reporting.checks import capture_lines
from tests.unit.di_effect_tooling.docs.reporting.checks import capture_reports

# ============================================================================
# Tests
# ============================================================================


def test_check_flags_duplicate_exact_redirect_mapping(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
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
        'import_module',
        lambda _name: TestNamespace(
            MAPPINGS=(
                ('docs/operations/blueprint/old-name.md', 'docs/operations/blueprint/new-name.md'),
            )
        ),
    )
    mapping_sources = (
        module.CompatibilityMappingSource(
            label='fake.MAPPINGS',
            module='fake.module',
            attribute='MAPPINGS',
            file_path='packages/di-effect-tooling/src/di_effect_tooling/repo/commands/fake.py',
        ),
    )

    issues = module._check_redirect_mapping_duplication(
        tmp_path,
        redirects_file=redirects.relative_to(tmp_path),
        mapping_sources=mapping_sources,
    )

    assert issues == [
        'fake.MAPPINGS: explicit mapping duplicates redirect SSOT: '
        'docs/operations/blueprint/old-name.md -> docs/operations/blueprint/new-name.md'
    ]


def test_check_flags_conflicting_prefix_redirect_mapping(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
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
        'import_module',
        lambda _name: TestNamespace(
            MAPPINGS=(
                (
                    'docs/guides/design/01_DESIGN_STYLE_GUIDE/02_PAGE.md',
                    'docs/guides/design/other.md',
                ),
            )
        ),
    )
    mapping_sources = (
        module.CompatibilityMappingSource(
            label='fake.MAPPINGS',
            module='fake.module',
            attribute='MAPPINGS',
            file_path='packages/di-effect-tooling/src/di_effect_tooling/repo/commands/fake.py',
        ),
    )

    issues = module._check_redirect_mapping_duplication(
        tmp_path,
        redirects_file=redirects.relative_to(tmp_path),
        mapping_sources=mapping_sources,
    )

    assert issues == [
        'fake.MAPPINGS: explicit mapping conflicts with redirect SSOT for '
        'docs/guides/design/01_DESIGN_STYLE_GUIDE/02_PAGE.md: '
        'redirect=docs/guides/design/design-style-guide.md, '
        'explicit=docs/guides/design/other.md'
    ]


def test_check_ignores_non_docs_and_uncovered_paths(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    redirects = tmp_path / 'docs' / '_meta' / 'redirects.toml'
    redirects.parent.mkdir(parents=True, exist_ok=True)
    write_toml_mapping_file(redirects, {})
    monkeypatch.setattr(
        module,
        'import_module',
        lambda _name: TestNamespace(
            MAPPINGS=(
                (
                    'packages/di-effect-tooling/src/di_effect_tooling/repo/commands/old.py',
                    'packages/di-effect-tooling/src/di_effect_tooling/repo/commands/new.py',
                ),
                ('docs/guides/reference/plain.md', 'docs/guides/reference/plain.md'),
            )
        ),
    )
    mapping_sources = (
        module.CompatibilityMappingSource(
            label='fake.MAPPINGS',
            module='fake.module',
            attribute='MAPPINGS',
            file_path='packages/di-effect-tooling/src/di_effect_tooling/repo/commands/fake.py',
        ),
    )

    issues = module._check_redirect_mapping_duplication(
        tmp_path,
        redirects_file=redirects.relative_to(tmp_path),
        mapping_sources=mapping_sources,
    )

    assert issues == []


def test_run_skips_when_no_relevant_files_changed(monkeypatch: pytest.MonkeyPatch) -> None:
    emitted = capture_lines(monkeypatch)
    monkeypatch.setattr(module, '_resolve_scope_paths', lambda *_args, **_kwargs: ())

    exit_code = module.run(
        TestNamespace(
            changed_only=True,
            base='origin/main',
            head='HEAD',
            redirects=module.DEFAULT_REDIRECTS_PATH,
            paths=[],
        )
    )

    assert exit_code == 0
    assert_check_skip(emitted, 'Doc redirect mapping duplication', 'no relevant files changed')


def test_run_skips_when_no_relevant_files_in_scope(monkeypatch: pytest.MonkeyPatch) -> None:
    emitted = capture_lines(monkeypatch)
    monkeypatch.setattr(
        module, '_resolve_scope_paths', lambda *_args, **_kwargs: ('docs/guides/demo.md',)
    )
    monkeypatch.setattr(module, '_mapping_sources_for_scope', lambda *args, **kwargs: ())

    exit_code = module.run(
        TestNamespace(
            changed_only=False,
            base=None,
            head=None,
            redirects=module.DEFAULT_REDIRECTS_PATH,
            paths=['docs/guides/demo.md'],
        )
    )

    assert exit_code == 0
    assert_check_skip(emitted, 'Doc redirect mapping duplication', 'no relevant files in scope')


def test_run_emits_failure_report_when_duplications_are_found(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    reports = capture_reports(monkeypatch)

    monkeypatch.setattr(module, '_resolve_scope_paths', lambda *_args, **_kwargs: None)
    monkeypatch.setattr(module, '_mapping_sources_for_scope', lambda *_args, **_kwargs: ())
    monkeypatch.setattr(
        module,
        '_check_redirect_mapping_duplication',
        lambda *_args, **_kwargs: ['source.py: explicit mapping duplicates redirect SSOT'],
    )

    exit_code = module.run(
        TestNamespace(
            changed_only=False,
            base=None,
            head=None,
            redirects=module.DEFAULT_REDIRECTS_PATH,
            paths=[],
        )
    )

    assert exit_code == 1
    assert_failure_report(
        reports,
        'Doc redirect mapping duplication',
        issues=['source.py: explicit mapping duplicates redirect SSOT'],
        hint=None,
    )


def test_run_emits_success_when_no_duplications_are_found(monkeypatch: pytest.MonkeyPatch) -> None:
    messages = capture_lines(monkeypatch)

    monkeypatch.setattr(module, '_resolve_scope_paths', lambda *_args, **_kwargs: None)
    monkeypatch.setattr(module, '_mapping_sources_for_scope', lambda *_args, **_kwargs: ())
    monkeypatch.setattr(module, '_check_redirect_mapping_duplication', lambda *_args, **_kwargs: [])

    exit_code = module.run(
        TestNamespace(
            changed_only=False,
            base=None,
            head=None,
            redirects=module.DEFAULT_REDIRECTS_PATH,
            paths=[],
        )
    )

    assert exit_code == 0
    assert_check_success(
        messages,
        'Doc redirect mapping duplication',
        detail='no duplicated explicit mappings found',
    )
