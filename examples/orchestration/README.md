# Orchestration Examples

---

## Overview

This directory demonstrates **production orchestration patterns** for scheduling and coordinating
quantitative data platform workflows. The focus is on dependency injection-based orchestration,
showing how to structure daily batch jobs, real-time processing, and multi-service coordination.

**Key Pattern**: Unlike traditional orchestrators (Airflow, Dagster) that focus on task scheduling,
di-effect orchestration emphasizes **service lifecycle management** and **dependency injection** for
clean, testable workflows.

---

## Prerequisites

- **Foundations**: Complete [`foundations/dependency_injection/injector_scopes.py`][ref-1]
  (SINGLETON scope)
- **Pipelines**: Complete
  [`dsl_and_pipelines/spec_plan_runner.py`](../dsl_and_pipelines/spec_plan_runner.py)
- **Data Ingestion**: Complete
  [`data_ingestion/connectors/database.py`](../data_ingestion/connectors/database.py) (connectors)
- **Knowledge**: Understanding of production deployment patterns

**Time**: 30 minutes

---

## Example in This Directory

### factor_scheduler.py

**Time**: 30min | **Level**: 🔴 Advanced | **Lines**: 485

**Description**: Daily factor calculation scheduler demonstrating production orchestration with DI

**What You'll Learn**:

- Multi-service orchestration with dependency injection
- SINGLETON scope for shared infrastructure (DB, Cache, Storage)
- Nested dependency injection (Scheduler → Calculator → Services)
- Error handling with Result monad throughout
- Production patterns: caching, checkpointing, monitoring

**Quant Use Case**: Schedule daily factor calculation job for HS300 index constituents

**Run**: `di-effect repo workflow examples --example examples.orchestration.factor_scheduler`

**Architecture**:

```mermaid
%%{init: {"flowchart": {"curve": "basis", "htmlLabels": true, "nodeSpacing": 36, "padding": 8, "rankSpacing": 44}, "theme": "base", "themeVariables": {"fontSize": "12px"}}}%%
flowchart TB
  scheduler["FactorScheduler"] --> calculator["FactorCalculator"]
  calculator --> db["DB (single)"]
  calculator --> cache["Cache (single)"]
  calculator --> storage["Storage (single)"]
```

All dependencies are resolved automatically by the Injector.

**Key Code Pattern**:

```python
# Infrastructure services (SINGLETON - shared across all operations)
class DatabaseConnection:
    """Time-series database for OHLCV queries"""

    def query_ohlcv(
        self, universe: str, start_date: date, end_date: date
    ) -> Result[str, Dict[str, Any]]:
        """Query historical data"""
        ...


class CacheService:
    """Redis cache for intermediate results"""

    def get(self, key: str) -> Result[str, Any]: ...

    def set(self, key: str, value: Any, ttl_seconds: int) -> Result[str, None]: ...


class StorageService:
    """S3/OSS for storing final factor files"""

    def upload_factor(
        self, factor_name: str, target_date: date, data: Dict
    ) -> Result[str, str]:
        """Upload factor to object storage"""
        ...


# Business logic (multi-service DI)
class FactorCalculator:
    def __init__(
        self,
        db: Inject[DatabaseConnection],
        cache: Inject[CacheService],
        storage: Inject[StorageService],
    ) -> None:
        """All dependencies injected automatically"""
        self.db = db
        self.cache = cache
        self.storage = storage

    def calculate_factor(
        self, factor_name: str, config: FactorConfig
    ) -> Result[str, FactorResult]:
        """Calculate factor with caching"""
        # Check cache
        cached = self.cache.get(f"factor:{factor_name}:{config.target_date}")
        if cached.is_success():
            return Success(cached.value)

        # Query data
        data = self.db.query_ohlcv(config.universe, ...)

        # Calculate
        factor_values = compute_factor(data, factor_name)

        # Upload to storage
        self.storage.upload_factor(factor_name, config.target_date, factor_values)

        # Cache result
        self.cache.set(cache_key, factor_values, ttl_seconds=86400)

        return Success(factor_values)


# Orchestrator (high-level workflow)
class FactorScheduler:
    def __init__(self, calculator: Inject[FactorCalculator]) -> None:
        """Calculator injected with its own dependencies resolved"""
        self.calculator = calculator

    def run_daily_job(
        self, config: FactorConfig
    ) -> Result[str, Dict[str, List[FactorResult]]]:
        """Run daily factor calculation for all configured factors"""
        results = []
        for factor_name in config.factors:
            result = self.calculator.calculate_factor(factor_name, config)
            if result.is_success():
                results.append(result.value)
            else:
                # Log error but continue with other factors
                log_error(f"{factor_name} failed: {result.error}")

        return Success({"results": results})
```

