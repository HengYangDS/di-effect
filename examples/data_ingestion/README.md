# Data Ingestion Examples

---

## Overview

This directory demonstrates **data source integration patterns** for quantitative data platforms.
Learn how to connect to various databases, object stores, and data sources commonly used in
financial data infrastructure.

**Key Focus**:

- Production-grade connection management with pooling and retry logic
- Type-safe connector factories with dependency injection
- Quantitative finance specific use cases (OHLCV, fundamentals, tick data)
- Performance optimization (batching, memory mapping, caching)

**Target Users**: Data engineers building quantitative data pipelines, infrastructure engineers
setting up data sources.

---

## Prerequisites

- **Foundations**: Complete [`foundations/dependency_injection/injector_basics.py`][ref-1]
  (dependency injection)
- **Knowledge**: Basic SQL, understanding of database connections
- **Time**: 2 hours to complete all examples
- `connectors/` owns source- and format-oriented entrypoints.
- `storage/` owns storage- and tiering-oriented entrypoints.

---

## Examples in This Directory

### Connector: database.py

**Time**: 15min | **Level**: 🟡 Intermediate

**Description**: Database connector factory patterns for multiple database types

**What You'll Learn**:

- Create type-safe database connectors with factory functions
- Use dependency injection for connection management
- Switch between databases (PostgreSQL, MySQL, DolphinDB, DuckDB)

**Quant Use Case**: Connect to multi-database infrastructure (MySQL for metadata, DolphinDB for
time-series, PostgreSQL for analytics)

**Run**: `di-effect repo workflow data-platform examples`

**Key Pattern**:

```python
from di_effect_adapters.database.backends.postgres import create_postgres_connection

# DI-managed connection with automatic pooling
injector.register(
    PostgresConnection, lambda: create_postgres_connection(dsn="postgresql://...")
)


# Use in business logic
class FactorRepository:
    def __init__(self, db: Inject[PostgresConnection]):
        self.db = db
```

### Connector: rdbms.py

**Time**: 20min | **Level**: 🟡 Intermediate

**Description**: Comprehensive RDBMS connector patterns (MySQL, PostgreSQL, Oracle)

**What You'll Learn**:

- Connection pooling configuration
- Transaction management
- Query parameterization for SQL injection prevention
- Error handling with Result monad

**Quant Use Case**: Query stock fundamental data from relational databases

**Run**: `di-effect repo workflow data-platform examples`

**Real-World Scenario**:

```python
@step
def fetch_fundamentals(symbols: List[str]) -> Result[str, DataFrame]:
    """Fetch PE ratio, ROE, market cap from PostgreSQL"""
    query = """
        SELECT symbol, pe_ratio, roe, market_cap, report_date
        FROM stock_fundamentals
        WHERE symbol = ANY(%s)
          AND report_date = (
              SELECT MAX(report_date)
              FROM stock_fundamentals s2
              WHERE s2.symbol = stock_fundamentals.symbol
          )
    """
    return db.query(query, (symbols,))
```

**Key Features**:

- Parameterized queries (prevent SQL injection)
- Connection pooling (10-20 connections typical)
- Automatic retry on transient failures
- Type-safe result parsing

### Connector: redis.py

**Time**: 15min | **Level**: 🟡 Intermediate

**Description**: Redis integration for real-time data snapshots

**What You'll Learn**:

- Pipeline batch reads for performance
- Redis data structure patterns (Hash, SortedSet)
- TTL-based cache management
- Atomic operations

**Quant Use Case**: Cache latest tick data for ultra-low-latency factor calculations

**Run**: `di-effect repo workflow data-platform examples`

**Real-World Scenario**:

```python
@step
def snapshot_latest_prices(symbols: List[str]) -> Dict[str, float]:
    """Get latest prices from Redis with <1ms latency"""
    pipeline = redis.pipeline()
    for symbol in symbols:
        pipeline.hget(f"tick:{symbol}", "price")

    prices = pipeline.execute()
    return dict(zip(symbols, prices))
```

**Performance**:

- Single GET: ~0.5ms latency
- Pipeline 1000 GETs: ~3ms total (vs 500ms sequential)
- **Speedup**: 150x with pipelining

**Use Case**: High-frequency trading systems need \<10ms factor calculation

### Connector: dolphindb.py

**Time**: 25min | **Level**: 🔴 Advanced

**Description**: DolphinDB time-series database integration for quantitative data

**What You'll Learn**:

- Partitioned table queries (date-range, symbol-based)
- Columnar storage optimization
- DolphinDB script execution
- Vector operations for performance

**Quant Use Case**: Store and query massive OHLCV datasets (10+ years, 5000+ stocks, minute-level)

**Run**: `di-effect repo workflow data-platform examples`

**Real-World Scenario**:

```python
@step
def query_ohlcv_range(
    symbols: List[str], start_date: date, end_date: date
) -> DataFrame:
    """Query 1-minute OHLCV data from DolphinDB partitioned table"""
    script = """
    select * from loadTable("dfs://stock_data", "ohlcv_1min")
    where date between {start_date} : {end_date}
      and symbol in {symbols}
    order by symbol, datetime
    """
    return ddb.run(
        script, {"start_date": start_date, "end_date": end_date, "symbols": symbols}
    )
```

**Performance**:

- Data size: 500GB (5000 stocks × 10 years × 1min bars)
- Query range: 1 month × 100 stocks
- Scan time: ~2 seconds (vs 30+ sec on PostgreSQL)
- **Speedup**: 15x with partitioning

**Key Optimization**: Partition by (date, symbol) for optimal range queries

### Storage: object_store.py

**Time**: 20min | **Level**: 🟡 Intermediate

**Description**: S3/OSS/MinIO object storage integration

**What You'll Learn**:

- Multi-part upload for large files
- Parallel download with connection pooling
- Versioning and lifecycle management
- Presigned URLs for temporary access

**Quant Use Case**: Store daily factor calculation results as Parquet files

**Run**: `di-effect repo workflow data-platform examples`

**Real-World Scenario**:

```python
@step
def save_factor_results(
    factor_name: str, calc_date: date, data: DataFrame
) -> Result[str, str]:
    """Save factor to S3 in Parquet format with partitioning"""
    path = f"s3://quant-factors/{factor_name}/year={calc_date.year}/month={calc_date.month:02d}/{calc_date}.parquet"

    data.to_parquet(path, compression="snappy", engine="pyarrow")
    return Success(value=path)
```

**Storage Layout**:

```mermaid
%%{init: {"flowchart": {"curve": "basis", "htmlLabels": true, "nodeSpacing": 36, "padding": 8, "rankSpacing": 44}, "theme": "base", "themeVariables": {"fontSize": "12px"}}}%%
flowchart TB
  root["s3://quant"]
  momentum["momentum_20d"]
  y2024["year=2024"]
  m01["month=01"]
  f15["2024-01-15.parq"]
  f16["2024-01-16.parq"]
  y2023["year=2023"]
  value["value_bp"]

  root --> momentum
  momentum --> y2024
  y2024 --> m01
  m01 --> f15
  m01 --> f16
  momentum --> y2023
  root --> value
```

Legend: root = s3://quant-factors/ · files end with .parquet

**Benefits**: Hive-style partitioning enables fast range queries in Spark/Presto

### Storage: memmap.py

**Time**: 20min | **Level**: 🔴 Advanced

**Description**: Memory-mapped file I/O for high-performance data access

**What You'll Learn**:

- Memory mapping NumPy arrays for zero-copy I/O
- Random access to multi-GB files without loading into RAM
- Shared memory between processes
- Lock-free concurrent reads

**Quant Use Case**: Ultra-fast factor loading for backtesting (10+ GB factor matrix)

**Run**: `di-effect repo workflow data-platform examples`

**Real-World Scenario**:

