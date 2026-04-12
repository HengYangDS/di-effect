"""Tests for scripts.checks.check_cli_config."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

import di_effect_tooling.cli.check_rendering as rendering_module
import di_effect_tooling.cli.check_reporting as reporting_module
import di_effect_tooling.cli.output as output_module
from scripts.checks import check_cli_config as module

# ============================================================================
# Tests
# ============================================================================


def test_defaults_come_from_policy():
    assert module.REQUIRED_TOKENS == module.CLI_CONFIG_REQUIRED_TOKENS
    assert module.ENTRYPOINT_TOKENS == module.CLI_CONFIG_ENTRYPOINT_TOKENS
    assert module.SCRIPT_PATH_TOKEN == module.CLI_CONFIG_SCRIPT_PATH_TOKEN
    assert module.DOC_PATH.as_posix() == module.CLI_CONFIG_DOC_PATH
    assert module.CACHE_ENV == module.CLI_CONFIG_CACHE_ENABLE_ENV
    assert module.CACHE_PATH_ENV == module.CLI_CONFIG_CACHE_PATH_ENV
    assert module.DEFAULT_CACHE_PATH.as_posix() == module.CLI_CONFIG_DEFAULT_CACHE_PATH


def test_missing_tokens_reports_script_path_token():
    text = '\n'.join(module.REQUIRED_TOKENS)
    missing = module._missing_tokens(text)  # noqa: SLF001
    assert 'one of: prepare_cli_args' in missing
    assert module.SCRIPT_PATH_TOKEN in missing


def test_collect_failures_reports_missing_doc(monkeypatch, tmp_path: Path):
    monkeypatch.setattr(module, 'DOC_PATH', Path('docs/missing.md'))
    monkeypatch.setattr(module, 'iter_cli_scripts', lambda _root: [])

    failures = module._collect_failures(tmp_path)  # noqa: SLF001

    assert any('Missing CLI config doc' in issue for issue in failures)


def test_resolve_cache_path_uses_policy_default(tmp_path: Path, monkeypatch):
    monkeypatch.delenv(module.CACHE_PATH_ENV, raising=False)
    cache_path = module._resolve_cache_path(tmp_path)  # noqa: SLF001
    assert cache_path == (tmp_path / module.CLI_CONFIG_DEFAULT_CACHE_PATH).resolve()


def test_run_emits_cache_skip(monkeypatch, tmp_path: Path):
    messages = []
    monkeypatch.delenv(output_module.LOG_JSON_ENV, raising=False)
    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)
    monkeypatch.setattr(reporting_module, 'emit_line', messages.append)
    monkeypatch.setattr(
        module,
        '_resolve_cache_state',
        lambda root: (tmp_path / 'cache.json', {'cli_config': {'fingerprint': 'abc'}}),
    )
    monkeypatch.setattr(module, '_resolve_cache_fingerprint', lambda root, entries: ('abc', True))

    exit_code = module._run()  # noqa: SLF001

    assert exit_code == 0
    assert messages == ['CLI config wiring skipped: cache hit.']


def test_run_emits_failure_report_for_wiring_failures(monkeypatch, tmp_path: Path):
    reports = []

    monkeypatch.delenv(output_module.LOG_JSON_ENV, raising=False)
    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)
    monkeypatch.setattr(module, '_resolve_cache_state', lambda _root: (None, None))
    monkeypatch.setattr(
        module,
        '_collect_failures',
        lambda _root: ['scripts/run/demo.py missing: CONFIG_OPTION, LOG_JSON_OPTION'],
    )  # noqa: SLF001
    monkeypatch.setattr(
        reporting_module,
        'emit_report',
        lambda report, **kwargs: reports.append((report, kwargs)),
    )

    exit_code = module._run()  # noqa: SLF001

    assert exit_code == 1
    assert len(reports) == 1
    report, kwargs = reports[0]
    assert report == rendering_module.render_check_failure_report(
        'CLI config wiring',
        rows=[('Documentation', module.DOC_PATH.as_posix())],
        issues=['scripts/run/demo.py missing: CONFIG_OPTION, LOG_JSON_OPTION'],
        hint=(
            'wire CONFIG_OPTION, CONFIG_SECTION_OPTION, LOG_JSON_OPTION, and '
            'prepare_cli_args(..., script_path=Path(__file__)) in governed CLI scripts'
        ),
    )
    assert kwargs['level'] == 'error'
    assert kwargs['report_type'] == 'check_failure'
    assert kwargs['report_title'] == 'CLI config wiring'
    assert isinstance(kwargs['report_sections'], list)
    assert kwargs['report_sections']


def test_run_emits_success_when_wiring_is_clean(monkeypatch, tmp_path: Path):
    messages = []

    monkeypatch.delenv(output_module.LOG_JSON_ENV, raising=False)
    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)
    monkeypatch.setattr(module, '_resolve_cache_state', lambda _root: (None, None))
    monkeypatch.setattr(module, '_collect_failures', lambda _root: [])  # noqa: SLF001
    monkeypatch.setattr(reporting_module, 'emit_line', messages.append)

    exit_code = module._run()  # noqa: SLF001

    assert exit_code == 0
    assert messages == ['CLI config wiring passed.']