**Setup (Dependency Injection)**:

```python
def main():
    # Step 1: Create DI container
    injector = Injector()

    # Step 2: Register infrastructure as SINGLETON (shared)
    injector.register(DatabaseConnection, scope=Scope.SINGLETON)
    injector.register(CacheService, scope=Scope.SINGLETON)
    injector.register(StorageService, scope=Scope.SINGLETON)

    # Step 3: Register business logic (dependencies auto-resolved)
    injector.register(FactorCalculator)
    injector.register(FactorScheduler)

    # Step 4: Resolve scheduler (entire dependency tree built automatically)
    scheduler = injector.resolve(FactorScheduler)

    # Step 5: Run job
    config = FactorConfig(
        universe="hs300",
        factors=["momentum_20d", "value_bp", "volatility_60d"],
        lookback_days=60,
        target_date=date(2024, 1, 15),
    )

    result = scheduler.run_daily_job(config)
```

**Dependency Resolution**:

```mermaid
%%{init: {"flowchart": {"curve": "basis", "htmlLabels": true, "nodeSpacing": 36, "padding": 8, "rankSpacing": 44}, "theme": "base", "themeVariables": {"fontSize": "12px"}}}%%
flowchart TB
  resolve["Resolve Scheduler"] --> need_calc["Need Calculator"]
  need_calc --> need_db["Need DB (single)"]
  need_calc --> need_cache["Need Cache"]
  need_calc --> need_storage["Need Storage"]
  need_db --> build_db["Build DB"]
  need_cache --> build_cache["Build Cache"]
  need_storage --> build_storage["Build Storage"]
  build_db --> build_calc["Build Calculator"]
  build_cache --> build_calc
  build_storage --> build_calc
  build_calc --> build_sched["Build Scheduler"]
  build_sched --> return_sched["Return Scheduler"]
```

All wiring is automatic; no manual factory code is needed.

**Caching Demonstration**:

```text
First Run: Calculate factors
    [DatabaseConnection] Query OHLCV: hs300 from 2024-01-01 to 2024-01-15
    [CacheService] Cache MISS: factor:momentum_20d:2024-01-15
    [FactorCalculator] Computing momentum_20d for 300 stocks...
    [StorageService] Upload factor: s3://quant-factors/momentum_20d/2024-01-15.parquet
    [CacheService] Cache SET: factor:momentum_20d:2024-01-15 (TTL: 86400s)
    ✓ momentum_20d: 300 stocks, 247.3ms, status=success

Second Run: Same job again (demonstrates caching)
    [CacheService] Cache HIT: factor:momentum_20d:2024-01-15
    ✓ momentum_20d: 300 stocks, 2.1ms, status=cached

Speedup: 247.3ms → 2.1ms (100x faster with cache!)
```

**Performance**:

- First run (no cache): ~800ms for 3 factors
- Second run (cached): ~10ms for 3 factors
- **Speedup**: 80x with caching

**Production Considerations**:

- Infrastructure services are SINGLETON (created once, reused)
- Business logic services are TRANSIENT (new instance per resolve)
- Cache TTL prevents stale data (24 hours for factors)
- Result monad for explicit error handling (no exceptions)
- Testability: swap real services with mocks via DI

---

## Integration with Traditional Orchestrators

### Airflow DAG Integration

