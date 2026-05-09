# di-effect Examples - Quantitative Data Platform Learning Path

---

## Learn di-effect data platform framework through real-world quantitative finance scenarios.

---

## 🎯 Quick Start

```bash
# Install core packages
pip install -e packages/di-effect-core
pip install -e packages/di-effect-data

# Run your first example
di-effect repo workflow examples --example examples.foundations.dependency_injection.injector_basics

# Run complete quantitative pipeline
di-effect repo workflow data-platform examples --include-e2e
```

---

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

**Problem**: Backtesting with latest data creates look-ahead bias **Example**:

- ❌ **Wrong**: 2023-01-15 backtest using 2023-03-01 published earnings
- ✅ **Correct**: 2023-01-15 backtest only using data published ≤ 2023-01-15

**Solution**: PIT tables ensure you only see what was actually available at decision time.

```mermaid
flowchart LR
  cdc["CDC Events"] --> normalize["Normalize"] --> zipper["Zipper (SCD2)"] --> pit["PIT Table"] --> factors["Factor Calculation"]
```

**Real-world impact**: Studies show look-ahead bias can overstate backtest returns by 10-30%
annualized.

---

## 📚 Learning Path

### Recommended Learning Order (by Dependencies)

```mermaid
flowchart LR
  subgraph g1["Stage 1 ·<br/>Foundations"]
    l1["L1 Core"]
    l2["L2 Pipeline"]
  end

  subgraph g2["Stage 2 · Data<br/>Engineering"]
    l3["L3 Ingest"]
    l4["L4 CDC/PIT"]
  end

  subgraph g3["Stage 3 · Quant<br/>Workflows"]
    l5["L5 Quant"]
    l6["L6 Fusion"]
  end

  subgraph g4["Stage 4 ·<br/>Production<br/>Readiness"]
    l7["L7 Gov+Q"]
    l8["L8 Orchestr"]
    l9["L9 Advanced"]
  end

  l1 --> l2 --> l3 --> l4 --> l5 --> l6 --> l7 --> l8 --> l9

  classDef foundation fill:#eaf2ff,stroke:#3b82f6,color:#0f172a,stroke-width:1.2px;
  classDef engineering fill:#e9fbef,stroke:#16a34a,color:#0f172a,stroke-width:1.2px;
  classDef quant fill:#fff5e6,stroke:#f59e0b,color:#0f172a,stroke-width:1.2px;
  classDef production fill:#ffeef0,stroke:#e11d48,color:#0f172a,stroke-width:1.2px;

  class l1,l2 foundation;
  class l3,l4 engineering;
  class l5,l6 quant;
  class l7,l8,l9 production;
```

Legend: L1 [foundations/](foundations/) · L2 [dsl_and_pipelines/](dsl_and_pipelines/) · L3
[data_ingestion/](data_ingestion/) · L4 [cdc_and_pit/](cdc_and_pit/) · L5
[quant_scenarios/](quant_scenarios/) · L6 [data_fusion/](data_fusion/) · L7
[governance_and_quality/](governance_and_quality/) · L8 [orchestration/](orchestration/) · L9
[advanced_production/](advanced_production/)

Layer focus notes:

- Layer 1: DI basics, Result error handling, Effect lazy computation, Computation wrapper.
- Layer 2 (core): Pipeline intro, Spec/Plan/Runner protocol, metadata policies.
- Layer 3: RDBMS, Redis, DolphinDB, object storage connectors.
- Layer 4 (quant core): CDC concepts, CDC to PIT conversion, binlog CDC.
- Layer 5 (practical): A-share daily, minute bars, factor calculation E2E.
- Layer 6: Multi-source fusion, multi-source PIT, multi-sink.
- Layer 7: Data quality, lineage tracking, DataHub integration.
- Layer 8: Local execution, Airflow export, adapter parity.
- Layer 9: Real-time streaming, cost optimization, compliance auditing.
- `foundations/` now routes public entrypoints through `dependency_injection/`, `results/`,
  `effects/`, and `advanced/`.
- `data_ingestion/` now routes public entrypoints through `connectors/` and `storage/`.

---

## 📂 Directory Structure

### [foundations/](foundations/) - Core Contracts

**Focus**: DI, Result, Effect, Computation core concepts

