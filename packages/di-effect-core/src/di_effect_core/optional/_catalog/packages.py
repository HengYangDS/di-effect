"""Optional package descriptor records.

Responsibility:
    Own normalized third-party package records for the optional catalog.
Usage:
    Imported by the public catalog interface when resolving package facts.
Boundary:
    Static descriptor construction only; no optional package imports.
"""

# ============================================================================
# Imports
# ============================================================================

from collections.abc import Mapping

from di_effect_core.optional.dependencies import OptionalDependencyDescriptor

from . import ids

# ============================================================================
# Private Helpers
# ============================================================================

_ACTIVE_MIN_PYTHON = '3.12'


def _minor_version(value: str) -> tuple[int, int]:
    major, minor = value.split('.', 2)[:2]
    return int(major), int(minor)


def _epoch_min_python(value: str) -> str:
    if _minor_version(value) < _minor_version(_ACTIVE_MIN_PYTHON):
        return _ACTIVE_MIN_PYTHON
    return value


def _package(
    package_id: str,
    import_path: str,
    latest_fixtureed_version: str,
    *,
    min_python: str = _ACTIVE_MIN_PYTHON,
    requirement: str | None = None,
    selection_rationale: str | None = None,
    runtime_version_spec: str | None = None,
) -> OptionalDependencyDescriptor:
    """Return one normalized package catalog record."""
    return OptionalDependencyDescriptor(
        dependency_id=package_id,
        distribution=package_id,
        import_path=import_path,
        latest_fixtureed_version=latest_fixtureed_version,
        min_python=_epoch_min_python(min_python),
        requirement=requirement or f'{package_id}>={latest_fixtureed_version}',
        selection_rationale=selection_rationale,
        runtime_version_spec=runtime_version_spec,
    )


# ============================================================================
# Module State
# ============================================================================

