"""Tests for fatal error output governance in check scripts."""

# ============================================================================
# Imports
# ============================================================================

import sys
from pathlib import Path
from types import SimpleNamespace

import di_effect_tooling.cli.check_rendering as rendering_module
import di_effect_tooling.cli.check_reporting as reporting_module
from scripts.checks import check_doc_anchors
from scripts.checks import check_doc_contracts
from scripts.checks import check_doc_freshness
from scripts.checks import check_doc_naming
from scripts.checks import check_doc_redirect_mapping_duplication
from scripts.checks import check_doc_registry
from scripts.checks import check_format_selection
from scripts.checks import check_guidelines_links
from scripts.checks import check_ini_syntax
from scripts.checks import check_markdown_lint
from scripts.checks import check_mermaid_render
from scripts.checks import check_no_cjk
from scripts.checks import check_non_semantic_naming
from scripts.checks import check_package_init_boundaries
from scripts.checks import check_py36_compat
from scripts.checks import check_section_governance
from scripts.checks import check_section_headers
from scripts.checks import check_semantic_identifier_review
from scripts.checks import check_superseded_adr_refs
from scripts.checks import check_typevar_imports
from scripts.checks import check_version_history
from scripts.checks import validate_policy_registry

# ============================================================================
# Tests
# ============================================================================


def _passthrough_prepare_cli_args(_ctx, **kwargs):
    return SimpleNamespace(**kwargs)


def test_reporting_public_error_aliases_match_internal_behavior(monkeypatch):
    messages = []

    def _capture(message, **kwargs):
        messages.append((message, kwargs))

    monkeypatch.setattr(reporting_module, 'emit_line', _capture)

    rendered = rendering_module.render_check_error('Doc anchors', reason='root not found: docs')
    reporting_module.emit_check_error('Doc anchors', reason='root not found: docs')

    assert rendered == 'Doc anchors error: root not found: docs.'
    assert messages == [
        (
            'Doc anchors error: root not found: docs.',
            {'file': sys.stderr, 'level': 'error'},
        )
    ]


def test_doc_anchors_emits_error_when_root_missing(monkeypatch, tmp_path: Path):
    messages = []

    def _capture(message, **kwargs):
        messages.append(message)

    missing = tmp_path / 'docs'
    monkeypatch.setattr(reporting_module, 'emit_line', _capture)
    monkeypatch.setattr(check_doc_anchors, 'resolve_docs_root', lambda *args, **kwargs: missing)

    exit_code = check_doc_anchors._run(  # noqa: SLF001
        SimpleNamespace(
            root='docs',
            include_archives=False,
            include_translation_backup=False,
            exclude_dirs='',
            only_readmes=False,
            redirects='docs/_meta/redirects.toml',
            paths=[],
        )
    )

    assert exit_code == 2
    assert messages == ['Doc anchors error: root not found: {0}.'.format(missing)]


def test_doc_redirect_mapping_duplication_emits_error_when_option_value_missing(monkeypatch):
    messages = []

    def _capture(message, **kwargs):
        messages.append(message)

    monkeypatch.setattr(reporting_module, 'emit_line', _capture)

    args, exit_code = check_doc_redirect_mapping_duplication._parse_args(['--base'])  # noqa: SLF001

    assert exit_code == 2
    assert args.base is None
    assert messages == ['Doc redirect mapping duplication error: missing value for option: --base.']


def test_doc_contracts_emits_error_when_contracts_file_missing(monkeypatch, tmp_path: Path):
    messages = []

    def _capture(message, **kwargs):
        messages.append(message)

    missing = tmp_path / 'docs' / '_meta' / 'contracts.toml'
    monkeypatch.setattr(reporting_module, 'emit_line', _capture)
    monkeypatch.setattr(check_doc_contracts, 'repo_root', lambda: tmp_path)
    monkeypatch.setattr(
        check_doc_contracts,
        'resolve_repo_path',
        lambda root, raw: tmp_path if raw == '.' else missing,
    )

    exit_code = check_doc_contracts._run(  # noqa: SLF001
        SimpleNamespace(root='.', contracts='docs/_meta/contracts.toml', warn_only=False, paths=[])
    )

    assert exit_code == 2
    assert messages == ['Doc contracts error: contracts file not found: {0}.'.format(missing)]


