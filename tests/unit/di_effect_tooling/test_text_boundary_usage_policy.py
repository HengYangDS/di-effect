"""Tests for text-boundary usage policy loading."""

# ============================================================================
# Imports
# ============================================================================

import importlib
from pathlib import Path

import pytest

import di_effect_tooling.repo.policy.checks.surfaces._text_boundary.policy as module
from tests._toml import write_toml_mapping_text_file

# ============================================================================
# Tests
# ============================================================================


def test_defaults_are_loaded() -> None:
    policy = module.load_text_boundary_usage_policy()

    assert policy.python_scan_roots == (Path('packages'), Path('tools'))
    assert policy.example_python_scan_roots == (Path('examples'),)
    assert policy.githook_python_scan_roots == (Path('.githooks'),)
    assert policy.test_python_scan_roots == (Path('tests'),)
    assert policy.direct_text_handle_allowed_paths == (
        Path('packages/di-effect-stdlib/src/di_effect_stdlib/io/text.py'),
    )
    assert policy.direct_text_io_allowed_paths == ()
    assert 'captured.err' in policy.test_boundary_attribute_chains
    assert 'write_json_mapping' in policy.canonical_private_writer_helpers
    assert policy.retired_modules == (
        'di_effect_stdlib.config.loaders.files',
        'di_effect_stdlib.config.loaders.formats.json_files',
        'di_effect_stdlib.config.loaders.formats.jsonl_files',
    )
    assert 'replace direct TOML parsing with' in policy.guidance_hint
    assert policy.text_handle_open_text_keywords == ('encoding', 'errors', 'newline')


def test_policy_can_load_external_toml(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    policy_path = tmp_path / 'text_boundary_usage.toml'
    write_toml_mapping_text_file(
        policy_path,
        '\n'.join(
            [
                '[scan]',
                'python_roots = ["pkg"]',
                'example_python_roots = ["examples"]',
                'githook_python_roots = ["hooks"]',
                'test_python_roots = ["tests"]',
                '',
                '[allow]',
                'direct_toml_parser_paths = ["pkg/runtime.py"]',
                'direct_line_read_paths = []',
                'direct_text_io_paths = ["pkg/io.py"]',
                'direct_text_handle_paths = ["hooks/bootstrap.py"]',
                '',
                '[test_boundary]',
                'attribute_chains = ["captured.out"]',
                '',
                '[toml_write]',
                'allow_markers = ["allow_direct_toml_write"]',
                '',
                '[writers]',
                'canonical_private_helpers = ["write_json_mapping"]',
                '',
                '[retired]',
                'modules = ["pkg.helpers.retired_loader"]',
                '',
                '[guidance]',
                'segments = ["use canonical helper", "avoid direct parse"]',
                '',
                '[text_handle_open]',
                'text_keywords = ["encoding"]',
                'ignored_bases = ["gzip"]',
            ]
        )
        + '\n',
    )
    monkeypatch.setenv('DI_EFFECT_TEXT_BOUNDARY_USAGE_POLICY_PATH', str(policy_path))
    reloaded = importlib.reload(module)
    try:
        policy = reloaded.load_text_boundary_usage_policy()
        assert policy.python_scan_roots == (Path('pkg'),)
        assert policy.repo_python_scan_roots == (Path('pkg'), Path('examples'), Path('hooks'))
        assert policy.json_file_write_scan_roots == (
            Path('pkg'),
            Path('examples'),
            Path('hooks'),
            Path('tests'),
        )
        assert policy.direct_text_io_allowed_paths == (Path('pkg/io.py'),)
        assert policy.retired_modules == ('pkg.helpers.retired_loader',)
        assert policy.guidance_hint == 'use canonical helper; avoid direct parse'
        assert policy.text_handle_open_text_keywords == ('encoding',)
        assert policy.text_handle_open_ignored_bases == ('gzip',)
    finally:
        monkeypatch.delenv('DI_EFFECT_TEXT_BOUNDARY_USAGE_POLICY_PATH', raising=False)
        importlib.reload(reloaded)


def test_apply_payload_rejects_empty_retired_module_item() -> None:
    with pytest.raises(ValueError, match='retired.modules must be non-empty'):
        module._apply_payload(  # noqa: SLF001
            {
                'scan': {
                    'python_roots': ['packages'],
                    'example_python_roots': [],
                    'githook_python_roots': [],
                    'test_python_roots': ['tests'],
                },
                'allow': {
                    'direct_toml_parser_paths': [],
                    'direct_line_read_paths': [],
                    'direct_text_io_paths': [],
                    'direct_text_handle_paths': [],
                },
                'test_boundary': {'attribute_chains': ['captured.out']},
                'toml_write': {'allow_markers': ['allow_direct_toml_write']},
                'writers': {'canonical_private_helpers': ['write_json_mapping']},
                'retired': {'modules': ['']},
                'guidance': {'segments': ['use canonical helper']},
                'text_handle_open': {
                    'text_keywords': ['encoding'],
                    'ignored_bases': ['gzip'],
                },
            }
        )


def test_apply_payload_rejects_empty_attribute_chain_item() -> None:
    with pytest.raises(ValueError, match='test_boundary.attribute_chains must be non-empty'):
        module._apply_payload(  # noqa: SLF001
            {
                'scan': {
                    'python_roots': ['packages'],
                    'example_python_roots': [],
                    'githook_python_roots': [],
                    'test_python_roots': ['tests'],
                },
                'allow': {
                    'direct_toml_parser_paths': [],
                    'direct_line_read_paths': [],
                    'direct_text_io_paths': [],
                    'direct_text_handle_paths': [],
                },
                'test_boundary': {'attribute_chains': ['']},
                'toml_write': {'allow_markers': ['allow_direct_toml_write']},
                'writers': {'canonical_private_helpers': ['write_json_mapping']},
                'guidance': {'segments': ['use canonical helper']},
                'text_handle_open': {
                    'text_keywords': ['encoding'],
                    'ignored_bases': ['gzip'],
                },
            }
        )
