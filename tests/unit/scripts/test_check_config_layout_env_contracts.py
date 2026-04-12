"""Tests for config-layout env contract helpers."""

# ============================================================================
# Imports
# ============================================================================

import di_effect_tooling.repo.env as repo_env
from scripts.checks import check_config_layout
from tests._json import write_json_mapping_file

# ============================================================================
# Helpers
# ============================================================================


def _build_tools_env_url(value_key: str, port: int, scheme: str = 'http') -> str:
    """Build one tools env URL from the tracked endpoint contract."""
    for contract in repo_env.TOOLS_ENV_ENDPOINT_PORT_CONTRACTS:
        if contract.get('value_key') != value_key:
            continue
        host = str(contract.get('host') or '').strip()
        path = str(contract.get('path') or '')
        return '{0}://{1}:{2}{3}'.format(scheme, host, port, path)
    message = 'Missing tools env endpoint contract for {0}'.format(value_key)
    raise AssertionError(message)


def _write_tools_env_example_with_sections(path, sections):
    lines = [
        '# ==============================================================================',
        '# Tools Environment Example',
        '# ==============================================================================',
        '',
    ]
    for index, title in enumerate(sections, 1):
        lines.extend(
            [
                '# ==============================================================================',
                f'# {title}',
                '# ==============================================================================',
                f'SECTION_{index}=1',
                '',
            ]
        )
    path.write_text('\n'.join(lines).rstrip('\n') + '\n', encoding='utf-8')


# ============================================================================
# Tests
# ============================================================================


def test_check_tools_shell_env_defaults_reports_tracked_default_duplication(tmp_path):
    env_dir = tmp_path / '.config' / 'env' / 'tools'
    env_dir.mkdir(parents=True, exist_ok=True)
    (env_dir / '.env.tools.example').write_text('A=1\n', encoding='utf-8')

    script_path = tmp_path / 'tools' / 'sample' / 'scripts' / 'run_sample.sh'
    script_path.parent.mkdir(parents=True, exist_ok=True)
    script_path.write_text('VALUE="${A:-1}"\n', encoding='utf-8')

    issues = check_config_layout._check_tools_shell_env_defaults(tmp_path)  # noqa: SLF001
    assert any(
        'Tools env default must live in .config/env/tools/.env.tools.example, not inline in'
        in issue
        and 'tools/sample/scripts/run_sample.sh:1' in issue
        and issue.endswith(': A')
        for issue in issues
    )


def test_check_tools_shell_env_defaults_ignores_internal_runtime_aliases(tmp_path):
    env_dir = tmp_path / '.config' / 'env' / 'tools'
    env_dir.mkdir(parents=True, exist_ok=True)
    (env_dir / '.env.tools.example').write_text('A=1\n', encoding='utf-8')

    script_path = tmp_path / 'tools' / 'sample' / 'scripts' / 'run_sample.sh'
    script_path.parent.mkdir(parents=True, exist_ok=True)
    script_path.write_text('ROOT="${AUTONOMY_REPO_ROOT:-/workspace}"\n', encoding='utf-8')

    issues = check_config_layout._check_tools_shell_env_defaults(tmp_path)  # noqa: SLF001
    assert issues == []


def test_check_tools_python_env_defaults_reports_tracked_literal_default(tmp_path):
    env_dir = tmp_path / '.config' / 'env' / 'tools'
    env_dir.mkdir(parents=True, exist_ok=True)
    (env_dir / '.env.tools.example').write_text(
        'DI_EFFECT_OPENLINEAGE_URL=http://host\n', encoding='utf-8'
    )

    script_path = tmp_path / 'tools' / 'lineage' / 'scripts' / 'emit_openlineage.py'
    script_path.parent.mkdir(parents=True, exist_ok=True)
    default_endpoint = _build_tools_env_url('DI_EFFECT_OPENLINEAGE_URL', 5000)
    script_path.write_text(
        "endpoint = get_env('DI_EFFECT_OPENLINEAGE_URL', default={0!r})\n".format(default_endpoint),
        encoding='utf-8',
    )

    issues = check_config_layout._check_tools_python_env_defaults(tmp_path)  # noqa: SLF001
    assert any(
        'Tools env default must live in .config/env/tools/.env.tools.example, not inline in'
        in issue
        and 'tools/lineage/scripts/emit_openlineage.py:1' in issue
        and issue.endswith(': DI_EFFECT_OPENLINEAGE_URL')
        for issue in issues
    )


