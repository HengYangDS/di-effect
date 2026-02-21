# di-effect Examples - Quantitative Data Platform Learning Path

**Learn di-effect data platform framework through real-world quantitative finance scenarios.**

## 🎯 Quick Start

```bash
# Install core packages
pip install -e packages/di-effect-core
pip install -e packages/di-effect-data

# Run your first example
python -m examples.foundations.injector_basics

# Run complete quantitative pipeline
python -m examples.quant_scenarios.daily_factor_pipeline
```

______________________________________________________________________

## 📖 Glossary (Quantitative Finance Terms)

**For readers new to quantitative finance**, here are key terms used throughout the examples:

| Term                | Full Name                              | Explanation                                                                                                       |
| ------------------- | -------------------------------------- | ----------------------------------------------------------------------------------------------------------------- |
| **CDC**             | Change Data Capture                    | Technology to track and capture database changes (inserts/updates/deletes) as event streams                       |
| **PIT**             | Point-in-Time                          | Historical data snapshot showing exactly what information was available at a specific moment in time              |
| **A-share**         | Chinese A-shares                       | Stocks of mainland China-based companies traded on Shanghai or Shenzhen stock exchanges (denominated in RMB)      |
| **Zipper Table**    | SCD Type 2 (Slowly Changing Dimension) | Data structure tracking all historical versions with start/end timestamps (like a zipper opening/closing)         |
| **Look-ahead Bias** | Future Information Leakage             | Critical error in backtesting where future data is incorrectly used to make past decisions, inflating performance |
| **Factor**          | Quantitative Factor                    | Feature variable used in quantitative strategies (e.g., P/E ratio, momentum, volatility)                          |
| **Binlog**          | Binary Log                             | MySQL's CDC data source recording all database modifications in binary format                                     |
| **Watermark**       | Processing Watermark                   | Marker tracking CDC event processing progress, enabling checkpointing and resume                                  |
| **Checkpoint**      | Recovery Checkpoint                    | Saved state enabling pipeline restart from last successful position after failures                                |
| **Backfill**        | Historical Data Backfill               | Process of retrospectively populating historical data for new factors or corrected data                           |

### Why PIT Matters in Quant Finance

**Problem**: Backtesting with latest data creates look-ahead bias
**Example**:

- ❌ **Wrong**: 2023-01-15 backtest using 2023-03-01 published earnings
- ✅ **Correct**: 2023-01-15 backtest only using data published ≤ 2023-01-15

**Solution**: PIT tables ensure you only see what was actually available at decision time.

```
CDC Events → Normalize → Zipper (SCD2) → PIT Table → Factor Calculation
```

**Real-world impact**: Studies show look-ahead bias can overstate backtest returns by 10-30% annualized.

______________________________________________________________________

## 📚 Learning Path

### Recommended Learning Order (by Dependencies)

```
Layer 1: Core Contracts (foundations/)
├─ DI basics → Result error handling → Effect lazy computation → Computation wrapper
└─ Foundation for Pipeline DSL and business scenarios

Layer 2: Pipeline DSL (dsl_and_pipelines/) ⭐ CORE
├─ Pipeline introduction → Spec/Plan/Runner protocol → Metadata policies
└─ Understand di-effect's core design philosophy

Layer 3: Data Ingestion (data_ingestion/)
├─ RDBMS → Redis → DolphinDB → Object Storage
└─ Master various data source integrations

Layer 4: CDC/PIT (cdc_and_pit/) ⭐ QUANT CORE
├─ CDC concepts → CDC to PIT conversion → Binlog CDC
└─ Avoid look-ahead bias with Point-in-Time data

Layer 5: Quantitative Scenarios (quant_scenarios/) ⭐ PRACTICAL
├─ A-share daily → A-share minute bars → Factor calculation E2E
└─ Complete business scenarios

Layer 6: Data Fusion (data_fusion/)
├─ Multi-source fusion → Multi-source PIT → Multi-sink
└─ Handle complex data integration requirements

Layer 7: Governance & Quality (governance_and_quality/)
├─ Data quality → Lineage tracking → DataHub integration
└─ Enterprise-grade data governance

Layer 8: Production Orchestration (orchestration/)
├─ Local execution → Airflow export → Adapter parity
└─ Production deployment

Layer 9: Advanced Topics (advanced_production/)
├─ Real-time streaming → Cost optimization → Compliance auditing
└─ Advanced production capabilities
```

