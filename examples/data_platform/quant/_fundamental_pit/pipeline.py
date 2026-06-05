"""Pipeline builder for the fundamental PIT example."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

from di_effect_data.io.spec.database.dolphindb.sink import dolphindb_sink
from di_effect_data.io.spec.database.rdbms.source import rdbms_source
from di_effect_data.io.spec.file import file_sink
from di_effect_data.pipeline.dsl.steps import extract_step
from di_effect_data.pipeline.dsl.steps import load_step
from di_effect_data.pipeline.dsl.steps import pipeline
from di_effect_data.pipeline.spec.core import PipelineSpec
from examples.data_platform._runtime._run_context import build_run_context
from examples.data_platform.quant._fundamental_pit.constants import DEFAULT_TRADE_DATE
from examples.data_platform.quant._fundamental_pit.constants import FACTOR_CSV_NAME
from examples.data_platform.quant._fundamental_pit.constants import FACTOR_DDB_NAME
from examples.data_platform.quant._fundamental_pit.constants import ORDERS_CSV_NAME
from examples.data_platform.quant._fundamental_pit.constants import OUTPUT_DIRNAME
from examples.data_platform.quant._fundamental_pit.constants import OWNERSHIP_TEAM
from examples.data_platform.quant._fundamental_pit.constants import PIPELINE_NAME
from examples.data_platform.quant._fundamental_pit.constants import PNL_JSON_NAME
from examples.data_platform.quant._fundamental_pit.steps import build_fundamental_pit
from examples.data_platform.quant._fundamental_pit.steps import compute_factors
from examples.data_platform.quant._fundamental_pit.steps import extract_pnl
from examples.data_platform.quant._fundamental_pit.steps import generate_orders
from examples.data_platform.quant._fundamental_pit.steps import merge_fundamentals
from examples.data_platform.quant._fundamental_pit.steps import simple_backtest
from examples.data_platform.quant._fundamental_pit.steps import validate_factors_quality
from examples.data_platform.quant._fundamental_pit.steps import validate_prices_quality

# ============================================================================
# Public API
# ============================================================================


def build_a_share_fundamental_pit_spec(base_dir: Path) -> PipelineSpec:
    """Build the A-share fundamental PIT pipeline spec rooted at the provided base directory."""
    run_context = build_run_context(trade_date=DEFAULT_TRADE_DATE)
    source = rdbms_source(database=str(base_dir / 'a_share.db'))
    sinks_dir = base_dir / OUTPUT_DIRNAME
    sinks_dir.mkdir(parents=True, exist_ok=True)

    prices = extract_step(
        name='extract_prices',
        source={**source, 'source.table': 'daily_prices'},
        outputs=('prices',),
        metadata={
            'schema.name': 'a_share_prices',
            'schema.version': 'v1',
        },
    )
    income = extract_step(
        name='extract_income',
        source={**source, 'source.table': 'income_statement'},
        outputs=('income',),
        metadata={
            'schema.name': 'a_share_income',
            'schema.version': 'v1',
        },
    )
    balance = extract_step(
        name='extract_balance',
        source={**source, 'source.table': 'balance_sheet'},
        outputs=('balance',),
        metadata={
            'schema.name': 'a_share_balance',
            'schema.version': 'v1',
        },
    )
    cashflow = extract_step(
        name='extract_cashflow',
        source={**source, 'source.table': 'cashflow_statement'},
        outputs=('cashflow',),
        metadata={
            'schema.name': 'a_share_cashflow',
            'schema.version': 'v1',
        },
    )

    factor_csv = load_step(
        name='load_factor_csv',
        inputs=('factors',),
        sink=file_sink(str(sinks_dir / FACTOR_CSV_NAME), fmt='csv'),
    )
    factor_ddb = load_step(
        name='load_factor_ddb',
        inputs=('factors',),
        sink=dolphindb_sink(
            database='dfs://quant',
            table='factor_daily',
            path=str(sinks_dir / FACTOR_DDB_NAME),
        ),
    )
    orders_csv = load_step(
        name='load_orders_csv',
        inputs=('orders',),
        sink=file_sink(str(sinks_dir / ORDERS_CSV_NAME), fmt='csv'),
    )
    pnl_json = load_step(
        name='load_pnl_json',
        inputs=('pnl',),
        sink=file_sink(str(sinks_dir / PNL_JSON_NAME), fmt='json'),
    )

    builder = (
        pipeline(
            PIPELINE_NAME,
            run_context=run_context,
            require_run_context=True,
        )
        .metadata(
            {
                'ownership.team': OWNERSHIP_TEAM,
                'catalog.tier': 'silver',
                'governance.classification': 'internal',
                'governance.region': 'cn-hk',
                'workload.class': 'batch',
                'release.version': 'v1',
            }
        )
        .steps(
            prices,
            income,
            balance,
            cashflow,
            validate_prices_quality,
            merge_fundamentals,
            build_fundamental_pit,
            compute_factors,
            validate_factors_quality,
            simple_backtest,
            generate_orders,
            extract_pnl,
            factor_csv,
            factor_ddb,
            orders_csv,
            pnl_json,
        )
    )
    return builder.build()