def test_check_tools_python_env_defaults_ignores_dynamic_env_file_fallback(tmp_path):
    env_dir = tmp_path / '.config' / 'env' / 'tools'
    env_dir.mkdir(parents=True, exist_ok=True)
    (env_dir / '.env.tools.example').write_text('DATA_MAP_HOST=0.0.0.0\n', encoding='utf-8')

    script_path = tmp_path / 'tools' / 'data_map' / 'scripts' / 'run_local.py'
    script_path.parent.mkdir(parents=True, exist_ok=True)
    script_path.write_text(
        "host = get_env('DATA_MAP_HOST', default=str(TOOLS_ENV_DEFAULTS.get('DATA_MAP_HOST') or resolve_default_bind_host()))\n",
        encoding='utf-8',
    )

    issues = check_config_layout._check_tools_python_env_defaults(tmp_path)  # noqa: SLF001
    assert issues == []


def test_check_lineage_runtime_env_contract_reports_missing_alias(tmp_path):
    lineage_dir = tmp_path / 'tools' / 'lineage'
    lineage_dir.mkdir(parents=True, exist_ok=True)
    (lineage_dir / 'marquez.yml').write_text(
        'server:\n  adminConnectors:\n  - type: http\n    port: ${MARQUEZ_ADMIN_PORT}\n',
        encoding='utf-8',
    )
    (lineage_dir / 'docker-compose.marquez.yml').write_text(
        '\n'.join(
            [
                'services:',
                '  marquez:',
                '    environment:',
                '      MARQUEZ_PORT: ${MARQUEZ_PORT}',
            ]
        )
        + '\n',
        encoding='utf-8',
    )

    issues = check_config_layout._check_lineage_runtime_env_contract(tmp_path)  # noqa: SLF001
    assert any(
        'Lineage runtime env alias missing in tools/lineage/docker-compose.marquez.yml:' in issue
        and 'MARQUEZ_ADMIN_PORT' in issue
        and 'tools/lineage/marquez.yml:4' in issue
        for issue in issues
    )


def test_check_lineage_runtime_env_contract_accepts_alias_mapping(tmp_path):
    lineage_dir = tmp_path / 'tools' / 'lineage'
    lineage_dir.mkdir(parents=True, exist_ok=True)
    (lineage_dir / 'marquez.yml').write_text(
        '\n'.join(
            [
                'server:',
                '  applicationConnectors:',
                '  - type: http',
                '    port: ${MARQUEZ_PORT}',
                'search:',
                '  enabled: ${SEARCH_ENABLED}',
            ]
        )
        + '\n',
        encoding='utf-8',
    )
    (lineage_dir / 'docker-compose.marquez.yml').write_text(
        '\n'.join(
            [
                'services:',
                '  marquez:',
                '    environment:',
                '      MARQUEZ_PORT: ${MARQUEZ_PORT}',
                '      SEARCH_ENABLED: ${SEARCH_ENABLED}',
            ]
        )
        + '\n',
        encoding='utf-8',
    )

    issues = check_config_layout._check_lineage_runtime_env_contract(tmp_path)  # noqa: SLF001
    assert issues == []


def test_check_tools_env_local_pointer_contract_reports_missing_keys(tmp_path):
    env_dir = tmp_path / '.config' / 'env' / 'tools'
    env_dir.mkdir(parents=True, exist_ok=True)
    first = check_config_layout.TOOLS_ENV_LOCAL_POINTER_KEYS[0]
    (env_dir / '.env.tools.example').write_text(
        f'{first}={check_config_layout.TOOLS_ENV_LOCAL_REL}\n',
        encoding='utf-8',
    )

    issues = check_config_layout._check_tools_env_local_pointer_contract(tmp_path)  # noqa: SLF001
    assert any('Tools env local pointer key missing' in issue for issue in issues)


