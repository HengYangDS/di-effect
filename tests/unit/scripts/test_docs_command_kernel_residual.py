"""Tests for docs command-kernel wrappers."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from types import SimpleNamespace

import pytest

from scripts.docs import check_doc_impact
from scripts.docs import generate_deprecated_proposals
from scripts.docs import generate_docos_artifacts
from scripts.docs import generate_health_report
from scripts.docs import generate_ssot_views
from scripts.docs import generate_stale_report
from scripts.docs import generate_toctree
from scripts.docs import new_doc

# ============================================================================
# Test Data
# ============================================================================

DOC_CASES = (
    (
        check_doc_impact,
        {'changes_dir': 'openspec/changes'},
        {'changes_dir': 'openspec/changes'},
    ),
    (
        generate_deprecated_proposals,
        {
            'catalog': 'docs/_meta/catalog.json',
            'output': 'var/reports/deprecated.md',
            'threshold': 180,
        },
        {
            'catalog': 'docs/_meta/catalog.json',
            'output': 'var/reports/deprecated.md',
            'threshold': 180,
        },
    ),
    (
        generate_health_report,
        {
            'catalog': 'docs/_meta/catalog.json',
            'manifest': 'docs/_meta/agent_manifest.json',
            'output': 'var/reports/health.md',
        },
        {
            'catalog': 'docs/_meta/catalog.json',
            'manifest': 'docs/_meta/agent_manifest.json',
            'output': 'var/reports/health.md',
        },
    ),
    (
        generate_ssot_views,
        {
            'paths': [Path('docs/guides/reference/README.md')],
            'ssot_root': 'docs',
            'taxonomy': 'docs/_meta/taxonomy.toml',
            'registry': 'docs/_meta/registry.toml',
            'registry_md': 'docs/operations/registry-guide.md',
            'redirects': 'docs/_meta/redirects.toml',
            'source': 'filesystem',
            'prune': True,
            'check': True,
        },
        {
            'paths': [Path('docs/guides/reference/README.md')],
            'ssot_root': 'docs',
            'taxonomy': 'docs/_meta/taxonomy.toml',
            'registry': 'docs/_meta/registry.toml',
            'registry_md': 'docs/operations/registry-guide.md',
            'redirects': 'docs/_meta/redirects.toml',
            'source': 'filesystem',
            'prune': True,
            'check': True,
        },
    ),
    (
        generate_stale_report,
        {
            'catalog': 'docs/_meta/catalog.json',
            'ownership': 'docs/_meta/ownership.toml',
            'output': 'var/reports/stale.md',
        },
        {
            'catalog': 'docs/_meta/catalog.json',
            'ownership': 'docs/_meta/ownership.toml',
            'output': 'var/reports/stale.md',
        },
    ),
    (
        generate_toctree,
        {
            'catalog': 'docs/_meta/catalog.json',
            'output': 'docs/_generated/all_docs.rst',
        },
        {
            'catalog': 'docs/_meta/catalog.json',
            'output': 'docs/_generated/all_docs.rst',
        },
    ),
    (
        new_doc,
        {
            'title': 'Kernel Convergence',
            'domain': 'GUIDE',
            'doc_type': 'guide',
            'owner': 'repoos',
            'status': 'Draft',
            'rel_path': 'guides/reference/kernel-convergence.md',
            'ssot_root': 'docs',
            'taxonomy': 'docs/_meta/taxonomy.toml',
            'registry': 'docs/_meta/registry.toml',
            'dry_run': True,
            'force': True,
        },
        {
            'title': 'Kernel Convergence',
            'domain': 'GUIDE',
            'doc_type': 'guide',
            'owner': 'repoos',
            'status': 'Draft',
            'rel_path': 'guides/reference/kernel-convergence.md',
            'ssot_root': 'docs',
            'taxonomy': 'docs/_meta/taxonomy.toml',
            'registry': 'docs/_meta/registry.toml',
            'dry_run': True,
            'force': True,
        },
    ),
)


def _retired_entrypoint_token() -> str:
    return ''.join(('apply_', 'cli_', 'options('))


# ============================================================================
# Tests
# ============================================================================


@pytest.mark.parametrize(('module', 'run_kwargs', 'expected_fields'), DOC_CASES)
def test_docs_run_prepares_cli_args_before_dispatch_residual(
    monkeypatch,
    module,
    run_kwargs: dict,
    expected_fields: dict,
) -> None:
    calls = {}
    ctx = SimpleNamespace()

    def _fake_prepare_cli_args(ctx_value, **kwargs):
        calls['ctx'] = ctx_value
        calls['prepare_kwargs'] = dict(kwargs)
        return SimpleNamespace(**kwargs)

    def _fake_run(args):
        calls['run_args'] = args
        return 23

    monkeypatch.setattr(module, 'prepare_cli_args', _fake_prepare_cli_args)
    monkeypatch.setattr(module, '_run', _fake_run)

    code = module.run(
        ctx=ctx,
        config_path='tooling.toml',
        config_section='scripts.docs',
        log_json=True,
        **run_kwargs,
    )

    assert code == 23
    assert calls['ctx'] is ctx
    assert calls['prepare_kwargs']['script_path'] == Path(module.__file__)
    assert calls['prepare_kwargs']['config_path'] == 'tooling.toml'
    assert calls['prepare_kwargs']['config_section'] == 'scripts.docs'
    assert calls['prepare_kwargs']['log_json'] is True
    for field, value in expected_fields.items():
        assert calls['prepare_kwargs'][field] == value
        assert getattr(calls['run_args'], field) == value


def test_generate_docos_artifacts_prepares_cli_args_before_dispatch_residual(monkeypatch) -> None:
    calls = {}
    ctx = SimpleNamespace()

    def _fake_prepare_cli_args(ctx_value, **kwargs):
        calls['ctx'] = ctx_value
        calls['prepare_kwargs'] = dict(kwargs)
        return SimpleNamespace(**kwargs)

    def _fake_run(args):
        calls['run_args'] = args
        return 0

    monkeypatch.setattr(generate_docos_artifacts, 'prepare_cli_args', _fake_prepare_cli_args)
    monkeypatch.setattr(generate_docos_artifacts, '_run', _fake_run)

    code = generate_docos_artifacts.generate(
        ctx=ctx,
        root=Path('workspace'),
        check=True,
        config_path='tooling.toml',
        config_section='scripts.docs.generate_docos_artifacts',
        log_json=True,
    )

    assert code == 0
    assert calls['ctx'] is ctx
    assert calls['prepare_kwargs']['script_path'] == Path(generate_docos_artifacts.__file__)
    assert calls['run_args'] == SimpleNamespace(root=Path('workspace'), check=True)


@pytest.mark.parametrize(
    'module',
    [
        check_doc_impact,
        generate_deprecated_proposals,
        generate_docos_artifacts,
        generate_health_report,
        generate_ssot_views,
        generate_stale_report,
        generate_toctree,
        new_doc,
    ],
)
def test_docs_main_delegates_to_run_app_residual(monkeypatch, module) -> None:
    monkeypatch.setattr(module, 'run_app', lambda *_args, **_kwargs: 9)

    assert module.main() == 9


def test_scripts_docs_do_not_use_retired_entrypoint_residual() -> None:
    root = Path(__file__).resolve().parents[3]
    offenders = []
    token = _retired_entrypoint_token()

    for path in sorted((root / 'scripts' / 'docs').rglob('*.py')):
        if token in path.read_text(encoding='utf-8'):
            offenders.append(path.relative_to(root).as_posix())

    assert offenders == []
