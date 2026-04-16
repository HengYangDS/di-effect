"""Tests for tail skip/no-op output governance in check scripts."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from types import SimpleNamespace

import di_effect_tooling.cli.check_rendering as rendering_module
import di_effect_tooling.cli.check_reporting as reporting_module
from scripts.checks import check_adr_metadata
from scripts.checks import check_cli_completions
from scripts.checks import check_doc_freshness
from scripts.checks import check_doc_modules
from scripts.checks import check_doc_native_markdown
from scripts.checks import check_no_cjk
from scripts.checks import check_noncanonical_artifact_paths
from scripts.checks import check_ssot_metadata
from scripts.checks import check_superseded_adr_refs
from scripts.checks import check_var_layout
from scripts.checks import check_version_history
from tests._toml import write_toml_text_file

# ============================================================================
# Tests
# ============================================================================


def _passthrough_prepare_cli_args(_ctx, **kwargs):
    return SimpleNamespace(**kwargs)


def test_adr_metadata_emits_skip_when_no_adr_files(monkeypatch, tmp_path: Path):
    messages = []
    monkeypatch.setattr(check_adr_metadata, 'repo_root', lambda: tmp_path)
    monkeypatch.setattr(check_adr_metadata, '_collect_adr_files', lambda root, adr_root, paths: [])
    monkeypatch.setattr(reporting_module, 'emit_line', messages.append)

    exit_code = check_adr_metadata._run(SimpleNamespace(paths=[]))  # noqa: SLF001

    assert exit_code == 0
    assert messages == ['ADR metadata skipped: no ADR files to check.']


def test_cli_completions_emits_cache_skip(monkeypatch, tmp_path: Path):
    messages = []
    monkeypatch.setattr(check_cli_completions, 'repo_root', lambda: tmp_path)
    monkeypatch.setattr(check_cli_completions, '_resolve_cache_enabled', lambda value: True)
    monkeypatch.setattr(
        check_cli_completions,
        '_resolve_cache_path',
        lambda root, value: tmp_path / 'cache.json',
    )
    monkeypatch.setattr(
        check_cli_completions,
        '_load_cache',
        lambda path: {check_cli_completions._cache_key(): {'fingerprint': 'abc'}},  # noqa: SLF001
    )
    monkeypatch.setattr(check_cli_completions, '_compute_fingerprint', lambda root, paths: 'abc')
    monkeypatch.setattr(reporting_module, 'emit_line', messages.append)

    exit_code = check_cli_completions._run(  # noqa: SLF001
        SimpleNamespace(
            output_dir='var/completions',
            shells=None,
            paths=[],
            cache=True,
            cache_path=None,
        )
    )

    assert exit_code == 0
    assert messages == ['CLI completions skipped: cache hit.']


def test_cli_completions_delegates_to_run_generation(monkeypatch, tmp_path: Path):
    observed = {}
    monkeypatch.setattr(check_cli_completions, 'repo_root', lambda: tmp_path)
    monkeypatch.setattr(check_cli_completions, '_has_outputs', lambda path: True)
    monkeypatch.setattr(check_cli_completions, 'get_env_bool', lambda name, default=False: default)
    monkeypatch.setattr(check_cli_completions, '_resolve_cache_enabled', lambda value: False)

    def _fake_run_generation(*, output_dir, shells, check, paths, jobs=None):
        observed['output_dir'] = output_dir
        observed['shells'] = shells
        observed['check'] = check
        observed['paths'] = paths
        observed['jobs'] = jobs
        return 0

    monkeypatch.setattr(
        check_cli_completions.generate_completions_module,
        '_run_generation',
        _fake_run_generation,
    )

    exit_code = check_cli_completions._run(  # noqa: SLF001
        SimpleNamespace(
            output_dir='var/completions',
            shells=['powershell'],
            paths=[Path('scripts/checks/demo.py')],
            cache=False,
            cache_path=None,
        )
    )

    assert exit_code == 0
    assert observed == {
        'output_dir': 'var/completions',
        'shells': ['powershell'],
        'check': True,
        'paths': [Path('scripts/checks/demo.py')],
        'jobs': None,
    }


def test_cli_completions_regenerates_in_ci_even_when_outputs_exist(monkeypatch, tmp_path: Path):
    observed = {}
    monkeypatch.setattr(check_cli_completions, 'repo_root', lambda: tmp_path)
    monkeypatch.setattr(check_cli_completions, '_has_outputs', lambda path: True)
    monkeypatch.setattr(check_cli_completions, 'get_env_bool', lambda name, default=False: True)
    monkeypatch.setattr(check_cli_completions, '_resolve_cache_enabled', lambda value: False)

    def _fake_run_generation(*, output_dir, shells, check, paths, jobs=None):
        observed['output_dir'] = output_dir
        observed['shells'] = shells
        observed['check'] = check
        observed['paths'] = paths
        observed['jobs'] = jobs
        return 0

    monkeypatch.setattr(
        check_cli_completions.generate_completions_module,
        '_run_generation',
        _fake_run_generation,
    )

    exit_code = check_cli_completions._run(  # noqa: SLF001
        SimpleNamespace(
            output_dir='var/completions',
            shells=['bash'],
            paths=[Path('scripts/checks/demo.py')],
            cache=False,
            cache_path=None,
        )
    )

    assert exit_code == 0
    assert observed == {
        'output_dir': 'var/completions',
        'shells': ['bash'],
        'check': False,
        'paths': [Path('scripts/checks/demo.py')],
        'jobs': None,
    }


def test_doc_modules_emits_skip_when_no_markdown_files(monkeypatch, tmp_path: Path):
    messages = []
    monkeypatch.setattr(
        check_doc_modules,
        'prepare_cli_args',
        lambda _ctx, **kwargs: SimpleNamespace(paths=kwargs['paths']),
    )
    monkeypatch.setattr(check_doc_modules, 'repo_root', lambda: tmp_path)
    monkeypatch.setattr(check_doc_modules, 'resolve_doc_paths', lambda *args, **kwargs: [])
    monkeypatch.setattr(reporting_module, 'emit_line', messages.append)

    exit_code = check_doc_modules.run(
        None,
        paths=['docs'],
        config_path=None,
        config_section=None,
        log_json=False,
    )

    assert exit_code == 0
    assert messages == ['Doc module commands skipped: no markdown files to check.']


def test_doc_native_markdown_emits_skip_when_no_markdown_files(monkeypatch, tmp_path: Path):
    messages = []
    monkeypatch.setattr(
        check_doc_native_markdown,
        'prepare_cli_args',
        lambda _ctx, **kwargs: SimpleNamespace(paths=kwargs['paths']),
    )
    monkeypatch.setattr(check_doc_native_markdown, 'repo_root', lambda: tmp_path)
    monkeypatch.setattr(check_doc_native_markdown, 'resolve_doc_paths', lambda *args, **kwargs: [])
    monkeypatch.setattr(reporting_module, 'emit_line', messages.append)

    exit_code = check_doc_native_markdown.run(
        None,
        paths=[Path('docs')],
        config_path=None,
        config_section=None,
        log_json=False,
    )

    assert exit_code == 0
    assert messages == ['Native Markdown syntax skipped: no markdown files to check.']


def test_noncanonical_artifact_paths_emits_cache_skip(monkeypatch, tmp_path: Path):
    messages = []
    (tmp_path / 'docs').mkdir()
    monkeypatch.setattr(check_noncanonical_artifact_paths, 'repo_root', lambda: tmp_path)
    monkeypatch.setattr(check_noncanonical_artifact_paths, '_resolve_cache_enabled', lambda: True)
    monkeypatch.setattr(
        check_noncanonical_artifact_paths,
        '_resolve_cache_path',
        lambda root: tmp_path / 'cache.json',
    )
    monkeypatch.setattr(
        check_noncanonical_artifact_paths,
        '_load_cache',
        lambda path: {
            check_noncanonical_artifact_paths._cache_key(): {'fingerprint': 'abc'}  # noqa: SLF001
        },
    )
    monkeypatch.setattr(
        check_noncanonical_artifact_paths,
        '_compute_fingerprint',
        lambda root, docs_root: 'abc',
    )
    monkeypatch.setattr(reporting_module, 'emit_line', messages.append)

    exit_code = check_noncanonical_artifact_paths.main()

    assert exit_code == 0
    assert messages == ['Non-canonical artifact paths skipped: cache hit.']


def test_noncanonical_artifact_paths_emits_skip_when_docs_dir_missing(monkeypatch, tmp_path: Path):
    messages = []
    monkeypatch.setattr(check_noncanonical_artifact_paths, 'repo_root', lambda: tmp_path)
    monkeypatch.setattr(reporting_module, 'emit_line', messages.append)

    exit_code = check_noncanonical_artifact_paths.main()

    assert exit_code == 0
    assert messages == ['Non-canonical artifact paths skipped: docs/ directory not found.']


def test_doc_freshness_emits_skip_when_no_doc_classes_configured(monkeypatch, tmp_path: Path):
    messages = []
    config_path = tmp_path / 'policy.toml'
    write_toml_text_file(config_path, '')
    monkeypatch.setattr(check_doc_freshness, 'prepare_cli_args', _passthrough_prepare_cli_args)
    monkeypatch.setattr(check_doc_freshness, 'repo_root', lambda: tmp_path)
    monkeypatch.setattr(check_doc_freshness, 'normalize_path', lambda path, root: config_path)
    monkeypatch.setattr(check_doc_freshness, '_load_policy', lambda path: {})
    monkeypatch.setattr(check_doc_freshness, '_load_doc_classes', lambda policy: [])
    monkeypatch.setattr(reporting_module, 'emit_line', messages.append)

    exit_code = check_doc_freshness.run(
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

    assert exit_code == 0
    assert messages == ['Document freshness skipped: no doc classes configured.']


def test_doc_freshness_emits_skip_when_no_documents_selected(monkeypatch, tmp_path: Path):
    messages = []
    config_path = tmp_path / 'policy.toml'
    write_toml_text_file(config_path, '')
    monkeypatch.setattr(check_doc_freshness, 'prepare_cli_args', _passthrough_prepare_cli_args)
    monkeypatch.setattr(check_doc_freshness, 'repo_root', lambda: tmp_path)
    monkeypatch.setattr(check_doc_freshness, 'normalize_path', lambda path, root: config_path)
    monkeypatch.setattr(check_doc_freshness, '_load_policy', lambda path: {})
    monkeypatch.setattr(check_doc_freshness, '_load_doc_classes', lambda policy: ['guide'])
    monkeypatch.setattr(
        check_doc_freshness,
        '_resolve_docs_to_check',
        lambda **kwargs: [],
    )
    monkeypatch.setattr(reporting_module, 'emit_line', messages.append)

    exit_code = check_doc_freshness.run(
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

    assert exit_code == 0
    assert messages == ['Document freshness skipped: no documents selected for freshness check.']


def test_no_cjk_emits_skip_when_no_ssot_markdown_files(monkeypatch, tmp_path: Path):
    messages = []
    docs_root = tmp_path / 'docs'
    docs_root.mkdir()
    monkeypatch.setattr(check_no_cjk, 'resolve_docs_root', lambda raw: docs_root)
    monkeypatch.setattr(check_no_cjk, 'repo_root', lambda: tmp_path)
    monkeypatch.setattr(check_no_cjk, 'resolve_doc_paths', lambda *args, **kwargs: [])
    monkeypatch.setattr(reporting_module, 'emit_line', messages.append)

    exit_code = check_no_cjk._run(SimpleNamespace(paths=[]))  # noqa: SLF001

    assert exit_code == 0
    assert messages == ['CJK check skipped: no SSOT markdown files to check.']


def test_ssot_metadata_emits_skip_when_no_ssot_markdown_files(monkeypatch, tmp_path: Path):
    messages = []
    monkeypatch.setattr(check_ssot_metadata, 'repo_root', lambda: tmp_path)
    monkeypatch.setattr(check_ssot_metadata, 'resolve_doc_paths', lambda *args, **kwargs: [])
    monkeypatch.setattr(reporting_module, 'emit_line', messages.append)

    exit_code = check_ssot_metadata._run(SimpleNamespace(paths=[]))  # noqa: SLF001

    assert exit_code == 0
    assert messages == ['SSOT metadata skipped: no SSOT markdown files to check.']


def test_superseded_adr_refs_emits_skip_when_index_has_no_superseded_entries(
    monkeypatch, tmp_path: Path
):
    messages = []
    monkeypatch.setattr(check_superseded_adr_refs, 'repo_root', lambda: tmp_path)
    monkeypatch.setattr(
        check_superseded_adr_refs,
        'resolve_repo_path',
        lambda root, value: tmp_path / str(value),
    )
    monkeypatch.setattr(check_superseded_adr_refs, '_load_superseded_ids', lambda index_path: [])
    monkeypatch.setattr(reporting_module, 'emit_line', messages.append)

    exit_code = check_superseded_adr_refs._run(  # noqa: SLF001
        SimpleNamespace(root='docs', index='docs/adr/adr-index.md', paths=[])
    )

    assert exit_code == 0
    assert messages == ['Superseded ADR references skipped: no superseded ADRs found in index.']


def test_version_history_emits_skip_when_no_ssot_markdown_files(monkeypatch, tmp_path: Path):
    messages = []
    docs_root = tmp_path / 'docs'
    docs_root.mkdir()
    monkeypatch.setattr(check_version_history, 'resolve_docs_root', lambda raw: docs_root)
    monkeypatch.setattr(check_version_history, 'repo_root', lambda: tmp_path)
    monkeypatch.setattr(check_version_history, 'resolve_doc_paths', lambda *args, **kwargs: [])
    monkeypatch.setattr(reporting_module, 'emit_line', messages.append)

    exit_code = check_version_history._run(SimpleNamespace(paths=[]))  # noqa: SLF001

    assert exit_code == 0
    assert messages == ['Version history skipped: no SSOT markdown files to check.']


def test_var_layout_emits_skip_when_var_dir_missing(monkeypatch, tmp_path: Path):
    messages = []
    monkeypatch.setattr(check_var_layout, 'repo_root', lambda: tmp_path)
    monkeypatch.setattr(reporting_module, 'emit_line', messages.append)

    exit_code = check_var_layout.main()

    assert exit_code == 0
    assert messages == ['Var layout skipped: var/ directory not found.']


def test_reporting_public_skip_aliases_match_internal_behavior(monkeypatch):
    messages = []
    monkeypatch.setattr(reporting_module, 'emit_line', messages.append)

    rendered = rendering_module.render_check_skip('Doc import examples', reason='cache hit')
    reporting_module.emit_check_skip('Doc import examples', reason='cache hit')

    assert rendered == 'Doc import examples skipped: cache hit.'
    assert messages == ['Doc import examples skipped: cache hit.']