def test_check_tools_env_local_pointer_contract_reports_noncanonical_value(tmp_path):
    env_dir = tmp_path / '.config' / 'env' / 'tools'
    env_dir.mkdir(parents=True, exist_ok=True)
    lines = []
    bad_key = check_config_layout.TOOLS_ENV_LOCAL_POINTER_KEYS[2]
    for key in check_config_layout.TOOLS_ENV_LOCAL_POINTER_KEYS:
        value = check_config_layout.TOOLS_ENV_LOCAL_REL
        if key == bad_key:
            value = '.config/env/tools/.env.alt.local'
        lines.append(f'{key}={value}')
    (env_dir / '.env.tools.example').write_text('\n'.join(lines) + '\n', encoding='utf-8')

    issues = check_config_layout._check_tools_env_local_pointer_contract(tmp_path)  # noqa: SLF001
    assert any(
        'Tools env local pointer key must map to .config/env/tools/.env.tools.local' in issue
        and bad_key in issue
        for issue in issues
    )


def test_check_tools_env_local_pointer_contract_accepts_canonical_values(tmp_path):
    env_dir = tmp_path / '.config' / 'env' / 'tools'
    env_dir.mkdir(parents=True, exist_ok=True)
    lines = [
        f'{key}={check_config_layout.TOOLS_ENV_LOCAL_REL}'
        for key in check_config_layout.TOOLS_ENV_LOCAL_POINTER_KEYS
    ]
    (env_dir / '.env.tools.example').write_text('\n'.join(lines) + '\n', encoding='utf-8')

    issues = check_config_layout._check_tools_env_local_pointer_contract(tmp_path)  # noqa: SLF001
    assert issues == []


def test_check_tools_env_section_order_reports_order_mismatch(tmp_path):
    env_dir = tmp_path / '.config' / 'env' / 'tools'
    env_dir.mkdir(parents=True, exist_ok=True)
    sections = list(check_config_layout.TOOLS_ENV_SECTION_ORDER)
    first_index = sections.index('Airflow')
    second_index = sections.index('Dagster')
    sections[first_index], sections[second_index] = sections[second_index], sections[first_index]
    _write_tools_env_example_with_sections(env_dir / '.env.tools.example', sections)

    issues = check_config_layout._check_tools_env_section_order(tmp_path)  # noqa: SLF001
    assert any('Tools env section order mismatch' in issue for issue in issues)


def test_check_tools_env_section_order_reports_non_adjacent_dag_sections(tmp_path):
    env_dir = tmp_path / '.config' / 'env' / 'tools'
    env_dir.mkdir(parents=True, exist_ok=True)
    sections = list(check_config_layout.TOOLS_ENV_SECTION_ORDER)
    airflow_index = sections.index('Airflow')
    sections.insert(airflow_index + 1, 'DAG Bridge Notes')
    _write_tools_env_example_with_sections(env_dir / '.env.tools.example', sections)

    issues = check_config_layout._check_tools_env_section_order(tmp_path)  # noqa: SLF001
    assert any('DAG scheduler sections must stay adjacent' in issue for issue in issues)


def test_check_tools_env_section_order_accepts_canonical_layout(tmp_path):
    env_dir = tmp_path / '.config' / 'env' / 'tools'
    env_dir.mkdir(parents=True, exist_ok=True)
    _write_tools_env_example_with_sections(
        env_dir / '.env.tools.example',
        check_config_layout.TOOLS_ENV_SECTION_ORDER,
    )

    issues = check_config_layout._check_tools_env_section_order(tmp_path)  # noqa: SLF001
    assert issues == []


def test_check_tools_env_mcp_template_contract_reports_missing_direct_key(tmp_path):
    env_dir = tmp_path / '.config' / 'env' / 'tools'
    env_dir.mkdir(parents=True, exist_ok=True)
    (env_dir / '.env.tools.example').write_text(
        'DATABASE_URL=sqlite:///var/tools/mcp/memory/memory.db\n',
        encoding='utf-8',
    )

    mcp_dir = (
        tmp_path
        / 'packages'
        / 'di-effect-tooling'
        / 'src'
        / 'di_effect_tooling'
        / 'pkgdata'
        / 'mcp'
    )
    mcp_dir.mkdir(parents=True, exist_ok=True)
    write_json_mapping_file(
        mcp_dir / 'mcp.docs.shared.json',
        {'mcpServers': {'context7': {'env': {'CONTEXT7_API_KEY': '${CONTEXT7_API_KEY}'}}}},
        indent=None,
    )

    issues = check_config_layout._check_tools_env_mcp_template_contract(tmp_path)  # noqa: SLF001
    assert any(
        'MCP template env contract missing key' in issue and 'CONTEXT7_API_KEY' in issue
        for issue in issues
    )


