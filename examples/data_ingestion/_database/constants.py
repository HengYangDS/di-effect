"""Constants for the database connector example."""

# ============================================================================
# Config
# ============================================================================

POSTGRES_DSN = 'postgres://localhost'
POSTGRES_TIMEOUT_S = 5
MYSQL_HOST = 'localhost'
MYSQL_USER = 'admin'
MYSQL_PASSWORD = 'ChangeMe_123!'
MYSQL_DATABASE = 'db'
MSSQL_DSN = 'Driver=SQL;Server=localhost'
REDIS_URL = 'redis://localhost:6379/0'
DUCKDB_PATH = 'analytics.db'
DUCKDB_READ_ONLY = True
DOLPHINDB_URL = 'localhost:8848'
KAFKA_BOOTSTRAP = 'localhost:9092'
KAFKA_TOPICS = ['market_ticks']
KAFKA_GROUP = 'a_share_demo'
RABBITMQ_URL = 'amqp://admin:ChangeMe_123!@localhost:5672'
