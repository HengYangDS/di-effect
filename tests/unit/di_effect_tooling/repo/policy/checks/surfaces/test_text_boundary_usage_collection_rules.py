"""Tests for text-boundary usage collection rule surfaces."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import Sequence

import pytest

from tests.unit.di_effect_tooling.repo.policy.checks.surfaces._text_boundary_usage_collection_test_support import (
    assert_source_issues,
)
from tests.unit.di_effect_tooling.repo.policy.checks.surfaces._text_boundary_usage_collection_test_support import (
    issue,
)
from tests.unit.di_effect_tooling.repo.policy.checks.surfaces._text_boundary_usage_collection_test_support import (
    issues,
)
from tests.unit.di_effect_tooling.repo.policy.checks.surfaces._text_boundary_usage_collection_test_support import (
    module,
)
from tests.unit.di_effect_tooling.repo.policy.checks.surfaces._text_boundary_usage_collection_test_support import (
    write_python_file,
)

# ============================================================================
# Tests
# ============================================================================


def test_direct_text_io_allowlist_is_empty() -> None:
    assert set() == module.DIRECT_TEXT_IO_ALLOWED_PATHS


def test_direct_text_handle_allowlist_is_single_bootstrap_boundary() -> None:
    assert {
        Path('packages/di-effect-stdlib/src/di_effect_stdlib/io/text.py'),
        Path('.githooks/_hook/repo/env.py'),
    } == module.DIRECT_TEXT_HANDLE_ALLOWED_PATHS


@pytest.mark.parametrize(
    ('rel_path', 'lines', 'expected'),
    [
        pytest.param(
            'packages/di-effect-tooling/src/di_effect_tooling/repo/policy/runtime/loading.py',
            ['import tomllib'],
            ('1:direct TOML parser import via tomllib',),
            id='tomllib-import-policy-loader',
        ),
        pytest.param(
            'packages/di-effect-data/src/di_effect_data/metadata/registry/loader.py',
            ['from di_effect_compat.packaging.toml import tomllib'],
            ('1:direct TOML parser import from di_effect_compat.packaging.toml: tomllib',),
            id='tomllib-import-metadata-registry',
        ),
        pytest.param(
            'packages/di-effect-tooling/src/di_effect_tooling/repo/policy/checks/cli/'
            'boundaries/execution/boundary.py',
            [
                'def load(payload: str):',
                '    return tomllib.loads(payload)',
            ],
            ('2:direct TOML parser call via tomllib.loads',),
            id='tomllib-call-execution-boundary',
        ),
        pytest.param(
            'packages/di-effect-tooling/src/di_effect_tooling/repo/commands/demo.py',
            [
                'def decode(payload: bytes):',
                '    return payload.decode("utf-8", errors="replace")',
            ],
            ('2:direct bytes decode via value.decode(..., errors="replace")',),
            id='lossy-bytes-decode',
        ),
        pytest.param(
            'packages/di-effect-tooling/src/di_effect_tooling/repo/commands/demo.py',
            [
                'from di_effect_tooling.process.commands.execution.run import run_command',
                '',
                'def run():',
                '    return run_command(["git", "status"], encoding="utf-8", errors="replace")',
            ],
            ('direct text-boundary call with errors="replace"',),
            id='lossy-errors-keyword',
        ),
        pytest.param(
            'packages/di-effect-tooling/src/di_effect_tooling/repo/commands/demo.py',
            [
                'from di_effect_tooling.process.commands.results.access import EXTERNAL_TEXT_ERRORS',
                'from di_effect_tooling.process.commands.results.access import decode_external_text',
                'from di_effect_tooling.process.commands.execution.run import run_command',
                '',
                'def decode(payload: bytes):',
                '    return decode_external_text(payload)',
                '',
                'def run():',
                '    return run_command(["git", "status"], encoding="utf-8", errors=EXTERNAL_TEXT_ERRORS)',
            ],
            (),
            id='canonical-external-text-helper',
        ),
        pytest.param(
            'notes/sample.py',
            ['import tomllib'],
            (),
            id='python-file-outside-policy-roots',
        ),
        pytest.param(
            'packages/di-effect-stdlib/src/di_effect_stdlib/config/loaders/formats/toml.py',
            [
                'import tomllib',
                '',
                'def parse(payload: str):',
                '    return tomllib.loads(payload)',
            ],
            (),
            id='canonical-tomllib-layer',
        ),
        pytest.param(
            'packages/di-effect-tooling/src/di_effect_tooling/repo/config/format_style/engines/'
            'loading.py',
            [
                'from di_effect_stdlib.config.loaders.formats.toml import load_toml_mapping',
                '',
                'def load(path):',
                '    return load_toml_mapping(path)',
            ],
            (),
            id='canonical-toml-mapping-helper',
        ),
        pytest.param(
            'packages/di-effect-tooling/src/di_effect_tooling/packaging/pyproject_io.py',
            ['from di_effect_stdlib.config.loaders.files import load_toml_file'],
            ('1:retired loader helper module import via di_effect_stdlib.config.loaders.files',),
            id='retired-loader-fixed-reader',
        ),
        pytest.param(
            'packages/di-effect-tooling/src/di_effect_tooling/docs/governance/registry/'
            'validation.py',
            [
                'import di_effect_stdlib.config.loaders.files as loader_files',
                '',
                'def load(path):',
                '    return loader_files.load_toml_file(path)',
            ],
            ('1:retired loader helper module import via di_effect_stdlib.config.loaders.files',),
            id='retired-loader-module-alias',
        ),
        pytest.param(
            'packages/di-effect-tooling/src/di_effect_tooling/repo/commands/maintenance/sample.py',
            ['from di_effect_stdlib.config.loaders.files import load_json_mapping'],
            ('1:retired loader helper module import via di_effect_stdlib.config.loaders.files',),
            id='retired-loader-json-mapping-helper',
        ),
        pytest.param(
            'packages/di-effect-tooling/src/di_effect_tooling/repo/commands/maintenance/sample.py',
            ['from di_effect_stdlib.config.loaders.files import write_json_mapping'],
            ('1:retired loader helper module import via di_effect_stdlib.config.loaders.files',),
            id='retired-loader-json-writer-helper',
        ),
        pytest.param(
            'packages/di-effect-tooling/src/di_effect_tooling/repo/resource/cli/tool/control.py',
            [
                'from di_effect_stdlib.config.loaders.dispatch import build_config_loaders',
                'from di_effect_stdlib.config.loaders.dispatch import load_config_file',
                '',
                'def load(path):',
                '    return load_config_file(path, loaders=build_config_loaders())',
            ],
            (),
            id='dispatch-surface-load-config-file',
        ),
        pytest.param(
            'packages/di-effect-tooling/src/di_effect_tooling/tools/data_map/generation/snapshot.py',
            [
                'from di_effect_stdlib.config.loaders.dispatch import build_config_loaders',
                'from di_effect_stdlib.config.loaders.dispatch import load_config_file',
                '',
                'def load(path):',
                '    return load_config_file(path, loaders=build_config_loaders())',
            ],
            (),
            id='tools-generic-dispatch-surface',
        ),
        pytest.param(
            'packages/di-effect-tooling/src/di_effect_tooling/docs/governance/registry/'
            'validation.py',
            ['from di_effect_stdlib.config.loaders.files import load_json_file'],
            ('1:retired loader helper module import via di_effect_stdlib.config.loaders.files',),
            id='retired-loader-json-file-helper',
        ),
        pytest.param(
            'tools/sample.py',
            [
                'import di_effect_stdlib.config.loaders.files as loader_files',
                '',
                'def load(path):',
                '    return loader_files.load_json_file(path)',
            ],
            ('1:retired loader helper module import via di_effect_stdlib.config.loaders.files',),
            id='retired-loader-json-alias',
        ),
        pytest.param(
            'tools/sample.py',
            [
                'import di_effect_stdlib.config as config',
                '',
                'def load(path):',
                '    return config.loaders.files.load_toml_mapping(path)',
            ],
            ('4:retired loader helper module call via di_effect_stdlib.config.loaders.files',),
            id='retired-loader-config-projection',
        ),
        pytest.param(
            'examples/demo.py',
            [
                'from di_effect_stdlib.config.loaders import formats',
                '',
                'def write(path, payload):',
                '    return formats.json_files.write_json_mapping(path, payload)',
            ],
            (
                '4:retired loader helper module call via '
                'di_effect_stdlib.config.loaders.formats.json_files',
            ),
            id='retired-format-projection',
        ),
        pytest.param(
            'packages/di-effect-tooling/src/di_effect_tooling/repo/commands/maintenance/sample.py',
            ['from di_effect_tooling.workflow.jsonio import load_json_object'],
            (
                '1:fixed JSON mapping reader imports retired workflow jsonio '
                'load_json_object helper',
            ),
            id='retired-workflow-jsonio-import',
        ),
        pytest.param(
            'packages/di-effect-tooling/src/di_effect_tooling/repo/commands/maintenance/sample.py',
            [
                'from di_effect_stdlib.config.loaders.formats.json import write_json_mapping',
                '',
                'def _write_json(path, payload):',
                '    """Write one JSON payload."""',
                '    write_json_mapping(path, payload, ensure_parent=True)',
            ],
            ('3:trivial private writer wrapper around canonical helper write_json_mapping',),
            id='trivial-private-writer-direct-import',
        ),
        pytest.param(
            'tools/sample.py',
            [
                'import di_effect_stdlib.config.loaders.formats.jsonl as jsonl_format',
                '',
                'def _append_event(path, payload):',
                '    jsonl_format.append_jsonl_mapping(path, payload, ensure_parent=True)',
            ],
            ('3:trivial private writer wrapper around canonical helper append_jsonl_mapping',),
            id='trivial-private-writer-module-alias',
        ),
        pytest.param(
            'packages/di-effect-tooling/src/di_effect_tooling/repo/commands/maintenance/sample.py',
            [
                'from di_effect_stdlib.config.loaders.formats.json import write_json_mapping',
                '',
                'def _write_json(path, payload):',
                '    target = path.with_suffix(".json")',
                '    write_json_mapping(target, payload, ensure_parent=True)',
            ],
            (),
            id='nontrivial-private-writer-wrapper',
        ),
        pytest.param(
            'tests/unit/sample.py',
            [
                'def write(tmp_path):',
                "    path = tmp_path / 'config.toml'",
                "    path.write_text('[meta]\\nversion = 1\\n', encoding='utf-8')",
            ],
            ('3:direct TOML file write via path.write_text(...)',),
            id='direct-toml-path-write-text',
        ),
        pytest.param(
            'packages/di-effect-tooling/src/di_effect_tooling/repo/commands/maintenance/sample.py',
            [
                'import di_effect_tooling.workflow.jsonio as workflow_jsonio',
                '',
                'def load(path):',
                '    return workflow_jsonio.load_json_object(path)',
            ],
            ('4:fixed JSON mapping reader uses retired workflow jsonio load_json_object helper',),
            id='retired-workflow-jsonio-module-alias',
        ),
    ],
)
def test_collect_issues_for_rule_surface_cases(
    tmp_path: Path,
    rel_path: str,
    lines: Sequence[str],
    expected: Sequence[str],
) -> None:
    assert_source_issues(tmp_path, rel_path, lines, issues(rel_path, *expected))


def test_collect_issues_collects_extensionless_python_hook_entrypoint(tmp_path: Path) -> None:
    write_python_file(tmp_path, '.githooks/_hook/__init__.py', '')
    write_python_file(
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

    collected = module.collect_text_boundary_usage_issues(tmp_path)  # noqa: SLF001

    assert collected == [
        issue(
            '.githooks/commit-msg',
            2,
            'retired loader helper module import via di_effect_stdlib.config.loaders.files',
        )
    ]


@pytest.mark.parametrize(
    ('rel_path', 'lines', 'expected'),
    [
        pytest.param(
            'tests/unit/sample.py',
            [
                'from di_effect_stdlib.io.text import write_text',
                '',
                'def write(tmp_path):',
                "    write_text(tmp_path / 'pyproject.toml', '[project]\\nname = \"demo\"\\n')",
            ],
            ('4:direct TOML file write via write_text(...)',),
            id='direct-toml-text-helper-write',
        ),
        pytest.param(
            'tests/unit/sample.py',
            [
                'from di_effect_stdlib.config.loaders.formats.toml import write_toml_mapping',
                '',
                'def write(tmp_path):',
                "    write_toml_mapping(tmp_path / 'config.toml', {'meta': {'version': 1}})",
            ],
            (),
            id='canonical-toml-write-helper',
        ),
        pytest.param(
            'tests/unit/sample.py',
            [
                'def write(tmp_path):',
                "    path = tmp_path / 'config.toml'",
                '    # Intentionally invalid TOML: allow_direct_toml_write',
                "    path.write_text('not = [', encoding='utf-8')",
            ],
            (),
            id='invalid-toml-exception-marker',
        ),
    ],
)
def test_collect_toml_file_write_issues_for_rule_surface_cases(
    tmp_path: Path,
    rel_path: str,
    lines: Sequence[str],
    expected: Sequence[str],
) -> None:
    assert_source_issues(
        tmp_path,
        rel_path,
        lines,
        issues(rel_path, *expected),
        collector=module._collect_toml_file_write_issues,  # noqa: SLF001
    )