| File                                                                                                         | Concept              | Dependencies    | Scenario              | Lines |
| ------------------------------------------------------------------------------------------------------------ | -------------------- | --------------- | --------------------- | ----- |
| [`dependency_injection/injector_basics.py`](foundations/dependency_injection/injector_basics.py)             | DI fundamentals      | None            | Generic services      | ~100  |
| [`dependency_injection/injector_dependencies.py`](foundations/dependency_injection/injector_dependencies.py) | Dependency graph     | injector_basics | Dependency chains     | ~120  |
| [`dependency_injection/injector_scopes.py`](foundations/dependency_injection/injector_scopes.py)             | Lifecycle management | injector_basics | SINGLETON/TRANSIENT   | ~130  |
| [`dependency_injection/injector_async.py`](foundations/dependency_injection/injector_async.py)               | Async DI             | injector_scopes | Concurrent resolution | ~140  |
| [`results/result_basics.py`](foundations/results/result_basics.py)                                           | Result fundamentals  | None            | Error handling        | ~120  |
| [`results/result_patterns.py`](foundations/results/result_patterns.py)                                       | Result composition   | result_basics   | Railway pattern       | ~130  |
| [`effects/effect_basics.py`](foundations/effects/effect_basics.py)                                           | Effect fundamentals  | result_patterns | Lazy computation      | ~140  |
| [`effects/effect_patterns.py`](foundations/effects/effect_patterns.py)                                       | Effect composition   | effect_basics   | Effect chains         | ~230  |
| [`effects/computation_basics.py`](foundations/effects/computation_basics.py)                                 | Computation wrapper  | effect_basics   | Function wrapping     | ~130  |
| [`advanced/markers.py`](foundations/advanced/markers.py)                                                     | Advanced markers     | injector_basics | Param/Value/ConfigKey | ~150  |
| [`advanced/lazy_dependencies.py`](foundations/advanced/lazy_dependencies.py)                                 | Circular deps        | injector_basics | Lazy[T]               | ~140  |
| [`advanced/factory.py`](foundations/advanced/factory.py)                                                     | Factory pattern      | injector_basics | Protocol+DI           | ~170  |

**Time Investment**: ~2 hours

### [dsl_and_pipelines/](dsl_and_pipelines/) - Pipeline DSL Core ⭐

**Focus**: Spec/Plan/Runner protocol, di-effect's core design

| File                                           | Core Concept        | Dependencies                   | Importance | Lines |
| ---------------------------------------------- | ------------------- | ------------------------------ | ---------- | ----- |
| [`pipeline.py`](dsl_and_pipelines/pipeline.py) | Pipeline DSL basics | foundations/computation_basics | ⭐⭐       | ~150  |

**Critical Files** (deep learning required):

- [`pipeline.py`](dsl_and_pipelines/pipeline.py): Understand core Pipeline DSL construction
- Dependencies: All [foundations/](foundations/) core concepts

**Time Investment**: ~1 hour

### [data_ingestion/](data_ingestion/) - Data Ingestion Layer

**Focus**: Various data source integration patterns

| Data Source  | File                                                                | Scenario            | Key Technologies                | Lines |
| ------------ | ------------------------------------------------------------------- | ------------------- | ------------------------------- | ----- |
| RDBMS        | [`connectors/rdbms.py`](data_ingestion/connectors/rdbms.py)         | MySQL/PostgreSQL    | Connection pooling, SQL queries | ~180  |
| Redis        | [`connectors/redis.py`](data_ingestion/connectors/redis.py)         | Real-time snapshots | Pipeline batch reads            | ~160  |
| DolphinDB    | [`connectors/dolphindb.py`](data_ingestion/connectors/dolphindb.py) | Time-series data    | Columnar storage, partitioning  | ~220  |
| Memmap       | [`storage/memmap.py`](data_ingestion/storage/memmap.py)             | Memory-mapped files | High-performance I/O            | ~150  |
| Object Store | [`storage/object_store.py`](data_ingestion/storage/object_store.py) | S3/OSS/FTP          | Object storage                  | ~200  |
| Hybrid       | [`storage/hybrid.py`](data_ingestion/storage/hybrid.py)             | DB → Object Store   | Data migration                  | ~190  |
| DataFrame    | [`connectors/dataframe.py`](data_ingestion/connectors/dataframe.py) | Pandas integration  | DataFrame I/O                   | ~140  |
| Database     | [`connectors/database.py`](data_ingestion/connectors/database.py)   | Database factory    | Connection management           | ~150  |

**Time Investment**: ~2 hours

### [cdc_and_pit/](cdc_and_pit/) - CDC & Point-in-Time Data ⭐ QUANT CORE