```python
from datetime import date

from di_effect_data.pipeline.dsl.steps import pipeline, step
from di_effect_orchestration.platforms.airflow import AirflowAdapter
from di_effect_orchestration.runtime.compilation import compile_orchestration_source
from examples.orchestration.factor_scheduler import FactorConfig, FactorScheduler


@step(outputs=("factor_report",))
def calculate_factors() -> dict:
    injector = setup_injector()
    scheduler = injector.resolve(FactorScheduler)
    result = scheduler.run_daily_job(
        FactorConfig(
            universe="hs300",
            factors=["momentum_20d", "value_bp", "volatility_60d"],
            lookback_days=60,
            target_date=date(2024, 1, 15),
        )
    )
    if result.is_failure():
        raise RuntimeError(f"Factor calculation failed: {result.error}")
    return result.value


spec = (
    pipeline("daily_factor_calculation")
    .schedule("0 9 * * 1-5")
    .steps(calculate_factors)
    .build()
)
compiled = compile_orchestration_source(spec, None)
dag = AirflowAdapter(export_format="dag").export(compiled)
```

**Benefits of This Pattern**:

- ✅ Airflow handles scheduling and retry logic
- ✅ di-effect handles service lifecycle and dependency management
- ✅ Clean separation: orchestration (Airflow) vs business logic (di-effect)
- ✅ Testability: run business-logic tests without Airflow

### Dagster Job Integration

```python
from datetime import date

from di_effect_data.pipeline.dsl.steps import pipeline, step
from di_effect_orchestration.platforms.dagster import DagsterAdapter
from di_effect_orchestration.runtime.compilation import compile_orchestration_source
from examples.orchestration.factor_scheduler import FactorConfig, FactorScheduler


@step(outputs=("factor_report",))
def calculate_factors() -> dict:
    injector = setup_injector()
    scheduler = injector.resolve(FactorScheduler)
    result = scheduler.run_daily_job(
        FactorConfig(
            universe="hs300",
            factors=["momentum_20d", "value_bp", "volatility_60d"],
            lookback_days=60,
            target_date=date(2024, 1, 15),
        )
    )
    if result.is_failure():
        raise RuntimeError(f"Factor calculation failed: {result.error}")
    return result.value


spec = pipeline("daily_factor_job").steps(calculate_factors).build()
compiled = compile_orchestration_source(spec, None)
job = DagsterAdapter(export_format="job").export(compiled)
```

---

## Comparison: di-effect vs Traditional Orchestrators

| Feature               | Airflow/Dagster                        | di-effect Orchestration            |
| --------------------- | -------------------------------------- | ---------------------------------- |
| **Scheduling**        | ✅ Excellent (cron, sensors, triggers) | ❌ None (use Airflow for this)     |
| **Dependency Graph**  | ✅ Task DAG                            | ✅ Service dependency graph        |
| **Service Lifecycle** | ❌ Manual (global state)               | ✅ Automatic (DI container)        |
| **Testing**           | ⚠️ Complex (mock Airflow context)      | ✅ Mock-friendly (service doubles) |
| **Code Reuse**        | ⚠️ Tied to orchestrator                | ✅ Pure business logic             |
| **Error Handling**    | ✅ Retry, alerting                     | ✅ Result monad + retry            |
| **Monitoring**        | ✅ UI, logs, metrics                   | ⚠️ Manual (add logging)            |

### Recommendation\*\*: \*\*Use Both Together

- **Airflow/Dagster**: Schedule jobs, manage retries, monitoring
- **di-effect**: Implement business logic with clean DI and testing

---

## Real-World Production Architecture

### Daily Factor Calculation with Airflow

