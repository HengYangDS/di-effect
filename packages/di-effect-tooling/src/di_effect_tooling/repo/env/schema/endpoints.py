"""Endpoint declarations for repository env files.

Responsibility: Define canonical endpoint and port bindings across tools and integration env files.
Usage: Import from env checks that validate host, port, and URL declarations.
Boundary: Constant declarations only; section ordering lives elsewhere.
"""

# ============================================================================
# Types and Constants
# ============================================================================

INTEGRATION_TOOLS_ENV_ALLOWED_DIFFERING_KEYS = (
    'DI_EFFECT_IT_POSTGRES_DSN',
    'DI_EFFECT_IT_MYSQL_HOST',
    'DI_EFFECT_IT_MSSQL_DSN',
    'DI_EFFECT_IT_REDIS_URL',
    'DI_EFFECT_IT_KAFKA_BOOTSTRAP',
    'DI_EFFECT_IT_RABBITMQ_URL',
    'DI_EFFECT_IT_DOLPHINDB_URL',
)
INTEGRATION_ENV_ENDPOINT_PORT_CONTRACTS = (
    {
        'value_key': 'DI_EFFECT_IT_POSTGRES_DSN',
        'port_key': 'DI_EFFECT_IT_POSTGRES_PORT',
        'type': 'url',
        'host': 'localhost',
    },
    {
        'value_key': 'DI_EFFECT_IT_MSSQL_DSN',
        'port_key': 'DI_EFFECT_IT_MSSQL_PORT',
        'type': 'mssql_dsn',
        'host': 'localhost',
    },
    {
        'value_key': 'DI_EFFECT_IT_REDIS_URL',
        'port_key': 'DI_EFFECT_IT_REDIS_PORT',
        'type': 'url',
        'host': 'localhost',
    },
    {
        'value_key': 'DI_EFFECT_IT_KAFKA_BOOTSTRAP',
        'port_key': 'DI_EFFECT_IT_KAFKA_PORT',
        'type': 'host_port',
        'host': 'localhost',
    },
    {
        'value_key': 'DI_EFFECT_IT_RABBITMQ_URL',
        'port_key': 'DI_EFFECT_IT_RABBITMQ_PORT',
        'type': 'url',
        'host': 'localhost',
    },
    {
        'value_key': 'DI_EFFECT_IT_DOLPHINDB_URL',
        'port_key': 'DI_EFFECT_IT_DOLPHINDB_PORT',
        'type': 'host_port',
        'host': 'localhost',
    },
)
TOOLS_ENV_ENDPOINT_PORT_CONTRACTS = (
    {
        'value_key': 'AIRFLOW_API_BASE_URL',
        'port_key': 'AIRFLOW_HOST_PORT',
        'type': 'url',
        'host': 'localhost',
    },
    {
        'value_key': 'PREFECT_UI_URL',
        'port_key': 'PREFECT_SERVER_PORT',
        'type': 'url',
        'host': 'localhost',
    },
    {
        'value_key': 'DI_EFFECT_OPENLINEAGE_URL',
        'port_key': 'MARQUEZ_API_HOST_PORT',
        'type': 'url',
        'host': 'localhost',
        'path': '/api/v1/lineage',
    },
)
TOOLS_ENV_DATAHUB_KAFKA_CONTRACT = {
    'internal_port_key': 'DATAHUB_KAFKA_INTERNAL_PORT',
    'broker_port_key': 'DATAHUB_KAFKA_BROKER_PORT',
    'host_port_key': 'DATAHUB_KAFKA_BROKER_HOST_PORT',
    'bootstrap_key': 'DATAHUB_KAFKA_BOOTSTRAP_SERVER',
    'advertised_listeners_key': 'DATAHUB_KAFKA_ADVERTISED_LISTENERS',
    'internal_host': 'broker',
    'external_host': 'localhost',
}