______________________________________________________________________

## 📂 Directory Structure

### foundations/ - Core Contracts

**Focus**: DI, Result, Effect, Computation core concepts

| File                       | Concept              | Dependencies    | Scenario              | Lines |
| -------------------------- | -------------------- | --------------- | --------------------- | ----- |
| `injector_basics.py`       | DI fundamentals      | None            | Generic services      | ~100  |
| `injector_dependencies.py` | Dependency graph     | injector_basics | Dependency chains     | ~120  |
| `injector_scopes.py`       | Lifecycle management | injector_basics | SINGLETON/TRANSIENT   | ~130  |
| `injector_async.py`        | Async DI             | injector_scopes | Concurrent resolution | ~140  |
| `result_basics.py`         | Result fundamentals  | None            | Error handling        | ~120  |
| `result_patterns.py`       | Result composition   | result_basics   | Railway pattern       | ~130  |
| `effect_basics.py`         | Effect fundamentals  | result_patterns | Lazy computation      | ~140  |
| `effect_patterns.py`       | Effect composition   | effect_basics   | Effect chains         | ~230  |
| `computation_basics.py`    | Computation wrapper  | effect_basics   | Function wrapping     | ~130  |
| `markers_advanced.py`      | Advanced markers     | injector_basics | Param/Value/ConfigKey | ~150  |
| `lazy_dependencies.py`     | Circular deps        | injector_basics | Lazy[T]               | ~140  |
| `factory.py`               | Factory pattern      | injector_basics | Protocol+DI           | ~170  |

**Time Investment**: ~2 hours

### dsl_and_pipelines/ - Pipeline DSL Core ⭐

**Focus**: Spec/Plan/Runner protocol, di-effect's core design

| File          | Core Concept        | Dependencies                   | Importance | Lines |
| ------------- | ------------------- | ------------------------------ | ---------- | ----- |
| `pipeline.py` | Pipeline DSL basics | foundations/computation_basics | ⭐⭐       | ~150  |

**Critical Files** (deep learning required):

- `pipeline.py`: Understand core Pipeline DSL construction
- Dependencies: All foundations/ core concepts

**Time Investment**: ~1 hour

### data_ingestion/ - Data Ingestion Layer

**Focus**: Various data source integration patterns

| Data Source  | File                      | Scenario            | Key Technologies                | Lines |
| ------------ | ------------------------- | ------------------- | ------------------------------- | ----- |
| RDBMS        | `rdbms_connector.py`      | MySQL/PostgreSQL    | Connection pooling, SQL queries | ~180  |
| Redis        | `redis_snapshot.py`       | Real-time snapshots | Pipeline batch reads            | ~160  |
| DolphinDB    | `dolphindb_timeseries.py` | Time-series data    | Columnar storage, partitioning  | ~220  |
| Memmap       | `memmap_storage.py`       | Memory-mapped files | High-performance I/O            | ~150  |
| Object Store | `object_store.py`         | S3/OSS/FTP          | Object storage                  | ~200  |
| Hybrid       | `hybrid_storage.py`       | DB → Object Store   | Data migration                  | ~190  |
| DataFrame    | `dataframe_io.py`         | Pandas integration  | DataFrame I/O                   | ~140  |
| Database     | `database.py`             | Database factory    | Connection management           | ~150  |

**Time Investment**: ~2 hours

### cdc_and_pit/ - CDC & Point-in-Time Data ⭐ QUANT CORE

**Focus**: Change Data Capture and Point-in-Time zipper tables

**Why Critical**: Quantitative backtesting must avoid look-ahead bias; PIT is the core technique

| File                 | Core Concept      | Dependencies         | Scenario          | Lines |
| -------------------- | ----------------- | -------------------- | ----------------- | ----- |
| `cdc_to_pit.py`      | CDC to PIT basics | data_ingestion/rdbms | A-share daily PIT | ~300  |
| `binlog_realtime.py` | Binlog CDC        | cdc_to_pit           | Real-time CDC     | ~530  |

**Key Technologies**:

- CDC event stream: `normalize_cdc_events()`
- Watermark: `build_watermark()`
- Zipper algorithm: `apply_cdc_events()`
- Checkpoint: `FileCheckpointStore`

**Time Investment**: ~2.5 hours

### quant_scenarios/ - Quantitative Business Scenarios ⭐ PRACTICAL

**Focus**: End-to-end real quantitative scenarios

**Core Value**: Complete production-grade pipelines for A-share market data processing

| File                       | Scenario                 | Pipeline Flow                             | Key Features                    | Lines |
| -------------------------- | ------------------------ | ----------------------------------------- | ------------------------------- | ----- |
| `daily_factor_pipeline.py` | A-share daily E2E        | MySQL → CDC/PIT → Factors → DolphinDB/CSV | Complete factor calculation     | ~1940 |
| `fundamental_pit.py`       | Financial statements PIT | RDBMS → PIT → Factor                      | Balance sheet, income statement | ~650  |
| `minute_bars.py`           | Intraday minute bars     | DolphinDB → ResampleBars → Factors        | High-frequency data             | ~760  |
| `tick_snapshot.py`         | Tick-level snapshots     | Redis → Process → Storage                 | Ultra-high frequency            | ~820  |

**Critical Example**:

- `daily_factor_pipeline.py`: Complete reference implementation
  - CDC event normalization
  - PIT zipper table construction
  - Multi-factor calculation
  - Quality checks and lineage
  - Multi-sink output (DolphinDB + CSV)

**Time Investment**: ~4 hours

### data_fusion/ - Data Fusion Layer

**Focus**: Multi-source data integration and alignment

| File                     | Pattern                    | Use Case                        | Complexity | Lines |
| ------------------------ | -------------------------- | ------------------------------- | ---------- | ----- |
| `multi_source_fusion.py` | Multi-source join          | Integrate Wind/JuYuan/Bloomberg | Medium     | ~510  |
| `multi_source_pit.py`    | Multi-source PIT alignment | Align PIT from multiple vendors | High       | ~480  |
| `multi_sink.py`          | Multi-sink parallel writes | Write to DB + File + Cache      | Medium     | ~300  |

**Time Investment**: ~2 hours

### governance_and_quality/ - Governance & Quality

**Focus**: Enterprise data governance and quality assurance

| File                     | Focus               | Integration                            | Lines |
| ------------------------ | ------------------- | -------------------------------------- | ----- |
| `quality_lineage.py`     | Quality + Lineage   | Data quality checks + lineage tracking | ~580  |
| `hotpath_monitoring.py`  | Hot path monitoring | Critical path health monitoring        | ~470  |
| `datahub_integration.py` | DataHub metadata    | Emit metadata to DataHub               | ~230  |

**Time Investment**: ~1.5 hours

### orchestration/ - Production Orchestration

**Focus**: Integration with production orchestration systems

| File                  | Orchestrator          | Pattern                  | Lines |
| --------------------- | --------------------- | ------------------------ | ----- |
| `factor_scheduler.py` | Quantitative Platform | Daily factor calculation | ~400  |
| `web_flask.py`        | WSGI                  | Health and metadata API  | ~120  |

**Note**: Demonstrates realistic quant platform orchestration with multi-service DI, caching, and error handling. Airflow/Dagster exports are handled via `di-effect-orchestration` package adapters

**Time Investment**: ~30 minutes

### advanced_production/ - Advanced Production Topics

**Focus**: Production-grade advanced capabilities

| File               | Topic               | Key Technologies              | Lines |
| ------------------ | ------------------- | ----------------------------- | ----- |
| `monitoring.py`    | Pipeline monitoring | Metrics, alerts, dashboards   | ~400  |
| `governance.py`    | Data governance     | Metadata management, catalog  | ~450  |
| `streaming.py`     | Real-time streaming | Kafka CDC, stream processing  | ~500  |
| `compliance.py`    | Compliance & cost   | Audit logs, cost optimization | ~380  |
| `feature_store.py` | Feature engineering | Feature computation, serving  | ~420  |

**Time Investment**: ~3 hours

______________________________________________________________________

## 📊 Coverage Matrix

### API Coverage