def test_check_tools_env_mcp_template_contract_accepts_direct_and_derived_keys(tmp_path):
    env_dir = tmp_path / '.config' / 'env' / 'tools'
    env_dir.mkdir(parents=True, exist_ok=True)
    (env_dir / '.env.tools.example').write_text(
        '\n'.join(
            (
                'CONTEXT7_API_KEY=__SET_ME__',
                'GITHUB_PERSONAL_ACCESS_TOKEN=__SET_ME__',
                'DATABASE_URL=sqlite:///var/tools/mcp/memory/memory.db',
                'REDIS_URL=redis://127.0.0.1:6379/0',
                'MEMORY_DB_PATH=var/tools/mcp/memory/memory.db',
                'SKILLS_DIR=skills',
                'YOUTRACK_MCP_URL=http://localhost:8080/mcp',
                'YOUTRACK_MCP_AUTH_HEADER=Bearer __SET_ME__',
                'MOTHERDUCK_TOKEN=__SET_ME__',
                'DI_EFFECT_IT_MYSQL_USER=user',
                'DI_EFFECT_IT_MYSQL_PASSWORD=__SET_ME__',
                'DI_EFFECT_IT_DUCKDB_PATH=./var/data/duckdb/warehouse.duckdb',
            )
        )
        + '\n',
        encoding='utf-8',
    )

    mcp_dir = (
        tmp_path
        / 'packages'
        / 'di-effect-tooling'
        / 'src'
        / 'di_effect_tooling'
        / 'pkgdata'
        / 'mcp'
    )
    mcp_dir.mkdir(parents=True, exist_ok=True)
    write_json_mapping_file(
        mcp_dir / 'mcp.contract.json',
        {
            'mcpServers': {
                'docs': {'env': {'CONTEXT7_API_KEY': '${CONTEXT7_API_KEY}'}},
                'memory': {
                    'env': {
                        'DATABASE_URL': '${DATABASE_URL}',
                        'REDIS_URL': '${REDIS_URL}',
                        'MEMORY_DB_PATH': '${MEMORY_DB_PATH}',
                    }
                },
                'skills': {'env': {'SKILLS_DIR': '${SKILLS_DIR}'}},
                'github': {
                    'env': {'GITHUB_PERSONAL_ACCESS_TOKEN': '${GITHUB_PERSONAL_ACCESS_TOKEN}'}
                },
                'youtrack': {
                    'env': {
                        'YOUTRACK_MCP_URL': '${YOUTRACK_MCP_URL}',
                        'YOUTRACK_MCP_AUTH_HEADER': '${YOUTRACK_MCP_AUTH_HEADER}',
                    }
                },
                'duckdb': {
                    'args': ['${DI_EFFECT_IT_DUCKDB_PATH}'],
                    'env': {'MOTHERDUCK_TOKEN': '${MOTHERDUCK_TOKEN}'},
                },
                'mysql': {
                    'args': ['${DI_EFFECT_IT_MYSQL_CONNECTION_STRING}'],
                    'env': {
                        'MYSQL_USER': '${DI_EFFECT_IT_MYSQL_USER}',
                        'MYSQL_PASSWORD': '${DI_EFFECT_IT_MYSQL_PASSWORD}',
                    },
                },
                'mssql': {'env': {'SERVER_NAME': '${DI_EFFECT_IT_MSSQL_SERVER_NAME}'}},
            }
        },
        sort_keys=False,
    )

    issues = check_config_layout._check_tools_env_mcp_template_contract(tmp_path)  # noqa: SLF001
    assert issues == []


def test_check_tools_env_mcp_memory_contract_reports_sqlite_drift(tmp_path):
    env_dir = tmp_path / '.config' / 'env' / 'tools'
    env_dir.mkdir(parents=True, exist_ok=True)
    (env_dir / '.env.tools.example').write_text(
        '\n'.join(
            (
                'MEMORY_DB_PATH=var/tools/mcp/memory/memory.db',
                'DATABASE_URL=sqlite:///var/tools/mcp/memory/other.db',
            )
        )
        + '\n',
        encoding='utf-8',
    )

    issues = check_config_layout._check_tools_env_mcp_memory_contract(tmp_path)  # noqa: SLF001
    assert any('Tools env MCP memory contract mismatch' in issue for issue in issues)


