"""Tests for scripts.maintenance.sync_tools_env_local."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from types import SimpleNamespace

from scripts.maintenance import sync_tools_env_local as sync_env

# ============================================================================
# Tests
# ============================================================================


def test_build_local_text_aligns_structure_and_preserves_local_values():
    example_text = (
        '# ===\n'
        '# Tools Environment Example\n'
        '# ===\n'
        '\n'
        '# Section A\n'
        'A=default-a\n'
        'B=default-b\n'
        '\n'
        '# Section B\n'
        'C=default-c\n'
    )
    local_text = '# old\nA=local-a\nC=local-c\nEXTRA=legacy\n'

    rendered, metrics = sync_env._build_local_text(  # noqa: SLF001
        example_text=example_text,
        local_text=local_text,
    )

    assert '# Tools Environment Local (gitignored)' in rendered
    assert 'A=local-a' in rendered
    assert 'B=default-b' in rendered
    assert 'C=local-c' in rendered
    assert 'EXTRA=legacy' not in rendered
    assert metrics['dropped_extras'] == 1
    assert metrics['extras'] == ['EXTRA']


def test_build_local_text_backfills_masters_and_renders_authoritative_aliases():
    example_text = (
        '# ===\n'
        '# Tools Environment Example\n'
        '# ===\n'
        '\n'
        '# Global Defaults (Optional)\n'
        'DI_EFFECT_DEFAULT_HOST=example-host\n'
        'DI_EFFECT_TOOLS_SERVICE_USER=service\n'
        'DI_EFFECT_TOOLS_SERVICE_PASSWORD=__SET_ME__\n'
        'DI_EFFECT_TOOLS_ADMIN_USER=admin\n'
        'DI_EFFECT_TOOLS_ADMIN_PASSWORD=__SET_ME__\n'
        '\n'
        '# Shared Integration Connections\n'
        'DI_EFFECT_IT_POSTGRES_USER=service\n'
        'DI_EFFECT_IT_POSTGRES_PASSWORD=__SET_ME__\n'
        'DI_EFFECT_IT_POSTGRES_DB=db\n'
        'DI_EFFECT_IT_POSTGRES_PORT=5432\n'
        'DI_EFFECT_IT_POSTGRES_DSN=postgres://service:__SET_ME__@postgres:5432/db\n'
        'DI_EFFECT_IT_KAFKA_PORT=9092\n'
        'DI_EFFECT_IT_KAFKA_ADVERTISE_ADDR=PLAINTEXT://example-host:9092\n'
        'DI_EFFECT_IT_RABBITMQ_USER=service\n'
        'DI_EFFECT_IT_RABBITMQ_PASSWORD=__SET_ME__\n'
        'DI_EFFECT_IT_RABBITMQ_PORT=5672\n'
        'DI_EFFECT_IT_RABBITMQ_URL=amqp://service:__SET_ME__@rabbitmq:5672\n'
        'DI_EFFECT_IT_MSSQL_SA_PASSWORD=__SET_ME__\n'
        'DI_EFFECT_IT_MSSQL_PORT=1433\n'
        'DI_EFFECT_IT_MSSQL_DSN=Driver=ODBC Driver 17 for SQL Server;Server=mssql,1433;Database=db;UID=sa;PWD=__SET_ME__\n'
        '\n'
        '# Airflow\n'
        'AIRFLOW_DB_URL=postgresql+psycopg2://service:__SET_ME__@postgres:5432/db\n'
        'AIRFLOW_HOST_PORT=8084\n'
        'AIRFLOW_API_BASE_URL=http://example-host:8084\n'
        'AIRFLOW_ADMIN_USER=admin\n'
        'AIRFLOW_ADMIN_PASSWORD=__SET_ME__\n'
        '\n'
        '# Prefect\n'
        'PREFECT_SERVER_PORT=4200\n'
        'PREFECT_UI_URL=http://example-host:4200\n'
        '\n'
        '# DataHub\n'
        'DATAHUB_KAFKA_INTERNAL_PORT=29092\n'
        'DATAHUB_KAFKA_BROKER_PORT=9092\n'
        'DATAHUB_KAFKA_BROKER_HOST_PORT=9093\n'
        'DATAHUB_KAFKA_BOOTSTRAP_SERVER=broker:29092\n'
        'DATAHUB_KAFKA_ADVERTISED_LISTENERS=PLAINTEXT://broker:29092,PLAINTEXT_HOST://example-host:9093\n'
        'DATAHUB_DB_HOST=mysql\n'
        'DATAHUB_DB_PORT=3306\n'
        'DATAHUB_DB_NAME=datahub\n'
        'DATAHUB_DB_USER=service\n'
        'DATAHUB_DB_PASSWORD=__SET_ME__\n'
        'DATAHUB_DB_ROOT_PASSWORD=__SET_ME__\n'
        'DATAHUB_CDC_USER=service\n'
        'DATAHUB_CDC_PASSWORD=__SET_ME__\n'
        'DATAHUB_DB_JDBC_URL=jdbc:mysql://mysql:3306/datahub?verifyServerCertificate=false&useSSL=true&useUnicode=yes&characterEncoding=UTF-8\n'
        '\n'
        '# Lineage (Marquez)\n'
        'MARQUEZ_DB_USER=service\n'
        'MARQUEZ_DB_PASSWORD=__SET_ME__\n'
        'MARQUEZ_API_HOST_PORT=5000\n'
        'DI_EFFECT_OPENLINEAGE_URL=http://example-host:5000/api/v1/lineage\n'
        '\n'
        '# YouTrack (Agentic Team Coordination)\n'
        'DI_EFFECT_YOUTRACK_PORT=8080\n'
        'DI_EFFECT_YOUTRACK_TOKEN=__SET_ME__\n'
        'YOUTRACK_MCP_URL=http://example-host:8080/mcp\n'
        'YOUTRACK_MCP_AUTH_HEADER=Bearer __SET_ME__\n'
    )
    local_text = (
        'DI_EFFECT_DEFAULT_HOST=devbox\n'
        'DI_EFFECT_IT_POSTGRES_USER=legacy-svc\n'
        'DI_EFFECT_IT_POSTGRES_PASSWORD=legacy-pass\n'
        'AIRFLOW_ADMIN_USER=ops\n'
        'AIRFLOW_ADMIN_PASSWORD=ops-pass\n'
        'DATAHUB_KAFKA_BROKER_PORT=9093\n'
        'DI_EFFECT_YOUTRACK_TOKEN=abc123\n'
    )

    rendered, _metrics = sync_env._build_local_text(  # noqa: SLF001
        example_text=example_text,
        local_text=local_text,
    )

    assert 'DI_EFFECT_TOOLS_SERVICE_USER=legacy-svc' in rendered
    assert 'DI_EFFECT_TOOLS_SERVICE_PASSWORD=legacy-pass' in rendered
    assert 'DI_EFFECT_TOOLS_ADMIN_USER=ops' in rendered
    assert 'DI_EFFECT_TOOLS_ADMIN_PASSWORD=ops-pass' in rendered
    assert (
        'DI_EFFECT_IT_POSTGRES_DSN=postgres://legacy-svc:legacy-pass@postgres:5432/db' in rendered
    )
    assert 'DI_EFFECT_IT_KAFKA_ADVERTISE_ADDR=PLAINTEXT://devbox:9092' in rendered
    assert (
        'AIRFLOW_DB_URL=postgresql+psycopg2://legacy-svc:legacy-pass@postgres:5432/db' in rendered
    )
    assert 'AIRFLOW_API_BASE_URL=http://devbox:8084' in rendered
    assert 'AIRFLOW_ADMIN_PASSWORD=ops-pass' in rendered
    assert 'PREFECT_UI_URL=http://devbox:4200' in rendered
    assert 'DATAHUB_KAFKA_BROKER_PORT=9092' in rendered
    assert (
        'DATAHUB_KAFKA_ADVERTISED_LISTENERS=PLAINTEXT://broker:29092,PLAINTEXT_HOST://devbox:9093'
    ) in rendered
    assert 'DATAHUB_DB_USER=legacy-svc' in rendered
    assert 'DATAHUB_DB_PASSWORD=legacy-pass' in rendered
    assert 'DATAHUB_DB_ROOT_PASSWORD=ops-pass' in rendered
    assert 'MARQUEZ_DB_USER=legacy-svc' in rendered
    assert 'DI_EFFECT_OPENLINEAGE_URL=http://devbox:5000/api/v1/lineage' in rendered
    assert 'YOUTRACK_MCP_URL=http://devbox:8080/mcp' in rendered
    assert 'YOUTRACK_MCP_AUTH_HEADER=Bearer abc123' in rendered
    assert _metrics['credential_impacts'] == []


def test_derive_youtrack_alias_values_use_canonical_typed_config():
    derived = sync_env._derive_youtrack_alias_values(  # noqa: SLF001
        default_host='host.docker.internal',
        youtrack_port='8080',
        youtrack_token='abc123',
    )

    assert derived == {
        'YOUTRACK_MCP_URL': 'http://host.docker.internal:8080/mcp',
        'YOUTRACK_MCP_AUTH_HEADER': 'Bearer abc123',
    }


def test_derive_youtrack_alias_values_preserve_placeholder_auth_header_shape():
    derived = sync_env._derive_youtrack_alias_values(  # noqa: SLF001
        default_host='devbox',
        youtrack_port='8080',
        youtrack_token='__SET_ME__',
    )

    assert derived == {
        'YOUTRACK_MCP_URL': 'http://devbox:8080/mcp',
        'YOUTRACK_MCP_AUTH_HEADER': 'Bearer __SET_ME__',
    }


def test_build_local_text_can_promote_shared_usernames_to_canonical_defaults():
    example_text = (
        '# ===\n'
        '# Tools Environment Example\n'
        '# ===\n'
        '\n'
        '# Global Defaults (Optional)\n'
        'DI_EFFECT_TOOLS_SERVICE_USER=service\n'
        'DI_EFFECT_TOOLS_SERVICE_PASSWORD=__SET_ME__\n'
        'DI_EFFECT_TOOLS_ADMIN_USER=admin\n'
        'DI_EFFECT_TOOLS_ADMIN_PASSWORD=__SET_ME__\n'
        '\n'
        '# Shared Integration Connections\n'
        'DI_EFFECT_IT_POSTGRES_USER=service\n'
        'DI_EFFECT_IT_POSTGRES_PASSWORD=__SET_ME__\n'
        'DI_EFFECT_IT_POSTGRES_DB=db\n'
        'DI_EFFECT_IT_POSTGRES_PORT=5432\n'
        'DI_EFFECT_IT_POSTGRES_DSN=postgres://service:__SET_ME__@postgres:5432/db\n'
        'DI_EFFECT_IT_MYSQL_USER=service\n'
        'DI_EFFECT_IT_MYSQL_PASSWORD=__SET_ME__\n'
        'DI_EFFECT_IT_RABBITMQ_USER=service\n'
        'DI_EFFECT_IT_RABBITMQ_PASSWORD=__SET_ME__\n'
        'DI_EFFECT_IT_RABBITMQ_PORT=5672\n'
        'DI_EFFECT_IT_RABBITMQ_URL=amqp://service:__SET_ME__@rabbitmq:5672\n'
        '\n'
        '# DBT\n'
        'DBT_POSTGRES_USER=service\n'
        'DBT_POSTGRES_PASSWORD=__SET_ME__\n'
        '\n'
        '# DataHub\n'
        'DATAHUB_KAFKA_INTERNAL_PORT=29092\n'
        'DATAHUB_KAFKA_BROKER_PORT=9092\n'
        'DATAHUB_KAFKA_BROKER_HOST_PORT=9093\n'
        'DATAHUB_DB_HOST=mysql\n'
        'DATAHUB_DB_PORT=3306\n'
        'DATAHUB_DB_NAME=datahub\n'
        'DATAHUB_DB_USER=service\n'
        'DATAHUB_DB_PASSWORD=__SET_ME__\n'
        'DATAHUB_DB_ROOT_PASSWORD=__SET_ME__\n'
        'DATAHUB_CDC_USER=service\n'
        'DATAHUB_CDC_PASSWORD=__SET_ME__\n'
        'DATAHUB_DB_JDBC_URL=jdbc:mysql://mysql:3306/datahub?verifyServerCertificate=false&useSSL=true&useUnicode=yes&characterEncoding=UTF-8\n'
        '\n'
        '# Lineage (Marquez)\n'
        'MARQUEZ_DB_USER=service\n'
        'MARQUEZ_DB_PASSWORD=__SET_ME__\n'
    )
    local_text = (
        'DI_EFFECT_TOOLS_SERVICE_USER=user\n'
        'DI_EFFECT_TOOLS_SERVICE_PASSWORD=secret\n'
        'DI_EFFECT_IT_POSTGRES_USER=user\n'
        'DI_EFFECT_IT_MYSQL_USER=user\n'
        'DI_EFFECT_IT_RABBITMQ_USER=user\n'
        'DBT_POSTGRES_USER=user\n'
        'DATAHUB_DB_USER=user\n'
        'DATAHUB_CDC_USER=user\n'
        'MARQUEZ_DB_USER=user\n'
    )

    rendered, metrics = sync_env._build_local_text(  # noqa: SLF001
        example_text=example_text,
        local_text=local_text,
        promote_shared_usernames=True,
    )

    assert 'DI_EFFECT_TOOLS_SERVICE_USER=service' in rendered
    assert 'DI_EFFECT_TOOLS_SERVICE_PASSWORD=secret' in rendered
    assert 'DI_EFFECT_IT_POSTGRES_USER=service' in rendered
    assert 'DI_EFFECT_IT_POSTGRES_DSN=postgres://service:secret@postgres:5432/db' in rendered
    assert 'DI_EFFECT_IT_MYSQL_USER=service' in rendered
    assert 'DI_EFFECT_IT_RABBITMQ_USER=service' in rendered
    assert 'DBT_POSTGRES_USER=service' in rendered
    assert 'DATAHUB_DB_USER=service' in rendered
    assert 'DATAHUB_CDC_USER=service' in rendered
    assert 'MARQUEZ_DB_USER=service' in rendered
    assert any(
        'integration/postgres: user -> service' in message
        for message in metrics['credential_impacts']
    )
    assert any(
        'integration/mysql: user -> service' in message for message in metrics['credential_impacts']
    )
    assert any(
        'integration/rabbitmq: user -> service' in message
        for message in metrics['credential_impacts']
    )
    assert any(
        'datahub/mysql: user -> service' in message for message in metrics['credential_impacts']
    )
    assert any(
        'lineage/marquez-db: user -> service' in message
        for message in metrics['credential_impacts']
    )


def test_build_local_text_normalizes_repo_structural_paths_to_portable_values(tmp_path: Path):
    root = tmp_path.resolve()
    memory_path = root / 'var' / 'tools' / 'mcp' / 'memory' / 'memory.db'
    duckdb_path = root / 'var' / 'data' / 'duckdb' / 'warehouse.duckdb'
    example_text = (
        '# ===\n'
        '# Tools Environment Example\n'
        '# ===\n'
        '\n'
        '# MCP Shared Runtime (Optional)\n'
        'SKILLS_DIR=skills\n'
        'MEMORY_DB_PATH=var/tools/mcp/memory/memory.db\n'
        'DATABASE_URL=sqlite:///var/tools/mcp/memory/memory.db\n'
        '\n'
        '# DBT\n'
        'DI_EFFECT_IT_DUCKDB_PATH=./var/data/duckdb/warehouse.duckdb\n'
    )
    local_text = (
        'SKILLS_DIR={0}\n'
        'MEMORY_DB_PATH={1}\n'
        'DATABASE_URL=sqlite:///{2}\n'
        'DI_EFFECT_IT_DUCKDB_PATH={3}\n'
    ).format(
        str(root / 'skills').replace('\\', '/'),
        str(memory_path).replace('\\', '/'),
        str(memory_path).replace('\\', '/'),
        str(duckdb_path).replace('\\', '/'),
    )

    rendered, _metrics = sync_env._build_local_text(  # noqa: SLF001
        example_text=example_text,
        local_text=local_text,
        root=root,
    )

    assert 'SKILLS_DIR=skills' in rendered
    assert 'MEMORY_DB_PATH=var/tools/mcp/memory/memory.db' in rendered
    assert 'DATABASE_URL=sqlite:///var/tools/mcp/memory/memory.db' in rendered
    assert 'DI_EFFECT_IT_DUCKDB_PATH=./var/data/duckdb/warehouse.duckdb' in rendered


def test_run_check_flags_repo_structural_absolute_path_drift(tmp_path, monkeypatch):
    root = tmp_path.resolve()
    env_dir = root / '.config' / 'env' / 'tools'
    env_dir.mkdir(parents=True, exist_ok=True)
    memory_path = root / 'var' / 'tools' / 'mcp' / 'memory' / 'memory.db'

    example_path = env_dir / '.env.tools.example'
    local_path = env_dir / '.env.tools.local'
    example_path.write_text(
        '# ===\n'
        '# Tools Environment Example\n'
        '# ===\n'
        '\n'
        'MEMORY_DB_PATH=var/tools/mcp/memory/memory.db\n'
        'DATABASE_URL=sqlite:///var/tools/mcp/memory/memory.db\n',
        encoding='utf-8',
    )
    local_path.write_text(
        'MEMORY_DB_PATH={0}\nDATABASE_URL=sqlite:///{1}\n'.format(
            str(memory_path).replace('\\', '/'),
            str(memory_path).replace('\\', '/'),
        ),
        encoding='utf-8',
    )

    monkeypatch.setattr(sync_env, 'repo_root', lambda: root)
    args = SimpleNamespace(
        example_file='.config/env/tools/.env.tools.example',
        local_file='.config/env/tools/.env.tools.local',
        apply=False,
        check=True,
        promote_shared_usernames=False,
    )

    assert sync_env._run(args) == 1  # noqa: SLF001


def test_run_returns_nonzero_in_check_mode_when_drift(tmp_path, monkeypatch):
    root = tmp_path
    env_dir = root / '.config' / 'env' / 'tools'
    env_dir.mkdir(parents=True, exist_ok=True)

    example_path = env_dir / '.env.tools.example'
    local_path = env_dir / '.env.tools.local'
    example_path.write_text(
        '# ===\n# Tools Environment Example\n# ===\n\nA=default\n',
        encoding='utf-8',
    )
    local_path.write_text(
        '# ===\n# Tools Environment Local (gitignored)\n# ===\n\nA=custom\nEXTRA=1\n',
        encoding='utf-8',
    )

    monkeypatch.setattr(sync_env, 'repo_root', lambda: root)
    args = SimpleNamespace(
        example_file='.config/env/tools/.env.tools.example',
        local_file='.config/env/tools/.env.tools.local',
        apply=False,
        check=True,
        promote_shared_usernames=False,
    )
    assert sync_env._run(args) == 1  # noqa: SLF001


def test_run_apply_rewrites_local_to_template_layout(tmp_path, monkeypatch):
    root = tmp_path
    env_dir = root / '.config' / 'env' / 'tools'
    env_dir.mkdir(parents=True, exist_ok=True)

    example_path = env_dir / '.env.tools.example'
    local_path = env_dir / '.env.tools.local'
    example_path.write_text(
        '# ===\n# Tools Environment Example\n# ===\n\n# S1\nA=default-a\n# S2\nB=default-b\n',
        encoding='utf-8',
    )
    local_path.write_text('A=override-a\nB=override-b\n', encoding='utf-8')

    monkeypatch.setattr(sync_env, 'repo_root', lambda: root)
    args = SimpleNamespace(
        example_file='.config/env/tools/.env.tools.example',
        local_file='.config/env/tools/.env.tools.local',
        apply=True,
        check=False,
        promote_shared_usernames=False,
    )
    assert sync_env._run(args) == 0  # noqa: SLF001
    aligned = local_path.read_text(encoding='utf-8')
    assert '# Tools Environment Local (gitignored)' in aligned
    assert 'A=override-a' in aligned
    assert 'B=override-b' in aligned
    assert aligned.endswith('\n')
