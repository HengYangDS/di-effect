"""Tests for scripts.sync.sync_mcp_examples."""

# ============================================================================
# Imports
# ============================================================================

import json
from pathlib import Path

from di_effect_stdlib.io.text import write_text
from scripts.sync import sync_mcp_examples

# ============================================================================
# Tests
# ============================================================================


def _seed_docs_memory_sources(tmp_path: Path) -> None:
    docs_path = tmp_path / sync_mcp_examples.PKGDATA_MCP_DIR / sync_mcp_examples.DOCS_SHARED_FILE
    memory_base_path = (
        tmp_path / sync_mcp_examples.PKGDATA_MCP_DIR / sync_mcp_examples.MEMORY_BASE_SHARED_FILE
    )
    memory_path = (
        tmp_path / sync_mcp_examples.PKGDATA_MCP_DIR / sync_mcp_examples.MEMORY_SHARED_FILE
    )
    docs_path.parent.mkdir(parents=True, exist_ok=True)
    write_text(
        docs_path,
        json.dumps({'mcpServers': {'context7': {'command': 'npx'}}}, indent=2),
        encoding='utf-8',
        ensure_parent=True,
    )
    write_text(
        memory_base_path,
        json.dumps({'mcpServers': {'memory-lite': {'command': 'npx'}}}, indent=2),
        encoding='utf-8',
        ensure_parent=True,
    )
    write_text(
        memory_path,
        json.dumps({'mcpServers': {'memory': {'command': 'npx'}}}, indent=2),
        encoding='utf-8',
        ensure_parent=True,
    )


def test_resolve_example_target_path():
    target = sync_mcp_examples._resolve_example_target_path('mcp.docs.shared.json')  # noqa: SLF001
    assert target.as_posix() == 'tools/mcp/mcp.docs.shared.example.json'
    target = sync_mcp_examples._resolve_example_target_path('mcp.json')  # noqa: SLF001
    assert target.as_posix() == 'tools/mcp/mcp.example.json'


def test_discover_example_source_files(tmp_path: Path):
    source_dir = tmp_path / sync_mcp_examples.PKGDATA_MCP_DIR
    source_dir.mkdir(parents=True, exist_ok=True)
    write_text(
        source_dir / 'mcp.json',
        json.dumps({'mcpServers': {'a': {'command': 'python'}}}, indent=2),
        encoding='utf-8',
        ensure_parent=True,
    )
    write_text(
        source_dir / 'mcp.shared.json',
        json.dumps({'mcpServers': {'b': {'command': 'python'}}}, indent=2),
        encoding='utf-8',
        ensure_parent=True,
    )
    write_text(
        source_dir / 'ignore.txt',
        'skip',
        encoding='utf-8',
        ensure_parent=True,
    )
    discovered = sync_mcp_examples._discover_example_source_files(tmp_path)  # noqa: SLF001
    assert tuple(discovered) == ('mcp.json', 'mcp.shared.json')


def test_replace_placeholders_recursively():
    payload = {
        'env': {
            'CONTEXT7_API_KEY': '${CONTEXT7_API_KEY}',
            'UNKNOWN': '${UNMAPPED_PLACEHOLDER}',
            'YOUTRACK_MCP_AUTH_HEADER': '${YOUTRACK_MCP_AUTH_HEADER}',
        },
        'args': ['${MYSQL_CONNECTION_STRING}', '${YOUTRACK_MCP_URL}', 'raw'],
    }
    rendered = sync_mcp_examples._replace_placeholders(  # noqa: SLF001
        payload,
        dict(sync_mcp_examples.PLACEHOLDER_SAMPLE_VALUES),
    )
    assert rendered['env']['CONTEXT7_API_KEY'] == 'replace_with_context7_api_key'
    assert rendered['env']['UNKNOWN'] == '${UNMAPPED_PLACEHOLDER}'
    assert rendered['env']['YOUTRACK_MCP_AUTH_HEADER'] == 'Bearer replace_with_youtrack_token'
    assert rendered['args'][0] == 'localhost:3306/analytics'
    assert rendered['args'][1] == 'http://localhost:8081/mcp'


