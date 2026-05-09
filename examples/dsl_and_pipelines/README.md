# Pipeline DSL Examples

---

## Overview

This directory demonstrates **di-effect's declarative Pipeline DSL** for building data
transformation workflows. The Pipeline DSL enables you to define complex data processing pipelines
declaratively, with automatic dependency resolution, parallel execution, and built-in error
handling.

**Key Concepts**:

- **Spec/Plan/Runner Pattern**: Separate what-to-do (Spec) from how-to-do-it (Plan) from execution
  (Runner)
- **@step Decorator**: Convert pure functions into pipeline steps with automatic dependency tracking
- **Declarative Composition**: Build complex pipelines by composing simple steps
- **Automatic Parallelization**: Independent steps run in parallel automatically

**Quantitative Platform Use Case**: Build multi-stage factor calculation pipelines, data ingestion
workflows, and ETL processes with type-safe composition and automatic optimization.

---

## Prerequisites

- **Foundations**: Complete [`../foundations/dependency_injection/injector_basics.py`][ref-1] and
  [`../foundations/results/result_basics.py`](../foundations/results/result_basics.py)
- **Concepts**: Understand dependency injection and Result monad patterns
- **Time**: 2-3 hours to complete all examples in order

---

## Examples in This Directory

### pipeline_hello_world.py

**Time**: 10min | **Level**: 🟢 Beginner

**Description**: Simplest possible pipeline for quantitative factor calculation **What You'll
Learn**:

- Define pipeline steps with `@step` decorator
- Build PipelineSpec with `.steps()` fluent API
- Execute pipeline and get results

**Quant Use Case**: Calculate simple momentum factor from stock price data **Run**:
`di-effect repo workflow examples`

**Key Code**:

```python
@step
def fetch_ohlcv(symbol: str) -> Dict[str, List[float]]:
    """Fetch historical price data"""


@step
def calculate_momentum(ohlcv: Dict) -> float:
    """Calculate momentum factor"""
```

### pipeline.py

**Time**: 20min | **Level**: 🟡 Intermediate

**Description**: Comprehensive tour of Pipeline DSL features **What You'll Learn**:

- Pipeline metadata and configuration
- Step dependencies and execution order
- Parallel vs sequential execution patterns
- Error handling in pipelines

**Quant Use Case**: Multi-factor calculation pipeline with data quality checks **Run**:
`di-effect repo workflow examples`

**Key Features**:

- Automatic dependency graph construction
- Parallel execution of independent steps
- Built-in error propagation with Result monad

### pipeline_steps.py

**Time**: 25min | **Level**: 🟡 Intermediate

**Description**: Advanced @step decorator patterns and techniques **What You'll Learn**:

- Step with multiple inputs/outputs
- Optional parameters and default values
- Step metadata and tagging
- Conditional step execution

**Quant Use Case**: Flexible factor calculation with configurable parameters **Run**:
`di-effect repo workflow examples`

**Key Patterns**:

```python
@step(tags=["data_quality"])
def validate_data(df: DataFrame, threshold: float = 0.95) -> Result[str, DataFrame]:
    """Step with default parameters and error handling"""
```

### spec_plan_runner.py

**Time**: 25min | **Level**: 🟡 Intermediate

**Description**: Deep dive into Spec/Plan/Runner protocol **What You'll Learn**:

- PipelineSpec: Declarative pipeline definition
- PipelinePlan: Optimized execution plan with DAG
- PipelineRunner: Execution engine with different strategies
- Plan inspection and optimization

**Quant Use Case**: Optimize complex multi-stage factor pipelines for production **Run**:
`di-effect repo workflow examples`

**Advanced Topics**:

- Plan visualization with Mermaid
- Execution strategy selection (sync/async/parallel)
- Plan caching and reuse
- Performance profiling

---

## Learning Order

### Recommended Sequence (80min total):

```text
Step 1: pipeline_hello_world.py (10min)
  ↓
  Learn: Basic pipeline structure, @step decorator
  ↓
Step 2: pipeline.py (20min)
  ↓
  Learn: Dependency resolution, parallel execution
  ↓
Step 3: pipeline_steps.py (25min)
  ↓
  Learn: Advanced step patterns, metadata, conditionals
  ↓
Step 4: spec_plan_runner.py (25min)
  ↓
  Learn: Spec/Plan/Runner protocol, optimization strategies
```

### Alternative: Skip-to-Production (30min):

If you're experienced with pipeline frameworks (Airflow, Luigi, Prefect):

1. Read [`pipeline_hello_world.py`](pipeline_hello_world.py) (5min skim)
1. Study [`spec_plan_runner.py`](spec_plan_runner.py) (25min deep dive)
1. Skip to [`../quant_scenarios/daily_factor_pipeline.py`][ref-2] (real-world example)