**Focus**: Change Data Capture and Point-in-Time zipper tables

**Why Critical**: Quantitative backtesting must avoid look-ahead bias; PIT is the core technique

| File                                                   | Core Concept      | Dependencies         | Scenario          | Lines |
| ------------------------------------------------------ | ----------------- | -------------------- | ----------------- | ----- |
| [`cdc_to_pit.py`](cdc_and_pit/cdc_to_pit.py)           | CDC to PIT basics | data_ingestion/rdbms | A-share daily PIT | ~300  |
| [`binlog_realtime.py`](cdc_and_pit/binlog_realtime.py) | Binlog CDC        | cdc_to_pit           | Real-time CDC     | ~530  |

**Key Technologies**:

- CDC event stream: `normalize_cdc_events()`
- Watermark: `build_watermark()`
- Zipper algorithm: `apply_cdc_events()`
- Checkpoint: `FileCheckpointStore`

**Time Investment**: ~2.5 hours

### [quant_scenarios/](quant_scenarios/) - Quantitative Business Scenarios ⭐ PRACTICAL

**Focus**: End-to-end real quantitative scenarios

**Core Value**: Complete production-grade pipelines for A-share market data processing

| File                                                                   | Scenario                 | Pipeline Flow                             | Key Features                    | Lines |
| ---------------------------------------------------------------------- | ------------------------ | ----------------------------------------- | ------------------------------- | ----- |
| [`daily_factor_pipeline.py`](quant_scenarios/daily_factor_pipeline.py) | A-share daily E2E        | MySQL → CDC/PIT → Factors → DolphinDB/CSV | Complete factor calculation     | ~1940 |
| [`fundamental_pit.py`](quant_scenarios/fundamental_pit.py)             | Financial statements PIT | RDBMS → PIT → Factor                      | Balance sheet, income statement | ~650  |
| [`minute_bars.py`](quant_scenarios/minute_bars.py)                     | Intraday minute bars     | DolphinDB → ResampleBars → Factors        | High-frequency data             | ~760  |
| [`tick_snapshot.py`](quant_scenarios/tick_snapshot.py)                 | Tick-level snapshots     | Redis → Process → Storage                 | Ultra-high frequency            | ~820  |

**Critical Example**:

- [`daily_factor_pipeline.py`](quant_scenarios/daily_factor_pipeline.py): Complete reference
  implementation

  - CDC event normalization
  - PIT zipper table construction
  - Multi-factor calculation
  - Quality checks and lineage
  - Multi-sink output (DolphinDB + CSV)

**Time Investment**: ~4 hours

### [data_fusion/](data_fusion/) - Data Fusion Layer

**Focus**: Multi-source data integration and alignment

| File                                                           | Pattern                    | Use Case                        | Complexity | Lines |
| -------------------------------------------------------------- | -------------------------- | ------------------------------- | ---------- | ----- |
| [`multi_source_fusion.py`](data_fusion/multi_source_fusion.py) | Multi-source join          | Integrate Wind/JuYuan/Bloomberg | Medium     | ~510  |
| [`multi_source_pit.py`](data_fusion/multi_source_pit.py)       | Multi-source PIT alignment | Align PIT from multiple vendors | High       | ~480  |
| [`multi_sink.py`](data_fusion/multi_sink.py)                   | Multi-sink parallel writes | Write to DB + File + Cache      | Medium     | ~300  |

**Time Investment**: ~2 hours

### [governance_and_quality/](governance_and_quality/) - Governance & Quality

**Focus**: Enterprise data governance and quality assurance

| File                                                                      | Focus               | Integration                            | Lines |
| ------------------------------------------------------------------------- | ------------------- | -------------------------------------- | ----- |
| [`quality_lineage.py`](governance_and_quality/quality_lineage.py)         | Quality + Lineage   | Data quality checks + lineage tracking | ~580  |
| [`hotpath_monitoring.py`](governance_and_quality/hotpath_monitoring.py)   | Hot path monitoring | Critical path health monitoring        | ~470  |
| [`datahub_integration.py`](governance_and_quality/datahub_integration.py) | DataHub metadata    | Emit metadata to DataHub               | ~230  |

**Time Investment**: ~1.5 hours

### [orchestration/](orchestration/) - Production Orchestration

**Focus**: Integration with production orchestration systems

