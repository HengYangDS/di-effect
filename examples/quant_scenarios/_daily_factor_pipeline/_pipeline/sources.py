"""Sources and sinks for the quant daily factor pipeline."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import Dict
from typing import Mapping

from di_effect_adapters.database.sql.keys import SQL_DIALECT as SQL_DIALECT_KEY
from di_effect_data.io.spec.database.dolphindb.sink import dolphindb_sink
from di_effect_data.io.spec.database.rdbms.source import rdbms_source
from di_effect_data.io.spec.file import file_sink
from di_effect_data.metadata.keys.resource import RESOURCE_URI as RESOURCE_URI_KEY
from di_effect_data.pipeline.dsl.steps import extract_step
from examples.quant_scenarios._daily_factor_pipeline.constants import CHECKPOINT_KEY
from examples.quant_scenarios._daily_factor_pipeline.constants import SQL_RESOURCE_URI
from examples.quant_scenarios._daily_factor_pipeline.constants import TABLE_NAME

# ============================================================================
# Private Helpers
# ============================================================================


def _build_quant_daily_source() -> Mapping[str, object]:
    """Build source spec."""
    source_mysql = rdbms_source(table=TABLE_NAME)
    source_mysql['source.pk'] = {TABLE_NAME: ['trade_date', 'symbol']}
    return source_mysql


def _build_quant_daily_sinks(checkpoint_path: Path) -> Dict[str, object]:
    """Build quant daily sinks."""
    sink_zipper = dolphindb_sink(
        database='dfs://ods',
        table='a_share_daily_zipper',
        path=str(checkpoint_path.parent / 'a_share_daily_zipper.json'),
    )
    sink_zipper['sink.schema'] = 'zipper'
    sink_factor_ddb = dolphindb_sink(
        database='dfs://factor',
        table='a_share_factor_daily',
        path=str(checkpoint_path.parent / 'a_share_factor_daily.json'),
        mode='defer',
    )
    sink_factor_ddb['sink.schema'] = 'factor'
    sink_factor_csv = file_sink(
        path=str(checkpoint_path.parent / 'a_share_factor_daily.csv'),
        fmt='csv',
    )
    sink_checkpoint = file_sink(
        path=str(checkpoint_path.parent / 'cdc_checkpoint.json'),
        fmt='json',
    )
    sink_watermark = file_sink(
        path=str(checkpoint_path.parent / 'cdc_watermark.json'),
        fmt='json',
    )
    sink_factor_stats = file_sink(
        path=str(checkpoint_path.parent / 'factor_stats.json'),
        fmt='json',
    )
    sink_quality_snapshot = file_sink(
        path=str(checkpoint_path.parent / 'quality_snapshot.json'),
        fmt='json',
    )
    sink_quality_factor = file_sink(
        path=str(checkpoint_path.parent / 'quality_factor.json'),
        fmt='json',
    )
    return {
        'zipper': sink_zipper,
        'factor_ddb': sink_factor_ddb,
        'factor_csv': sink_factor_csv,
        'checkpoint': sink_checkpoint,
        'watermark': sink_watermark,
        'factor_stats': sink_factor_stats,
        'quality_snapshot': sink_quality_snapshot,
        'quality_factor': sink_quality_factor,
    }


def _build_quant_daily_extract_step(
    source_mysql: Mapping[str, object], checkpoint_path: Path
) -> object:
    """Build quant daily extract step."""
    return extract_step(
        name='extract_mysql_snapshot',
        source=source_mysql,
        outputs=('daily_snapshot',),
        metadata={
            RESOURCE_URI_KEY: str(SQL_RESOURCE_URI),
            SQL_DIALECT_KEY: 'mysql',
            'checkpoint.key': CHECKPOINT_KEY,
            'checkpoint.store.type': 'file',
            'checkpoint.store.uri': str(checkpoint_path),
        },
    )
