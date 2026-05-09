"""Tests for text-boundary usage collection over repository JSON document flows."""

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

RUN_REPORT_PATH = 'packages/di-effect-tooling/src/di_effect_tooling/repo/commands/run/run_report.py'
JSON_LOAD_LINES = [
    'import json',
    '',
    'def load(path):',
    "    return json.loads(path.read_text(encoding='utf-8'))",
]
JSON_LOAD_ISSUES = (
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
            'packages/di-effect-tooling/src/di_effect_tooling/python/cli/ty.py',
            JSON_LOAD_LINES,
            JSON_LOAD_ISSUES,
            id='run-ty-json-document-load',
        ),
        pytest.param(
            'packages/di-effect-tooling/src/di_effect_tooling/repo/policy/checks/cli/'
            'governance/policy/authority/principles.py',
            JSON_LOAD_LINES,
            JSON_LOAD_ISSUES,
            id='governance-principles-json-document-load',
        ),
        pytest.param(
            'packages/di-effect-orchestration/src/di_effect_orchestration/xcom.py',
            JSON_LOAD_LINES,
            JSON_LOAD_ISSUES,
            id='xcom-json-document-load',
        ),
        pytest.param(
            'packages/di-effect-tooling/src/di_effect_tooling/lint/cli/deptry.py',
            JSON_LOAD_LINES,
            JSON_LOAD_ISSUES,
            id='deptry-json-document-load',
        ),
        pytest.param(
            'packages/di-effect-tooling/src/di_effect_tooling/python/cli/ty.py',
            [
                'from di_effect_stdlib.config.loaders.formats.json import load_json_document',
                '',
                'def load(path):',
                '    return load_json_document(path)',
            ],
            (),
            id='canonical-json-document-helper',
        ),
        pytest.param(
            'examples/demo.py',
            [
                'from di_effect_stdlib.config.loaders.formats.json_files import write_json_mapping',
                '',
                'def write(path, payload):',
                '    return write_json_mapping(path, payload)',
            ],
            (
                '1:retired loader helper module import via '
                'di_effect_stdlib.config.loaders.formats.json_files',
            ),
            id='retired-json-files-import',
        ),
        pytest.param(
            'tests/unit/test_report.py',
            [
                'import di_effect_stdlib.config.loaders.formats.jsonl_files as jsonl_files',
                '',
                'def write(path, payload):',
                '    return jsonl_files.append_jsonl_mapping(path, payload)',
            ],
            (
                '1:retired loader helper module import via '
                'di_effect_stdlib.config.loaders.formats.jsonl_files',
            ),
            id='retired-jsonl-files-import',
        ),
        pytest.param(
            RUN_REPORT_PATH,
            [
                'import json',
                '',
                'def write(path, payload):',
                "    path.write_text(json.dumps(payload), encoding='utf-8')",
            ],
            (
                'direct text file write via path.write_text(...)',
                'direct JSON file write via path.write_text(json.dumps(...))',
            ),
            id='json-path-write-text',
        ),
        pytest.param(
            'tests/unit/test_report.py',
            [
                'import json',
                '',
                'def write(path, payload):',
                "    path.write_text(json.dumps(payload), encoding='utf-8')",
            ],
            ('direct JSON file write via path.write_text(json.dumps(...))',),
            id='json-path-write-text-tests-root',
        ),
        pytest.param(
            'examples/demo.py',
            [
                'import json',
                '',
                'def write(path, payload):',
                "    path.write_text(json.dumps(payload), encoding='utf-8')",
            ],
            (
                'direct text file write via path.write_text(...)',
                'direct JSON file write via path.write_text(json.dumps(...))',
            ),
            id='json-path-write-text-examples-root',
        ),
        pytest.param(
            RUN_REPORT_PATH,
            [
                'import json',
                '',
                'def write(path, payload):',
                '    text = json.dumps(payload) + "\\n"',
                "    path.write_text(text, encoding='utf-8')",
            ],
            (
                '5:direct text file write via path.write_text(...)',
                '5:direct JSON file write via path.write_text(json.dumps(...))',
            ),
            id='tainted-json-path-write-text',
        ),
        pytest.param(
            RUN_REPORT_PATH,
            [
                'import json',
                'from di_effect_stdlib.io.text import write_text',
                '',
                'def write(path, payload):',
                "    write_text(path, json.dumps(payload), encoding='utf-8')",
            ],
            ('5:direct JSON file write via write_text(json.dumps(...))',),
            id='json-helper-write-text',
        ),
        pytest.param(
            RUN_REPORT_PATH,
            [
                'import json',
                'from di_effect_stdlib.io.text import write_text',
                '',
                'def write(path, payload):',
                '    content = json.dumps(payload) + "\\n"',
                "    write_text(path, content, encoding='utf-8')",
            ],
            ('6:direct JSON file write via write_text(json.dumps(...))',),
            id='tainted-json-helper-write-text',
        ),
        pytest.param(
            RUN_REPORT_PATH,
            [
                'import json',
                '',
                'def write(path, payload):',
                "    with path.open('w', encoding='utf-8') as handle:",
                '        line = json.dumps(payload) + "\\n"',
                '        handle.write(line)',
            ],
            (
                '4:direct text file handle open via path.open(...)',
                '6:direct JSON file write via handle.write(json.dumps(...))',
            ),
            id='json-dumps-handle-write',
        ),
        pytest.param(
            RUN_REPORT_PATH,
            [
                'import json',
                'import os',
                '',
                'def write(fd, payload):',
                "    with os.fdopen(fd, 'w', encoding='utf-8') as handle:",
                '        line = json.dumps(payload) + "\\n"',
                '        handle.write(line)',
            ],
            ('7:direct JSON file write via handle.write(json.dumps(...))',),
            id='json-dumps-fdopen-handle-write',
        ),
        pytest.param(
            RUN_REPORT_PATH,
            [
                'import json',
                '',
                'def write(path, payload):',
                "    with open(path, 'w', encoding='utf-8') as handle:",
                '        json.dump(payload, handle)',
            ],
            (
                '4:direct text file handle open via open(...)',
                '5:direct JSON file write via json.dump(...)',
            ),
            id='json-dump-file-handle',
        ),
        pytest.param(
            RUN_REPORT_PATH,
            [
                'from di_effect_stdlib.config.loaders.formats.jsonl import append_jsonl_mapping',
                'from di_effect_stdlib.config.loaders.formats.json import write_json_mapping',
                '',
                'def write(path, payload):',
                '    write_json_mapping(path, payload)',
                '    append_jsonl_mapping(path, payload)',
            ],
            (),
            id='canonical-json-writers',
        ),
        pytest.param(
            RUN_REPORT_PATH,
            [
                'import io',
                'import json',
                '',
                'def write(payload):',
                '    handle = io.StringIO()',
                '    handle.write(json.dumps(payload))',
            ],
            (),
            id='non-file-handle-json-write',
        ),
        pytest.param(
            'packages/di-effect-tooling/src/di_effect_tooling/repo/autonomy/runtime/'
            'single_agent/__main__.py',
            JSON_LOAD_LINES,
            JSON_LOAD_ISSUES,
            id='single-agent-orchestrator-json-load',
        ),
    ],
)
def test_collect_issues_for_json_document_cases(
    tmp_path: Path,
    rel_path: str,
    lines: Sequence[str],
    expected: Sequence[str],
) -> None:
    assert_source_issues(tmp_path, rel_path, lines, issues(rel_path, *expected))