def test_check_tools_env_mcp_memory_contract_accepts_canonical_sqlite_alignment(tmp_path):
    env_dir = tmp_path / '.config' / 'env' / 'tools'
    env_dir.mkdir(parents=True, exist_ok=True)
    (env_dir / '.env.tools.example').write_text(
        '\n'.join(
            (
                'MEMORY_DB_PATH=./var/tools/mcp/memory/memory.db',
                'DATABASE_URL=sqlite:///var/tools/mcp/memory/memory.db',
            )
        )
        + '\n',
        encoding='utf-8',
    )

    issues = check_config_layout._check_tools_env_mcp_memory_contract(tmp_path)  # noqa: SLF001
    assert issues == []


def test_check_integration_env_contract_reports_missing_compose_key(tmp_path):
    env_dir = tmp_path / '.config' / 'env' / 'integration'
    env_dir.mkdir(parents=True, exist_ok=True)
    (env_dir / '.env.integration.example').write_text('A=1\n', encoding='utf-8')

    compose_path = tmp_path / 'tools' / 'integration' / 'docker-compose.integration.yml'
    compose_path.parent.mkdir(parents=True, exist_ok=True)
    compose_path.write_text(
        '\n'.join(
            [
                'services:',
                '  db:',
                '    environment:',
                '      A: ${A}',
                '      B: ${B:-2}',
            ]
        )
        + '\n',
        encoding='utf-8',
    )

    issues = check_config_layout._check_integration_env_contract(tmp_path)  # noqa: SLF001
    assert any(
        'Integration env contract missing key in .config/env/integration/.env.integration.example: B'
        in issue
        and 'tools/integration/docker-compose.integration.yml:5' in issue
        for issue in issues
    )


def test_check_integration_env_contract_accepts_declared_compose_keys(tmp_path):
    env_dir = tmp_path / '.config' / 'env' / 'integration'
    env_dir.mkdir(parents=True, exist_ok=True)
    (env_dir / '.env.integration.example').write_text('A=1\nB=2\n', encoding='utf-8')

    compose_path = tmp_path / 'tools' / 'integration' / 'docker-compose.integration.yml'
    compose_path.parent.mkdir(parents=True, exist_ok=True)
    compose_path.write_text(
        '\n'.join(
            [
                'services:',
                '  db:',
                '    environment:',
                '      A: ${A}',
                '      B: ${B:-2}',
            ]
        )
        + '\n',
        encoding='utf-8',
    )

    issues = check_config_layout._check_integration_env_contract(tmp_path)  # noqa: SLF001
    assert issues == []


def test_check_compose_published_host_ports_reports_numeric_literal(tmp_path):
    compose_path = tmp_path / 'tools' / 'bi' / 'docker-compose.metabase.yml'
    compose_path.parent.mkdir(parents=True, exist_ok=True)
    compose_path.write_text(
        '\n'.join(
            [
                'services:',
                '  metabase:',
                '    ports:',
                '    - 3002:3000',
            ]
        )
        + '\n',
        encoding='utf-8',
    )

    issues = check_config_layout._check_compose_published_host_ports(tmp_path)  # noqa: SLF001
    joined = '\n'.join(issues)
    assert (
        'Compose published host port must be env-governed via .config/env/tools/.env.tools.example'
        in joined
    )
    assert 'tools/bi/docker-compose.metabase.yml:4' in joined


def test_check_compose_published_host_ports_accepts_env_reference(tmp_path):
    compose_path = tmp_path / 'tools' / 'bi' / 'docker-compose.metabase.yml'
    compose_path.parent.mkdir(parents=True, exist_ok=True)
    compose_path.write_text(
        '\n'.join(
            [
                'services:',
                '  metabase:',
                '    ports:',
                '    - ${METABASE_HOST_PORT}:3000',
            ]
        )
        + '\n',
        encoding='utf-8',
    )

    issues = check_config_layout._check_compose_published_host_ports(tmp_path)  # noqa: SLF001
    assert issues == []