def test_ini_syntax_emits_error_when_option_is_unsupported(monkeypatch):
    messages = []

    def _capture(message, **kwargs):
        messages.append(message)

    monkeypatch.setattr(reporting_module, 'emit_line', _capture)

    raw_paths, exit_code = check_ini_syntax._parse_args(['--broken'])  # noqa: SLF001

    assert exit_code == 2
    assert raw_paths == []
    assert messages == ['INI syntax error: unsupported option(s): --broken.']


def test_doc_freshness_emits_error_when_governance_config_missing(monkeypatch, tmp_path: Path):
    messages = []

    def _capture(message, **kwargs):
        messages.append(message)

    missing = tmp_path / 'policy.toml'
    monkeypatch.setattr(reporting_module, 'emit_line', _capture)
    monkeypatch.setattr(check_doc_freshness, 'prepare_cli_args', _passthrough_prepare_cli_args)
    monkeypatch.setattr(check_doc_freshness, 'repo_root', lambda: tmp_path)
    monkeypatch.setattr(check_doc_freshness, 'normalize_path', lambda path, root: missing)

    exit_code = check_doc_freshness.run(  # type: ignore[misc]
        None,
        governance_config='policy.toml',
        changed_only=True,
        base=None,
        head=None,
        propose_archive=False,
        config_path=None,
        config_section=None,
        log_json=False,
        paths=[],
    )

    assert exit_code == 2
    assert messages == [
        'Document freshness error: governance config not found: {0}.'.format(missing)
    ]


def test_non_semantic_naming_emits_error_when_option_is_unsupported(monkeypatch):
    messages = []

    def _capture(message, **kwargs):
        messages.append(message)

    monkeypatch.setattr(reporting_module, 'emit_line', _capture)

    args, exit_code = check_non_semantic_naming._parse_args(['--legacy'])  # noqa: SLF001

    assert exit_code == 2
    assert args.paths == []
    assert messages == ['Semantic naming error: unsupported option: --legacy.']


def test_doc_naming_emits_error_when_root_missing(monkeypatch, tmp_path: Path):
    messages = []

    def _capture(message, **kwargs):
        messages.append(message)

    monkeypatch.setattr(reporting_module, 'emit_line', _capture)
    monkeypatch.setattr(check_doc_naming, 'repo_root', lambda: tmp_path)

    exit_code = check_doc_naming._run(SimpleNamespace(root='docs', paths=[]))  # noqa: SLF001

    assert exit_code == 2
    assert messages == [
        'Doc naming error: root not found: {0}.'.format((tmp_path / 'docs').resolve())
    ]


def test_package_init_boundaries_emits_error_when_option_value_missing(monkeypatch):
    messages = []

    def _capture(message, **kwargs):
        messages.append(message)

    monkeypatch.setattr(reporting_module, 'emit_line', _capture)

    args, exit_code = check_package_init_boundaries._parse_args(['--head'])  # noqa: SLF001

    assert exit_code == 2
    assert args.head is None
    assert messages == ['Package init boundary error: missing value for option: --head.']


def test_doc_registry_emits_error_when_registry_missing(monkeypatch, tmp_path: Path):
    messages = []

    def _capture(message, **kwargs):
        messages.append(message)

    docs_root = tmp_path / 'docs'
    missing_registry = docs_root / '_meta' / 'registry.toml'
    docs_root.mkdir(parents=True, exist_ok=True)
    monkeypatch.setattr(reporting_module, 'emit_line', _capture)
    monkeypatch.setattr(check_doc_registry, 'repo_root', lambda: tmp_path)
    monkeypatch.setattr(check_doc_registry, 'resolve_docs_root', Path)

    exit_code = check_doc_registry._run(  # noqa: SLF001
        SimpleNamespace(root=str(docs_root), registry=str(missing_registry), paths=[])
    )

    assert exit_code == 2
    assert messages == [
        'REGISTRY validation error: registry not found: {0}.'.format(missing_registry)
    ]