| API Component      | Examples    | Files                                |
| ------------------ | ----------- | ------------------------------------ |
| Injector           | ✅ Complete | foundations/injector\_\*.py          |
| Result[E,T]        | ✅ Complete | foundations/result\_\*.py            |
| Effect[R,E,T]      | ✅ Complete | foundations/effect\_\*.py            |
| Computation[R,E,T] | ✅ Complete | foundations/computation\_\*.py       |
| PipelineSpec       | ✅ Complete | dsl_and_pipelines/, quant_scenarios/ |
| IO Connectors      | ✅ Complete | data_ingestion/                      |
| CDC/PIT            | ✅ Complete | cdc_and_pit/, quant_scenarios/       |

### Quantitative Scenarios

| Market  | Frequency | Files                                        |
| ------- | --------- | -------------------------------------------- |
| A-share | Daily     | daily_factor_pipeline.py, fundamental_pit.py |
| A-share | Minute    | minute_bars.py                               |
| A-share | Tick      | tick_snapshot.py                             |

______________________________________________________________________

## 🎓 Learning Recommendations

### Week 1: Foundations (8-10 hours)

- Day 1-2: DI basics (foundations/)
- Day 3-4: Result and Effect patterns
- Day 5: Computation and advanced markers

### Week 2: Pipeline DSL (6-8 hours)

- Day 1-2: Pipeline DSL basics
- Day 3-4: Data ingestion connectors
- Day 5: Practice building pipelines

### Week 3: Quantitative Core (10-12 hours)

- Day 1-2: CDC concepts and implementation
- Day 3-4: PIT zipper tables
- Day 5: Review daily_factor_pipeline.py

### Week 4: Advanced Topics (8-10 hours)

- Day 1: Data fusion patterns
- Day 2: Governance and quality
- Day 3-4: Production scenarios
- Day 5: Final project

**Total Time**: ~32-40 hours for complete mastery

______________________________________________________________________

## 💡 Best Practices

### Pipeline Design

1. **Declarative over Imperative**: Use PipelineSpec DSL
1. **Metadata First**: Always include metadata for governance
1. **Adapter Parity**: Ensure local run semantics match Airflow/Dagster export

### CDC/PIT Usage

1. **Watermark Management**: Track processing progress
1. **Checkpoint Strategy**: Use FileCheckpointStore for reliability
1. **Event Ordering**: Always sort CDC events by (timestamp, version)

### Error Handling

1. **Use Result[E,T]**: Avoid exceptions for expected errors
1. **Railway Pattern**: Chain operations with flat_map()
1. **Error Context**: Attach business context to errors

### Performance

1. **Lazy Evaluation**: Use Effect for deferred computation
1. **Batch Processing**: Process CDC events in batches
1. **Memory Mapping**: Use memmap for large datasets

______________________________________________________________________

## ⚡ Performance Tips

### Tip 1: Use SINGLETON Scope for Expensive Objects

**Problem**: Database connections recreated on every injection
**Solution**: Register with SINGLETON scope

```python
from di_effect_core.injector.scope import Scope

injector.register(DatabaseConnection, scope=Scope.SINGLETON)
# ✅ Created once, reused everywhere (40-60% faster)
```

**See**: `foundations/injector_scopes.py`

### Tip 2: Leverage Parallel Pipeline Execution

**Problem**: Sequential processing wastes time on I/O waits
**Solution**: Design independent steps for parallel execution

```python
@step
def fetch_prices() -> dict:     # Runs in parallel
    return {...}

@step
def fetch_fundamentals() -> dict:  # Runs in parallel
    return {...}

@step
def merge(prices: dict, fundamentals: dict) -> dict:  # Waits for both
    return {**prices, **fundamentals}
```

**Impact**: 2-3x speedup for I/O-bound pipelines

**See**: `notebooks/quickstart/first_pipeline.ipynb` (Example 3)

### Tip 3: Use Lazy[T] Only When Necessary

**Problem**: Overuse of Lazy[T] adds indirection overhead
**Solution**: Only use Lazy[T] for breaking circular dependencies

```python
# ❌ Unnecessary lazy
class Service:
    def __init__(self, logger: Inject[Lazy[Logger]]):
        self.logger = logger.get()  # Extra .get() call every time

# ✅ Direct injection
class Service:
    def __init__(self, logger: Inject[Logger]):
        self.logger = logger  # Direct access
```

**See**: `foundations/lazy_dependencies.py`

