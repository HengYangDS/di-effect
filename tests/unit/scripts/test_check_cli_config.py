"""Tests for scripts.checks.check_cli_config."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

import di_effect_tooling.cli.check_reporting as reporting_module
import di_effect_tooling.cli.output as output_module
from scripts.checks import check_cli_config as module

# ============================================================================
# Tests
# ============================================================================


def test_defaults_come_from_policy():
    assert module.REQUIRED_TOKENS == module.CLI_CONFIG_REQUIRED_TOKENS
    assert module.SCRIPT_PATH_TOKEN == module.CLI_CONFIG_SCRIPT_PATH_TOKEN
    assert module.DOC_PATH.as_posix() == module.CLI_CONFIG_DOC_PATH
    assert module.CACHE_ENV == module.CLI_CONFIG_CACHE_ENABLE_ENV
    assert module.CACHE_PATH_ENV == module.CLI_CONFIG_CACHE_PATH_ENV
    assert module.DEFAULT_CACHE_PATH.as_posix() == module.CLI_CONFIG_DEFAULT_CACHE_PATH


def test_missing_tokens_reports_script_path_token():
    text = '\n'.join(module.REQUIRED_TOKENS)
    missing = module._missing_tokens(text)  # noqa: SLF001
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