def test_section_headers_emits_error_when_option_is_unsupported(monkeypatch):
    messages = []

    def _capture(message, **kwargs):
        messages.append(message)

    monkeypatch.setattr(reporting_module, 'emit_line', _capture)

    fix, paths, exit_code = check_section_headers._parse_args(['--unknown'])  # noqa: SLF001

    assert exit_code == 2
    assert fix is False
    assert paths == []
    assert messages == ['Section headers error: unsupported option(s): --unknown.']


def test_format_selection_emits_error_when_changed_scope_unavailable(monkeypatch, tmp_path: Path):
    messages = []

    def _capture(message, **kwargs):
        messages.append(message)

    monkeypatch.setattr(reporting_module, 'emit_line', _capture)
    monkeypatch.setattr(check_format_selection, 'repo_root', lambda: tmp_path)
    monkeypatch.setattr(
        check_format_selection, 'git_changed_files', lambda _root, _base, _head: None
    )

    exit_code = check_format_selection.main(['--changed-only'])

    assert exit_code == 2
    assert messages == [
        'Format selection error: failed to resolve changed files for --changed-only scope.'
    ]


def test_semantic_identifier_review_emits_error_when_option_is_unsupported(monkeypatch):
    messages = []

    def _capture(message, **kwargs):
        messages.append(message)

    monkeypatch.setattr(reporting_module, 'emit_line', _capture)

    args, exit_code = check_semantic_identifier_review._parse_args(['--legacy'])  # noqa: SLF001

    assert exit_code == 2
    assert args.paths == []
    assert messages == ['Semantic identifier review error: unsupported option: --legacy.']


def test_guidelines_links_emits_error_when_root_missing(monkeypatch, tmp_path: Path):
    messages = []

    def _capture(message, **kwargs):
        messages.append(message)

    monkeypatch.setattr(reporting_module, 'emit_line', _capture)
    monkeypatch.setattr(check_guidelines_links, 'repo_root', lambda: tmp_path)

    exit_code = check_guidelines_links._run(  # noqa: SLF001
        SimpleNamespace(paths=[], root='docs', include_var=False)
    )

    assert exit_code == 2
    assert messages == [
        'Guidelines link check error: root not found: {0}.'.format((tmp_path / 'docs').resolve())
    ]


def test_markdown_lint_emits_error_when_config_missing(monkeypatch, tmp_path: Path):
    messages = []

    def _capture(message, **kwargs):
        messages.append(message)

    missing = tmp_path / '.config' / 'lint' / 'markdown' / '.markdownlint-cli2.yaml'
    monkeypatch.setattr(reporting_module, 'emit_line', _capture)
    monkeypatch.setattr(check_markdown_lint, 'prepare_cli_args', _passthrough_prepare_cli_args)
    monkeypatch.setattr(check_markdown_lint, 'repo_root', lambda: tmp_path)
    monkeypatch.setattr(check_markdown_lint, '_find_legacy_configs', lambda root: [])
    monkeypatch.setattr(check_markdown_lint, 'normalize_path', lambda path, root: missing)

    exit_code = check_markdown_lint.run(  # type: ignore[misc]
        None,
        config=str(check_markdown_lint.MARKDOWNLINT_CONFIG),
        cache=False,
        cache_path=None,
        config_path=None,
        config_section=None,
        log_json=False,
        paths=[],
    )

    assert exit_code == 2
    assert messages == ['Markdown lint error: config file not found: {0}.'.format(missing)]