def test_check_tools_env_endpoint_port_alignment_reports_url_port_drift(tmp_path):
    env_path = tmp_path / '.config' / 'env' / 'tools' / '.env.tools.example'
    env_path.parent.mkdir(parents=True, exist_ok=True)
    airflow_drift = _build_tools_env_url('AIRFLOW_API_BASE_URL', 8080)
    env_path.write_text(
        '\n'.join(
            [
                'AIRFLOW_API_BASE_URL={0}'.format(airflow_drift),
                'AIRFLOW_HOST_PORT=8084',
            ]
        )
        + '\n',
        encoding='utf-8',
    )

    issues = check_config_layout._check_tools_env_endpoint_port_alignment(tmp_path)  # noqa: SLF001
    assert any(
        'Tools env endpoint contract mismatch in .config/env/tools/.env.tools.example: '
        'AIRFLOW_API_BASE_URL -> localhost:8080'
        in issue
        and 'expected localhost:8084 from AIRFLOW_HOST_PORT' in issue
        for issue in issues
    )


def test_check_tools_env_endpoint_port_alignment_accepts_canonical_values(tmp_path):
    env_path = tmp_path / '.config' / 'env' / 'tools' / '.env.tools.example'
    env_path.parent.mkdir(parents=True, exist_ok=True)
    airflow_url = _build_tools_env_url('AIRFLOW_API_BASE_URL', 8084)
    prefect_url = _build_tools_env_url('PREFECT_UI_URL', 4200)
    openlineage_url = _build_tools_env_url('DI_EFFECT_OPENLINEAGE_URL', 5000)
    youtrack_url = _build_tools_env_url('YOUTRACK_MCP_URL', 8080)
    env_path.write_text(
        '\n'.join(
            [
                'AIRFLOW_API_BASE_URL={0}'.format(airflow_url),
                'AIRFLOW_HOST_PORT=8084',
                'PREFECT_UI_URL={0}'.format(prefect_url),
                'PREFECT_SERVER_PORT=4200',
                'MARQUEZ_API_HOST_PORT=5000',
                'DI_EFFECT_OPENLINEAGE_URL={0}'.format(openlineage_url),
                'DI_EFFECT_YOUTRACK_PORT=8080',
                'YOUTRACK_MCP_URL={0}'.format(youtrack_url),
            ]
        )
        + '\n',
        encoding='utf-8',
    )

    issues = check_config_layout._check_tools_env_endpoint_port_alignment(tmp_path)  # noqa: SLF001
    assert issues == []


def test_check_tools_env_datahub_kafka_contract_reports_host_port_drift(tmp_path):
    env_path = tmp_path / '.config' / 'env' / 'tools' / '.env.tools.example'
    env_path.parent.mkdir(parents=True, exist_ok=True)
    env_path.write_text(
        '\n'.join(
            [
                'DATAHUB_KAFKA_INTERNAL_PORT=29092',
                'DATAHUB_KAFKA_BROKER_PORT=9092',
                'DATAHUB_KAFKA_BROKER_HOST_PORT=9093',
                'DATAHUB_KAFKA_BOOTSTRAP_SERVER=broker:29092',
                'DATAHUB_KAFKA_ADVERTISED_LISTENERS=PLAINTEXT://broker:29092,PLAINTEXT_HOST://localhost:9092',
            ]
        )
        + '\n',
        encoding='utf-8',
    )

    issues = check_config_layout._check_tools_env_datahub_kafka_contract(tmp_path)  # noqa: SLF001
    assert any(
        'Tools env DataHub Kafka contract mismatch' in issue
        and 'DATAHUB_KAFKA_ADVERTISED_LISTENERS must advertise localhost:9093' in issue
        for issue in issues
    )