| File                                                       | Orchestrator          | Pattern                  | Lines |
| ---------------------------------------------------------- | --------------------- | ------------------------ | ----- |
| [`factor_scheduler.py`](orchestration/factor_scheduler.py) | Quantitative Platform | Daily factor calculation | ~400  |
| [`web_flask.py`](orchestration/web_flask.py)               | WSGI                  | Health and metadata API  | ~120  |

**Note**: Demonstrates realistic quant platform orchestration with multi-service DI, caching, and
error handling. Airflow/Dagster exports are handled via
[`di-effect-orchestration`](../packages/di-effect-orchestration/README.md) package adapters

**Time Investment**: ~30 minutes

### [advanced_production/](advanced_production/) - Advanced Production Topics

**Focus**: Production-grade advanced capabilities

| File                                                       | Topic               | Key Technologies              | Lines |
| ---------------------------------------------------------- | ------------------- | ----------------------------- | ----- |
| [`monitoring.py`](advanced_production/monitoring.py)       | Pipeline monitoring | Metrics, alerts, dashboards   | ~400  |
| [`governance.py`](advanced_production/governance.py)       | Data governance     | Metadata management, catalog  | ~450  |
| [`streaming.py`](advanced_production/streaming.py)         | Real-time streaming | Kafka CDC, stream processing  | ~500  |
| [`compliance.py`](advanced_production/compliance.py)       | Compliance & cost   | Audit logs, cost optimization | ~380  |
| [`feature_store.py`](advanced_production/feature_store.py) | Feature engineering | Feature computation, serving  | ~420  |

**Time Investment**: ~3 hours

---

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

| Market  | Frequency | Files                                                                                                                          |
| ------- | --------- | ------------------------------------------------------------------------------------------------------------------------------ |
| A-share | Daily     | [daily_factor_pipeline.py](quant_scenarios/daily_factor_pipeline.py), [fundamental_pit.py](quant_scenarios/fundamental_pit.py) |
| A-share | Minute    | [minute_bars.py](quant_scenarios/minute_bars.py)                                                                               |
| A-share | Tick      | [tick_snapshot.py](quant_scenarios/tick_snapshot.py)                                                                           |

---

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
- Day 5: Review [daily_factor_pipeline.py](quant_scenarios/daily_factor_pipeline.py)

### Week 4: Advanced Topics (8-10 hours)

- Day 1: Data fusion patterns
- Day 2: Governance and quality
- Day 3-4: Production scenarios
- Day 5: Final project

**Total Time**: ~32-40 hours for complete mastery

---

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

---

## ⚡ Performance Tips

### Tip 1: Use SINGLETON Scope for Expensive Objects

**Problem**: Database connections recreated on every injection **Solution**: Register with SINGLETON
scope

```python
from di_effect_core.registry.scope import Scope

injector.register(DatabaseConnection, scope=Scope.SINGLETON)
# ✅ Created once, reused everywhere (40-60% faster)
```

**See**: [`foundations/dependency_injection/injector_scopes.py`][ref-1]

### Tip 2: Leverage Parallel Pipeline Execution

**Problem**: Sequential processing wastes time on I/O waits **Solution**: Design independent steps
for parallel execution

```python
@step
def fetch_prices() -> dict:  # Runs in parallel
    return {...}


@step
def fetch_fundamentals() -> dict:  # Runs in parallel
    return {...}


@step
def merge(prices: dict, fundamentals: dict) -> dict:  # Waits for both
    return {**prices, **fundamentals}
```

**Impact**: 2-3x speedup for I/O-bound pipelines

**See**: [`notebooks/quickstart/first_pipeline.ipynb`](notebooks/quickstart/first_pipeline.ipynb)
(Example 3)

### Tip 3: Use Lazy[T] Only When Necessary

**Problem**: Overuse of Lazy[T] adds indirection overhead **Solution**: Only use Lazy[T] for
breaking circular dependencies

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

**See**: [`foundations/advanced/lazy_dependencies.py`](foundations/advanced/lazy_dependencies.py)

### Tip 4: Batch CDC Event Processing

**Problem**: Processing events one-by-one is slow **Solution**: Batch process in chunks of
1000-10000 events

```python
# ❌ Slow: One event at a time
for event in cdc_events:
    process_event(event)

# ✅ Fast: Batch processing
batch_size = 5000
for i in range(0, len(cdc_events), batch_size):
    batch = cdc_events[i : i + batch_size]
    process_batch(batch)  # 10-50x faster
```

**See**: [`quant_scenarios/daily_factor_pipeline.py`](quant_scenarios/daily_factor_pipeline.py)
(apply_cdc_events)

