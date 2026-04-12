"""Tests for run_policy defaults and mode toggles."""

# ============================================================================
# Imports
# ============================================================================

import importlib

from scripts.run import run_policy
from tests._toml import write_toml_mapping_text_file

# ============================================================================
# Tests
# ============================================================================


def test_resolve_active_scope_legacy_terms_enabled_defaults_true_for_scheduled(monkeypatch):
    captured = {}

    def _fake_get_env_bool(name, default=False):  # noqa: ANN001
        captured['name'] = name
        captured['default'] = default
        return bool(default)

    monkeypatch.setattr(run_policy, 'get_env_bool', _fake_get_env_bool)
    assert run_policy._resolve_active_scope_legacy_terms_enabled('scheduled') is True  # noqa: SLF001
    assert captured['name'] == run_policy.policy_constants.POLICY_ACTIVE_SCOPE_LEGACY_TERMS_ENV  # noqa: SLF001
    assert captured['default'] is True


def test_resolve_active_scope_legacy_terms_enabled_defaults_false_for_local(monkeypatch):
    captured = {}

    def _fake_get_env_bool(name, default=False):  # noqa: ANN001
        captured['name'] = name
        captured['default'] = default
        return bool(default)

    monkeypatch.setattr(run_policy, 'get_env_bool', _fake_get_env_bool)
    assert run_policy._resolve_active_scope_legacy_terms_enabled('local') is False  # noqa: SLF001
    assert captured['name'] == run_policy.policy_constants.POLICY_ACTIVE_SCOPE_LEGACY_TERMS_ENV  # noqa: SLF001
    assert captured['default'] is False


def test_resolve_non_semantic_naming_enabled_defaults_true(monkeypatch):
    captured = {}

    def _fake_get_env_bool(name, default=False):  # noqa: ANN001
        captured['name'] = name
        captured['default'] = default
        return bool(default)

    monkeypatch.setattr(run_policy, 'get_env_bool', _fake_get_env_bool)
    assert run_policy._resolve_non_semantic_naming_enabled('local') is True  # noqa: SLF001
    assert captured['name'] == run_policy.policy_constants.POLICY_NON_SEMANTIC_NAMING_ENV  # noqa: SLF001
    assert captured['default'] is True


def test_module_defaults_can_load_profile_override(monkeypatch, tmp_path):
    profile_path = tmp_path / 'run_policy.toml'
    write_toml_mapping_text_file(
        profile_path,
        '\n'.join(
            [
                '[defaults]',
                'verbose_output = true',
                'evidence_dir = "var/evidence/policy"',
                'evidence_tag = "policy"',
                'list_gates = true',
                'list_json = true',
                'list_verbose = true',
                'policy_mode = "scheduled"',
                'fast = true',
                'changed_only = true',
                'base = "origin/main"',
                'head = "HEAD"',
                'docs_changed_only = "true"',
                'mypy_changed_only = "false"',
                'cli_changed_only = "true"',
                'mermaid_jobs = "4"',
                'mermaid_cache = "false"',
                'mermaid_config = ".config/lint/mermaid.json"',
            ]
        )
        + '\n',
    )
    monkeypatch.setenv('DI_EFFECT_RUN_POLICY_PROFILE_PATH', str(profile_path))
    reloaded = importlib.reload(run_policy)
    try:
        assert reloaded._DEFAULTS.verbose_output is True  # noqa: SLF001
        assert reloaded._DEFAULTS.evidence_dir == 'var/evidence/policy'  # noqa: SLF001
        assert reloaded._DEFAULTS.evidence_tag == 'policy'  # noqa: SLF001
        assert reloaded._DEFAULTS.list_gates is True  # noqa: SLF001
        assert reloaded._DEFAULTS.list_json is True  # noqa: SLF001
        assert reloaded._DEFAULTS.list_verbose is True  # noqa: SLF001
        assert reloaded._DEFAULTS.policy_mode == 'scheduled'  # noqa: SLF001
        assert reloaded._DEFAULTS.fast is True  # noqa: SLF001
        assert reloaded._DEFAULTS.changed_only is True  # noqa: SLF001
        assert reloaded._DEFAULTS.base == 'origin/main'  # noqa: SLF001
        assert reloaded._DEFAULTS.head == 'HEAD'  # noqa: SLF001
        assert reloaded._DEFAULTS.docs_changed_only is True  # noqa: SLF001
        assert reloaded._DEFAULTS.mypy_changed_only is False  # noqa: SLF001
        assert reloaded._DEFAULTS.cli_changed_only is True  # noqa: SLF001
        assert reloaded._DEFAULTS.mermaid_jobs == 4  # noqa: SLF001
        assert reloaded._DEFAULTS.mermaid_cache is False  # noqa: SLF001
        assert reloaded._DEFAULTS.mermaid_config == '.config/lint/mermaid.json'  # noqa: SLF001
    finally:
        monkeypatch.delenv('DI_EFFECT_RUN_POLICY_PROFILE_PATH', raising=False)
        importlib.reload(reloaded)