```python
import numpy as np


@step
def create_factor_matrix(shape: Tuple[int, int]) -> np.memmap:
    """Create memory-mapped factor matrix (days × stocks)"""
    # 5000 days × 5000 stocks × 8 bytes = 200MB on disk
    # But uses only ~1MB RAM for metadata
    return np.memmap("factor_momentum.dat", dtype="float64", mode="w+", shape=shape)


@step
def load_factor_slice(dates: List[date]) -> np.array:
    """Load specific date slice - only reads needed data"""
    mm = np.memmap("factor_momentum.dat", dtype="float64", mode="r", shape=(5000, 5000))
    return mm[date_indices, :]  # Zero-copy slice
```

**Performance**:

- File size: 10GB (5000 days × 5000 stocks × float64)
- Load time (full): 30 seconds (read from disk)
- Load time (memmap): 0.001 seconds (map file to memory)
- **Speedup**: 30,000x for random access

**Use Case**: Backtest engine loading factors for 10+ years, only reading needed dates

### Storage: hybrid.py

**Time**: 25min | **Level**: 🔴 Advanced

**Description**: Multi-tier storage pattern (Hot: DB, Warm: Object Store, Cold: Tape)

**What You'll Learn**:

- Tiered storage architecture design
- Automatic data migration based on access patterns
- Cost optimization (DB vs S3 vs Glacier)
- Query routing based on data temperature

**Quant Use Case**: Optimize storage costs for historical factor data (recent = DB, old = S3)

**Run**: `di-effect repo workflow data-platform examples`

**Real-World Scenario**:

```python
class HybridFactorStore:
    def __init__(
        self,
        db: Inject[PostgreSQL],  # Hot: Last 30 days
        s3: Inject[S3Client],  # Warm: 30-365 days
        glacier: Inject[GlacierClient],  # Cold: >365 days
    ):
        self.db = db
        self.s3 = s3
        self.glacier = glacier

    def get_factor(self, factor: str, date: date) -> Result[str, DataFrame]:
        """Route query to appropriate storage tier"""
        days_old = (date.today() - date).days

        if days_old <= 30:
            return self.db.query(...)  # <10ms latency
        elif days_old <= 365:
            return self.s3.read_parquet(...)  # ~100ms latency
        else:
            return self.glacier.restore_and_read(...)  # ~4 hour latency
```

**Cost Comparison** (1TB factor data, 3 years):

| Tier        | Storage Period | Monthly Cost | Latency  | Use Case             |
| ----------- | -------------- | ------------ | -------- | -------------------- |
| PostgreSQL  | 30 days        | $200         | \<10ms   | Real-time trading    |
| S3 Standard | 30-365 days    | $23          | ~100ms   | Backtest development |
| S3 Glacier  | >365 days      | $4           | ~4 hours | Compliance archive   |

**Savings**: 90% cost reduction vs all-PostgreSQL

### Connector: dataframe.py

**Time**: 15min | **Level**: 🟡 Intermediate

**Description**: DataFrame I/O patterns for Pandas/Polars

**What You'll Learn**:

- Read/write CSV, Parquet, Feather formats
- Format selection based on use case
- Compression tradeoffs
- Schema validation

**Quant Use Case**: Exchange factor calculation results between pipeline stages

**Run**: `di-effect repo workflow data-platform examples`

**Format Comparison**:

| Format  | Read Speed    | Write Speed   | Size (1M rows) | Use Case                  |
| ------- | ------------- | ------------- | -------------- | ------------------------- |
| CSV     | Slow (1x)     | Slow (1x)     | 100MB          | Human readable, debugging |
| Parquet | Fast (10x)    | Fast (5x)     | 15MB           | Production storage        |
| Feather | Fastest (15x) | Fastest (10x) | 40MB           | Temp files, inter-process |

**Recommendation**: Use Parquet for storage, Feather for IPC

---

## Learning Order

### Recommended Sequence (2 hours total):

```mermaid
%%{init: {"flowchart": {"curve": "basis", "htmlLabels": true, "nodeSpacing": 36, "padding": 8, "rankSpacing": 44}, "theme": "base", "themeVariables": {"fontSize": "12px"}}}%%
flowchart TB
  s1["database 15m"]
  s2["rdbms_conn 20m"]
  s3["redis_snap 15m"]
  s4["dataframe_io 15m"]
  s5["ddb_timeseries 25m"]
  s6["object_store 20m"]
  s7["memmap_store 20m"]
  s8["hybrid_store 25m"]
  s1 --> s2 --> s3 --> s4 --> s5 --> s6 --> s7 --> s8
```

