"""Tests for governed success and failure-report output in check scripts."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from types import SimpleNamespace

import di_effect_tooling.cli.check_reporting as reporting_module
from scripts.checks import check_doc_format
from scripts.checks import check_doc_registry
from scripts.checks import check_no_cjk
from scripts.checks import check_package_metadata
from scripts.checks import check_superseded_adr_refs
from scripts.checks import check_version_history
from scripts.checks import validate_policy_registry

# ============================================================================
# Tests
# ============================================================================


def test_reporting_public_success_aliases_match_internal_behavior(monkeypatch):
    messages = []

    monkeypatch.setattr(reporting_module, 'emit_line', messages.append)

    rendered = reporting_module.render_check_success('CJK check')
    reporting_module.emit_check_success('CJK check')

    assert rendered == 'CJK check passed.'
    assert messages == ['CJK check passed.']


def test_no_cjk_emits_failure_report_when_scan_finds_cjk(monkeypatch, tmp_path: Path):
    reports = []
    docs_root = tmp_path / 'docs'
    docs_root.mkdir()

    def _capture(report, **kwargs):
        reports.append((report, kwargs))

    monkeypatch.setattr(check_no_cjk, 'resolve_docs_root', lambda raw: docs_root)
    monkeypatch.setattr(check_no_cjk, 'repo_root', lambda: tmp_path)
    monkeypatch.setattr(
        check_no_cjk,
        'resolve_doc_paths',
        lambda *args, **kwargs: [docs_root / 'guide.md'],
    )
    monkeypatch.setattr(
        check_no_cjk,
        '_scan_files',
        lambda paths: ['docs/guide.md:12 contains CJK characters'],
    )
    monkeypatch.setattr(reporting_module, 'emit_report', _capture)

    exit_code = check_no_cjk._run(SimpleNamespace(paths=[]))  # noqa: SLF001

    assert exit_code == 1
    assert reports == [
        (
            reporting_module.render_check_failure_report(
                'CJK check',
                issues=['docs/guide.md:12 contains CJK characters'],
            ),
            {'level': 'error'},
        )
    ]


def test_no_cjk_emits_success_when_scan_is_clean(monkeypatch, tmp_path: Path):
    messages = []
    docs_root = tmp_path / 'docs'
    docs_root.mkdir()

    monkeypatch.setattr(check_no_cjk, 'resolve_docs_root', lambda raw: docs_root)
    monkeypatch.setattr(check_no_cjk, 'repo_root', lambda: tmp_path)
    monkeypatch.setattr(
        check_no_cjk,
        'resolve_doc_paths',
        lambda *args, **kwargs: [docs_root / 'guide.md'],
    )
    monkeypatch.setattr(check_no_cjk, '_scan_files', lambda paths: [])
    monkeypatch.setattr(reporting_module, 'emit_line', messages.append)

    exit_code = check_no_cjk._run(SimpleNamespace(paths=[]))  # noqa: SLF001

    assert exit_code == 0
    assert messages == ['CJK check passed.']


def test_superseded_adr_refs_emits_failure_report_when_annotations_missing(
    monkeypatch, tmp_path: Path
):
    reports = []

    def _capture(report, **kwargs):
        reports.append((report, kwargs))

    monkeypatch.setattr(check_superseded_adr_refs, 'repo_root', lambda: tmp_path)
    monkeypatch.setattr(
        check_superseded_adr_refs,
        'resolve_repo_path',
        lambda root, value: tmp_path / str(value),
    )
    monkeypatch.setattr(
        check_superseded_adr_refs,
        '_load_superseded_ids',
        lambda index_path: ['ADR-001'],
    )
    monkeypatch.setattr(
        check_superseded_adr_refs,
        '_collect_issues',
        lambda scan_root, superseded_ids, paths: ['docs/guide.md:7: ADR-001'],
    )
    monkeypatch.setattr(reporting_module, 'emit_report', _capture)

    exit_code = check_superseded_adr_refs._run(  # noqa: SLF001
        SimpleNamespace(root='docs', index='docs/adr/adr-index.md', paths=[])
    )

    assert exit_code == 1
    assert reports == [
        (
            reporting_module.render_check_failure_report(
                'Superseded ADR references',
                issues=['docs/guide.md:7: ADR-001'],
                hint='annotate superseded ADR references explicitly in prose',
            ),
            {'level': 'error'},
        )
    ]


def test_superseded_adr_refs_emits_success_when_scan_is_clean(monkeypatch, tmp_path: Path):
    messages = []

    monkeypatch.setattr(check_superseded_adr_refs, 'repo_root', lambda: tmp_path)
    monkeypatch.setattr(
        check_superseded_adr_refs,
        'resolve_repo_path',
        lambda root, value: tmp_path / str(value),
    )
    monkeypatch.setattr(
        check_superseded_adr_refs,
        '_load_superseded_ids',
        lambda index_path: ['ADR-001'],
    )
    monkeypatch.setattr(
        check_superseded_adr_refs,
        '_collect_issues',
        lambda scan_root, superseded_ids, paths: [],
    )
    monkeypatch.setattr(reporting_module, 'emit_line', messages.append)

    exit_code = check_superseded_adr_refs._run(  # noqa: SLF001
        SimpleNamespace(root='docs', index='docs/adr/adr-index.md', paths=[])
    )

    assert exit_code == 0
    assert messages == ['Superseded ADR references passed.']


def test_version_history_emits_failure_report_when_scan_finds_history_issues(
    monkeypatch, tmp_path: Path
):
    reports = []
    docs_root = tmp_path / 'docs'
    docs_root.mkdir()

    def _capture(report, **kwargs):
        reports.append((report, kwargs))

    monkeypatch.setattr(check_version_history, 'resolve_docs_root', lambda raw: docs_root)
    monkeypatch.setattr(check_version_history, 'repo_root', lambda: tmp_path)
    monkeypatch.setattr(
        check_version_history,
        'resolve_doc_paths',
        lambda *args, **kwargs: [docs_root / 'guide.md'],
    )
    monkeypatch.setattr(
        check_version_history,
        '_scan_file',
        lambda path: ['docs/guide.md: ## Version History table missing header row'],
    )
    monkeypatch.setattr(reporting_module, 'emit_report', _capture)

    exit_code = check_version_history._run(SimpleNamespace(paths=[]))  # noqa: SLF001

    assert exit_code == 1
    assert reports == [
        (
            reporting_module.render_check_failure_report(
                'Version history',
                issues=['docs/guide.md: ## Version History table missing header row'],
            ),
            {'level': 'error'},
        )
    ]


def test_version_history_emits_success_when_scan_is_clean(monkeypatch, tmp_path: Path):
    messages = []
    docs_root = tmp_path / 'docs'
    docs_root.mkdir()

    monkeypatch.setattr(check_version_history, 'resolve_docs_root', lambda raw: docs_root)
    monkeypatch.setattr(check_version_history, 'repo_root', lambda: tmp_path)
    monkeypatch.setattr(
        check_version_history,
        'resolve_doc_paths',
        lambda *args, **kwargs: [docs_root / 'guide.md'],
    )
    monkeypatch.setattr(check_version_history, '_scan_file', lambda path: [])
    monkeypatch.setattr(reporting_module, 'emit_line', messages.append)

    exit_code = check_version_history._run(SimpleNamespace(paths=[]))  # noqa: SLF001

    assert exit_code == 0
    assert messages == ['Version history passed.']


def test_doc_format_emits_success_when_no_format_issues(monkeypatch):
    messages = []
    monkeypatch.setattr(reporting_module, 'emit_line', messages.append)

    exit_code = check_doc_format._report_issues([], 0)  # noqa: SLF001

    assert exit_code == 0
    assert messages == ['Doc format passed.']


def test_doc_format_emits_success_detail_when_only_baseline_issues_remain(monkeypatch):
    messages = []
    monkeypatch.setattr(reporting_module, 'emit_line', messages.append)

    exit_code = check_doc_format._report_issues([], 3)  # noqa: SLF001

    assert exit_code == 0
    assert messages == ['Doc format passed: ignored 3 baseline issue(s).']


def test_doc_registry_emits_failure_report_when_registry_is_empty(monkeypatch, tmp_path: Path):
    reports = []
    docs_root = tmp_path / 'docs'
    registry = docs_root / '_meta' / 'registry.toml'
    docs_root.mkdir()
    registry.parent.mkdir(parents=True, exist_ok=True)
    registry.write_text('', encoding='utf-8')

    def _capture(report, **kwargs):
        reports.append((report, kwargs))

    monkeypatch.setattr(check_doc_registry, 'repo_root', lambda: tmp_path)
    monkeypatch.setattr(check_doc_registry, '_parse_registry_toml', lambda path: ([], []))
    monkeypatch.setattr(reporting_module, 'emit_report', _capture)

    exit_code = check_doc_registry._run(  # noqa: SLF001
        SimpleNamespace(root=str(docs_root), registry=str(registry), paths=[])
    )

    assert exit_code == 1
    assert reports == [
        (
            reporting_module.render_check_failure_report(
                'REGISTRY validation',
                issues=['Registry contains no entries.'],
            ),
            {'level': 'error'},
        )
    ]


def test_doc_registry_emits_success_when_registry_is_valid(monkeypatch, tmp_path: Path):
    messages = []
    docs_root = tmp_path / 'docs'
    registry = docs_root / '_meta' / 'registry.toml'
    docs_root.mkdir()
    registry.parent.mkdir(parents=True, exist_ok=True)
    registry.write_text('', encoding='utf-8')
    entries = [
        check_doc_registry._RegistryEntry(  # noqa: SLF001
            doc_id='DOC-ROOT-001',
            path='guide.md',
            role='spec',
            status='active',
            notes='',
        )
    ]

    monkeypatch.setattr(check_doc_registry, 'repo_root', lambda: tmp_path)
    monkeypatch.setattr(check_doc_registry, '_parse_registry_toml', lambda path: (entries, []))
    monkeypatch.setattr(check_doc_registry, '_validate_registry', lambda entries, domain_map: [])
    monkeypatch.setattr(
        check_doc_registry,
        '_validate_coverage',
        lambda entries, root, paths, repo: [],
    )
    monkeypatch.setattr(reporting_module, 'emit_line', messages.append)

    exit_code = check_doc_registry._run(  # noqa: SLF001
        SimpleNamespace(root=str(docs_root), registry=str(registry), paths=[])
    )

    assert exit_code == 0
    assert messages == ['REGISTRY validation passed.']


def test_package_metadata_emits_failure_report_when_canonical_package_missing(
    monkeypatch, tmp_path
):
    reports = []

    def _capture(report, **kwargs):
        reports.append((report, kwargs))

    monkeypatch.setattr(check_package_metadata, 'repo_root', lambda: tmp_path)
    monkeypatch.setattr(
        check_package_metadata,
        '_iter_package_pyprojects_with_names',
        lambda root: [],
    )
    monkeypatch.setattr(reporting_module, 'emit_report', _capture)

    exit_code = check_package_metadata.main()

    assert exit_code == 1
    assert reports == [
        (
            reporting_module.render_check_failure_report(
                'Package metadata consistency',
                issues=[
                    "Canonical package '{0}' not found.".format(
                        check_package_metadata.CANONICAL_PACKAGE
                    )
                ],
            ),
            {'level': 'error'},
        )
    ]


def test_package_metadata_emits_success_when_metadata_matches(monkeypatch, tmp_path):
    messages = []
    project_payload = {
        'version': '1.0.0',
        'requires-python': '>=3.10',
        'license': 'MIT',
        'readme': 'README.md',
        'authors': [],
    }
    build_payload = {
        'requires': ['setuptools'],
        'build-backend': 'setuptools.build_meta',
    }

    monkeypatch.setattr(check_package_metadata, 'repo_root', lambda: tmp_path)
    monkeypatch.setattr(
        check_package_metadata,
        '_iter_package_pyprojects_with_names',
        lambda root: [(check_package_metadata.CANONICAL_PACKAGE, tmp_path / 'pyproject.toml')],
    )
    monkeypatch.setattr(
        check_package_metadata,
        '_load_canonical_metadata',
        lambda packages: check_package_metadata._CanonicalMetadata(  # noqa: SLF001
            project=project_payload,
            version='1.0.0',
            requires='>=3.10',
            license_value='MIT',
            readme_value=('file', 'README.md', None),
            authors_value=(),
            build_value=(('setuptools',), 'setuptools.build_meta'),
        ),
    )
    monkeypatch.setattr(
        check_package_metadata,
        'load_pyproject',
        lambda path: {'project': project_payload, 'build-system': build_payload},
    )
    monkeypatch.setattr(reporting_module, 'emit_line', messages.append)

    exit_code = check_package_metadata.main()

    assert exit_code == 0
    assert messages == ['Package metadata consistency passed.']


def test_validate_policy_registry_emits_success_summary(monkeypatch):
    messages = []
    registry = SimpleNamespace(version='1', keys=['a', 'b'], profiles=['default'])

    monkeypatch.setattr(validate_policy_registry, '_bootstrap_paths', lambda: None)
    monkeypatch.setattr(
        validate_policy_registry,
        '_load_policy_registry_loader',
        lambda: lambda path: registry,
    )
    monkeypatch.setattr(reporting_module, 'emit_line', messages.append)

    exit_code = validate_policy_registry._run(None)  # noqa: SLF001

    assert exit_code == 0
    assert messages == ['Policy registry passed: version 1; keys=2; profiles=1.']