---

## Integration Points

### From Foundations:

- [`../foundations/results/result_patterns.py`][ref-3] - Error handling in pipeline steps
- [`../foundations/dependency_injection/injector_scopes.py`][ref-4] - DI in pipeline runners

### To Data Engineering:

- [`data_ingestion/`](../data_ingestion/README.md) - Use connectors in pipeline steps
- [`../cdc_and_pit/cdc_to_pit.py`](../cdc_and_pit/cdc_to_pit.py) - Build CDC processing pipelines
- [`../data_fusion/multi_source_fusion.py`](../data_fusion/multi_source_fusion.py) - Combine
  multiple data sources

### To Production:

- [`../quant_scenarios/daily_factor_pipeline.py`][ref-5] - Complete production pipeline
- [`../advanced_production/monitoring.py`](../advanced_production/monitoring.py) - Add observability
  to pipelines
- [`../notebooks/quickstart/production_patterns.ipynb`][ref-6] - Production-ready patterns

---

## Real-World Quantitative Finance Applications

### Factor Calculation Pipelines

**Pattern**: Multi-stage factor computation with data quality checks

```python
pipeline("factor_calculation").steps(
    fetch_fundamentals,  # From database
    validate_data,  # Quality checks (parallel)
    calculate_value,  # Value factors (parallel)
    calculate_momentum,  # Momentum factors (parallel)
    calculate_quality,  # Quality factors (parallel)
    combine_factors,  # Merge all factors
    save_to_storage,  # Write to S3/OSS
)
```

**See**: [`../quant_scenarios/daily_factor_pipeline.py`][ref-7]

### Data Ingestion Workflows

**Pattern**: Extract-Transform-Load with error recovery

```python
pipeline("data_ingestion").steps(
    extract_from_source,  # Read from external API/DB
    validate_schema,  # Check data integrity
    normalize_format,  # Convert to standard format
    deduplicate,  # Remove duplicates
    load_to_warehouse,  # Write to data warehouse
)
```

**See**: [`../data_ingestion/connectors/database.py`](../data_ingestion/connectors/database.py),
[`../data_fusion/multi_source_fusion.py`](../data_fusion/multi_source_fusion.py)

### Real-Time Market Data Processing

**Pattern**: Stream processing with windowing and aggregation

```python
pipeline("market_data_stream").steps(
    consume_tick_data,  # From Kafka/RabbitMQ
    aggregate_to_bars,  # 1min/5min bars
    calculate_indicators,  # Technical indicators
    detect_signals,  # Trading signals
    publish_to_subscribers,  # Downstream consumers
)
```

**See**: [`../quant_scenarios/minute_bars.py`](../quant_scenarios/minute_bars.py),
[`../quant_scenarios/tick_snapshot.py`](../quant_scenarios/tick_snapshot.py)

### Backtest Data Preparation

**Pattern**: Historical data alignment with PIT semantics

```python
pipeline("backtest_prep").steps(
    load_price_data,  # OHLCV data
    load_fundamentals_pit,  # Point-in-time fundamentals
    align_timestamps,  # Ensure no look-ahead bias
    calculate_factors,  # Factor values at each date
    save_backtest_dataset,  # Ready for backtest engine
)
```

**See**: [`../cdc_and_pit/cdc_to_pit.py`](../cdc_and_pit/cdc_to_pit.py),
[`../quant_scenarios/fundamental_pit.py`](../quant_scenarios/fundamental_pit.py)

---

## Key Design Patterns

### Pattern 1: Parallel Independent Steps

```python
@step
def fetch_prices() -> Dict: ...


@step
def fetch_fundamentals() -> Dict: ...


@step
def merge(prices: Dict, fundamentals: Dict) -> Dict:
    # merge waits for both parallel steps
    return {**prices, **fundamentals}
```

**Speedup**: 2-3x for I/O-bound operations **See**:
[`../notebooks/quickstart/first_pipeline.ipynb`][ref-8] (Example 3)

### Pattern 2: Error Propagation with Result

```python
@step
def validate(data: Dict) -> Result[str, Dict]:
    if not data:
        return Failure(error="Empty data")
    return Success(value=data)


@step
def process(data: Dict) -> Dict:
    # Only runs if validate succeeded
    return transform(data)
```

**Benefit**: Explicit error handling, no exceptions **See**:
[`pipeline_steps.py`](pipeline_steps.py) (Error Handling section)

### Pattern 3: Configurable Pipelines

```python
@step
def calculate_factor(data: Dict, lookback: int = 20) -> float:
    # Default parameter enables reusability
    return compute(data, lookback)


# Usage:
spec_20d = pipeline("momentum_20d").steps(
    fetch_data, lambda d: calculate_factor(d, lookback=20)
)

spec_60d = pipeline("momentum_60d").steps(
    fetch_data, lambda d: calculate_factor(d, lookback=60)
)
```

