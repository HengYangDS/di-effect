"""Tests for script literals policy helpers."""

# ============================================================================
# Imports
# ============================================================================

import importlib

import di_effect_tooling.repo.script_literals_policy as script_literals_policy

# ============================================================================
# Tests
# ============================================================================


def test_defaults_are_loaded():
    assert '.py' in script_literals_policy.SCRIPT_LITERALS_SCAN_SUFFIXES
    assert (
        'resources/registry/resources.json' in script_literals_policy.SCRIPT_LITERALS_ALLOWED_PATHS
    )
    assert script_literals_policy.SCRIPT_LITERALS_KEY_PATTERNS


def test_policy_can_load_external_toml(monkeypatch, tmp_path):
    policy_path = tmp_path / 'script_literals.toml'
    policy_path.write_text(
        '\n'.join(
            [
                '[scan]',
                'suffixes = [".cfg"]',
                'allowed_paths = ["./a/b.txt"]',
                '',
                '[[patterns.key]]',
                'label = "k"',
                'regex = "abc"',
                '',
                '[[patterns.path]]',
                'label = "p"',
                'regex = "def"',
            ]
        )
        + '\n',
        encoding='utf-8',
    )
    monkeypatch.setenv('DI_EFFECT_SCRIPT_LITERALS_POLICY_PATH', str(policy_path))
    module = importlib.reload(script_literals_policy)
    try:
        assert module.SCRIPT_LITERALS_SCAN_SUFFIXES == ('.cfg',)
        assert module.SCRIPT_LITERALS_ALLOWED_PATHS == ('a/b.txt',)
        assert [item[0] for item in module.SCRIPT_LITERALS_KEY_PATTERNS] == ['k']
        assert [item[0] for item in module.SCRIPT_LITERALS_PATH_PATTERNS] == ['p']
    finally:
        monkeypatch.delenv('DI_EFFECT_SCRIPT_LITERALS_POLICY_PATH', raising=False)
        importlib.reload(module)