```mermaid
%%{init: {"flowchart": {"curve": "basis", "htmlLabels": true, "nodeSpacing": 36, "padding": 8, "rankSpacing": 44}, "theme": "base", "themeVariables": {"fontSize": "12px"}}}%%
flowchart TB
  scheduler["Airflow Sched"] --> dag["DAG daily_factor"]
  dag --> task["Task calc_factors"]
  task --> injector["di-effect Injector"]
  injector --> db["DB (single)"]
  injector --> cache["Cache (single)"]
  injector --> storage["Storage (single)"]
  injector --> factor_scheduler["FactorScheduler"]
  factor_scheduler --> calculator["FactorCalculator"]
  calculator --> results["Factor Results"]
  results --> callback["Slack Callback"]
```

**Deployment**:

- Airflow: Manages scheduling, retries, monitoring
- di-effect: Implements factor calculation logic
- Separation: Business logic testable without Airflow

---

## Common Patterns

### Pattern 1: Multi-Stage Pipeline Orchestration

```python
class MultiStagePipeline:
    def __init__(
        self,
        data_collector: Inject[DataCollector],
        data_validator: Inject[DataValidator],
        factor_calculator: Inject[FactorCalculator],
        result_publisher: Inject[ResultPublisher],
    ) -> None:
        """4-stage pipeline with DI"""
        self.collector = data_collector
        self.validator = data_validator
        self.calculator = factor_calculator
        self.publisher = result_publisher

    def run(self, date: date) -> Result[str, Dict]:
        """Execute 4-stage pipeline with error handling"""
        # Stage 1: Collect data
        data_result = self.collector.collect(date)
        if data_result.is_failure():
            return Failure(f"Stage 1 failed: {data_result.error}")

        # Stage 2: Validate data
        valid_result = self.validator.validate(data_result.value)
        if valid_result.is_failure():
            return Failure(f"Stage 2 failed: {valid_result.error}")

        # Stage 3: Calculate factors
        factors_result = self.calculator.calculate(valid_result.value)
        if factors_result.is_failure():
            return Failure(f"Stage 3 failed: {factors_result.error}")

        # Stage 4: Publish results
        publish_result = self.publisher.publish(factors_result.value)
        if publish_result.is_failure():
            return Failure(f"Stage 4 failed: {publish_result.error}")

        return Success({"stages_completed": 4, "factors": publish_result.value})
```

### Pattern 2: Conditional Orchestration

```python
class ConditionalOrchestrator:
    def __init__(
        self,
        cache: Inject[CacheService],
        full_calculator: Inject[FullCalculator],
        incremental_calculator: Inject[IncrementalCalculator],
    ) -> None:
        self.cache = cache
        self.full_calculator = full_calculator
        self.incremental_calculator = incremental_calculator

    def run(self, date: date) -> Result[str, Dict]:
        """Choose calculation strategy based on cache status"""
        cache_status = self.cache.get(f"factors:{date}")

        if cache_status.is_success():
            # Cache hit: Use incremental update
            return self.incremental_calculator.update(cache_status.value, date)
        else:
            # Cache miss: Full calculation
            return self.full_calculator.calculate_all(date)
```

### Pattern 3: Parallel Service Orchestration

```python
from concurrent.futures import ThreadPoolExecutor


class ParallelOrchestrator:
    def __init__(
        self,
        price_service: Inject[PriceService],
        fundamental_service: Inject[FundamentalService],
        sentiment_service: Inject[SentimentService],
    ) -> None:
        self.price_service = price_service
        self.fundamental_service = fundamental_service
        self.sentiment_service = sentiment_service

    def fetch_all_data(self, symbols: List[str]) -> Dict[str, Any]:
        """Fetch data from 3 services in parallel"""
        with ThreadPoolExecutor(max_workers=3) as executor:
            price_future = executor.submit(self.price_service.fetch, symbols)
            fundamental_future = executor.submit(
                self.fundamental_service.fetch, symbols
            )
            sentiment_future = executor.submit(self.sentiment_service.fetch, symbols)

            return {
                "prices": price_future.result(),
                "fundamentals": fundamental_future.result(),
                "sentiment": sentiment_future.result(),
            }
```

---

## Testing

### Unit Testing with Mocks

