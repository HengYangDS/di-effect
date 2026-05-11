"""Tests for text-boundary usage collection over repository boundary reads."""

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
    issues,
)

# ============================================================================
# Test Data
# ============================================================================

CHECK_LINES_PATH = (
    'packages/di-effect-tooling/src/di_effect_tooling/repo/commands/checks/check_lines.py'
)
RUN_REPORT_PATH = 'packages/di-effect-tooling/src/di_effect_tooling/repo/commands/run/run_report.py'
PKGDATA_ACCESS_PATH = (
    'packages/di-effect-tooling/src/di_effect_tooling/mcp/runtime/templating/pkgdata_access.py'
)
JSON_MAPPING_LOAD_LINES = [
    'import json',
    '',
    'def load(path):',
    "    return json.loads(path.read_text(encoding='utf-8'))",
]
JSON_MAPPING_LOAD_ISSUES = (
    'direct text file read via path.read_text(...)',
    'direct JSON file parse via json.loads(...)',
)

# ============================================================================
# Tests
# ============================================================================


@pytest.mark.parametrize(
    ('rel_path', 'lines', 'expected'),
    [
        pytest.param(
            'packages/di-effect-tooling/src/di_effect_tooling/repo/control_plane/checks/'
            'runtime/handoff_recovery.py',
            JSON_MAPPING_LOAD_LINES,
            JSON_MAPPING_LOAD_ISSUES,
            id='handoff-contract-json-load',
        ),
        pytest.param(
            'packages/di-effect-tooling/src/di_effect_tooling/repo/opportunity/refactor/tuning/'
            'sync_policy.py',
            JSON_MAPPING_LOAD_LINES,
            JSON_MAPPING_LOAD_ISSUES,
            id='refactor-sync-policy-json-load',
        ),
        pytest.param(
            'packages/di-effect-tooling/src/di_effect_tooling/repo/commands/maintenance/'
            'normalize/layout/module.py',
            JSON_MAPPING_LOAD_LINES,
            JSON_MAPPING_LOAD_ISSUES,
            id='normalize-module-layout-json-load',
        ),
        pytest.param(
            'packages/di-effect-data/src/di_effect_data/checkpoints/stores.py',
            JSON_MAPPING_LOAD_LINES,
            JSON_MAPPING_LOAD_ISSUES,
            id='file-checkpoint-store-json-load',
        ),
        pytest.param(
            'packages/di-effect-tooling/src/di_effect_tooling/repo/workspace/ide/control.py',
            [
                'import json',
                '',
                'def load(path):',
                "    raw = path.read_text(encoding='utf-8')",
                '    return json.loads(raw)',
            ],
            (
                'direct text file read via path.read_text(...)',
                '5:direct JSON file parse via json.loads(...)',
            ),
            id='workspace-ide-control-json-load',
        ),
        pytest.param(
            RUN_REPORT_PATH,
            [
                'import json',
                'from di_effect_stdlib.io.text import read_text',
                '',
                'def load(path):',
                "    content = read_text(path, encoding='utf-8')",
                '    return json.loads(content)',
            ],
            ('6:direct JSON file parse via json.loads(...)',),
            id='json-parse-from-read-text-helper',
        ),
        pytest.param(
            CHECK_LINES_PATH,
            [
                'from di_effect_stdlib.io.text import read_text',
                '',
                'def collect(path):',
                "    return read_text(path, encoding='utf-8').splitlines()",
            ],
            ('direct line read via read_text(...).splitlines()',),
            id='read-text-splitlines',
        ),
        pytest.param(
            CHECK_LINES_PATH,
            [
                'def collect(path):',
                "    return path.read_text(encoding='utf-8')",
            ],
            ('2:direct text file read via path.read_text(...)',),
            id='path-read-text',
        ),
        pytest.param(
            CHECK_LINES_PATH,
            [
                'def store(path, payload):',
                "    path.write_text(payload, encoding='utf-8')",
            ],
            ('2:direct text file write via path.write_text(...)',),
            id='path-write-text',
        ),
        pytest.param(
            CHECK_LINES_PATH,
            [
                'def collect(path):',
                "    with path.open('r', encoding='utf-8') as handle:",
                '        return handle.read()',
            ],
            ('2:direct text file handle open via path.open(...)',),
            id='path-open-text-handle',
        ),
        pytest.param(
            CHECK_LINES_PATH,
            [
                'def collect(path):',
                "    with open(path, encoding='utf-8') as handle:",
                '        return handle.read()',
            ],
            ('2:direct text file handle open via open(...)',),
            id='builtin-open-text-handle',
        ),
        pytest.param(
            CHECK_LINES_PATH,
            [
                'def collect(path):',
                "    return path.read_text(encoding='utf-8').splitlines()",
            ],
            (
                '2:direct text file read via path.read_text(...)',
                '2:direct line read via path.read_text(...).splitlines()',
            ),
            id='path-read-text-splitlines',
        ),
        pytest.param(
            CHECK_LINES_PATH,
            [
                'from di_effect_stdlib.io.text import read_text',
                '',
                'def collect(path):',
                "    raw = read_text(path, encoding='utf-8')",
                '    return raw.splitlines()',
            ],
            ('5:line read via variable sourced from read_text(...)',),
            id='read-text-taint-chain',
        ),
        pytest.param(
            CHECK_LINES_PATH,
            [
                'def collect(path):',
                "    raw = path.read_text(encoding='utf-8')",
                '    return raw.splitlines()',
            ],
            (
                '2:direct text file read via path.read_text(...)',
                '3:line read via variable sourced from path.read_text(...)',
            ),
            id='path-read-text-taint-chain',
        ),
        pytest.param(
            CHECK_LINES_PATH,
            [
                'def collect(stdout):',
                '    raw = stdout',
                '    return raw.splitlines()',
            ],
            (),
            id='non-file-backed-splitlines',
        ),
        pytest.param(
            CHECK_LINES_PATH,
            [
                'from di_effect_stdlib.io.text import read_lines',
                '',
                'def collect(path):',
                "    return read_lines(path, encoding='utf-8')",
            ],
            (),
            id='canonical-read-lines',
        ),
        pytest.param(
            CHECK_LINES_PATH,
            [
                'from di_effect_stdlib.io.text import open_text',
                '',
                'def collect(path):',
                "    with open_text(path, encoding='utf-8') as handle:",
                '        return handle.read()',
            ],
            (),
            id='canonical-open-text',
        ),
        pytest.param(
            '.githooks/pre-push',
            [
                '#!/usr/bin/env python',
                'from _hook.repo.loading import load_stdlib_text_module',
                '',
                'def collect(path):',
                '    text_module = load_stdlib_text_module()',
                "    return text_module.read_text(path, encoding='utf-8')",
            ],
            (),
            id='hook-loaded-canonical-text-module',
        ),
        pytest.param(
            '.githooks/pre-push',
            [
                '#!/usr/bin/env python',
                'from _hook.repo.loading import load_stdlib_text_module',
                '',
                'def collect(path):',
                "    with load_stdlib_text_module().open_text(path, encoding='utf-8') as handle:",
                '        return handle.read()',
            ],
            (),
            id='hook-loaded-canonical-open-text',
        ),
        pytest.param(
            PKGDATA_ACCESS_PATH,
            [
                'from di_effect_compat.packaging.resources import files',
                '',
                'def read_text_resource(name):',
                "    resource = files('di_effect_tooling').joinpath('pkgdata', name)",
                "    return resource.read_text(encoding='utf-8')",
            ],
            ('5:direct text file read via path.read_text(...)',),
            id='resource-read-text',
        ),
        pytest.param(
            PKGDATA_ACCESS_PATH,
            [
                'from di_effect_compat.packaging.resources import files',
                'from di_effect_stdlib.io.text import read_text',
                '',
                'def read_text_resource(name):',
                "    resource = files('di_effect_tooling').joinpath('pkgdata', name)",
                "    return read_text(resource, encoding='utf-8')",
            ],
            (),
            id='canonical-resource-read-text',
        ),
        pytest.param(
            'packages/di-effect-data/src/di_effect_data/metadata/registry/loader.py',
            [
                'from di_effect_compat.packaging.resources import files',
                'from di_effect_stdlib.config.loaders.formats.toml import load_toml_mapping',
                '',
                'def load_registry():',
                "    resource = files('di_effect_data').joinpath('registry.toml')",
                "    return load_toml_mapping(resource, encoding='utf-8')",
            ],
            (),
            id='canonical-resource-toml-loader',
        ),
        pytest.param(
            RUN_REPORT_PATH,
            [
                'import json',
                '',
                'def load(path):',
                "    return json.loads(path.read_text(encoding='utf-8').splitlines()[-1])",
            ],
            (
                '4:direct text file read via path.read_text(...)',
                '4:direct line read via path.read_text(...).splitlines()',
                '4:direct JSON file parse via json.loads(...)',
            ),
            id='jsonl-parse-from-splitlines-expression',
        ),
        pytest.param(
            RUN_REPORT_PATH,
            [
                'import json',
                '',
                'def load(path):',
                "    raw = path.read_text(encoding='utf-8')",
                '    lines = raw.splitlines()',
                '    return json.loads(lines[-1])',
            ],
            (
                '4:direct text file read via path.read_text(...)',
                '5:line read via variable sourced from path.read_text(...)',
                '6:direct JSON file parse via json.loads(...)',
            ),
            id='jsonl-parse-from-splitlines-taint-chain',
        ),
        pytest.param(
            'packages/di-effect-tooling/src/di_effect_tooling/workflow/jsonio.py',
            [
                'from di_effect_stdlib.config.loaders.formats.json import load_json_mapping',
                '',
                'def load(path):',
                '    return load_json_mapping(path)',
            ],
            (),
            id='canonical-workflow-json-mapping-helper',
        ),
    ],
)
def test_collect_issues_for_repo_boundary_cases(
    tmp_path: Path,
    rel_path: str,
    lines: Sequence[str],
    expected: Sequence[str],
) -> None:
    assert_source_issues(tmp_path, rel_path, lines, issues(rel_path, *expected))
