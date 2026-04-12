"""Tests for scripts.checks.check_mapping_helper_usage."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

import pytest

from scripts.checks import check_mapping_helper_usage as module

# ============================================================================
# Helpers
# ============================================================================


def _write_python_file(root: Path, rel_path: str, content: str) -> None:
    """Write one Python module under the temporary repo root."""
    path = root / rel_path
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content, encoding='utf-8')


# ============================================================================
# Tests
# ============================================================================


def test_collect_issues_flags_direct_tomllib_import_in_policy_loader(tmp_path: Path) -> None:
    _write_python_file(
        tmp_path,
        'packages/di-effect-tooling/src/di_effect_tooling/repo/policy_loader.py',
        'import tomllib\n',
    )

    issues = module._collect_issues(tmp_path)  # noqa: SLF001

    assert issues == [
        'packages/di-effect-tooling/src/di_effect_tooling/repo/policy_loader.py:1: '
        'direct TOML parser import via tomllib'
    ]


def test_direct_text_io_allowlist_is_empty() -> None:
    assert set() == module.DIRECT_TEXT_IO_ALLOWED_PATHS


def test_direct_text_handle_allowlist_is_single_bootstrap_boundary() -> None:
    assert {
        Path('packages/di-effect-stdlib/src/di_effect_stdlib/io/text.py'),
        Path('.githooks/_repo_env.py'),
    } == module.DIRECT_TEXT_HANDLE_ALLOWED_PATHS


def test_collect_issues_flags_direct_tomllib_import_in_metadata_registry_loader(
    tmp_path: Path,
) -> None:
    _write_python_file(
        tmp_path,
        'packages/di-effect-data/src/di_effect_data/metadata_registry/loader.py',
        'from di_effect_compat.toml import tomllib\n',
    )

    issues = module._collect_issues(tmp_path)  # noqa: SLF001

    assert issues == [
        'packages/di-effect-data/src/di_effect_data/metadata_registry/loader.py:1: '
        'direct TOML parser import from di_effect_compat.toml: tomllib'
    ]


def test_collect_issues_flags_direct_tomllib_call_in_execution_boundary(tmp_path: Path) -> None:
    _write_python_file(
        tmp_path,
        'scripts/checks/check_execution_boundary.py',
        '\n'.join(
            [
                'def load(payload: str):',
                '    return tomllib.loads(payload)',
            ]
        )
        + '\n',
    )

    issues = module._collect_issues(tmp_path)  # noqa: SLF001

    assert issues == [
        'scripts/checks/check_execution_boundary.py:2: direct TOML parser call via tomllib.loads'
    ]


def test_collect_issues_flags_direct_lossy_bytes_decode(tmp_path: Path) -> None:
    _write_python_file(
        tmp_path,
        'scripts/demo.py',
        '\n'.join(
            [
                'def decode(payload: bytes):',
                '    return payload.decode("utf-8", errors="replace")',
            ]
        )
        + '\n',
    )

    issues = module._collect_issues(tmp_path)  # noqa: SLF001

    assert issues == [
        'scripts/demo.py:2: direct bytes decode via value.decode(..., errors="replace")'
    ]


def test_collect_issues_flags_direct_lossy_errors_keyword(tmp_path: Path) -> None:
    _write_python_file(
        tmp_path,
        'scripts/demo.py',
        '\n'.join(
            [
                'from di_effect_tooling.process.commands import run_command',
                '',
                'def run():',
                '    return run_command(["git", "status"], encoding="utf-8", errors="replace")',
            ]
        )
        + '\n',
    )

    issues = module._collect_issues(tmp_path)  # noqa: SLF001

    assert issues == ['scripts/demo.py:4: direct text-boundary call with errors="replace"']


def test_collect_issues_allows_canonical_external_text_helper_usage(tmp_path: Path) -> None:
    _write_python_file(
        tmp_path,
        'scripts/demo.py',
        '\n'.join(
            [
                'from di_effect_tooling.process.commands import EXTERNAL_TEXT_ERRORS',
                'from di_effect_tooling.process.commands import decode_external_text',
                'from di_effect_tooling.process.commands import run_command',
                '',
                'def decode(payload: bytes):',
                '    return decode_external_text(payload)',
                '',
                'def run():',
                '    return run_command(["git", "status"], encoding="utf-8", errors=EXTERNAL_TEXT_ERRORS)',
            ]
        )
        + '\n',
    )

    issues = module._collect_issues(tmp_path)  # noqa: SLF001

    assert issues == []


def test_collect_issues_ignores_python_files_outside_scan_roots(tmp_path: Path) -> None:
    _write_python_file(
        tmp_path,
        'notes/sample.py',
        'import tomllib\n',
    )

    issues = module._collect_issues(tmp_path)  # noqa: SLF001

    assert issues == []


def test_collect_issues_allows_canonical_tomllib_layer(tmp_path: Path) -> None:
    _write_python_file(
        tmp_path,
        'packages/di-effect-stdlib/src/di_effect_stdlib/config/loaders/files.py',
        '\n'.join(
            [
                'import tomllib',
                '',
                'def parse(payload: str):',
                '    return tomllib.loads(payload)',
            ]
        )
        + '\n',
    )

    issues = module._collect_issues(tmp_path)  # noqa: SLF001

    assert issues == []


def test_collect_issues_allows_canonical_toml_mapping_helpers(tmp_path: Path) -> None:
    _write_python_file(
        tmp_path,
        'packages/di-effect-tooling/src/di_effect_tooling/repo/config_layout_format_style.py',
        '\n'.join(
            [
                'from di_effect_stdlib.config.loaders.files import load_toml_mapping',
                '',
                'def load(path):',
                '    return load_toml_mapping(path)',
            ]
        )
        + '\n',
    )

    issues = module._collect_issues(tmp_path)  # noqa: SLF001

    assert issues == []


def test_collect_issues_flags_generic_toml_loader_import_in_fixed_reader(tmp_path: Path) -> None:
    _write_python_file(
        tmp_path,
        'packages/di-effect-tooling/src/di_effect_tooling/packaging/pyproject_io.py',
        'from di_effect_stdlib.config.loaders.files import load_toml_file\n',
    )

    issues = module._collect_issues(tmp_path)  # noqa: SLF001

    assert issues == [
        'packages/di-effect-tooling/src/di_effect_tooling/packaging/pyproject_io.py:1: '
        'fixed TOML mapping reader imports generic load_toml_file helper'
    ]


def test_collect_issues_flags_generic_toml_loader_call_via_module_alias(tmp_path: Path) -> None:
    _write_python_file(
        tmp_path,
        'scripts/checks/check_doc_orphan.py',
        '\n'.join(
            [
                'import di_effect_stdlib.config.loaders.files as loader_files',
                '',
                'def load(path):',
                '    return loader_files.load_toml_file(path)',
            ]
        )
        + '\n',
    )

    issues = module._collect_issues(tmp_path)  # noqa: SLF001

    assert issues == [
        'scripts/checks/check_doc_orphan.py:4: '
        'fixed TOML mapping reader uses generic load_toml_file helper'
    ]


def test_collect_issues_allows_generic_dispatch_surface_load_toml_file(tmp_path: Path) -> None:
    _write_python_file(
        tmp_path,
        'scripts/run/run_changed_tests.py',
        '\n'.join(
            [
                'from di_effect_stdlib.config.loaders.files import load_toml_file',
                '',
                'def load(path):',
                '    return load_toml_file(path)',
            ]
        )
        + '\n',
    )

    issues = module._collect_issues(tmp_path)  # noqa: SLF001

    assert issues == []


def test_collect_issues_allows_tools_generic_dispatch_surface(tmp_path: Path) -> None:
    _write_python_file(
        tmp_path,
        'tools/data_map/scripts/generate_snapshot.py',
        '\n'.join(
            [
                'from di_effect_stdlib.config.loaders.files import load_json_mapping',
                'from di_effect_stdlib.config.loaders.files import load_toml_file',
                '',
                'def load(path):',
                '    return load_toml_file(path) if path.suffix == ".toml" else load_json_mapping(path)',
            ]
        )
        + '\n',
    )

    issues = module._collect_issues(tmp_path)  # noqa: SLF001

    assert issues == []


def test_collect_issues_flags_retired_json_loader_import(tmp_path: Path) -> None:
    _write_python_file(
        tmp_path,
        'scripts/checks/check_doc_orphan.py',
        'from di_effect_stdlib.config.loaders.files import load_json_file\n',
    )

    issues = module._collect_issues(tmp_path)  # noqa: SLF001

    assert issues == [
        'scripts/checks/check_doc_orphan.py:1: '
        'fixed JSON mapping reader imports generic load_json_file helper'
    ]


def test_collect_issues_flags_retired_json_loader_call_via_module_alias(tmp_path: Path) -> None:
    _write_python_file(
        tmp_path,
        'tools/sample.py',
        '\n'.join(
            [
                'import di_effect_stdlib.config.loaders.files as loader_files',
                '',
                'def load(path):',
                '    return loader_files.load_json_file(path)',
            ]
        )
        + '\n',
    )

    issues = module._collect_issues(tmp_path)  # noqa: SLF001

    assert issues == [
        'tools/sample.py:4: fixed JSON mapping reader uses generic load_json_file helper'
    ]


def test_collect_issues_flags_retired_workflow_jsonio_import(tmp_path: Path) -> None:
    _write_python_file(
        tmp_path,
        'scripts/maintenance/sample.py',
        'from di_effect_tooling.workflow.jsonio import load_json_object\n',
    )

    issues = module._collect_issues(tmp_path)  # noqa: SLF001

    assert issues == [
        'scripts/maintenance/sample.py:1: '
        'fixed JSON mapping reader imports retired workflow jsonio load_json_object helper'
    ]


def test_collect_issues_flags_trivial_private_writer_wrapper_imported_directly(
    tmp_path: Path,
) -> None:
    _write_python_file(
        tmp_path,
        'scripts/maintenance/sample.py',
        '\n'.join(
            [
                'from di_effect_stdlib.config.loaders.files import write_json_mapping',
                '',
                'def _write_json(path, payload):',
                '    """Write one JSON payload."""',
                '    write_json_mapping(path, payload, ensure_parent=True)',
            ]
        )
        + '\n',
    )

    issues = module._collect_issues(tmp_path)  # noqa: SLF001

    assert issues == [
        'scripts/maintenance/sample.py:3: '
        'trivial private writer wrapper around canonical helper write_json_mapping'
    ]


def test_collect_issues_flags_trivial_private_writer_wrapper_via_module_alias(
    tmp_path: Path,
) -> None:
    _write_python_file(
        tmp_path,
        'tools/sample.py',
        '\n'.join(
            [
                'import di_effect_stdlib.config.loaders.files as loader_files',
                '',
                'def _append_event(path, payload):',
                '    loader_files.append_jsonl_mapping(path, payload, ensure_parent=True)',
            ]
        )
        + '\n',
    )

    issues = module._collect_issues(tmp_path)  # noqa: SLF001

    assert issues == [
        'tools/sample.py:3: '
        'trivial private writer wrapper around canonical helper append_jsonl_mapping'
    ]


def test_collect_issues_scans_extensionless_python_hook_entrypoint(tmp_path: Path) -> None:
    _write_python_file(
        tmp_path,
        '.githooks/_hook/__init__.py',
        '',
    )
    _write_python_file(
        tmp_path,
        '.githooks/commit-msg',
        '\n'.join(
            [
                '#!/usr/bin/env python',
                'from di_effect_stdlib.config.loaders.files import load_toml_file',
            ]
        )
        + '\n',
    )

    issues = module._collect_issues(tmp_path)  # noqa: SLF001

    assert issues == [
        '.githooks/commit-msg:2: fixed TOML mapping reader imports generic load_toml_file helper'
    ]


def test_collect_issues_allows_nontrivial_private_writer_wrapper(tmp_path: Path) -> None:
    _write_python_file(
        tmp_path,
        'scripts/maintenance/sample.py',
        '\n'.join(
            [
                'from di_effect_stdlib.config.loaders.files import write_json_mapping',
                '',
                'def _write_json(path, payload):',
                '    target = path.with_suffix(".json")',
                '    write_json_mapping(target, payload, ensure_parent=True)',
            ]
        )
        + '\n',
    )

    issues = module._collect_issues(tmp_path)  # noqa: SLF001

    assert issues == []


def test_collect_issues_flags_direct_toml_path_write_text(tmp_path: Path) -> None:
    _write_python_file(
        tmp_path,
        'tests/unit/sample.py',
        '\n'.join(
            [
                'def write(tmp_path):',
                "    path = tmp_path / 'config.toml'",
                "    path.write_text('[meta]\\nversion = 1\\n', encoding='utf-8')",
            ]
        )
        + '\n',
    )

    issues = module._collect_issues(tmp_path)  # noqa: SLF001

    assert issues == ['tests/unit/sample.py:3: direct TOML file write via path.write_text(...)']


def test_collect_issues_flags_direct_toml_text_helper_write(tmp_path: Path) -> None:
    _write_python_file(
        tmp_path,
        'tests/unit/sample.py',
        '\n'.join(
            [
                'from di_effect_stdlib.io.text import write_text',
                '',
                'def write(tmp_path):',
                "    write_text(tmp_path / 'pyproject.toml', '[project]\\nname = \"demo\"\\n')",
            ]
        )
        + '\n',
    )

    issues = module._collect_toml_file_write_issues(tmp_path)  # noqa: SLF001

    assert issues == ['tests/unit/sample.py:4: direct TOML file write via write_text(...)']


def test_collect_issues_allows_canonical_toml_write_helper(tmp_path: Path) -> None:
    _write_python_file(
        tmp_path,
        'tests/unit/sample.py',
        '\n'.join(
            [
                'from di_effect_stdlib.config.loaders.files import write_toml_mapping',
                '',
                'def write(tmp_path):',
                "    write_toml_mapping(tmp_path / 'config.toml', {'meta': {'version': 1}})",
            ]
        )
        + '\n',
    )

    issues = module._collect_toml_file_write_issues(tmp_path)  # noqa: SLF001

    assert issues == []


def test_collect_issues_allows_explicit_invalid_toml_exception_marker(tmp_path: Path) -> None:
    _write_python_file(
        tmp_path,
        'tests/unit/sample.py',
        '\n'.join(
            [
                'def write(tmp_path):',
                "    path = tmp_path / 'config.toml'",
                '    # Intentionally invalid TOML: allow_direct_toml_write',
                "    path.write_text('not = [', encoding='utf-8')",
            ]
        )
        + '\n',
    )

    issues = module._collect_toml_file_write_issues(tmp_path)  # noqa: SLF001

    assert issues == []


def test_collect_issues_flags_retired_workflow_jsonio_call_via_module_alias(
    tmp_path: Path,
) -> None:
    _write_python_file(
        tmp_path,
        'scripts/maintenance/sample.py',
        '\n'.join(
            [
                'import di_effect_tooling.workflow.jsonio as workflow_jsonio',
                '',
                'def load(path):',
                '    return workflow_jsonio.load_json_object(path)',
            ]
        )
        + '\n',
    )

    issues = module._collect_issues(tmp_path)  # noqa: SLF001

    assert issues == [
        'scripts/maintenance/sample.py:4: '
        'fixed JSON mapping reader uses retired workflow jsonio load_json_object helper'
    ]


def test_collect_issues_flags_direct_json_mapping_load_in_handoff_contract(tmp_path: Path) -> None:
    _write_python_file(
        tmp_path,
        'scripts/checks/check_handoff_recovery_contract.py',
        '\n'.join(
            [
                'import json',
                '',
                'def load(path):',
                "    return json.loads(path.read_text(encoding='utf-8'))",
            ]
        )
        + '\n',
    )

    issues = module._collect_issues(tmp_path)  # noqa: SLF001

    assert issues == [
        'scripts/checks/check_handoff_recovery_contract.py:4: '
        'direct text file read via path.read_text(...)',
        'scripts/checks/check_handoff_recovery_contract.py:4: '
        'direct JSON file parse via json.loads(...)',
    ]


def test_collect_issues_flags_direct_json_mapping_load_in_refactor_sync_support(
    tmp_path: Path,
) -> None:
    _write_python_file(
        tmp_path,
        'scripts/maintenance/refactor_opportunity_sync_support.py',
        '\n'.join(
            [
                'import json',
                '',
                'def load(path):',
                "    return json.loads(path.read_text(encoding='utf-8'))",
            ]
        )
        + '\n',
    )

    issues = module._collect_issues(tmp_path)  # noqa: SLF001

    assert issues == [
        'scripts/maintenance/refactor_opportunity_sync_support.py:4: '
        'direct text file read via path.read_text(...)',
        'scripts/maintenance/refactor_opportunity_sync_support.py:4: '
        'direct JSON file parse via json.loads(...)',
    ]


def test_collect_issues_flags_direct_json_mapping_load_in_normalize_module_layout(
    tmp_path: Path,
) -> None:
    _write_python_file(
        tmp_path,
        'scripts/maintenance/normalize_module_layout.py',
        '\n'.join(
            [
                'import json',
                '',
                'def load(path):',
                "    return json.loads(path.read_text(encoding='utf-8'))",
            ]
        )
        + '\n',
    )

    issues = module._collect_issues(tmp_path)  # noqa: SLF001

    assert issues == [
        'scripts/maintenance/normalize_module_layout.py:4: '
        'direct text file read via path.read_text(...)',
        'scripts/maintenance/normalize_module_layout.py:4: '
        'direct JSON file parse via json.loads(...)',
    ]


def test_collect_issues_flags_direct_json_mapping_load_in_file_checkpoint_store(
    tmp_path: Path,
) -> None:
    _write_python_file(
        tmp_path,
        'packages/di-effect-data/src/di_effect_data/checkpoints.py',
        '\n'.join(
            [
                'import json',
                '',
                'def load(path):',
                "    return json.loads(path.read_text(encoding='utf-8'))",
            ]
        )
        + '\n',
    )

    issues = module._collect_issues(tmp_path)  # noqa: SLF001

    assert issues == [
        'packages/di-effect-data/src/di_effect_data/checkpoints.py:4: '
        'direct text file read via path.read_text(...)',
        'packages/di-effect-data/src/di_effect_data/checkpoints.py:4: '
        'direct JSON file parse via json.loads(...)',
    ]


def test_collect_issues_flags_direct_json_mapping_load_in_run_ai_ide_audit(
    tmp_path: Path,
) -> None:
    _write_python_file(
        tmp_path,
        'scripts/run/run_ai_ide_audit.py',
        '\n'.join(
            [
                'import json',
                '',
                'def load(path):',
                "    raw = path.read_text(encoding='utf-8')",
                '    return json.loads(raw)',
            ]
        )
        + '\n',
    )

    issues = module._collect_issues(tmp_path)  # noqa: SLF001

    assert issues == [
        'scripts/run/run_ai_ide_audit.py:4: direct text file read via path.read_text(...)',
        'scripts/run/run_ai_ide_audit.py:5: direct JSON file parse via json.loads(...)',
    ]


def test_collect_issues_flags_direct_json_file_parse_from_read_text_helper(
    tmp_path: Path,
) -> None:
    _write_python_file(
        tmp_path,
        'scripts/run/run_report.py',
        '\n'.join(
            [
                'import json',
                'from di_effect_stdlib.io.text import read_text',
                '',
                'def load(path):',
                "    content = read_text(path, encoding='utf-8')",
                '    return json.loads(content)',
            ]
        )
        + '\n',
    )

    issues = module._collect_issues(tmp_path)  # noqa: SLF001

    assert issues == ['scripts/run/run_report.py:6: direct JSON file parse via json.loads(...)']


def test_collect_issues_flags_direct_line_read_from_read_text_splitlines(tmp_path: Path) -> None:
    _write_python_file(
        tmp_path,
        'scripts/checks/check_lines.py',
        '\n'.join(
            [
                'from di_effect_stdlib.io.text import read_text',
                '',
                'def collect(path):',
                "    return read_text(path, encoding='utf-8').splitlines()",
            ]
        )
        + '\n',
    )

    issues = module._collect_issues(tmp_path)  # noqa: SLF001

    assert issues == [
        'scripts/checks/check_lines.py:4: direct line read via read_text(...).splitlines()'
    ]


def test_collect_issues_flags_direct_path_read_text_outside_canonical_layer(tmp_path: Path) -> None:
    _write_python_file(
        tmp_path,
        'scripts/checks/check_lines.py',
        '\n'.join(
            [
                'def collect(path):',
                "    return path.read_text(encoding='utf-8')",
            ]
        )
        + '\n',
    )

    issues = module._collect_issues(tmp_path)  # noqa: SLF001

    assert issues == [
        'scripts/checks/check_lines.py:2: direct text file read via path.read_text(...)'
    ]


def test_collect_issues_flags_direct_path_write_text_outside_canonical_layer(
    tmp_path: Path,
) -> None:
    _write_python_file(
        tmp_path,
        'scripts/checks/check_lines.py',
        '\n'.join(
            [
                'def store(path, payload):',
                "    path.write_text(payload, encoding='utf-8')",
            ]
        )
        + '\n',
    )

    issues = module._collect_issues(tmp_path)  # noqa: SLF001

    assert issues == [
        'scripts/checks/check_lines.py:2: direct text file write via path.write_text(...)'
    ]


def test_collect_issues_flags_direct_text_handle_open_via_path_open(tmp_path: Path) -> None:
    _write_python_file(
        tmp_path,
        'scripts/checks/check_lines.py',
        '\n'.join(
            [
                'def collect(path):',
                "    with path.open('r', encoding='utf-8') as handle:",
                '        return handle.read()',
            ]
        )
        + '\n',
    )

    issues = module._collect_issues(tmp_path)  # noqa: SLF001

    assert issues == [
        'scripts/checks/check_lines.py:2: direct text file handle open via path.open(...)'
    ]


def test_collect_issues_flags_direct_text_handle_open_via_builtin_open(tmp_path: Path) -> None:
    _write_python_file(
        tmp_path,
        'scripts/checks/check_lines.py',
        '\n'.join(
            [
                'def collect(path):',
                "    with open(path, encoding='utf-8') as handle:",
                '        return handle.read()',
            ]
        )
        + '\n',
    )

    issues = module._collect_issues(tmp_path)  # noqa: SLF001

    assert issues == ['scripts/checks/check_lines.py:2: direct text file handle open via open(...)']


def test_collect_issues_flags_direct_line_read_from_path_read_text_splitlines(
    tmp_path: Path,
) -> None:
    _write_python_file(
        tmp_path,
        'scripts/checks/check_lines.py',
        '\n'.join(
            [
                'def collect(path):',
                "    return path.read_text(encoding='utf-8').splitlines()",
            ]
        )
        + '\n',
    )

    issues = module._collect_issues(tmp_path)  # noqa: SLF001

    assert issues == [
        'scripts/checks/check_lines.py:2: direct text file read via path.read_text(...)',
        'scripts/checks/check_lines.py:2: direct line read via path.read_text(...).splitlines()',
    ]


def test_collect_issues_flags_line_read_from_read_text_taint_chain(tmp_path: Path) -> None:
    _write_python_file(
        tmp_path,
        'scripts/checks/check_lines.py',
        '\n'.join(
            [
                'from di_effect_stdlib.io.text import read_text',
                '',
                'def collect(path):',
                "    raw = read_text(path, encoding='utf-8')",
                '    return raw.splitlines()',
            ]
        )
        + '\n',
    )

    issues = module._collect_issues(tmp_path)  # noqa: SLF001

    assert issues == [
        'scripts/checks/check_lines.py:5: line read via variable sourced from read_text(...)'
    ]


def test_collect_issues_flags_line_read_from_path_read_text_taint_chain(tmp_path: Path) -> None:
    _write_python_file(
        tmp_path,
        'scripts/checks/check_lines.py',
        '\n'.join(
            [
                'def collect(path):',
                "    raw = path.read_text(encoding='utf-8')",
                '    return raw.splitlines()',
            ]
        )
        + '\n',
    )

    issues = module._collect_issues(tmp_path)  # noqa: SLF001

    assert issues == [
        'scripts/checks/check_lines.py:2: direct text file read via path.read_text(...)',
        'scripts/checks/check_lines.py:3: line read via variable sourced from path.read_text(...)',
    ]


def test_collect_issues_ignores_splitlines_on_non_file_backed_text(tmp_path: Path) -> None:
    _write_python_file(
        tmp_path,
        'scripts/checks/check_lines.py',
        '\n'.join(
            [
                'def collect(stdout):',
                '    raw = stdout',
                '    return raw.splitlines()',
            ]
        )
        + '\n',
    )

    issues = module._collect_issues(tmp_path)  # noqa: SLF001

    assert issues == []


def test_collect_issues_allows_canonical_read_lines_helper(tmp_path: Path) -> None:
    _write_python_file(
        tmp_path,
        'scripts/checks/check_lines.py',
        '\n'.join(
            [
                'from di_effect_stdlib.io.text import read_lines',
                '',
                'def collect(path):',
                "    return read_lines(path, encoding='utf-8')",
            ]
        )
        + '\n',
    )

    issues = module._collect_issues(tmp_path)  # noqa: SLF001

    assert issues == []


def test_collect_issues_allows_canonical_open_text_helper(tmp_path: Path) -> None:
    _write_python_file(
        tmp_path,
        'scripts/checks/check_lines.py',
        '\n'.join(
            [
                'from di_effect_stdlib.io.text import open_text',
                '',
                'def collect(path):',
                "    with open_text(path, encoding='utf-8') as handle:",
                '        return handle.read()',
            ]
        )
        + '\n',
    )

    issues = module._collect_issues(tmp_path)  # noqa: SLF001

    assert issues == []


def test_collect_issues_allows_hook_loaded_canonical_text_module(tmp_path: Path) -> None:
    _write_python_file(
        tmp_path,
        '.githooks/pre-push',
        '\n'.join(
            [
                '#!/usr/bin/env python',
                'from _hook.repo_loaders import load_stdlib_text_module',
                '',
                'def collect(path):',
                '    text_module = load_stdlib_text_module()',
                "    return text_module.read_text(path, encoding='utf-8')",
            ]
        )
        + '\n',
    )

    issues = module._collect_issues(tmp_path)  # noqa: SLF001

    assert issues == []


def test_collect_issues_allows_hook_loaded_canonical_open_text(tmp_path: Path) -> None:
    _write_python_file(
        tmp_path,
        '.githooks/pre-push',
        '\n'.join(
            [
                '#!/usr/bin/env python',
                'from _hook.repo_loaders import load_stdlib_text_module',
                '',
                'def collect(path):',
                "    with load_stdlib_text_module().open_text(path, encoding='utf-8') as handle:",
                '        return handle.read()',
            ]
        )
        + '\n',
    )

    issues = module._collect_issues(tmp_path)  # noqa: SLF001

    assert issues == []


def test_collect_issues_flags_direct_resource_read_text_boundary(tmp_path: Path) -> None:
    _write_python_file(
        tmp_path,
        'packages/di-effect-tooling/src/di_effect_tooling/mcp/runtime/pkgdata_access.py',
        '\n'.join(
            [
                'from di_effect_compat.resources import files',
                '',
                'def read_text_resource(name):',
                "    resource = files('di_effect_tooling').joinpath('pkgdata', name)",
                "    return resource.read_text(encoding='utf-8')",
            ]
        )
        + '\n',
    )

    issues = module._collect_issues(tmp_path)  # noqa: SLF001

    assert issues == [
        'packages/di-effect-tooling/src/di_effect_tooling/mcp/runtime/pkgdata_access.py:5: '
        'direct text file read via path.read_text(...)'
    ]


def test_collect_issues_allows_resource_read_via_canonical_text_helper(tmp_path: Path) -> None:
    _write_python_file(
        tmp_path,
        'packages/di-effect-tooling/src/di_effect_tooling/mcp/runtime/pkgdata_access.py',
        '\n'.join(
            [
                'from di_effect_compat.resources import files',
                'from di_effect_stdlib.io.text import read_text',
                '',
                'def read_text_resource(name):',
                "    resource = files('di_effect_tooling').joinpath('pkgdata', name)",
                "    return read_text(resource, encoding='utf-8')",
            ]
        )
        + '\n',
    )

    issues = module._collect_issues(tmp_path)  # noqa: SLF001

    assert issues == []


def test_collect_issues_allows_resource_toml_load_via_canonical_loader(tmp_path: Path) -> None:
    _write_python_file(
        tmp_path,
        'packages/di-effect-data/src/di_effect_data/metadata_registry/loader.py',
        '\n'.join(
            [
                'from di_effect_compat.resources import files',
                'from di_effect_stdlib.config.loaders.files import load_toml_mapping',
                '',
                'def load_registry():',
                "    resource = files('di_effect_data').joinpath('registry.toml')",
                "    return load_toml_mapping(resource, encoding='utf-8')",
            ]
        )
        + '\n',
    )

    issues = module._collect_issues(tmp_path)  # noqa: SLF001

    assert issues == []


def test_collect_issues_flags_direct_jsonl_parse_from_splitlines_expression(
    tmp_path: Path,
) -> None:
    _write_python_file(
        tmp_path,
        'scripts/run/run_report.py',
        '\n'.join(
            [
                'import json',
                '',
                'def load(path):',
                "    return json.loads(path.read_text(encoding='utf-8').splitlines()[-1])",
            ]
        )
        + '\n',
    )

    issues = module._collect_issues(tmp_path)  # noqa: SLF001

    assert issues == [
        'scripts/run/run_report.py:4: direct text file read via path.read_text(...)',
        'scripts/run/run_report.py:4: direct line read via path.read_text(...).splitlines()',
        'scripts/run/run_report.py:4: direct JSON file parse via json.loads(...)',
    ]


def test_collect_issues_flags_direct_jsonl_parse_from_splitlines_taint_chain(
    tmp_path: Path,
) -> None:
    _write_python_file(
        tmp_path,
        'scripts/run/run_report.py',
        '\n'.join(
            [
                'import json',
                '',
                'def load(path):',
                "    raw = path.read_text(encoding='utf-8')",
                '    lines = raw.splitlines()',
                '    return json.loads(lines[-1])',
            ]
        )
        + '\n',
    )

    issues = module._collect_issues(tmp_path)  # noqa: SLF001

    assert issues == [
        'scripts/run/run_report.py:4: direct text file read via path.read_text(...)',
        'scripts/run/run_report.py:5: line read via variable sourced from path.read_text(...)',
        'scripts/run/run_report.py:6: direct JSON file parse via json.loads(...)',
    ]


def test_collect_issues_allows_json_mapping_helper_in_workflow_jsonio(tmp_path: Path) -> None:
    _write_python_file(
        tmp_path,
        'packages/di-effect-tooling/src/di_effect_tooling/workflow/jsonio.py',
        '\n'.join(
            [
                'from di_effect_stdlib.config.loaders.files import load_json_mapping',
                '',
                'def load(path):',
                '    return load_json_mapping(path)',
            ]
        )
        + '\n',
    )

    issues = module._collect_issues(tmp_path)  # noqa: SLF001

    assert issues == []


def test_collect_issues_flags_direct_json_document_load_in_run_ty(tmp_path: Path) -> None:
    _write_python_file(
        tmp_path,
        'scripts/run/run_ty.py',
        '\n'.join(
            [
                'import json',
                '',
                'def load(path):',
                "    return json.loads(path.read_text(encoding='utf-8'))",
            ]
        )
        + '\n',
    )

    issues = module._collect_issues(tmp_path)  # noqa: SLF001

    assert issues == [
        'scripts/run/run_ty.py:4: direct text file read via path.read_text(...)',
        'scripts/run/run_ty.py:4: direct JSON file parse via json.loads(...)',
    ]


def test_collect_issues_flags_direct_json_document_load_in_summarize_assumptions(
    tmp_path: Path,
) -> None:
    _write_python_file(
        tmp_path,
        'scripts/maintenance/summarize_assumptions.py',
        '\n'.join(
            [
                'import json',
                '',
                'def load(path):',
                "    return json.loads(path.read_text(encoding='utf-8'))",
            ]
        )
        + '\n',
    )

    issues = module._collect_issues(tmp_path)  # noqa: SLF001

    assert issues == [
        'scripts/maintenance/summarize_assumptions.py:4: direct text file read via path.read_text(...)',
        'scripts/maintenance/summarize_assumptions.py:4: direct JSON file parse via json.loads(...)',
    ]


def test_collect_issues_flags_direct_json_document_load_in_xcom(tmp_path: Path) -> None:
    _write_python_file(
        tmp_path,
        'packages/di-effect-orchestration/src/di_effect_orchestration/xcom.py',
        '\n'.join(
            [
                'import json',
                '',
                'def load(path):',
                "    return json.loads(path.read_text(encoding='utf-8'))",
            ]
        )
        + '\n',
    )

    issues = module._collect_issues(tmp_path)  # noqa: SLF001

    assert issues == [
        'packages/di-effect-orchestration/src/di_effect_orchestration/xcom.py:4: '
        'direct text file read via path.read_text(...)',
        'packages/di-effect-orchestration/src/di_effect_orchestration/xcom.py:4: '
        'direct JSON file parse via json.loads(...)',
    ]


def test_collect_issues_flags_direct_json_document_load_in_run_deptry(
    tmp_path: Path,
) -> None:
    _write_python_file(
        tmp_path,
        'scripts/run/run_deptry.py',
        '\n'.join(
            [
                'import json',
                '',
                'def load(path):',
                "    return json.loads(path.read_text(encoding='utf-8'))",
            ]
        )
        + '\n',
    )

    issues = module._collect_issues(tmp_path)  # noqa: SLF001

    assert issues == [
        'scripts/run/run_deptry.py:4: direct text file read via path.read_text(...)',
        'scripts/run/run_deptry.py:4: direct JSON file parse via json.loads(...)',
    ]


def test_collect_issues_allows_json_document_helper_in_run_ty(tmp_path: Path) -> None:
    _write_python_file(
        tmp_path,
        'scripts/run/run_ty.py',
        '\n'.join(
            [
                'from di_effect_stdlib.config.loaders.files import load_json_document',
                '',
                'def load(path):',
                '    return load_json_document(path)',
            ]
        )
        + '\n',
    )

    issues = module._collect_issues(tmp_path)  # noqa: SLF001

    assert issues == []


def test_collect_issues_flags_direct_json_write_text_call(tmp_path: Path) -> None:
    _write_python_file(
        tmp_path,
        'scripts/run/run_report.py',
        '\n'.join(
            [
                'import json',
                '',
                'def write(path, payload):',
                "    path.write_text(json.dumps(payload), encoding='utf-8')",
            ]
        )
        + '\n',
    )

    issues = module._collect_issues(tmp_path)  # noqa: SLF001

    assert issues == [
        'scripts/run/run_report.py:4: direct text file write via path.write_text(...)',
        'scripts/run/run_report.py:4: direct JSON file write via path.write_text(json.dumps(...))',
    ]


def test_collect_issues_flags_direct_json_write_text_call_in_tests_root(tmp_path: Path) -> None:
    _write_python_file(
        tmp_path,
        'tests/unit/test_report.py',
        '\n'.join(
            [
                'import json',
                '',
                'def write(path, payload):',
                "    path.write_text(json.dumps(payload), encoding='utf-8')",
            ]
        )
        + '\n',
    )

    issues = module._collect_issues(tmp_path)  # noqa: SLF001

    assert issues == [
        'tests/unit/test_report.py:4: direct JSON file write via path.write_text(json.dumps(...))'
    ]


def test_collect_issues_flags_direct_json_write_text_call_in_examples_root(
    tmp_path: Path,
) -> None:
    _write_python_file(
        tmp_path,
        'examples/demo.py',
        '\n'.join(
            [
                'import json',
                '',
                'def write(path, payload):',
                "    path.write_text(json.dumps(payload), encoding='utf-8')",
            ]
        )
        + '\n',
    )

    issues = module._collect_issues(tmp_path)  # noqa: SLF001

    assert issues == [
        'examples/demo.py:4: direct text file write via path.write_text(...)',
        'examples/demo.py:4: direct JSON file write via path.write_text(json.dumps(...))',
    ]


def test_collect_issues_flags_tainted_json_write_text_call(tmp_path: Path) -> None:
    _write_python_file(
        tmp_path,
        'scripts/run/run_report.py',
        '\n'.join(
            [
                'import json',
                '',
                'def write(path, payload):',
                '    text = json.dumps(payload) + "\\n"',
                "    path.write_text(text, encoding='utf-8')",
            ]
        )
        + '\n',
    )

    issues = module._collect_issues(tmp_path)  # noqa: SLF001

    assert issues == [
        'scripts/run/run_report.py:5: direct text file write via path.write_text(...)',
        'scripts/run/run_report.py:5: direct JSON file write via path.write_text(json.dumps(...))',
    ]


def test_collect_issues_flags_direct_json_helper_write_text_call(tmp_path: Path) -> None:
    _write_python_file(
        tmp_path,
        'scripts/run/run_report.py',
        '\n'.join(
            [
                'import json',
                'from di_effect_stdlib.io.text import write_text',
                '',
                'def write(path, payload):',
                "    write_text(path, json.dumps(payload), encoding='utf-8')",
            ]
        )
        + '\n',
    )

    issues = module._collect_issues(tmp_path)  # noqa: SLF001

    assert issues == [
        'scripts/run/run_report.py:5: direct JSON file write via write_text(json.dumps(...))'
    ]


def test_collect_issues_flags_tainted_json_helper_write_text_call(tmp_path: Path) -> None:
    _write_python_file(
        tmp_path,
        'scripts/run/run_report.py',
        '\n'.join(
            [
                'import json',
                'from di_effect_stdlib.io.text import write_text',
                '',
                'def write(path, payload):',
                '    content = json.dumps(payload) + "\\n"',
                "    write_text(path, content, encoding='utf-8')",
            ]
        )
        + '\n',
    )

    issues = module._collect_issues(tmp_path)  # noqa: SLF001

    assert issues == [
        'scripts/run/run_report.py:6: direct JSON file write via write_text(json.dumps(...))'
    ]


def test_collect_issues_flags_handle_write_json_dumps_for_file_handle(tmp_path: Path) -> None:
    _write_python_file(
        tmp_path,
        'scripts/run/run_report.py',
        '\n'.join(
            [
                'import json',
                '',
                'def write(path, payload):',
                "    with path.open('w', encoding='utf-8') as handle:",
                '        line = json.dumps(payload) + "\\n"',
                '        handle.write(line)',
            ]
        )
        + '\n',
    )

    issues = module._collect_issues(tmp_path)  # noqa: SLF001

    assert issues == [
        'scripts/run/run_report.py:4: direct text file handle open via path.open(...)',
        'scripts/run/run_report.py:6: direct JSON file write via handle.write(json.dumps(...))',
    ]


def test_collect_issues_flags_handle_write_json_dumps_for_fdopen_handle(tmp_path: Path) -> None:
    _write_python_file(
        tmp_path,
        'scripts/run/run_report.py',
        '\n'.join(
            [
                'import json',
                'import os',
                '',
                'def write(fd, payload):',
                "    with os.fdopen(fd, 'w', encoding='utf-8') as handle:",
                '        line = json.dumps(payload) + "\\n"',
                '        handle.write(line)',
            ]
        )
        + '\n',
    )

    issues = module._collect_issues(tmp_path)  # noqa: SLF001

    assert issues == [
        'scripts/run/run_report.py:7: direct JSON file write via handle.write(json.dumps(...))'
    ]


def test_collect_issues_flags_json_dump_for_file_handle(tmp_path: Path) -> None:
    _write_python_file(
        tmp_path,
        'scripts/run/run_report.py',
        '\n'.join(
            [
                'import json',
                '',
                'def write(path, payload):',
                "    with open(path, 'w', encoding='utf-8') as handle:",
                '        json.dump(payload, handle)',
            ]
        )
        + '\n',
    )

    issues = module._collect_issues(tmp_path)  # noqa: SLF001

    assert issues == [
        'scripts/run/run_report.py:4: direct text file handle open via open(...)',
        'scripts/run/run_report.py:5: direct JSON file write via json.dump(...)',
    ]


def test_collect_issues_allows_canonical_json_writers(tmp_path: Path) -> None:
    _write_python_file(
        tmp_path,
        'scripts/run/run_report.py',
        '\n'.join(
            [
                'from di_effect_stdlib.config.loaders.files import append_jsonl_mapping',
                'from di_effect_stdlib.config.loaders.files import write_json_mapping',
                '',
                'def write(path, payload):',
                '    write_json_mapping(path, payload)',
                '    append_jsonl_mapping(path, payload)',
            ]
        )
        + '\n',
    )

    issues = module._collect_issues(tmp_path)  # noqa: SLF001

    assert issues == []


def test_collect_issues_ignores_non_file_handle_json_write(tmp_path: Path) -> None:
    _write_python_file(
        tmp_path,
        'scripts/run/run_report.py',
        '\n'.join(
            [
                'import io',
                'import json',
                '',
                'def write(payload):',
                '    handle = io.StringIO()',
                '    handle.write(json.dumps(payload))',
            ]
        )
        + '\n',
    )

    issues = module._collect_issues(tmp_path)  # noqa: SLF001

    assert issues == []


def test_collect_issues_flags_direct_json_mapping_load_in_single_agent_orchestrator(
    tmp_path: Path,
) -> None:
    _write_python_file(
        tmp_path,
        'scripts/maintenance/run_single_agent_orchestrator.py',
        '\n'.join(
            [
                'import json',
                '',
                'def load(path):',
                "    return json.loads(path.read_text(encoding='utf-8'))",
            ]
        )
        + '\n',
    )

    issues = module._collect_issues(tmp_path)  # noqa: SLF001

    assert issues == [
        'scripts/maintenance/run_single_agent_orchestrator.py:4: '
        'direct text file read via path.read_text(...)',
        'scripts/maintenance/run_single_agent_orchestrator.py:4: '
        'direct JSON file parse via json.loads(...)',
    ]


def test_collect_issues_flags_test_json_parse_from_cli_result_output(tmp_path: Path) -> None:
    _write_python_file(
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

    issues = module._collect_issues(tmp_path)  # noqa: SLF001

    assert issues == [
        'tests/unit/test_cli_result.py:5: test JSON boundary parse via json.loads(...)'
    ]


def test_collect_issues_flags_test_json_parse_from_captured_output_alias(tmp_path: Path) -> None:
    _write_python_file(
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

    issues = module._collect_issues(tmp_path)  # noqa: SLF001

    assert issues == ['tests/unit/test_capture.py:5: test JSON boundary parse via json.loads(...)']


def test_collect_issues_flags_test_json_parse_from_decoded_http_body(tmp_path: Path) -> None:
    _write_python_file(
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

    issues = module._collect_issues(tmp_path)  # noqa: SLF001

    assert issues == [
        'tests/integration/test_http.py:4: test JSON boundary parse via json.loads(...)'
    ]


def test_collect_issues_flags_test_json_parse_from_splitlines_buffer(tmp_path: Path) -> None:
    _write_python_file(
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

    issues = module._collect_issues(tmp_path)  # noqa: SLF001

    assert issues == ['tests/unit/test_jsonl.py:5: test JSON boundary parse via json.loads(...)']


def test_collect_issues_allows_test_json_helper_for_boundary_text(tmp_path: Path) -> None:
    _write_python_file(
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

    issues = module._collect_issues(tmp_path)  # noqa: SLF001

    assert issues == []


def test_collect_issues_allows_test_json_helper_for_boundary_file(tmp_path: Path) -> None:
    _write_python_file(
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

    issues = module._collect_issues(tmp_path)  # noqa: SLF001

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
        module._collect_issues(tmp_path)  # noqa: SLF001


def test_collect_issues_flags_test_toml_parse_from_path_read_text(tmp_path: Path) -> None:
    _write_python_file(
        tmp_path,
        'tests/unit/test_profile.py',
        '\n'.join(
            [
                'from di_effect_compat.toml import tomllib',
                '',
                'def test_parse(path):',
                "    return tomllib.loads(path.read_text(encoding='utf-8'))",
            ]
        )
        + '\n',
    )

    issues = module._collect_issues(tmp_path)  # noqa: SLF001

    assert issues == [
        'tests/unit/test_profile.py:4: test TOML boundary parse via tomllib.loads(...)'
    ]


def test_collect_issues_flags_test_toml_parse_from_read_text_helper(tmp_path: Path) -> None:
    _write_python_file(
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

    issues = module._collect_issues(tmp_path)  # noqa: SLF001

    assert issues == [
        'tests/unit/test_contracts.py:5: test TOML boundary parse via tomllib.loads(...)'
    ]


def test_collect_issues_allows_test_toml_canonical_loader(tmp_path: Path) -> None:
    _write_python_file(
        tmp_path,
        'tests/unit/test_profile.py',
        '\n'.join(
            [
                'from di_effect_stdlib.config.loaders.files import load_toml_mapping',
                '',
                'def test_parse(path):',
                '    return load_toml_mapping(path)',
            ]
        )
        + '\n',
    )

    issues = module._collect_issues(tmp_path)  # noqa: SLF001

    assert issues == []