def test_markdown_lint_emits_error_when_legacy_configs_exist(monkeypatch, tmp_path: Path):
    messages = []

    def _capture(message, **kwargs):
        messages.append(message)

    legacy = tmp_path / 'legacy' / 'a.yaml'
    legacy.parent.mkdir(parents=True, exist_ok=True)
    legacy.write_text('x: 1\n', encoding='utf-8')

    monkeypatch.setattr(reporting_module, 'emit_line', _capture)
    monkeypatch.setattr(check_markdown_lint, 'prepare_cli_args', _passthrough_prepare_cli_args)
    monkeypatch.setattr(check_markdown_lint, 'repo_root', lambda: tmp_path)
    monkeypatch.setattr(check_markdown_lint, '_find_legacy_configs', lambda root: [legacy])

    exit_code = check_markdown_lint.run(  # type: ignore[misc]
        None,
        config=str(check_markdown_lint.MARKDOWNLINT_CONFIG),
        cache=False,
        cache_path=None,
        config_path=None,
        config_section=None,
        log_json=False,
        paths=[],
    )

    assert exit_code == 2
    assert messages == [
        'Markdown lint error: deprecated markdownlint config paths detected: legacy/a.yaml.'
    ]


def test_markdown_lint_emits_error_when_config_path_is_noncanonical(monkeypatch, tmp_path: Path):
    messages = []

    def _capture(message, **kwargs):
        messages.append(message)

    canonical = tmp_path / check_markdown_lint.MARKDOWNLINT_CONFIG
    canonical.parent.mkdir(parents=True, exist_ok=True)
    canonical.write_text('globs:\n  - "**/*.md"\n', encoding='utf-8')
    custom = tmp_path / 'legacy.yaml'
    custom.write_text('globs:\n  - "**/*.md"\n', encoding='utf-8')

    monkeypatch.setattr(reporting_module, 'emit_line', _capture)
    monkeypatch.setattr(check_markdown_lint, 'prepare_cli_args', _passthrough_prepare_cli_args)
    monkeypatch.setattr(check_markdown_lint, 'repo_root', lambda: tmp_path)
    monkeypatch.setattr(check_markdown_lint, '_find_legacy_configs', lambda root: [])

    exit_code = check_markdown_lint.run(  # type: ignore[misc]
        None,
        config='legacy.yaml',
        cache=False,
        cache_path=None,
        config_path=None,
        config_section=None,
        log_json=False,
        paths=[],
    )

    assert exit_code == 2
    assert messages == [
        'Markdown lint error: non-canonical markdownlint config path: legacy.yaml; '
        'use .config/lint/markdown/.markdownlint-cli2.yaml (stable; do not rename).'
    ]


def test_mermaid_render_emits_error_when_config_missing(monkeypatch, tmp_path: Path):
    messages = []

    def _capture(message, **kwargs):
        messages.append(message)

    missing = tmp_path / 'mermaid.json'
    monkeypatch.setattr(reporting_module, 'emit_line', _capture)

    exit_code = check_mermaid_render._run(  # noqa: SLF001
        SimpleNamespace(
            paths=[],
            strip_default_renderer=False,
            forbid_legacy_neutral_theme=False,
            cache=True,
            jobs=0,
        ),
        tmp_path,
        tmp_path / 'docs',
        missing,
        tmp_path / 'artifacts',
    )

    assert exit_code == 2
    assert messages == ['Mermaid render error: config file not found: mermaid.json.']


def test_section_governance_emits_error_when_dry_run_without_fix(monkeypatch):
    messages = []

    def _capture(message, **kwargs):
        messages.append(message)

    monkeypatch.setattr(reporting_module, 'emit_line', _capture)
    exit_code = check_section_governance._run(  # noqa: SLF001
        check_section_governance.SectionGovernanceOptions(
            check=False,
            fix=False,
            changed_only=False,
            base=None,
            head=None,
            config='dummy.toml',
            exceptions='dummy-exceptions.toml',
            atlas_out=None,
            profile=(),
            warn_only=False,
            dry_run=True,
            init_missing_sections=False,
            trend_baseline=None,
            fail_on_regression=False,
            paths=(),
        )
    )

    assert exit_code == 2
    assert messages == ['Section governance error: --dry-run requires --fix.']