_PACKAGES: Mapping[str, OptionalDependencyDescriptor] = {
    package.dependency_id: package
    for package in (
        _package(ids.ECOSYSTEM_PACKAGE_ACRYL_DATAHUB, 'datahub', '1.6.0'),
        _package(ids.ECOSYSTEM_PACKAGE_ADBC_DRIVER_MANAGER, 'adbc_driver_manager', '1.11.0'),
        _package(ids.ECOSYSTEM_PACKAGE_ADBC_DRIVER_POSTGRESQL, 'adbc_driver_postgresql', '1.11.0'),
        _package(ids.ECOSYSTEM_PACKAGE_ADBC_DRIVER_SQLITE, 'adbc_driver_sqlite', '1.11.0'),
        _package(ids.ECOSYSTEM_PACKAGE_APACHE_AIRFLOW, 'airflow', '3.2.2'),
        _package(
            ids.ECOSYSTEM_PACKAGE_APACHE_DOLPHINSCHEDULER,
            'pydolphinscheduler',
            '4.1.0',
            min_python='3.9',
        ),
        _package(
            ids.ECOSYSTEM_PACKAGE_BCRYPT,
            'bcrypt',
            '5.0.0',
        ),
        _package(
            ids.ECOSYSTEM_PACKAGE_BIDICT,
            'bidict',
            '0.23.1',
        ),
        _package(ids.ECOSYSTEM_PACKAGE_BOTO3, 'boto3', '1.43.24'),
        _package(
            ids.ECOSYSTEM_PACKAGE_CRONITER,
            'croniter',
            '6.2.2',
            min_python='3.9',
        ),
        _package(
            ids.ECOSYSTEM_PACKAGE_CRYPTOGRAPHY,
            'cryptography',
            '48.0.0',
        ),
        _package(ids.ECOSYSTEM_PACKAGE_DAGSTER, 'dagster', '1.13.8'),
        _package(ids.ECOSYSTEM_PACKAGE_DAGSTER_WEBSERVER, 'dagster_webserver', '1.13.8'),
        _package(
            ids.ECOSYSTEM_PACKAGE_DASK,
            'dask.distributed',
            '2023.7.1',
            requirement='dask[distributed]==2023.7.1',
            selection_rationale='aligned with soda-core-pandas-dask dask-sql<2023.10 profile',
        ),
        _package(ids.ECOSYSTEM_PACKAGE_DBT_CORE, 'dbt', '1.11.11'),
        _package(
            ids.ECOSYSTEM_PACKAGE_DI_EFFECT_STDLIB,
            'di_effect_stdlib',
            '0.4.0',
            requirement='di-effect-stdlib[logging]>=0.4.0',
        ),
        _package(ids.ECOSYSTEM_PACKAGE_DELTALAKE, 'deltalake', '1.6.0'),
        _package(
            ids.ECOSYSTEM_PACKAGE_DOLPHINDB,
            'dolphindb',
            '3.0.4.2',
            min_python='3.8',
        ),
        _package(ids.ECOSYSTEM_PACKAGE_DUCKDB, 'duckdb', '1.5.3'),
        _package(
            ids.ECOSYSTEM_PACKAGE_DYNACONF,
            'dynaconf',
            '3.2.13',
        ),
        _package(
            ids.ECOSYSTEM_PACKAGE_FILELOCK,
            'filelock',
            '3.29.1',
        ),
        _package(ids.ECOSYSTEM_PACKAGE_FSSPEC, 'fsspec', '2026.4.0'),
        _package(ids.ECOSYSTEM_PACKAGE_GREAT_EXPECTATIONS, 'great_expectations', '1.18.0'),
        _package(
            ids.ECOSYSTEM_PACKAGE_GRPCIO,
            'grpc',
            '1.81.0',
        ),
        _package(
            ids.ECOSYSTEM_PACKAGE_HUMANIZE,
            'humanize',
            '4.15.0',
        ),
        _package(
            ids.ECOSYSTEM_PACKAGE_HTTPX,
            'httpx',
            '0.28.1',
            min_python='3.8',
        ),
        _package(
            ids.ECOSYSTEM_PACKAGE_INFLECTION,
            'inflection',
            '0.5.1',
            min_python='3.5',
            requirement='inflection>=0.5.1',
        ),
        _package(
            ids.ECOSYSTEM_PACKAGE_JOBLIB,
            'joblib',
            '1.5.3',
        ),
        _package(
            ids.ECOSYSTEM_PACKAGE_KAFKA_PYTHON,
            'kafka',
            '2.3.2',
            requirement='kafka-python>=2.3.2',
        ),
        _package(ids.ECOSYSTEM_PACKAGE_LANGCHAIN, 'langchain', '1.3.4'),
        _package(ids.ECOSYSTEM_PACKAGE_LLAMA_INDEX, 'llama_index', '0.14.22'),
        _package(
            ids.ECOSYSTEM_PACKAGE_MAKEFUN,
            'makefun',
            '1.16.0',
            requirement='makefun>=1.16.0',
        ),
        _package(
            ids.ECOSYSTEM_PACKAGE_MARSHMALLOW,
            'marshmallow',
            '4.3.0',
        ),
        _package(ids.ECOSYSTEM_PACKAGE_MCP, 'mcp', '1.27.2'),
        _package(
            ids.ECOSYSTEM_PACKAGE_MSGPACK,
            'msgpack',
            '1.1.2',
        ),
        _package(
            ids.ECOSYSTEM_PACKAGE_MSGSPEC,
            'msgspec',
            '0.21.1',
        ),
        _package(
            ids.ECOSYSTEM_PACKAGE_MYST_PARSER,
            'myst_parser',
            '5.1.0',
            requirement='myst-parser>=5.1.0,<6',
        ),
        _package(
            ids.ECOSYSTEM_PACKAGE_NETWORKX,
            'networkx',
            '3.6.1',
        ),
        _package(
            ids.ECOSYSTEM_PACKAGE_NUMPY,
            'numpy',
            '2.4.6',
            min_python='3.11',
        ),
        _package(
            ids.ECOSYSTEM_PACKAGE_OPENAI,
            'openai',
            '2.41.0',
            min_python='3.9',
        ),
        _package(ids.ECOSYSTEM_PACKAGE_OPENLINEAGE_PYTHON, 'openlineage', '1.48.0'),
        _package(
            ids.ECOSYSTEM_PACKAGE_OPENMETADATA_INGESTION,
            'metadata',
            '1.12.10.0',
            min_python='3.9',
        ),
        _package(
            ids.ECOSYSTEM_PACKAGE_OPENTELEMETRY_API,
            'opentelemetry',
            '1.42.1',
            min_python='3.9',
        ),
        _package(
            ids.ECOSYSTEM_PACKAGE_OPENTELEMETRY_SDK,
            'opentelemetry.sdk',
            '1.42.1',
            min_python='3.9',
        ),
        _package(
            ids.ECOSYSTEM_PACKAGE_ORJSON,
            'orjson',
            '3.11.9',
        ),
        _package(
            ids.ECOSYSTEM_PACKAGE_OSS2,
            'oss2',
            '2.19.1',
            requirement='oss2>=2.19.1',
        ),
        _package(
            ids.ECOSYSTEM_PACKAGE_PANDAS,
            'pandas',
            '3.0.3',
            min_python='3.11',
        ),
        _package(
            ids.ECOSYSTEM_PACKAGE_PARAMIKO,
            'paramiko',
            '5.0.0',
            min_python='3.9',
        ),
        _package(
            ids.ECOSYSTEM_PACKAGE_PIKA,
            'pika',
            '1.4.1',
            min_python='3.7',
        ),
        _package(ids.ECOSYSTEM_PACKAGE_POLARS, 'polars', '1.41.2'),
        _package(ids.ECOSYSTEM_PACKAGE_PREFECT, 'prefect', '3.7.4'),
        _package(
            ids.ECOSYSTEM_PACKAGE_PROMETHEUS_CLIENT,
            'prometheus_client',
            '0.25.0',
            min_python='3.9',
        ),
        _package(
            ids.ECOSYSTEM_PACKAGE_PSYCOGP2_BINARY,
            'psycopg2',
            '2.9.12',
            min_python='3.9',
        ),
        _package(ids.ECOSYSTEM_PACKAGE_PYARROW, 'pyarrow', '24.0.0'),
        _package(
            ids.ECOSYSTEM_PACKAGE_PYDANTIC,
            'pydantic',
            '2.13.4',
            runtime_version_spec='>=2',
        ),
        _package(
            ids.ECOSYSTEM_PACKAGE_PYJWT,
            'jwt',
            '2.13.0',
        ),
        _package(
            ids.ECOSYSTEM_PACKAGE_PYMYSQL,
            'pymysql',
            '1.2.0',
            min_python='3.9',
        ),
        _package(
            ids.ECOSYSTEM_PACKAGE_PYTHON_DATEUTIL,
            'dateutil.parser',
            '2.9.0.post0',
            requirement='python-dateutil>=2.9.0.post0',
        ),
        _package(
            ids.ECOSYSTEM_PACKAGE_PYTHON_DOTENV,
            'dotenv',
            '1.2.2',
        ),
        _package(
            ids.ECOSYSTEM_PACKAGE_PYODBC,
            'pyodbc',
            '5.3.0',
            min_python='3.9',
        ),
        _package(
            ids.ECOSYSTEM_PACKAGE_PSUTIL,
            'psutil',
            '7.2.2',
            requirement='psutil>=7.2.2',
        ),
        _package(ids.ECOSYSTEM_PACKAGE_RAY, 'ray', '2.55.1'),
        _package(ids.ECOSYSTEM_PACKAGE_REDIS, 'redis', '8.0.0'),
        _package(
            ids.ECOSYSTEM_PACKAGE_RICH,
            'rich',
            '15.0.0',
        ),
        _package(
            ids.ECOSYSTEM_PACKAGE_RX,
            'rx',
            '3.2.0',
        ),
        _package(
            ids.ECOSYSTEM_PACKAGE_SPHINX,
            'sphinx',
            '9.1.0',
            requirement='sphinx>=9.1.0,<10',
        ),
        _package(
            ids.ECOSYSTEM_PACKAGE_SPHINX_RTD_THEME,
            'sphinx_rtd_theme',
            '3.1.0',
            requirement='sphinx-rtd-theme>=3.1.0,<4',
        ),
        _package(
            ids.ECOSYSTEM_PACKAGE_SODA_CORE_PANDAS_DASK,
            'soda',
            '3.5.6',
            requirement='soda-core-pandas-dask>=3.5.6',
        ),
        _package(ids.ECOSYSTEM_PACKAGE_SQLALCHEMY, 'sqlalchemy', '2.0.50'),
        _package(
            ids.ECOSYSTEM_PACKAGE_STRUCTLOG,
            'structlog',
            '26.1.0',
        ),
        _package(ids.ECOSYSTEM_PACKAGE_TEMPORALIO, 'temporalio', '1.28.0'),
        _package(
            ids.ECOSYSTEM_PACKAGE_TENACITY,
            'tenacity',
            '9.1.4',
        ),
        _package(
            ids.ECOSYSTEM_PACKAGE_TOMLI_W,
            'tomli_w',
            '1.2.0',
        ),
        _package(
            ids.ECOSYSTEM_PACKAGE_TQDM,
            'tqdm',
            '4.68.1',
        ),
        _package(
            ids.ECOSYSTEM_PACKAGE_WRAPT,
            'wrapt',
            '2.2.1',
        ),
    )
}
