"""Optional package descriptor records.

Responsibility: own normalized third-party package records for the optional catalog.
Usage: imported by the public catalog interface when resolving package facts.
Boundary: static descriptor construction only; no optional package imports.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import Mapping
from typing import Optional

from di_effect_core.optional.dependencies import OptionalDependencyDescriptor

from . import ids

# ============================================================================
# Private Helpers
# ============================================================================


def _package(
    package_id: str,
    import_path: str,
    latest_supported_version: str,
    *,
    min_python: str = '3.10',
    requirement: Optional[str] = None,
    selection_rationale: Optional[str] = None,
    runtime_version_spec: Optional[str] = None,
) -> OptionalDependencyDescriptor:
    """Return one normalized package catalog record."""
    return OptionalDependencyDescriptor(
        dependency_id=package_id,
        distribution=package_id,
        import_path=import_path,
        latest_supported_version=latest_supported_version,
        min_python=min_python,
        requirement=requirement
        or f"{package_id}>={latest_supported_version}; python_version >= '{min_python}'",
        selection_rationale=selection_rationale,
        runtime_version_spec=runtime_version_spec,
    )


# ============================================================================
# Module State
# ============================================================================

_PACKAGES: Mapping[str, OptionalDependencyDescriptor] = {
    package.dependency_id: package
    for package in (
        _package(ids.ECOSYSTEM_PACKAGE_ACRYL_DATAHUB, 'datahub', '1.5.0.18'),
        _package(ids.ECOSYSTEM_PACKAGE_ADBC_DRIVER_MANAGER, 'adbc_driver_manager', '1.11.0'),
        _package(ids.ECOSYSTEM_PACKAGE_ADBC_DRIVER_POSTGRESQL, 'adbc_driver_postgresql', '1.11.0'),
        _package(ids.ECOSYSTEM_PACKAGE_ADBC_DRIVER_SQLITE, 'adbc_driver_sqlite', '1.11.0'),
        _package(ids.ECOSYSTEM_PACKAGE_APACHE_AIRFLOW, 'airflow', '3.2.1'),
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
            min_python='3.8',
            selection_rationale='py36/py37 retain bcrypt>=3.2.0 while py38+ tracks current wheels',
            runtime_version_spec='>=3.2.0',
        ),
        _package(
            ids.ECOSYSTEM_PACKAGE_BIDICT,
            'bidict',
            '0.23.1',
            min_python='3.8',
            selection_rationale='py36 retains bidict>=0.21.4,<0.22; py37 retains bidict>=0.22.1,<0.23',
            runtime_version_spec='>=0.21.4',
        ),
        _package(ids.ECOSYSTEM_PACKAGE_BOTO3, 'boto3', '1.43.4'),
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
            min_python='3.9',
            requirement="cryptography>=48.0.0; python_version >= '3.9' "
            "and python_full_version != '3.9.0' "
            "and python_full_version != '3.9.1'",
            selection_rationale='py36-py38 and py39.0/py39.1 retain cryptography>=3.4.0',
            runtime_version_spec='>=3.4.0',
        ),
        _package(ids.ECOSYSTEM_PACKAGE_DAGSTER, 'dagster', '1.13.3'),
        _package(ids.ECOSYSTEM_PACKAGE_DAGSTER_WEBSERVER, 'dagster_webserver', '1.13.3'),
        _package(
            ids.ECOSYSTEM_PACKAGE_DASK,
            'dask.distributed',
            '2023.7.1',
            requirement="dask[distributed]==2023.7.1; python_version >= '3.10'",
            selection_rationale='aligned with soda-core-pandas-dask dask-sql<2023.10 profile',
        ),
        _package(ids.ECOSYSTEM_PACKAGE_DBT_CORE, 'dbt', '1.11.8'),
        _package(
            ids.ECOSYSTEM_PACKAGE_DI_EFFECT_STDLIB,
            'di_effect_stdlib',
            '0.4.0',
            min_python='3.6',
            requirement='di-effect-stdlib[logging]>=0.4.0',
        ),
        _package(ids.ECOSYSTEM_PACKAGE_DELTALAKE, 'deltalake', '1.5.1'),
        _package(
            ids.ECOSYSTEM_PACKAGE_DOLPHINDB,
            'dolphindb',
            '3.0.4.2',
            min_python='3.8',
        ),
        _package(ids.ECOSYSTEM_PACKAGE_DUCKDB, 'duckdb', '1.5.2'),
        _package(
            ids.ECOSYSTEM_PACKAGE_DYNACONF,
            'dynaconf',
            '3.2.13',
            min_python='3.8',
            selection_rationale='py36 retains dynaconf>=3.1.5,<3.2; py37 retains dynaconf>=3.1.11,<3.2',
            runtime_version_spec='>=3.1.5',
        ),
        _package(
            ids.ECOSYSTEM_PACKAGE_FILELOCK,
            'filelock',
            '3.29.0',
            selection_rationale='py36 retains filelock>=3.4.1,<3.5; py37 retains filelock>=3.12.2,<3.13; '
            'py38 retains filelock>=3.16.1,<3.17; py39 retains filelock>=3.19.1,<3.20',
            runtime_version_spec='>=3.4.1',
        ),
        _package(ids.ECOSYSTEM_PACKAGE_FSSPEC, 'fsspec', '2026.4.0'),
        _package(ids.ECOSYSTEM_PACKAGE_GREAT_EXPECTATIONS, 'great_expectations', '1.17.1'),
        _package(
            ids.ECOSYSTEM_PACKAGE_GRPCIO,
            'grpc',
            '1.80.0',
            min_python='3.9',
            selection_rationale='runtime probe keeps grpcio>=1.48.0 for py37/py38 transport support',
            runtime_version_spec='>=1.48.0',
        ),
        _package(
            ids.ECOSYSTEM_PACKAGE_HUMANIZE,
            'humanize',
            '4.15.0',
            selection_rationale='py36 retains humanize>=3.14,<3.15; py37 retains humanize>=4.6,<4.7; '
            'py38 retains humanize>=4.10,<4.11; py39 retains humanize>=4.13,<4.14',
            runtime_version_spec='>=3.14',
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
            min_python='3.9',
            selection_rationale='py36 retains joblib>=1.1.1,<1.2; py37 retains joblib>=1.3.2,<1.4; '
            'py38 retains joblib>=1.4.2,<1.5',
            runtime_version_spec='>=1.1.1',
        ),
        _package(
            ids.ECOSYSTEM_PACKAGE_KAFKA_PYTHON,
            'kafka',
            '2.3.1',
            min_python='3.6',
            requirement='kafka-python>=2.3.1',
        ),
        _package(ids.ECOSYSTEM_PACKAGE_LANGCHAIN, 'langchain', '1.2.17'),
        _package(ids.ECOSYSTEM_PACKAGE_LLAMA_INDEX, 'llama_index', '0.14.21'),
        _package(
            ids.ECOSYSTEM_PACKAGE_MAKEFUN,
            'makefun',
            '1.16.0',
            min_python='3.6',
            requirement='makefun>=1.16.0',
        ),
        _package(
            ids.ECOSYSTEM_PACKAGE_MARSHMALLOW,
            'marshmallow',
            '4.3.0',
            selection_rationale='py36 retains marshmallow==3.14.1; py37 retains marshmallow>=3.19,<3.20; '
            'py38 retains marshmallow>=3.22,<3.23; py39 retains marshmallow>=4.0.1,<4.1',
            runtime_version_spec='>=3.14.1',
        ),
        _package(ids.ECOSYSTEM_PACKAGE_MCP, 'mcp', '1.27.0'),
        _package(
            ids.ECOSYSTEM_PACKAGE_MSGPACK,
            'msgpack',
            '1.1.2',
            min_python='3.9',
            selection_rationale='py36/py37 retain msgpack>=1.0.5,<1.1; py38 retains msgpack>=1.1.1,<1.2',
            runtime_version_spec='>=1.0.5',
        ),
        _package(
            ids.ECOSYSTEM_PACKAGE_MSGSPEC,
            'msgspec',
            '0.21.1',
            selection_rationale='py38 retains msgspec>=0.18.6,<0.19; py39 retains msgspec>=0.20,<0.21',
            runtime_version_spec='>=0.18.6',
        ),
        _package(
            ids.ECOSYSTEM_PACKAGE_MYST_PARSER,
            'myst_parser',
            '5.0.0',
            min_python='3.11',
            requirement="myst-parser>=5.0.0,<6; python_version >= '3.11'",
            selection_rationale='py36 retains myst-parser>=0.16.1,<0.17; '
            'py37 retains myst-parser>=1,<2; py38/py39 retain myst-parser>=3.0.1,<4; '
            'py310 retains myst-parser>=4.0.1,<5',
            runtime_version_spec='>=0.16.1,<6',
        ),
        _package(
            ids.ECOSYSTEM_PACKAGE_NETWORKX,
            'networkx',
            '3.6.1',
            min_python='3.11',
            selection_rationale='py36 retains networkx>=2.5.1,<2.6; py37 retains networkx>=2.6.3,<2.7; '
            'py38-py310 retain their latest Python-compatible 3.x minors',
            runtime_version_spec='>=2.5.1,<4',
        ),
        _package(
            ids.ECOSYSTEM_PACKAGE_NUMPY,
            'numpy',
            '2.4.4',
            min_python='3.11',
        ),
        _package(
            ids.ECOSYSTEM_PACKAGE_OPENAI,
            'openai',
            '2.34.0',
            min_python='3.9',
        ),
        _package(ids.ECOSYSTEM_PACKAGE_OPENLINEAGE_PYTHON, 'openlineage', '1.46.0'),
        _package(
            ids.ECOSYSTEM_PACKAGE_OPENMETADATA_INGESTION,
            'metadata',
            '1.12.6.4',
            min_python='3.9',
        ),
        _package(
            ids.ECOSYSTEM_PACKAGE_OPENTELEMETRY_API,
            'opentelemetry',
            '1.41.1',
            min_python='3.9',
        ),
        _package(
            ids.ECOSYSTEM_PACKAGE_OPENTELEMETRY_SDK,
            'opentelemetry.sdk',
            '1.41.1',
            min_python='3.9',
        ),
        _package(
            ids.ECOSYSTEM_PACKAGE_ORJSON,
            'orjson',
            '3.11.8',
            selection_rationale='py36 retains orjson>=3.6.1,<3.7; py37 retains orjson>=3.9.7,<3.10; '
            'py38 retains orjson>=3.10.15,<3.11; py39 retains orjson>=3.11.5,<3.12',
            runtime_version_spec='>=3.6.1',
        ),
        _package(
            ids.ECOSYSTEM_PACKAGE_OSS2,
            'oss2',
            '2.19.1',
            min_python='3.6',
            requirement='oss2>=2.19.1',
        ),
        _package(
            ids.ECOSYSTEM_PACKAGE_PANDAS,
            'pandas',
            '3.0.2',
            min_python='3.11',
        ),
        _package(
            ids.ECOSYSTEM_PACKAGE_PARAMIKO,
            'paramiko',
            '4.0.0',
            min_python='3.9',
        ),
        _package(
            ids.ECOSYSTEM_PACKAGE_PIKA,
            'pika',
            '1.3.2',
            min_python='3.7',
        ),
        _package(ids.ECOSYSTEM_PACKAGE_POLARS, 'polars', '1.40.1'),
        _package(ids.ECOSYSTEM_PACKAGE_PREFECT, 'prefect', '3.6.29'),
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
            '2.13.3',
            min_python='3.9',
            selection_rationale='pydantic v1 track retains pydantic>=1.7.4,<2; '
            'pydantic v2 py37 retains >=2.5.3,<2.6; py38 retains >=2.10.6,<2.11',
            runtime_version_spec='>=1.7.4',
        ),
        _package(
            ids.ECOSYSTEM_PACKAGE_PYJWT,
            'jwt',
            '2.12.1',
            min_python='3.9',
            selection_rationale='py36-py38 retain pyjwt>=2.3.0 while py39+ tracks current release',
            runtime_version_spec='>=2.3.0',
        ),
        _package(
            ids.ECOSYSTEM_PACKAGE_PYMYSQL,
            'pymysql',
            '1.1.3',
            min_python='3.9',
        ),
        _package(
            ids.ECOSYSTEM_PACKAGE_PYTHON_DATEUTIL,
            'dateutil.parser',
            '2.9.0.post0',
            min_python='2.7',
            requirement='python-dateutil>=2.9.0.post0',
        ),
        _package(
            ids.ECOSYSTEM_PACKAGE_PYTHON_DOTENV,
            'dotenv',
            '1.2.2',
            selection_rationale='py36 retains python-dotenv>=0.20,<0.21; py37 retains >=0.21.1,<0.22; '
            'py38 retains >=1.0.1,<1.1; py39 retains >=1.2.1,<1.3',
            runtime_version_spec='>=0.20',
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
            min_python='3.6',
            requirement='psutil>=7.2.2',
        ),
        _package(ids.ECOSYSTEM_PACKAGE_RAY, 'ray', '2.55.1'),
        _package(ids.ECOSYSTEM_PACKAGE_REDIS, 'redis', '7.4.0'),
        _package(
            ids.ECOSYSTEM_PACKAGE_RICH,
            'rich',
            '15.0.0',
            min_python='3.9',
            selection_rationale='py36 retains rich>=10.11.0,<11; py37 retains rich>=13.8.1,<13.9; '
            'py38 retains rich>=14.3.4,<15',
            runtime_version_spec='>=10.11.0',
        ),
        _package(
            ids.ECOSYSTEM_PACKAGE_RX,
            'rx',
            '3.2.0',
            min_python='3.6',
        ),
        _package(
            ids.ECOSYSTEM_PACKAGE_SPHINX,
            'sphinx',
            '9.1.0',
            min_python='3.12',
            requirement="sphinx>=9.1.0,<10; python_version >= '3.12'",
            selection_rationale='docs extra pins Sphinx by Python and myst-parser compatibility: '
            'py36 uses >=4.5,<5; py37 uses >=5.3,<6; py38/py39 use >=7.x,<8; '
            'py310 uses >=8.1.3,<9; py311 uses >=9.0.4,<10',
            runtime_version_spec='>=4.5,<10',
        ),
        _package(
            ids.ECOSYSTEM_PACKAGE_SPHINX_RTD_THEME,
            'sphinx_rtd_theme',
            '3.1.0',
            min_python='3.8',
            requirement="sphinx-rtd-theme>=3.1.0,<4; python_version >= '3.8'",
            selection_rationale='py36 retains sphinx-rtd-theme>=1.3,<2 for myst-parser 0.16/Sphinx <5; '
            'py37 retains sphinx-rtd-theme>=2,<3 for Sphinx 5',
            runtime_version_spec='>=1.3,<4',
        ),
        _package(
            ids.ECOSYSTEM_PACKAGE_SODA_CORE_PANDAS_DASK,
            'soda',
            '3.5.6',
            min_python='3.9',
            requirement="soda-core-pandas-dask>=3.5.6; python_version >= '3.9' "
            "and python_version < '3.12'",
        ),
        _package(ids.ECOSYSTEM_PACKAGE_SQLALCHEMY, 'sqlalchemy', '2.0.49'),
        _package(
            ids.ECOSYSTEM_PACKAGE_STRUCTLOG,
            'structlog',
            '25.5.0',
            min_python='3.8',
            selection_rationale='py36 retains structlog>=21.5.0,<22; py37 retains structlog>=23.1.0,<24',
            runtime_version_spec='>=21.5.0',
        ),
        _package(ids.ECOSYSTEM_PACKAGE_TEMPORALIO, 'temporalio', '1.27.0'),
        _package(
            ids.ECOSYSTEM_PACKAGE_TENACITY,
            'tenacity',
            '9.1.4',
            selection_rationale='py36 retains tenacity>=8.2.2,<8.3; py37 retains tenacity>=8.2.3,<8.3; '
            'py38 retains tenacity>=9.0,<9.1; py39 retains tenacity>=9.1.2,<9.2',
            runtime_version_spec='>=8.2.2',
        ),
        _package(
            ids.ECOSYSTEM_PACKAGE_TOMLI_W,
            'tomli_w',
            '1.2.0',
            min_python='3.9',
            selection_rationale='py36 retains tomli-w>=0.4,<0.5; py37/py38 retain tomli-w>=1.0,<1.1',
            runtime_version_spec='>=0.4',
        ),
        _package(
            ids.ECOSYSTEM_PACKAGE_TQDM,
            'tqdm',
            '4.67.3',
            min_python='3.7',
            selection_rationale='py36 retains tqdm>=4.64.1,<4.65',
            runtime_version_spec='>=4.64.1',
        ),
        _package(
            ids.ECOSYSTEM_PACKAGE_WRAPT,
            'wrapt',
            '2.1.2',
            min_python='3.9',
            selection_rationale='py36/py37 retain wrapt>=1.16,<2; py38 retains wrapt>=2.0.1,<2.1',
            runtime_version_spec='>=1.16.0',
        ),
    )
}