```python
import pytest
from unittest.mock import Mock
from examples.orchestration.factor_scheduler import FactorScheduler, FactorCalculator


def test_scheduler_handles_calculator_failure():
    """Test scheduler error handling when calculator fails"""
    # Mock calculator that returns failure
    mock_calculator = Mock(spec=FactorCalculator)
    mock_calculator.calculate_factor.return_value = Failure("Database connection lost")

    # Create scheduler with mock (no DI container needed!)
    scheduler = FactorScheduler(calculator=mock_calculator)

    # Run job
    config = FactorConfig(
        universe="test",
        factors=["momentum_20d"],
        lookback_days=20,
        target_date=date(2024, 1, 15),
    )
    result = scheduler.run_daily_job(config)

    # Assert error handling
    assert result.is_failure()
    assert "Database connection lost" in result.error
    mock_calculator.calculate_factor.assert_called_once()
```

**Benefits**:

- ✅ No DI container needed in tests
- ✅ Mock any service via constructor injection
- ✅ Fast test execution (no real services)

---

## Troubleshooting

### Q: Services being created multiple times (performance issue)

**A**: Use SINGLETON scope for expensive services:

```python
# WRONG: TRANSIENT scope (default) - creates new instance every time
injector.register(DatabaseConnection)

# CORRECT: SINGLETON scope - creates once, reuses everywhere
injector.register(DatabaseConnection, scope=Scope.SINGLETON)
```

**Impact**: 10-50x faster for services with expensive initialization

### Q: Circular dependency error

**A**: Use Lazy[T] to break the cycle:

```python
from di_effect_core.runtime.lazy import Lazy


class ServiceA:
    def __init__(self, b: Inject[Lazy[ServiceB]]):
        self.b = b  # Lazy reference, resolved later


class ServiceB:
    def __init__(self, a: Inject[ServiceA]):
        self.a = a
```

**See**: [`foundations/advanced/lazy_dependencies.py`][ref-2]

### Q: How to add monitoring/observability?

**A**: Inject logger and metrics services:

```python
class FactorScheduler:
    def __init__(
        self,
        calculator: Inject[FactorCalculator],
        logger: Inject[StructuredLogger],
        metrics: Inject[MetricsCollector],
    ) -> None:
        self.calculator = calculator
        self.logger = logger
        self.metrics = metrics

    def run_daily_job(self, config: FactorConfig):
        start_time = time.time()
        self.logger.info("Starting daily job", universe=config.universe)

        result = self.calculator.calculate_factor(...)

        elapsed = time.time() - start_time
        self.metrics.record("factor_calculation_duration_ms", elapsed * 1000)
        self.logger.info("Completed daily job", duration_ms=elapsed * 1000)

        return result
```

**See**: [`advanced_production/monitoring.py`](../advanced_production/monitoring.py)

---

## Additional Resources

### Internal Docs:

- [`examples/reference.md`](../reference.md) - Quick reference for DI patterns
- [`docs/adr/adr-index.md`](../../docs/adr/adr-index.md) - Service lifecycle decisions

### Related Examples:

- [`quant_scenarios/daily_factor_pipeline.py`][ref-3] - Complete production pipeline
- [`foundations/dependency_injection/injector_scopes.py`][ref-4] - SINGLETON vs TRANSIENT
- [`advanced_production/monitoring.py`](../advanced_production/monitoring.py) - Add observability

### External Resources:

- Airflow: <https://airflow.apache.org/docs/>
- Dagster: <https://docs.dagster.io/>
- di-effect-orchestration package: Airflow/Dagster adapters
- **Total Examples**: 1 file (485 lines)
- **Time Investment**: 30 minutes
- **Key Takeaway**: Use di-effect for service lifecycle, Airflow/Dagster for scheduling
- **Next Steps**: Add monitoring with
  [`advanced_production/monitoring.py`](../advanced_production/monitoring.py)

[ref-1]: ../foundations/dependency_injection/injector_scopes.py
[ref-2]: ../foundations/advanced/lazy_dependencies.py
[ref-3]: ../quant_scenarios/daily_factor_pipeline.py
[ref-4]: ../foundations/dependency_injection/injector_scopes.py