def test_check_tools_env_datahub_kafka_contract_reports_collapsed_port_roles(tmp_path):
    env_path = tmp_path / '.config' / 'env' / 'tools' / '.env.tools.example'
    env_path.parent.mkdir(parents=True, exist_ok=True)
    env_path.write_text(
        '\n'.join(
            [
                'DATAHUB_KAFKA_INTERNAL_PORT=29092',
                'DATAHUB_KAFKA_BROKER_PORT=9093',
                'DATAHUB_KAFKA_BROKER_HOST_PORT=9093',
                'DATAHUB_KAFKA_BOOTSTRAP_SERVER=broker:29092',
                'DATAHUB_KAFKA_ADVERTISED_LISTENERS=PLAINTEXT://broker:29092,PLAINTEXT_HOST://localhost:9093',
            ]
        )
        + '\n',
        encoding='utf-8',
    )

    issues = check_config_layout._check_tools_env_datahub_kafka_contract(tmp_path)  # noqa: SLF001
    assert any(
        'DATAHUB_KAFKA_BROKER_PORT and DATAHUB_KAFKA_BROKER_HOST_PORT should represent distinct'
        in issue
        for issue in issues
    )


def test_check_tools_env_datahub_kafka_contract_accepts_canonical_values(tmp_path):
    env_path = tmp_path / '.config' / 'env' / 'tools' / '.env.tools.example'
    env_path.parent.mkdir(parents=True, exist_ok=True)
    env_path.write_text(
        '\n'.join(
            [
                'DATAHUB_KAFKA_INTERNAL_PORT=29092',
                'DATAHUB_KAFKA_BROKER_PORT=9092',
                'DATAHUB_KAFKA_BROKER_HOST_PORT=9093',
                'DATAHUB_KAFKA_BOOTSTRAP_SERVER=broker:29092',
                'DATAHUB_KAFKA_ADVERTISED_LISTENERS=PLAINTEXT://broker:29092,PLAINTEXT_HOST://localhost:9093',
            ]
        )
        + '\n',
        encoding='utf-8',
    )

    issues = check_config_layout._check_tools_env_datahub_kafka_contract(tmp_path)  # noqa: SLF001
    assert issues == []


def test_check_integration_env_endpoint_port_alignment_reports_drift(tmp_path):
    env_path = tmp_path / '.config' / 'env' / 'integration' / '.env.integration.example'
    env_path.parent.mkdir(parents=True, exist_ok=True)
    env_path.write_text(
        '\n'.join(
            [
                'DI_EFFECT_IT_REDIS_PORT=6380',
                'DI_EFFECT_IT_REDIS_URL=redis://localhost:6379/0',
            ]
        )
        + '\n',
        encoding='utf-8',
    )

    issues = check_config_layout._check_integration_env_endpoint_port_alignment(  # noqa: SLF001
        tmp_path
    )
    assert any(
        'Integration env endpoint contract mismatch in .config/env/integration/.env.integration.example: '
        'DI_EFFECT_IT_REDIS_URL -> localhost:6379/0'
        in issue
        and 'expected localhost:6380/0 from DI_EFFECT_IT_REDIS_PORT' in issue
        for issue in issues
    )


def test_check_integration_env_endpoint_port_alignment_accepts_canonical_values(tmp_path):
    env_path = tmp_path / '.config' / 'env' / 'integration' / '.env.integration.example'
    env_path.parent.mkdir(parents=True, exist_ok=True)
    env_path.write_text(
        '\n'.join(
            [
                'DI_EFFECT_IT_POSTGRES_PORT=5432',
                'DI_EFFECT_IT_POSTGRES_DSN=postgres://user:password@localhost:5432/db',
                'DI_EFFECT_IT_MSSQL_PORT=1433',
                'DI_EFFECT_IT_MSSQL_DSN=Driver=ODBC Driver 17 for SQL Server;Server=localhost,1433;Database=db;UID=user;PWD=__SET_ME__',
                'DI_EFFECT_IT_REDIS_PORT=6379',
                'DI_EFFECT_IT_REDIS_URL=redis://localhost:6379/0',
                'DI_EFFECT_IT_KAFKA_PORT=9092',
                'DI_EFFECT_IT_KAFKA_BOOTSTRAP=localhost:9092',
                'DI_EFFECT_IT_RABBITMQ_PORT=5672',
                'DI_EFFECT_IT_RABBITMQ_URL=amqp://user:password@localhost:5672',
                'DI_EFFECT_IT_DOLPHINDB_PORT=8848',
                'DI_EFFECT_IT_DOLPHINDB_URL=localhost:8848',
            ]
        )
        + '\n',
        encoding='utf-8',
    )

    issues = check_config_layout._check_integration_env_endpoint_port_alignment(  # noqa: SLF001
        tmp_path
    )
    assert issues == []


