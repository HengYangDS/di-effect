"""Tests for text-boundary usage collection over test-only boundary parsing."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

import pytest

from tests.unit.di_effect_tooling.repo.policy.checks.surfaces._text_boundary_usage_collection_test_support import (
    module,
)
from tests.unit.di_effect_tooling.repo.policy.checks.surfaces._text_boundary_usage_collection_test_support import (
    write_python_file,
)

# ============================================================================
# Tests
# ============================================================================


def test_collect_issues_flags_test_json_parse_from_cli_result_output(tmp_path: Path) -> None:
    write_python_file(
        tmp_path,
        'tests/unit/test_cli_result.py',
        '\n'.join(
            [
                'import json',
                '',
                'def test_parse(result):',
                '    payload = result.output',
                '    return json.loads(payload)',
            ]
        )
        + '\n',
    )

    issues = module.collect_text_boundary_usage_issues(tmp_path)  # noqa: SLF001

    assert issues == [
        'tests/unit/test_cli_result.py:5: test JSON boundary parse via json.loads(...)'
    ]


def test_collect_issues_flags_test_json_parse_from_captured_output_alias(tmp_path: Path) -> None:
    write_python_file(
        tmp_path,
        'tests/unit/test_capture.py',
        '\n'.join(
            [
                'from json import loads',
                '',
                'def test_parse(captured):',
                '    text = captured.out',
                '    return loads(text)',
            ]
        )
        + '\n',
    )

    issues = module.collect_text_boundary_usage_issues(tmp_path)  # noqa: SLF001

    assert issues == ['tests/unit/test_capture.py:5: test JSON boundary parse via json.loads(...)']


def test_collect_issues_flags_test_json_parse_from_decoded_http_body(tmp_path: Path) -> None:
    write_python_file(
        tmp_path,
        'tests/integration/test_http.py',
        '\n'.join(
            [
                'import json as json_lib',
                '',
                'def test_parse(body):',
                "    return json_lib.loads(body.decode('utf-8'))",
            ]
        )
        + '\n',
    )

    issues = module.collect_text_boundary_usage_issues(tmp_path)  # noqa: SLF001

    assert issues == [
        'tests/integration/test_http.py:4: test JSON boundary parse via json.loads(...)'
    ]


def test_collect_issues_flags_test_json_parse_from_splitlines_buffer(tmp_path: Path) -> None:
    write_python_file(
        tmp_path,
        'tests/unit/test_jsonl.py',
        '\n'.join(
            [
                'import json',
                '',
                'def test_parse(buffer):',
                '    lines = buffer.getvalue().splitlines()',
                '    return json.loads(lines[-1])',
            ]
        )
        + '\n',
    )

    issues = module.collect_text_boundary_usage_issues(tmp_path)  # noqa: SLF001

    assert issues == ['tests/unit/test_jsonl.py:5: test JSON boundary parse via json.loads(...)']


def test_collect_issues_allows_test_json_helper_for_boundary_text(tmp_path: Path) -> None:
    write_python_file(
        tmp_path,
        'tests/unit/test_cli_result.py',
        '\n'.join(
            [
                'from tests._json import parse_json_document_text',
                '',
                'def test_parse(result):',
                '    payload = result.output',
                '    return parse_json_document_text(payload)',
            ]
        )
        + '\n',
    )

    issues = module.collect_text_boundary_usage_issues(tmp_path)  # noqa: SLF001

    assert issues == []


def test_collect_issues_allows_test_json_helper_for_boundary_file(tmp_path: Path) -> None:
    write_python_file(
        tmp_path,
        'tests/unit/test_snapshot.py',
        '\n'.join(
            [
                'from tests._json import load_json_document_file',
                '',
                'def test_parse(path):',
                '    return load_json_document_file(path)',
            ]
        )
        + '\n',
    )

    issues = module.collect_text_boundary_usage_issues(tmp_path)  # noqa: SLF001

    assert issues == []


def test_collect_issues_rejects_utf8_bom_test_file(tmp_path: Path) -> None:
    path = tmp_path / 'tests' / 'unit' / 'test_bom.py'
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        '\ufefffrom tests._json import parse_json_document_text\n'
        '\n'
        'def test_parse(result):\n'
        '    return parse_json_document_text(result.output)\n',
        encoding='utf-8',
    )

    with pytest.raises(UnicodeDecodeError, match='UTF-8 BOM'):
        module.collect_text_boundary_usage_issues(tmp_path)  # noqa: SLF001


def test_collect_issues_flags_test_toml_parse_from_path_read_text(tmp_path: Path) -> None:
    write_python_file(
        tmp_path,
        'tests/unit/test_profile.py',
        '\n'.join(
            [
                'from di_effect_compat.packaging.toml import tomllib',
                '',
                'def test_parse(path):',
                "    return tomllib.loads(path.read_text(encoding='utf-8'))",
            ]
        )
        + '\n',
    )

    issues = module.collect_text_boundary_usage_issues(tmp_path)  # noqa: SLF001

    assert issues == [
        'tests/unit/test_profile.py:4: test TOML boundary parse via tomllib.loads(...)'
    ]


def test_collect_issues_flags_test_toml_parse_from_read_text_helper(tmp_path: Path) -> None:
    write_python_file(
        tmp_path,
        'tests/unit/test_contracts.py',
        '\n'.join(
            [
                'import tomllib',
                'from di_effect_stdlib.io.text import read_text',
                '',
                'def test_parse(path):',
                "    return tomllib.loads(read_text(path, encoding='utf-8'))",
            ]
        )
        + '\n',
    )

    issues = module.collect_text_boundary_usage_issues(tmp_path)  # noqa: SLF001

    assert issues == [
        'tests/unit/test_contracts.py:5: test TOML boundary parse via tomllib.loads(...)'
    ]


def test_collect_issues_allows_test_toml_canonical_loader(tmp_path: Path) -> None:
    write_python_file(
        tmp_path,
        'tests/unit/test_profile.py',
        '\n'.join(
            [
                'from di_effect_stdlib.config.loaders.formats.toml import load_toml_mapping',
                '',
                'def test_parse(path):',
                '    return load_toml_mapping(path)',
            ]
        )
        + '\n',
    )

    issues = module.collect_text_boundary_usage_issues(tmp_path)  # noqa: SLF001

    assert issues == []


def test_issue_collector_registry_preserves_expected_order() -> None:
    assert (  # noqa: SLF001
        module._collect_direct_toml_parser_issues,
        module._collect_repo_direct_text_io_issues,
        module._collect_repo_direct_text_handle_open_issues,
        module._collect_repo_lossy_external_text_issues,
        module._collect_repo_text_line_read_issues,
        module._collect_repo_json_file_boundary_issues,
        module._collect_repo_json_file_write_issues,
        module._collect_toml_file_write_issues,
        module._collect_canonical_surface_issues,
        module._collect_retired_module_surface_issues,
        module._collect_test_json_boundary_issues,
        module._collect_test_toml_boundary_issues,
    ) == module._ISSUE_COLLECTORS
