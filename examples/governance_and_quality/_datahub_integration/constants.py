"""Constants for the DataHub integration example."""

# ============================================================================
# Config
# ============================================================================

ARTIFACTS_DIRNAME = 'datahub_emit'
DEFAULT_PLATFORM = 'dolphindb'
DEFAULT_ENV = 'PROD'
DEFAULT_URL = 'http://localhost:8086'

ENV_PLATFORM = 'DI_EFFECT_DATAHUB_PLATFORM'
ENV_ENV = 'DI_EFFECT_DATAHUB_ENV'
ENV_EMIT = 'DI_EFFECT_DATAHUB_EMIT'
ENV_URL = 'DI_EFFECT_DATAHUB_URL'

DATASETS = (
    {
        'name': 'ds://raw/a_share/daily_bars',
        'owner': 'data-platform',
        'tags': ('raw', 'a_share'),
        'metadata': {'tier': 'bronze'},
        'description': 'A-share daily bars (raw, PIT)',
        'schema': {'name': 'a_share_daily_bars', 'version': '1'},
        'governance': {
            'governance.classification': 'internal',
            'governance.region': 'cn-hk',
        },
    },
    {
        'name': 'ds://mart/a_share/factors',
        'owner': 'quant-research',
        'tags': ('mart', 'a_share'),
        'metadata': {'tier': 'gold'},
        'description': 'A-share factor mart (daily)',
        'schema': {'name': 'a_share_factor_mart', 'version': '1'},
        'governance': {
            'governance.classification': 'internal',
            'governance.region': 'cn-hk',
        },
    },
)