def test_check_shared_integration_env_alignment_reports_unexpected_mismatch(tmp_path):
    tools_env = tmp_path / '.config' / 'env' / 'tools' / '.env.tools.example'
    integration_env = tmp_path / '.config' / 'env' / 'integration' / '.env.integration.example'
    tools_env.parent.mkdir(parents=True, exist_ok=True)
    integration_env.parent.mkdir(parents=True, exist_ok=True)
    tools_env.write_text('DI_EFFECT_IT_MYSQL_PORT=3307\n', encoding='utf-8')
    integration_env.write_text('DI_EFFECT_IT_MYSQL_PORT=3306\n', encoding='utf-8')

    issues = check_config_layout._check_shared_integration_env_alignment(tmp_path)  # noqa: SLF001
    assert any(
        'Shared integration env key mismatch between .config/env/integration/.env.integration.example and .config/env/tools/.env.tools.example: DI_EFFECT_IT_MYSQL_PORT'
        in issue
        for issue in issues
    )


def test_check_shared_integration_env_alignment_accepts_documented_network_variants(tmp_path):
    tools_env = tmp_path / '.config' / 'env' / 'tools' / '.env.tools.example'
    integration_env = tmp_path / '.config' / 'env' / 'integration' / '.env.integration.example'
    tools_env.parent.mkdir(parents=True, exist_ok=True)
    integration_env.parent.mkdir(parents=True, exist_ok=True)
    tools_env.write_text(
        '\n'.join(
            [
                'DI_EFFECT_IT_POSTGRES_DSN=postgres://user:password@postgres:5432/db',
                'DI_EFFECT_IT_MYSQL_HOST=mysql',
                'DI_EFFECT_IT_MSSQL_DSN=Driver=ODBC Driver 17 for SQL Server;Server=mssql,1433;Database=db;UID=user;PWD=__SET_ME__',
                'DI_EFFECT_IT_REDIS_URL=redis://redis:6379/0',
                'DI_EFFECT_IT_KAFKA_BOOTSTRAP=kafka:9092',
                'DI_EFFECT_IT_RABBITMQ_URL=amqp://user:password@rabbitmq:5672',
                'DI_EFFECT_IT_DOLPHINDB_URL=dolphindb:8848',
                'DI_EFFECT_IT_MYSQL_PORT=3306',
            ]
        )
        + '\n',
        encoding='utf-8',
    )
    integration_env.write_text(
        '\n'.join(
            [
                'DI_EFFECT_IT_POSTGRES_DSN=postgres://user:password@localhost:5432/db',
                'DI_EFFECT_IT_MYSQL_HOST=localhost',
                'DI_EFFECT_IT_MSSQL_DSN=Driver=ODBC Driver 17 for SQL Server;Server=localhost,1433;Database=db;UID=user;PWD=__SET_ME__',
                'DI_EFFECT_IT_REDIS_URL=redis://localhost:6379/0',
                'DI_EFFECT_IT_KAFKA_BOOTSTRAP=localhost:9092',
                'DI_EFFECT_IT_RABBITMQ_URL=amqp://user:password@localhost:5672',
                'DI_EFFECT_IT_DOLPHINDB_URL=localhost:8848',
                'DI_EFFECT_IT_MYSQL_PORT=3306',
            ]
        )
        + '\n',
        encoding='utf-8',
    )

    issues = check_config_layout._check_shared_integration_env_alignment(tmp_path)  # noqa: SLF001
    assert issues == []


def test_check_runtime_env_reports_deprecated_key_prefix(tmp_path):
    env_dir = tmp_path / '.config' / 'env' / 'tools'
    env_dir.mkdir(parents=True, exist_ok=True)
    (env_dir / '.env.tools.example').write_text(
        'DI_EFFECT_WORK_TRACKING_OPS_SOURCE_PROVIDER=youtrack\n',
        encoding='utf-8',
    )

    issues = check_config_layout._check_runtime_env(tmp_path)  # noqa: SLF001
    assert any('deprecated key prefix "DI_EFFECT_WORK_TRACKING_OPS_"' in issue for issue in issues)