### Tip 4: Batch CDC Event Processing

**Problem**: Processing events one-by-one is slow
**Solution**: Batch process in chunks of 1000-10000 events

```python
# ❌ Slow: One event at a time
for event in cdc_events:
    process_event(event)

# ✅ Fast: Batch processing
batch_size = 5000
for i in range(0, len(cdc_events), batch_size):
    batch = cdc_events[i:i+batch_size]
    process_batch(batch)  # 10-50x faster
```

**See**: `quant_scenarios/daily_factor_pipeline.py` (apply_cdc_events)

### Tip 5: Profile Before Optimizing

**Problem**: Guessing bottlenecks leads to wasted effort
**Solution**: Use cProfile to identify actual hot spots

```python
import cProfile
import pstats

profiler = cProfile.Profile()
profiler.enable()

# Run your pipeline
result = run_pipeline()

profiler.disable()
stats = pstats.Stats(profiler).sort_stats('cumulative')
stats.print_stats(20)  # Top 20 slowest functions
```

**Rule**: Only optimize functions that are:

- > 10ms per call AND >100 calls/sec, OR
- User-facing latency >100ms

**See**: `notebooks/quickstart/production_patterns.ipynb` (Pattern 5)

### Performance Benchmarks

| Optimization     | Example Speedup | When to Use                   |
| ---------------- | --------------- | ----------------------------- |
| SINGLETON scope  | 2-5x            | Database connections, config  |
| Parallel steps   | 2-3x            | I/O-bound pipeline steps      |
| Batch processing | 10-50x          | CDC events, large datasets    |
| Memory mapping   | 3-10x           | Multi-GB files, random access |
| Effect lazy eval | Varies          | Conditional execution paths   |

**Note**: Actual speedup depends on workload. Always profile your specific use case.

______________________________________________________________________

## 🔍 FAQ

### Q: What is the Spec/Plan/Runner protocol?

**A**: Core design pattern in di-effect:

- **Spec**: Declarative pipeline definition (what to do)
- **Plan**: Compiled execution plan (how to do it)
- **Runner**: Execution engine (do it)

Benefits: Testability, portability, multi-runtime support

### Q: Why is CDC/PIT critical for quant finance?

**A**: **Look-ahead bias prevention**. In backtesting, you must only use data available at that point in time. PIT (Point-in-Time) zipper tables ensure this by tracking all historical changes with effective dates.

Example: A stock's PE ratio on 2023-01-15 should use financial statements published BEFORE that date, not the latest one.

### Q: What's the difference between Effect and Computation?

**A**:

- **Effect[R,E,T]**: Pure lazy computation with context
- **Computation[R,E,T]**: Effect + metadata for DI registration

Use Effect for business logic, Computation for injectable components.

### Q: How do I run examples locally?

**A**:

```bash
# Individual example
python -m examples.foundations.injector_basics

# All foundations examples
cd examples/foundations
for f in *.py; do python -m examples.foundations.${f%.py}; done

# Run tests
pytest tests/integration/examples/ -v
```

______________________________________________________________________

## 📚 Additional Resources

### Documentation

- [Architecture Overview](../docs/ssot/guides/data-platform/00_INTRO/02_OVERVIEW.md)
- [Spec/Plan/Runner Protocol](../docs/ssot/guides/data-platform/13_SPEC_PLAN_RUNNER.md)
- [ADR-034: Pipeline DSL](../docs/ssot/adr/ADR-034-PIPELINE_DSL_SPECIFICATION.md)
- [ADR-035: Orchestration Adapter Contract](../docs/ssot/adr/ADR-035-ORCHESTRATION_ADAPTER_CONTRACT.md)

### External Resources

- DolphinDB: https://www.dolphindb.com/
- DataHub: https://datahubproject.io/
- Airflow: https://airflow.apache.org/

______________________________________________________________________

## 🤝 Contributing

When adding new examples:

1. Follow the existing naming conventions (no `_poc` suffixes)
1. Include comprehensive docstrings
1. Add quantitative finance context where applicable
1. Update this README with new examples
1. Add tests to `tests/integration/examples/`

**Total Examples**: 39 Python files (~9400 lines)
**Test Coverage**: 8/8 integration tests passing (100%)
**Quality**: Production-grade quantitative data platform reference implementations
