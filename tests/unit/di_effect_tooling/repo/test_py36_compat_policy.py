"""Tests for Python 3.6 compatibility policy helpers."""

# ============================================================================
# Imports
# ============================================================================

import importlib
import re
from pathlib import Path

import pytest

import di_effect_tooling.repo.policy.model.constants as policy_constants
import di_effect_tooling.repo.python_portability.py36 as py36_compat_policy
from tests._toml import write_toml_mapping_text_file

# ============================================================================
# Tests
# ============================================================================


def test_defaults_are_loaded() -> None:
    assert '.githooks' in py36_compat_policy.PY36_COMPAT_EXTRA_ROOTS
    assert 'conftest.py' in py36_compat_policy.PY36_COMPAT_EXTRA_ROOTS
    assert 'examples' in py36_compat_policy.PY36_COMPAT_EXTRA_ROOTS
    assert 'repo_path_bootstrap.py' in py36_compat_policy.PY36_COMPAT_EXTRA_ROOTS
    assert 'sitecustomize.py' in py36_compat_policy.PY36_COMPAT_EXTRA_ROOTS
    assert 'tools' in py36_compat_policy.PY36_COMPAT_EXTRA_ROOTS
    assert py36_compat_policy.PY36_COMPAT_DEFAULT_BASE == ''
    assert (
        py36_compat_policy.PY36_COMPAT_TYPING_BACKPORT_POLICY.canonical_module
        == 'typing_extensions'
    )
    assert (
        py36_compat_policy.PY36_COMPAT_TYPING_BACKPORT_POLICY.required_dependency
        == 'typing-extensions'
    )
    assert (
        'Protocol'
        in py36_compat_policy.PY36_COMPAT_TYPING_BACKPORT_POLICY.disallowed_stdlib_symbols
    )
    assert (
        'subprocess.run:capture_output',
        'subprocess.run(capture_output=...) is unavailable on Python 3.6',
    ) in py36_compat_policy.PY36_COMPAT_DISALLOWED_FUNCTION_KEYWORD_CALLS
    assert (
        'shlex.join',
        'shlex.join() requires Python 3.8+',
    ) in py36_compat_policy.PY36_COMPAT_DISALLOWED_FUNCTION_CALLS
    assert (
        'asyncio.get_running_loop',
        'asyncio.get_running_loop() requires Python 3.7+; use the repo asyncio loop helper',
    ) in py36_compat_policy.PY36_COMPAT_DISALLOWED_FUNCTION_CALLS
    assert (
        'asyncio.run',
        'asyncio.run() requires Python 3.7+; use an explicit event loop fallback',
    ) in py36_compat_policy.PY36_COMPAT_DISALLOWED_FUNCTION_CALLS
    assert (
        'asyncio.get_running_loop',
        ('packages/di-effect-core/src/di_effect_core/concurrency/asyncio.py',),
    ) in py36_compat_policy.PY36_COMPAT_ALLOWED_FUNCTION_CALL_PATHS
    assert (
        'di_effect_compat.runtime.map_backend.MapBackend'
        in py36_compat_policy.PY36_COMPAT_DISALLOWED_ANNOTATION_GENERICS
    )
    assert 're.Match' in py36_compat_policy.PY36_COMPAT_DISALLOWED_ANNOTATION_TARGETS
    assert 're.Pattern' in py36_compat_policy.PY36_COMPAT_DISALLOWED_ANNOTATION_TARGETS
    assert (
        'di_effect_core.collections.pset.PSet'
        in py36_compat_policy.PY36_COMPAT_DISALLOWED_ANNOTATION_GENERICS
    )
    assert (
        'fromisoformat',
        'date/datetime.fromisoformat() requires Python 3.7+',
    ) in py36_compat_policy.PY36_COMPAT_DISALLOWED_METHOD_CALLS
    assert (
        'is_relative_to',
        'Path.is_relative_to() requires Python 3.9+',
    ) in py36_compat_policy.PY36_COMPAT_DISALLOWED_METHOD_CALLS
    assert (
        'unlink:missing_ok',
        'Path.unlink(missing_ok=...) is unavailable on Python 3.6',
    ) in py36_compat_policy.PY36_COMPAT_DISALLOWED_METHOD_KEYWORD_CALLS
    assert '**/__pycache__/**' in py36_compat_policy.PY36_COMPAT_EXCLUDE_GLOBS


def test_policy_model_constants_are_concrete_module_bindings_for_py36_imports() -> None:
    assert 'CLI_TOOLING_PATHS' in vars(policy_constants)
    assert 'FAST_POLICY_MODES' in vars(policy_constants)
    assert 'POLICY_MODE_ENV' in vars(policy_constants)
    assert {
        'packages/di-effect-tooling/src/di_effect_tooling/cli/metadata/inventory'
    } == policy_constants.CLI_TOOLING_PATHS