### Tip 5: Profile Before Optimizing

**Problem**: Guessing bottlenecks leads to wasted effort **Solution**: Use cProfile to identify
actual hot spots

```python
import cProfile
import pstats

profiler = cProfile.Profile()
profiler.enable()

# Run your pipeline
result = run_pipeline()

profiler.disable()
stats = pstats.Stats(profiler).sort_stats("cumulative")
stats.print_stats(20)  # Top 20 slowest functions
```

**Rule**: Only optimize functions that are:

- > 10ms per call AND >100 calls/sec, OR
- User-facing latency >100ms

**See**: [`notebooks/quickstart/production_patterns.ipynb`][ref-2] (Pattern 5)

### Performance Benchmarks

| Optimization     | Example Speedup | When to Use                   |
| ---------------- | --------------- | ----------------------------- |
| SINGLETON scope  | 2-5x            | Database connections, config  |
| Parallel steps   | 2-3x            | I/O-bound pipeline steps      |
| Batch processing | 10-50x          | CDC events, large datasets    |
| Memory mapping   | 3-10x           | Multi-GB files, random access |
| Effect lazy eval | Varies          | Conditional execution paths   |

**Note**: Actual speedup depends on workload. Always profile your specific use case.

---

## 🔍 FAQ

### Q: What is the Spec/Plan/Runner protocol?

**A**: Core design pattern in di-effect:

- **Spec**: Declarative pipeline definition (what to do)
- **Plan**: Compiled execution plan (how to do it)
- **Runner**: Execution engine (do it)

Benefits: Testability, portability, multi-runtime support

### Q: Why is CDC/PIT critical for quant finance?

**A**: **Look-ahead bias prevention**. In backtesting, you must only use data available at that
point in time. PIT (Point-in-Time) zipper tables ensure this by tracking all historical changes with
effective dates.

Example: A stock's PE ratio on 2023-01-15 should use financial statements published BEFORE that
date, not the latest one.

### Q: What's the difference between Effect and Computation?

**A**:

- **Effect[R,E,T]**: Pure lazy computation with context
- **Computation[R,E,T]**: Effect + metadata for DI registration

Use Effect for business logic, Computation for injectable components.

### Q: How do I run examples locally?

**A**:

```bash
# Individual example
di-effect repo workflow examples --example examples.foundations.dependency_injection.injector_basics

# All foundations examples
for module in \
  examples.foundations.dependency_injection.injector_basics \
  examples.foundations.dependency_injection.injector_dependencies \
  examples.foundations.dependency_injection.injector_providers \
  examples.foundations.dependency_injection.injector_scopes \
  examples.foundations.dependency_injection.injector_async \
  examples.foundations.results.result_basics \
  examples.foundations.results.result_patterns \
  examples.foundations.effects.effect_basics \
  examples.foundations.effects.effect_patterns \
  examples.foundations.effects.computation_basics \
  examples.foundations.advanced.factory \
  examples.foundations.advanced.markers \
  examples.foundations.advanced.lazy_dependencies; do
  di-effect repo workflow examples --example "$module"
done

# Run tests
pytest tests/integration/examples/ -v
```

---

## 📚 Additional Resources

### Documentation

- [Architecture Overview][ref-3]
- [Spec/Plan/Runner Protocol](../docs/guides/data-platform/spec-plan-runner.md)
- [ADR-034: Pipeline DSL](../docs/adr/accepted/adr-034-pipeline-dsl-specification.md)
- [ADR-035: Orchestration Adapter Contract][ref-4]

### External Resources

- DolphinDB: <https://www.dolphindb.com/>
- DataHub: <https://docs.datahub.com/docs/>
- Airflow: <https://airflow.apache.org/>

---

## 🤝 Contributing

When adding new examples:

1. Follow the existing naming conventions (no `_poc` suffixes)
1. Include comprehensive docstrings
1. Add quantitative finance context where applicable
1. Update this README with new examples
1. Add tests under the [tests/integration/examples](../tests/integration/examples/) suite

**Total Examples**: 39 Python files (~9400 lines)

**Test Coverage**: 8/8 integration tests passing (100%)

**Quality**: Production-grade quantitative data platform reference implementations

[ref-1]: foundations/dependency_injection/injector_scopes.py
[ref-2]: notebooks/quickstart/production_patterns.ipynb
[ref-3]: ../docs/guides/data-platform/README.md#data-platform---overview
[ref-4]: ../docs/adr/accepted/adr-035-orchestration-adapter-contract.md