Learning focus:

- Step 1: Factory pattern, DI for connections.
- Step 2: Connection pooling, transactions.
- Step 3: Caching, pipeline batching.
- Step 4: Format tradeoffs.
- Step 5: Time-series DB optimization.
- Step 6: Cloud storage patterns.
- Step 7: Zero-copy I/O.
- Step 8: Cost-optimized architecture.

---

## Integration Points

### From Foundations:

- [`foundations/dependency_injection/injector_basics.py`][ref-2] - DI for connection management
- [`foundations/results/result_patterns.py`](../foundations/results/result_patterns.py) - Error
  handling for I/O failures

### To Pipeline DSL:

- [`dsl_and_pipelines/pipeline.py`](../dsl_and_pipelines/pipeline.py) - Use connectors in pipeline
  steps
- [`dsl_and_pipelines/pipeline_steps.py`](../dsl_and_pipelines/pipeline_steps.py) - Compose data
  ingestion logic

### To Production:

- [`quant_scenarios/daily_factor_pipeline.py`][ref-3] - Complete E2E with multiple sources
- [`cdc_and_pit/binlog_realtime.py`](../cdc_and_pit/binlog_realtime.py) - CDC event ingestion
- [`data_fusion/multi_source_fusion.py`](../data_fusion/multi_source_fusion.py) - Combine multiple
  data sources

---

## Real-World Quantitative Platform Architecture

### Typical Data Flow:

```mermaid
%%{init: {"flowchart": {"curve": "basis", "htmlLabels": true, "nodeSpacing": 36, "padding": 8, "rankSpacing": 44}, "theme": "base", "themeVariables": {"fontSize": "12px"}}}%%
flowchart TB
  subgraph external["External"]
    direction TB
    api["Market Data API"]
    feed["Exchange Feed"]
    vendors["Data Vendors"]
  end

  api --> redis_cache["Redis cache"]
  feed --> kafka["Kafka buffer"]
  vendors --> mysql["MySQL catalog"]

  redis_cache --> ingestion["Ingestion"]
  kafka --> ingestion
  mysql --> ingestion

  ingestion --> storage["Storage"]
  storage --> ddb["DolphinDB OHLCV"]
  storage --> pg["Postgres fund"]
  storage --> s3["S3 archives"]
  storage --> redis_out["Redis low-lat"]

  storage --> processing["Processing"]
  processing --> pipelines["Factor pipelines"]
```

**This Directory Covers**: All components in Storage Layer

---

## Performance Optimization Patterns

### Pattern 1: Connection Pooling

```python
# ❌ Bad: New connection per query
def bad_query(sql: str):
    conn = psycopg2.connect(dsn)  # Expensive! 50-100ms
    result = conn.execute(sql)
    conn.close()
    return result


# ✅ Good: Reuse pooled connections
pool = ConnectionPool(min_size=5, max_size=20)


def good_query(sql: str):
    with pool.get_connection() as conn:  # <1ms
        return conn.execute(sql)
```

**Speedup**: 50-100x for high-frequency queries

### Pattern 2: Batch Reads

```python
# ❌ Bad: Query one symbol at a time
for symbol in symbols:  # 5000 symbols
    data = db.query(f"SELECT * FROM ohlcv WHERE symbol='{symbol}'")
    # 5000 queries × 10ms = 50 seconds

# ✅ Good: Single batch query
data = db.query(f"SELECT * FROM ohlcv WHERE symbol IN ({','.join(symbols)})")
# 1 query × 100ms = 0.1 seconds
```

**Speedup**: 500x for bulk operations

### Pattern 3: Format Selection

```python
# Writing 1M row DataFrame

# CSV: 5 seconds, 100MB
df.to_csv("data.csv")

# Parquet: 0.5 seconds, 15MB (10x faster, 7x smaller)
df.to_parquet("data.parquet", compression="snappy")

# Feather: 0.3 seconds, 40MB (16x faster)
df.to_feather("data.feather")
```