def test_policy_can_load_external_toml(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    policy_path = tmp_path / 'py36_compat.toml'
    write_toml_mapping_text_file(
        policy_path,
        '\n'.join(
            [
                '[scan]',
                'extra_roots = ["examples", "tools"]',
                'exclude_globs = ["docs/**", "var/**"]',
                '',
                '[diff]',
                'default_base = "origin/develop"',
                '',
                '[typing_backports]',
                'canonical_module = "typing_extensions"',
                'required_dependency = "typing-extensions"',
                'disallowed_stdlib_symbols = ["Protocol", "Final"]',
                '',
                '[runtime.disallowed_method_calls]',
                'fromisoformat = "date/datetime.fromisoformat() requires Python 3.7+"',
                'is_relative_to = "Path.is_relative_to() requires Python 3.9+"',
                '',
                '[runtime.disallowed_method_keyword_calls]',
                '"unlink:missing_ok" = "Path.unlink(missing_ok=...) is unavailable on Python 3.6"',
                '',
                '[runtime.disallowed_function_keyword_calls]',
                '"subprocess.run:text" = "subprocess.run(text=...) is unavailable on Python 3.6"',
                '',
                '[runtime.disallowed_function_calls]',
                '"shlex.join" = "shlex.join() requires Python 3.8+"',
            ]
        )
        + '\n',
    )
    monkeypatch.setenv('DI_EFFECT_PY36_COMPAT_POLICY_PATH', str(policy_path))
    module = importlib.reload(py36_compat_policy)
    try:
        assert module.PY36_COMPAT_EXTRA_ROOTS == ('examples', 'tools')
        assert module.PY36_COMPAT_EXCLUDE_GLOBS == ('docs/**', 'var/**')
        assert module.PY36_COMPAT_DEFAULT_BASE == 'origin/develop'
        assert module.PY36_COMPAT_TYPING_BACKPORT_POLICY.canonical_module == 'typing_extensions'
        assert module.PY36_COMPAT_TYPING_BACKPORT_POLICY.required_dependency == 'typing-extensions'
        assert module.PY36_COMPAT_TYPING_BACKPORT_POLICY.disallowed_stdlib_symbols == (
            'Protocol',
            'Final',
        )
        assert (
            'subprocess.run:text',
            'subprocess.run(text=...) is unavailable on Python 3.6',
        ) in module.PY36_COMPAT_DISALLOWED_FUNCTION_KEYWORD_CALLS
        assert (
            'shlex.join',
            'shlex.join() requires Python 3.8+',
        ) in module.PY36_COMPAT_DISALLOWED_FUNCTION_CALLS
        assert (
            'fromisoformat',
            'date/datetime.fromisoformat() requires Python 3.7+',
        ) in module.PY36_COMPAT_DISALLOWED_METHOD_CALLS
        assert (
            'is_relative_to',
            'Path.is_relative_to() requires Python 3.9+',
        ) in module.PY36_COMPAT_DISALLOWED_METHOD_CALLS
        assert (
            'unlink:missing_ok',
            'Path.unlink(missing_ok=...) is unavailable on Python 3.6',
        ) in module.PY36_COMPAT_DISALLOWED_METHOD_KEYWORD_CALLS
    finally:
        monkeypatch.delenv('DI_EFFECT_PY36_COMPAT_POLICY_PATH', raising=False)
        importlib.reload(module)


def test_tests_do_not_use_mock_call_args_properties_unavailable_on_py37() -> None:
    root = Path(__file__).resolve().parents[4]
    this_file = Path(__file__).resolve()
    patterns = (
        re.compile(r'\.call_args\.(args|kwargs)\b'),
        re.compile(r'\.call_args_list\[[^\]]+\]\.(args|kwargs)\b'),
        re.compile(r'\.mock_calls\[[^\]]+\]\.(args|kwargs)\b'),
    )
    offenders = []
    for path in sorted((root / 'tests').rglob('*.py')):
        if path == this_file:
            continue
        text = path.read_text(encoding='utf-8')
        if any(pattern.search(text) for pattern in patterns):
            offenders.append(str(path.relative_to(root)))

    assert offenders == []


def test_test_support_imports_do_not_cross_tests_unit_packages() -> None:
    root = Path(__file__).resolve().parents[4]
    this_file = Path(__file__).resolve()
    pattern = re.compile(r'^(from tests\.unit\.|import tests\.unit\.)', re.MULTILINE)
    offenders = []
    for path in sorted((root / 'tests').rglob('*.py')):
        if path == this_file:
            continue
        text = path.read_text(encoding='utf-8')
        if pattern.search(text):
            offenders.append(str(path.relative_to(root)))

    assert offenders == []