def test_sync_examples_writes_and_check_passes(tmp_path: Path):
    _seed_docs_memory_sources(tmp_path)
    source_name = 'mcp.docs.shared.json'
    source_path = tmp_path / sync_mcp_examples.PKGDATA_MCP_DIR / source_name
    source_path.parent.mkdir(parents=True, exist_ok=True)
    source_payload = {
        '_comment': 'Docs overlay additions.',
        'mcpServers': {
            'context7': {'env': {'CONTEXT7_API_KEY': '${CONTEXT7_API_KEY}'}},
            'docs-mcp-server': {
                'command': 'npx',
                'args': [
                    '-y',
                    '@arabold/docs-mcp-server@2.0.4',
                    'mcp',
                    '--protocol',
                    'stdio',
                    '--read-only',
                    '--store-path',
                    '${REPO_ROOT}/var/tools/mcp/docs',
                ],
            },
        },
    }
    write_text(
        source_path, json.dumps(source_payload, indent=2), encoding='utf-8', ensure_parent=True
    )

    assert (
        sync_mcp_examples._sync_examples(  # noqa: SLF001
            tmp_path,
            check=False,
            source_files=(source_name,),
            sample_values=dict(sync_mcp_examples.PLACEHOLDER_SAMPLE_VALUES),
        )
        == 0
    )

    target_path = tmp_path / sync_mcp_examples._resolve_example_target_path(source_name)  # noqa: SLF001
    target_payload = json.loads(target_path.read_text(encoding='utf-8'))
    assert target_payload['mcpServers']['context7']['env']['CONTEXT7_API_KEY'] == (
        'replace_with_context7_api_key'
    )
    assert target_payload['_comment'].startswith('Generated from ')

    assert (
        sync_mcp_examples._sync_examples(  # noqa: SLF001
            tmp_path,
            check=True,
            source_files=(source_name,),
            sample_values=dict(sync_mcp_examples.PLACEHOLDER_SAMPLE_VALUES),
        )
        == 0
    )


def test_sync_examples_check_detects_drift(tmp_path: Path):
    _seed_docs_memory_sources(tmp_path)
    source_name = 'mcp.skills.shared.json'
    source_path = tmp_path / sync_mcp_examples.PKGDATA_MCP_DIR / source_name
    target_path = tmp_path / sync_mcp_examples._resolve_example_target_path(source_name)  # noqa: SLF001
    source_path.parent.mkdir(parents=True, exist_ok=True)
    target_path.parent.mkdir(parents=True, exist_ok=True)

    source_path.write_text(
        json.dumps(
            {
                '_comment': 'Skills overlay additions.',
                'mcpServers': {
                    'skills-search': {'command': 'npx', 'args': ['-y', 'skills-search-mcp@0.2.0']}
                },
            },
            indent=2,
        ),
        encoding='utf-8',
    )
    write_text(target_path, '{}\n', encoding='utf-8', ensure_parent=True)

    assert (
        sync_mcp_examples._sync_examples(  # noqa: SLF001
            tmp_path,
            check=True,
            source_files=(source_name,),
            sample_values=dict(sync_mcp_examples.PLACEHOLDER_SAMPLE_VALUES),
        )
        == 1
    )


def test_sync_legacy_docs_memory_example_merges_segment_sources(tmp_path: Path):
    docs_path = tmp_path / sync_mcp_examples.PKGDATA_MCP_DIR / sync_mcp_examples.DOCS_SHARED_FILE
    memory_base_path = (
        tmp_path / sync_mcp_examples.PKGDATA_MCP_DIR / sync_mcp_examples.MEMORY_BASE_SHARED_FILE
    )
    memory_path = (
        tmp_path / sync_mcp_examples.PKGDATA_MCP_DIR / sync_mcp_examples.MEMORY_SHARED_FILE
    )
    legacy_path = (
        tmp_path / sync_mcp_examples.TOOLS_MCP_DIR / sync_mcp_examples.DOCS_MEMORY_LEGACY_EXAMPLE
    )
    docs_path.parent.mkdir(parents=True, exist_ok=True)
    write_text(
        docs_path,
        json.dumps({'mcpServers': {'context7': {'command': 'npx'}}}, indent=2),
        encoding='utf-8',
        ensure_parent=True,
    )
    write_text(
        memory_base_path,
        json.dumps({'mcpServers': {'memory-lite': {'command': 'npx'}}}, indent=2),
        encoding='utf-8',
        ensure_parent=True,
    )
    write_text(
        memory_path,
        json.dumps({'mcpServers': {'memory': {'command': 'npx'}}}, indent=2),
        encoding='utf-8',
        ensure_parent=True,
    )

    stale, updated = sync_mcp_examples._sync_legacy_docs_memory_example(  # noqa: SLF001
        tmp_path,
        check=False,
        sample_values=dict(sync_mcp_examples.PLACEHOLDER_SAMPLE_VALUES),
    )
    assert stale is None
    assert updated == legacy_path.resolve()
    payload = json.loads(legacy_path.read_text(encoding='utf-8'))
    assert 'Generated from' in payload['_comment']
    assert list(payload['mcpServers']) == ['context7', 'memory-lite', 'memory']

    stale, updated = sync_mcp_examples._sync_legacy_docs_memory_example(  # noqa: SLF001
        tmp_path,
        check=True,
        sample_values=dict(sync_mcp_examples.PLACEHOLDER_SAMPLE_VALUES),
    )
    assert stale is None
    assert updated is None


def test_build_placeholder_sample_values_reads_tools_env_example(tmp_path: Path):
    env_path = tmp_path / sync_mcp_examples.TOOLS_ENV_EXAMPLE_REL_PATH
    env_path.parent.mkdir(parents=True, exist_ok=True)
    env_path.write_text('YOUTRACK_MCP_URL=http://localhost:9099/mcp\n', encoding='utf-8')

    values = sync_mcp_examples._build_placeholder_sample_values(tmp_path)  # noqa: SLF001
    assert values['YOUTRACK_MCP_URL'] == 'http://localhost:9099/mcp'
