"""Tests for compat capability authority policy helpers."""

# ============================================================================
# Imports
# ============================================================================

import importlib

import di_effect_tooling.repo.compat_capability_authority_policy as policy_module

# ============================================================================
# Tests
# ============================================================================


def test_defaults_are_loaded():
    by_name = {
        authority.name: authority for authority in policy_module.COMPAT_CAPABILITY_AUTHORITIES
    }

    assert 'compat.attrs' in by_name
    assert 'compat.metadata' in by_name
    assert by_name['core.asyncio.to_thread'].canonical_symbols == ('to_thread',)
    assert policy_module.COMPAT_CAPABILITY_AUTHORITY_FAIL_ON_STALE_ALLOWLIST is True
    assert 'packages' in policy_module.COMPAT_CAPABILITY_AUTHORITY_SCAN_ROOTS
    assert 'tools' in policy_module.COMPAT_CAPABILITY_AUTHORITY_SCAN_ROOTS
    assert (
        'packages/di-effect-core/src/di_effect_core/collections/pmap.py:pmap'
        in policy_module.COMPAT_CAPABILITY_AUTHORITY_ALLOWED_WRAPPER_FUNCTIONS
    )


def test_policy_can_load_external_toml(monkeypatch, tmp_path):
    policy_path = tmp_path / 'compat_capability_authority.toml'
    policy_path.write_text(
        '\n'.join(
            [
                '[scan]',
                'roots = ["alpha"]',
                'suffixes = [".py"]',
                'exclude_paths = ["alpha/generated.py"]',
                '',
                '[rules]',
                'fail_on_stale_allowlist = false',
                '',
                '[[authority]]',
                'name = "compat.sample"',
                'authority_kind = "compat"',
                'canonical_module = "di_effect_compat.sample"',
                'canonical_symbols = ["load"]',
                'owner_paths = ["packages/sample.py"]',
                'allowed_wrapper_functions = ["scripts/demo.py:load"]',
            ]
        )
        + '\n',
        encoding='utf-8',
    )
    monkeypatch.setenv('DI_EFFECT_COMPAT_CAPABILITY_AUTHORITY_POLICY_PATH', str(policy_path))
    module = importlib.reload(policy_module)
    try:
        assert module.COMPAT_CAPABILITY_AUTHORITY_SCAN_ROOTS == ('alpha',)
        assert module.COMPAT_CAPABILITY_AUTHORITY_EXCLUDE_PATHS == ('alpha/generated.py',)
        assert module.COMPAT_CAPABILITY_AUTHORITY_FAIL_ON_STALE_ALLOWLIST is False
        assert module.COMPAT_CAPABILITY_AUTHORITY_ALLOWED_WRAPPER_FUNCTIONS == (
            'scripts/demo.py:load',
        )
        assert len(module.COMPAT_CAPABILITY_AUTHORITIES) == 1
        authority = module.COMPAT_CAPABILITY_AUTHORITIES[0]
        assert authority.name == 'compat.sample'
        assert authority.canonical_symbols == ('load',)
    finally:
        monkeypatch.delenv('DI_EFFECT_COMPAT_CAPABILITY_AUTHORITY_POLICY_PATH', raising=False)
        importlib.reload(module)