**Benefit**: Reusable steps with different configurations **See**:
[`../quant_scenarios/daily_factor_pipeline.py`][ref-9] (configure_pipeline)

---

## Performance Considerations

### Parallel Execution

- **Default**: Independent steps run in parallel automatically
- **Control**: Use `.sequential()` flag to force serial execution
- **Benefit**: 2-3x speedup for I/O-bound workloads
- **Trade-off**: Higher memory usage for concurrent execution

### Lazy Evaluation

- **Default**: Steps are lazy - only execute when result is needed
- **Benefit**: Skip unnecessary work in conditional pipelines
- **Example**: Early-exit on data quality failure

### Plan Caching

- **Strategy**: Cache compiled PipelinePlan for reuse
- **Benefit**: Avoid recompiling spec on each run (10-50ms saved)
- **Use Case**: Production pipelines that run hourly/daily

---

## Common Pitfalls

### ❌ Pitfall 1: Mutable State in Steps

```python
# WRONG: Step modifies mutable input
@step
def bad_step(data: List) -> List:
    data.append(42)  # Modifies input!
    return data
```

**Problem**: Non-deterministic behavior, hard to debug **Solution**: Return new objects, treat
inputs as immutable

### ❌ Pitfall 2: Blocking I/O in Steps

```python
# WRONG: Blocking database call
@step
def slow_step(symbol: str) -> Dict:
    return db.query(f"SELECT * FROM stocks WHERE symbol='{symbol}'")
    # Blocks entire pipeline!
```

**Problem**: Serializes I/O, no parallelization benefit **Solution**: Use async/await or batch
queries

### ❌ Pitfall 3: Hidden Dependencies

```python
# WRONG: Hidden global state
CACHE = {}


@step
def uses_cache(key: str) -> str:
    return CACHE.get(key, "default")  # Hidden dependency!
```

**Problem**: Non-reproducible pipelines, testing difficulty **Solution**: Make dependencies explicit
via DI

---

## Additional Resources

### Interactive Learning:

- [`../notebooks/quickstart/first_pipeline.ipynb`][ref-10] - Build pipelines interactively
- [`../notebooks/quickstart/production_patterns.ipynb`][ref-11] - Production deployment patterns

### Production Examples:

- [`../quant_scenarios/daily_factor_pipeline.py`][ref-12] - Complete E2E pipeline (1942 lines)
- [`../orchestration/factor_scheduler.py`](../orchestration/factor_scheduler.py) - Orchestration
  with DI

### Documentation:

- [`examples/reference.md`](../reference.md) - Quick reference for common patterns
- [`docs/adr/adr-index.md`](../../docs/adr/adr-index.md) - Design rationale for Spec/Plan/Runner

### Related Concepts:

- Pipeline DSL vs Airflow/Prefect: See [`examples/README.md`](../README.md) FAQ section
- Spec/Plan/Runner protocol: See [`examples/README.md`](../README.md) Learning Path section

---

## Troubleshooting

### Q: Pipeline doesn't execute in parallel

**A**: Check if steps have true independence. If step B depends on step A's output (via type
signature), they will run sequentially. Use `plan.visualize()` to inspect DAG.

### Q: "Cannot resolve dependency" error

**A**: Ensure all step inputs are outputs of previous steps or provided as initial params. Check
type signatures match exactly.

### Q: Pipeline is slower than sequential code

**A**: Overhead of pipeline framework (5-10ms per step). Only worth it for steps >50ms or when
parallelization provides speedup. Profile with [`spec_plan_runner.py`](spec_plan_runner.py)
techniques.

- **Total Examples**: 4 files (~800 lines)
- **Time Investment**: 80 minutes for complete mastery
- **Next Steps**: Apply to [`quant_scenarios/`](../quant_scenarios/README.md) for real-world
  quantitative pipelines

[ref-1]: ../foundations/dependency_injection/injector_basics.py
[ref-10]: ../notebooks/quickstart/first_pipeline.ipynb
[ref-11]: ../notebooks/quickstart/production_patterns.ipynb
[ref-12]: ../quant_scenarios/daily_factor_pipeline.py
[ref-2]: ../quant_scenarios/daily_factor_pipeline.py
[ref-3]: ../foundations/results/result_patterns.py
[ref-4]: ../foundations/dependency_injection/injector_scopes.py
[ref-5]: ../quant_scenarios/daily_factor_pipeline.py
[ref-6]: ../notebooks/quickstart/production_patterns.ipynb
[ref-7]: ../quant_scenarios/daily_factor_pipeline.py
[ref-8]: ../notebooks/quickstart/first_pipeline.ipynb
[ref-9]: ../quant_scenarios/daily_factor_pipeline.py