**Use Parquet for**: Long-term storage, cross-tool compatibility **Use Feather for**: Temporary
files, Python-to-Python IPC

---

## Common Pitfalls

### ❌ Pitfall 1: SQL Injection

```python
# WRONG: String interpolation
symbol = user_input
sql = f"SELECT * FROM stocks WHERE symbol = '{symbol}'"
# Vulnerable to: symbol = "'; DROP TABLE stocks; --"
```

**Solution**: Use parameterized queries

```python
# CORRECT: Parameterized query
sql = "SELECT * FROM stocks WHERE symbol = %s"
result = db.execute(sql, (symbol,))
```

### ❌ Pitfall 2: Loading Entire Dataset into Memory

```python
# WRONG: Load 10GB file into RAM
df = pd.read_parquet("10gb_data.parquet")  # OOM crash
df = df[df["date"] == target_date]
```

**Solution**: Use filters or memory mapping

```python
# CORRECT: Filter at read time
df = pd.read_parquet(
    "10gb_data.parquet", filters=[("date", "=", target_date)]  # Only reads needed rows
)
```

### ❌ Pitfall 3: Synchronous I/O in Async Context

```python
# WRONG: Blocking call in async function
async def fetch_data():
    data = requests.get(url)  # Blocks entire event loop!
    return data
```

**Solution**: Use async-compatible libraries

```python
# CORRECT: Non-blocking async I/O
async def fetch_data():
    async with aiohttp.ClientSession() as session:
        async with session.get(url) as resp:
            return await resp.json()
```

---

## Troubleshooting

### Q: "Too many connections" error from PostgreSQL

**A**: Your connection pool is exhausted. Either:

1. Increase max_size in ConnectionPool
1. Reduce concurrent queries
1. Check for connection leaks (unclosed connections)

**See**: [`Connector: rdbms.py`](#connector-rdbmspy) (connection pool configuration)

### Q: DolphinDB query is slow despite partitioning

**A**: Check your query plan with `explain` and ensure:

1. Partition pruning is working (WHERE clause on partition key)
1. You're not selecting unnecessary columns (use specific columns, not `SELECT *`)
1. Date range is reasonable (\<1 month for minute data)

**See**: [`Connector: dolphindb.py`](#connector-dolphindbpy) (optimization section)

### Q: S3 multipart upload fails intermittently

**A**: Transient network errors. Implement retry logic:

```python
from tenacity import retry, stop_after_attempt, wait_exponential


@retry(stop=stop_after_attempt(3), wait=wait_exponential(min=1, max=10))
def upload_with_retry(bucket, key, data):
    s3.upload_fileobj(data, bucket, key)
```

---

## Additional Resources

### Documentation:

- [`examples/reference.md`](../reference.md) - Quick reference for connector patterns
- [`docs/adr/adr-index.md`](../../docs/adr/adr-index.md) - Storage tier decision guide

### Related Examples:

- [`cdc_and_pit/binlog_realtime.py`](../cdc_and_pit/binlog_realtime.py) - Real-time CDC from MySQL
- [`quant_scenarios/daily_factor_pipeline.py`][ref-4] - Multi-source production pipeline
- [`data_fusion/multi_source_fusion.py`](../data_fusion/multi_source_fusion.py) - Combine multiple
  data sources

### External Docs:

- DolphinDB: <https://docs.dolphindb.com/>
- psycopg2: <https://www.psycopg.org/docs/>
- boto3 (S3): <https://boto3.amazonaws.com/v1/documentation/api/latest/index.html>
- **Total Examples**: 8 files (~1,500 lines)
- **Time Investment**: 2 hours for complete mastery
- **Next Steps**: Apply to [`cdc_and_pit/`](../cdc_and_pit/README.md) for CDC event ingestion
  patterns

[ref-1]: ../foundations/dependency_injection/injector_basics.py
[ref-2]: ../foundations/dependency_injection/injector_basics.py
[ref-3]: ../quant_scenarios/daily_factor_pipeline.py
[ref-4]: ../quant_scenarios/daily_factor_pipeline.py