def test_no_cjk_emits_error_when_ssot_root_missing(monkeypatch, tmp_path: Path):
    messages = []

    def _capture(message, **kwargs):
        messages.append(message)

    monkeypatch.setattr(reporting_module, 'emit_line', _capture)
    monkeypatch.setattr(check_no_cjk, 'resolve_docs_root', lambda raw: tmp_path / 'docs')

    exit_code = check_no_cjk._run(SimpleNamespace(paths=[]))  # noqa: SLF001

    assert exit_code == 2
    assert messages == ['CJK check error: docs/ssot dir not found.']


def test_py36_compat_emits_error_when_changed_only_and_paths_conflict(monkeypatch, tmp_path: Path):
    messages = []

    def _capture(message, **kwargs):
        messages.append(message)

    monkeypatch.setattr(reporting_module, 'emit_line', _capture)
    monkeypatch.setattr(check_py36_compat, 'repo_root', lambda: tmp_path)

    exit_code = check_py36_compat._run(  # noqa: SLF001
        SimpleNamespace(
            paths=[tmp_path / 'scripts' / 'x.py'],
            changed_only=True,
            base=None,
            head=None,
        )
    )

    assert exit_code == 2
    assert messages == [
        'Python 3.6 compatibility error: --changed-only cannot be combined with explicit paths.'
    ]


def test_superseded_adr_refs_emits_error_when_index_missing(monkeypatch, tmp_path: Path):
    messages = []

    def _capture(message, **kwargs):
        messages.append(message)

    monkeypatch.setattr(reporting_module, 'emit_line', _capture)
    monkeypatch.setattr(check_superseded_adr_refs, 'repo_root', lambda: tmp_path)
    monkeypatch.setattr(
        check_superseded_adr_refs,
        'resolve_repo_path',
        lambda root, value: root / str(value),
    )

    exit_code = check_superseded_adr_refs._run(  # noqa: SLF001
        SimpleNamespace(root='docs', index='docs/adr/adr-index.md', paths=[])
    )

    assert exit_code == 2
    assert messages == [
        'Superseded ADR references error: missing ADR index at {0}.'.format(
            tmp_path / 'docs' / 'adr' / 'adr-index.md'
        )
    ]


def test_typevar_imports_emits_error_when_types_py_missing(monkeypatch, tmp_path: Path):
    messages = []

    def _capture(message, **kwargs):
        messages.append(message)

    monkeypatch.setattr(reporting_module, 'emit_line', _capture)

    exit_code = check_typevar_imports._run([str(tmp_path)])  # noqa: SLF001

    assert exit_code == 2
    assert messages == ['TypeVar imports error: types.py not found in provided paths.']


def test_version_history_emits_error_when_ssot_root_missing(monkeypatch, tmp_path: Path):
    messages = []

    def _capture(message, **kwargs):
        messages.append(message)

    monkeypatch.setattr(reporting_module, 'emit_line', _capture)
    monkeypatch.setattr(check_version_history, 'resolve_docs_root', lambda raw: tmp_path / 'docs')

    exit_code = check_version_history._run(SimpleNamespace(paths=[]))  # noqa: SLF001

    assert exit_code == 2
    assert messages == ['Version history error: docs/ssot dir not found.']


def test_validate_policy_registry_emits_error_when_loader_import_fails(monkeypatch):
    messages = []

    def _capture(message, **kwargs):
        messages.append(message)

    def _raise_import_error():
        raise ImportError('boom')

    monkeypatch.setattr(reporting_module, 'emit_line', _capture)
    monkeypatch.setattr(validate_policy_registry, '_bootstrap_paths', lambda: None)
    monkeypatch.setattr(
        validate_policy_registry, '_load_policy_registry_loader', _raise_import_error
    )

    exit_code = validate_policy_registry._run(None)  # noqa: SLF001

    assert exit_code == 1
    assert messages == ['Policy registry error: unable to import policy registry loader: boom.']
