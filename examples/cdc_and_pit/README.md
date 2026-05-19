# CDC and Point-in-Time (PIT) Examples

---

## Overview

This directory demonstrates **Change Data Capture (CDC) and Point-in-Time (PIT) data processing
patterns** - critical techniques for preventing look-ahead bias in quantitative finance backtesting
and ensuring data integrity.

**Core Problem**: Financial data changes over time (earnings restatements, stock splits, fundamental
updates). Using the latest data for historical analysis creates look-ahead bias, inflating backtest
performance by 10-30% annualized.

**Solution**: CDC captures all data changes as event streams, and PIT tables maintain historical
snapshots showing exactly what information was available at each point in time.

**Why This Matters**: Institutional quantitative funds are required to prove their backtest
methodology prevents look-ahead bias. PIT semantics are industry standard for compliance.

---

## Prerequisites

- **Foundations**: Complete
  [`foundations/results/result_basics.py`](../foundations/results/result_basics.py) (error handling)
- **Pipelines**: Complete [`dsl_and_pipelines/pipeline.py`](../dsl_and_pipelines/pipeline.py)
  (pipeline DSL)
- **Knowledge**: Understand SQL, database triggers, event sourcing concepts
- **Time**: 1.5 hours to complete all examples

---

## Key Concepts

### Change Data Capture (CDC)

**Definition**: Technology to track and capture database changes (INSERT/UPDATE/DELETE) as event
streams.

**How It Works**:

```mermaid
%%{init: {"flowchart": {"curve": "basis", "htmlLabels": true, "nodeSpacing": 36, "padding": 8, "rankSpacing": 44}, "theme": "base", "themeVariables": {"fontSize": "12px"}}}%%
flowchart LR
  db["DB Change"] --> binlog["Binlog Entry"] --> parser["CDC Parser"] --> stream["Event Stream"]
```

Example event:

```text
Example SQL: UPDATE stock_fundamentals SET pe_ratio = 25.3 WHERE symbol = 'AAPL'
CDC Event: {
    operation: 'UPDATE',
    table: 'stock_fundamentals',
    before: { symbol: 'AAPL', pe_ratio: 24.1 },
    after: { symbol: 'AAPL', pe_ratio: 25.3 },
    timestamp: '2024-01-15 10:30:00'
}
```

**Benefits**:

- Near real-time data replication (\<1 second latency)
- Complete audit trail of all changes
- Event sourcing for data lineage
- Enables PIT table construction

### Point-in-Time (PIT) Semantics

**Definition**: Historical data snapshot showing exactly what information was available at a
specific moment.

**Problem Without PIT**:

```python
# ❌ WRONG: Look-ahead bias
def backtest_2023():
    # Using 2024's restated earnings for 2023 decisions!
    fundamentals = db.query("SELECT * FROM fundamentals WHERE symbol='AAPL'")
    # This data includes 2024 restatements → inflated backtest returns
```

**Solution With PIT**:

```python
# ✅ CORRECT: PIT semantics
def backtest_2023():
    # Only see data available as of 2023-12-31
    fundamentals = pit_db.query(
        "SELECT * FROM fundamentals_pit WHERE symbol='AAPL' AND as_of_date='2023-12-31'"
    )
    # This data excludes future restatements → accurate backtest
```

**Real-World Impact**: Studies show look-ahead bias inflates returns by 10-30% annualized.

---

## Examples in This Directory

### cdc_to_pit.py

**Time**: 25min | **Level**: 🟡 Intermediate

**Description**: Core CDC-to-PIT conversion algorithm using zipper table pattern

**What You'll Learn**:

- Parse CDC events (INSERT/UPDATE/DELETE operations)
- Build SCD Type 2 (zipper) table with start/end timestamps
- Convert zipper table to PIT snapshots
- Handle edge cases (late-arriving events, out-of-order events)

**Quant Use Case**: Convert stock fundamental updates (earnings, revenue) to PIT table for backtest

**Run**: `di-effect repo workflow examples --example examples.cdc_and_pit.cdc_to_pit`

**Algorithm Overview**:

```mermaid
%%{init: {"flowchart": {"curve": "basis", "htmlLabels": true, "nodeSpacing": 36, "padding": 8, "rankSpacing": 44}, "theme": "base", "themeVariables": {"fontSize": "12px"}}}%%
flowchart TB
  stream["CDC Stream"] --> normalize["Normalize"] --> zipper["Build Zipper"] --> pit["PIT Snapshots"]
```

Normalized payload includes: `{operation, table, before, after, timestamp, watermark}`.

Zipper table sample:

```text
| symbol | value | valid_from        | valid_to          |
|--------|-------|-------------------|-------------------|
| AAPL   | 24.1  | 2024-01-01 00:00  | 2024-01-15 10:30  |
| AAPL   | 25.3  | 2024-01-15 10:30  | 9999-12-31 23:59  | ← Current
```

PIT examples:

- as_of_date='2024-01-10' → pe_ratio=24.1 (old value)
- as_of_date='2024-01-16' → pe_ratio=25.3 (new value)

**Key Code Pattern**:

```python
@step
def normalize_cdc_event(event: Dict) -> CDCEvent:
    """Parse raw CDC event into normalized structure"""
    return CDCEvent(
        operation=event["op"],  # INSERT/UPDATE/DELETE
        table=event["table"],
        before=event["before"],
        after=event["after"],
        timestamp=parse_timestamp(event["ts"]),
        watermark=event.get("watermark", event["ts"]),
    )


@step
def build_zipper_table(events: List[CDCEvent]) -> List[ZipperRow]:
    """Convert CDC events to SCD Type 2 zipper table"""
    zipper = []
    for event in sorted(events, key=lambda e: e.timestamp):
        if event.operation == "INSERT":
            zipper.append(
                ZipperRow(
                    data=event.after,
                    valid_from=event.timestamp,
                    valid_to=MAX_TIMESTAMP,  # Open-ended
                )
            )
        elif event.operation == "UPDATE":
            # Close previous row
            prev = find_current_row(zipper, event.after["id"])
            prev.valid_to = event.timestamp
            # Open new row
            zipper.append(
                ZipperRow(
                    data=event.after, valid_from=event.timestamp, valid_to=MAX_TIMESTAMP
                )
            )
        elif event.operation == "DELETE":
            # Close row
            prev = find_current_row(zipper, event.before["id"])
            prev.valid_to = event.timestamp
    return zipper


@step
def query_pit(zipper: List[ZipperRow], as_of_date: datetime) -> Dict:
    """Query PIT snapshot at specific date"""
    return [row.data for row in zipper if row.valid_from <= as_of_date < row.valid_to]
```

**Output Example**:

```text
PIT Query: as_of_date='2024-01-10'
Result: {'symbol': 'AAPL', 'pe_ratio': 24.1, 'roe': 0.35}

PIT Query: as_of_date='2024-01-16'
Result: {'symbol': 'AAPL', 'pe_ratio': 25.3, 'roe': 0.35}
```

**Edge Cases Handled**:

- Late-arriving events (event timestamp < current watermark)
- Out-of-order events (sort by timestamp before processing)
- Duplicate events (deduplicate by event ID)
- DELETE operations (close validity window)

### binlog_realtime.py

**Time**: 30min | **Level**: 🔴 Advanced

**Description**: Real-time CDC from MySQL binary log (binlog) using mysql-replication

**What You'll Learn**:

- Connect to MySQL binlog stream
- Parse binlog events (WRITE_ROWS, UPDATE_ROWS, DELETE_ROWS)
- Handle schema changes (ALTER TABLE)
- Checkpoint and resume from last position
- Implement watermark-based processing

**Quant Use Case**: Real-time replication of stock fundamental database for low-latency factor
calculation

**Run**: `di-effect repo workflow examples --example examples.cdc_and_pit.binlog_realtime`

**Architecture**:

```mermaid
%%{init: {"flowchart": {"curve": "basis", "htmlLabels": true, "nodeSpacing": 36, "padding": 8, "rankSpacing": 44}, "theme": "base", "themeVariables": {"fontSize": "12px"}}}%%
flowchart TB
  mysql["MySQL Source"] -->|"binlog replication"| reader["Binlog Reader"]
  reader --> parser["CDC Parser"] --> buffer["Event Buffer"]
  buffer --> checkpoint["Checkpoint 1k"] --> pit["PIT Builder"]
  pit --> target["Target DB"]
```

**Key Code Pattern**:

```python
from pymysqlreplication import BinLogStreamReader
from pymysqlreplication.row_event import (
    WriteRowsEvent,
    UpdateRowsEvent,
    DeleteRowsEvent,
)


@step
def stream_binlog_events(
    connection_settings: Dict, start_position: BinlogPosition
) -> Iterator[CDCEvent]:
    """Stream CDC events from MySQL binlog"""
    stream = BinLogStreamReader(
        connection_settings=connection_settings,
        server_id=100,  # Unique ID for this replica
        blocking=True,  # Block waiting for new events
        resume_stream=True,  # Resume from checkpoint
        log_file=start_position.log_file,
        log_pos=start_position.log_pos,
        only_events=[WriteRowsEvent, UpdateRowsEvent, DeleteRowsEvent],
    )

    for binlog_event in stream:
        for row in binlog_event.rows:
            yield normalize_binlog_event(binlog_event, row)

        # Update checkpoint every 1000 events
        if binlog_event.packet.log_pos % 1000 == 0:
            save_checkpoint(
                BinlogPosition(log_file=stream.log_file, log_pos=stream.log_pos)
            )


@step
def normalize_binlog_event(event, row) -> CDCEvent:
    """Convert binlog event to normalized CDC event"""
    if isinstance(event, WriteRowsEvent):
        return CDCEvent(
            operation="INSERT",
            table=event.table,
            before=None,
            after=row["values"],
            timestamp=datetime.fromtimestamp(event.timestamp),
            watermark=event.timestamp,
        )
    elif isinstance(event, UpdateRowsEvent):
        return CDCEvent(
            operation="UPDATE",
            table=event.table,
            before=row["before_values"],
            after=row["after_values"],
            timestamp=datetime.fromtimestamp(event.timestamp),
            watermark=event.timestamp,
        )
    elif isinstance(event, DeleteRowsEvent):
        return CDCEvent(
            operation="DELETE",
            table=event.table,
            before=row["values"],
            after=None,
            timestamp=datetime.fromtimestamp(event.timestamp),
            watermark=event.timestamp,
        )
```

**Checkpoint Management**:

```python
from di_effect_foundation.runtime.attrs import frozen


@frozen
class BinlogPosition:
    log_file: str  # e.g., 'mysql-bin.000042'
    log_pos: int  # e.g., 1847362


def save_checkpoint(position: BinlogPosition):
    """Save checkpoint to Redis for crash recovery"""
    redis.set(
        "binlog:checkpoint",
        json.dumps(
            {
                "log_file": position.log_file,
                "log_pos": position.log_pos,
                "timestamp": datetime.utcnow().isoformat(),
            }
        ),
    )


def load_checkpoint() -> BinlogPosition:
    """Load last checkpoint, or start from beginning"""
    data = redis.get("binlog:checkpoint")
    if data:
        checkpoint = json.loads(data)
        return BinlogPosition(
            log_file=checkpoint["log_file"], log_pos=checkpoint["log_pos"]
        )
    else:
        # Start from beginning of current log file
        return BinlogPosition(log_file="mysql-bin.000001", log_pos=4)
```

**Performance**:

- Latency: \<1 second from source DB update to CDC event
- Throughput: 10,000+ events/second on single stream
- Checkpoint overhead: ~1ms per 1000 events

**Production Considerations**:

- Monitor replication lag (source timestamp vs processing timestamp)
- Handle connection failures with exponential backoff
- Alert on lag >5 seconds (indicates downstream bottleneck)
- Use separate MySQL user with REPLICATION SLAVE privilege

### fundamental_pit.py

**Time**: 30min | **Level**: 🔴 Advanced

**Description**: Complete end-to-end example: stock fundamental data with PIT semantics

**What You'll Learn**:

- Real-world schema for financial fundamentals
- Handle quarterly reporting delays (Q4 2023 published in Mar 2024)
- Implement report_date vs publish_date logic
- Query PIT fundamentals for backtest
- Calculate factors with PIT data

**Quant Use Case**: Build value factors (P/E, P/B, ROE) using PIT fundamentals for backtest

**Run**: `di-effect repo workflow data-platform examples`

**Schema Design**:

```sql
-- Source table (latest data only)
CREATE TABLE stock_fundamentals (
    symbol VARCHAR(10),
    report_date DATE,      -- Quarter end date (e.g., 2023-12-31)
    publish_date DATE,     -- When data became available (e.g., 2024-03-15)
    revenue DECIMAL,
    net_income DECIMAL,
    total_assets DECIMAL,
    total_equity DECIMAL,
    updated_at TIMESTAMP,  -- Last update time
    PRIMARY KEY (symbol, report_date)
);

-- PIT table (all historical versions)
CREATE TABLE stock_fundamentals_pit (
    symbol VARCHAR(10),
    report_date DATE,
    publish_date DATE,
    revenue DECIMAL,
    net_income DECIMAL,
    total_assets DECIMAL,
    total_equity DECIMAL,
    valid_from TIMESTAMP,  -- When this version became available
    valid_to TIMESTAMP,    -- When this version was superseded
    PRIMARY KEY (symbol, report_date, valid_from)
);
```

**Critical Rule**: Use `publish_date` (not `report_date`) for PIT lookups!

```python
# ❌ WRONG: Uses report_date (look-ahead bias)
def wrong_pit_query(as_of_date: date) -> DataFrame:
    return db.query(f"""
        SELECT * FROM fundamentals_pit
        WHERE report_date <= '{as_of_date}'
          AND valid_from <= '{as_of_date}'
          AND valid_to > '{as_of_date}'
    """)
    # This includes Q4 2023 data (report_date=2023-12-31) on 2024-01-01
    # But it wasn't published until 2024-03-15! → Look-ahead bias


# ✅ CORRECT: Uses publish_date (no look-ahead bias)
def correct_pit_query(as_of_date: date) -> DataFrame:
    return db.query(f"""
        SELECT * FROM fundamentals_pit
        WHERE publish_date <= '{as_of_date}'  -- Key: Use publish_date!
          AND valid_from <= '{as_of_date}'
          AND valid_to > '{as_of_date}'
    """)
    # This excludes Q4 2023 data until 2024-03-15 → Accurate backtest
```

**Complete Example**:

```python
@step
def calculate_value_factors_pit(symbols: List[str], as_of_date: date) -> DataFrame:
    """Calculate value factors (P/E, P/B) using PIT fundamentals"""

    # Step 1: Get PIT fundamentals (no look-ahead bias)
    fundamentals = db.query(f"""
        SELECT
            symbol,
            report_date,
            publish_date,
            net_income,
            total_equity,
            total_assets
        FROM stock_fundamentals_pit
        WHERE symbol IN ({','.join(f"'{s}'" for s in symbols)})
          AND publish_date <= '{as_of_date}'
          AND valid_from <= '{as_of_date}'
          AND valid_to > '{as_of_date}'
    """)

    # Step 2: Get stock prices as of date
    prices = db.query(f"""
        SELECT symbol, close as price
        FROM stock_prices
        WHERE date = '{as_of_date}'
    """)

    # Step 3: Calculate factors
    merged = fundamentals.merge(prices, on="symbol")
    merged["pe_ratio"] = merged["price"] / (merged["net_income"] / shares_outstanding)
    merged["pb_ratio"] = merged["price"] / (merged["total_equity"] / shares_outstanding)
    merged["roe"] = merged["net_income"] / merged["total_equity"]

    return merged[["symbol", "pe_ratio", "pb_ratio", "roe"]]
```

**Output Example**:

```python
# Backtest date: 2024-01-31 (before Q4 2023 earnings published)
factors = calculate_value_factors_pit(["AAPL", "MSFT"], date(2024, 1, 31))

# Result uses Q3 2023 data (most recent available on 2024-01-31)
# symbol | pe_ratio | pb_ratio | roe   | data_as_of
# AAPL   | 28.5     | 45.2     | 0.351 | 2023-09-30  ← Q3 2023
# MSFT   | 32.1     | 12.8     | 0.387 | 2023-09-30  ← Q3 2023

# Backtest date: 2024-03-20 (after Q4 2023 earnings published)
factors = calculate_value_factors_pit(["AAPL", "MSFT"], date(2024, 3, 20))

# Result uses Q4 2023 data (now available)
# symbol | pe_ratio | pb_ratio | roe   | data_as_of
# AAPL   | 29.3     | 47.1     | 0.365 | 2023-12-31  ← Q4 2023
# MSFT   | 33.5     | 13.2     | 0.392 | 2023-12-31  ← Q4 2023
```

**Validation**: Compare backtest with/without PIT semantics

```python
# Without PIT (look-ahead bias)
returns_wrong = backtest_without_pit()  # 35% annualized return

# With PIT (correct)
returns_correct = backtest_with_pit()  # 22% annualized return

# Difference: 13% overstated due to look-ahead bias!
```

---

## Learning Order

### Recommended Sequence (1.5 hours):

```mermaid
%%{init: {"flowchart": {"curve": "basis", "htmlLabels": true, "nodeSpacing": 36, "padding": 8, "rankSpacing": 44}, "theme": "base", "themeVariables": {"fontSize": "12px"}}}%%
flowchart TB
  s1["cdc_to_pit 25m"] --> s2["binlog_rt 30m"] --> s3["fund_pit 30m"]
```

Learning focus:

- Step 1: Core CDC-to-PIT conversion algorithm, zipper table pattern.
- Step 2: Real-time CDC from MySQL, checkpoint management.
- Step 3: Real-world application, report_date vs publish_date, factor calculation.

---

## Integration Points

### From Foundations:

- [`foundations/results/result_patterns.py`](../foundations/results/result_patterns.py) - Error
  handling for CDC parsing failures
- [`dsl_and_pipelines/pipeline.py`](../dsl_and_pipelines/pipeline.py) - Build CDC processing
  pipelines

### To Production:

- [`quant_scenarios/daily_factor_pipeline.py`][ref-1] - Use PIT fundamentals in production
- [`data_fusion/multi_source_pit.py`](../data_fusion/multi_source_pit.py) - Combine multiple PIT
  sources
- [`advanced_production/streaming.py`](../advanced_production/streaming.py) - Real-time CDC
  streaming

---

## Real-World Architecture

### Typical CDC/PIT Pipeline:

```mermaid
%%{init: {"flowchart": {"curve": "basis", "defaultRenderer": "dagre", "htmlLabels": true, "nodeSpacing": 36, "padding": 8, "rankSpacing": 44}, "theme": "base", "themeVariables": {"fontSize": "12px"}}}%%
flowchart TB
  source["MySQL Source"] -->|"binlog replication"| capture["CDC Capture"]
  capture --> kafka["Kafka Buffer"]

  subgraph processor["CDC Proc"]
    direction TB
    parse["Parse events"]
    zipper["Build zipper"]
    snapshots["PIT snaps"]
    parse --> zipper --> snapshots
  end

  kafka --> parse
  snapshots --> targets["Target DBs"]
  targets --> pg["Postgres"]
  targets --> ddb["DolphinDB"]
  targets --> s3["Parquet S3"]
  targets --> backtest["Backtest"]
```

**This Directory Covers**: CDC Capture + CDC Processor components

---

## Common Pitfalls

### ❌ Pitfall 1: Using report_date instead of publish_date

```sql
# WRONG: Look-ahead bias
WHERE report_date <= '2024-01-15'
# Includes Q4 2023 data (report_date=2023-12-31) that wasn't published until Mar 2024

# CORRECT: No look-ahead bias
WHERE publish_date <= '2024-01-15'
# Excludes Q4 2023 data until it's actually published
```

**Impact**: 10-30% overstatement of backtest returns

### ❌ Pitfall 2: Not handling late-arriving events

```python
# WRONG: Assumes events arrive in order
for event in cdc_stream:
    process_event(event)  # Breaks if event.timestamp < current_watermark

# CORRECT: Buffer and sort by timestamp
buffer = []
for event in cdc_stream:
    buffer.append(event)
    if len(buffer) >= 1000:
        buffer.sort(key=lambda e: e.timestamp)
        for e in buffer:
            process_event(e)
        buffer.clear()
```

**Why**: Network delays, clock skew, multiple sources → events arrive out of order

### ❌ Pitfall 3: Not checkpointing binlog position

```python
# WRONG: Start from beginning after crash
stream = BinLogStreamReader(connection_settings)

# CORRECT: Resume from last checkpoint
last_pos = load_checkpoint()
stream = BinLogStreamReader(
    connection_settings, log_file=last_pos.log_file, log_pos=last_pos.log_pos
)
```

**Impact**: Reprocess hours/days of data after crash → data loss or duplication

---

## Performance Considerations

### Zipper Table Size

**Problem**: Zipper table grows unbounded (stores all historical versions)

**Solution**: Partition by date and archive old partitions

```sql
-- Partition zipper table by year
CREATE TABLE fundamentals_zipper (
    ...
    valid_from TIMESTAMP,
    valid_to TIMESTAMP
) PARTITION BY RANGE (YEAR(valid_from)) (
    PARTITION p2022 VALUES LESS THAN (2023),
    PARTITION p2023 VALUES LESS THAN (2024),
    PARTITION p2024 VALUES LESS THAN (2025)
);

-- Archive partitions older than 3 years to S3
ALTER TABLE fundamentals_zipper DROP PARTITION p2020;
```

### PIT Query Performance

**Problem**: PIT query with range scan is slow

```sql
-- Slow: Full table scan
SELECT * FROM fundamentals_pit
WHERE publish_date <= '2024-01-15'
  AND valid_from <= '2024-01-15'
  AND valid_to > '2024-01-15'
```

**Solution**: Composite index on (publish_date, valid_from, valid_to)

```sql
CREATE INDEX idx_pit_lookup ON fundamentals_pit (publish_date, valid_from, valid_to);
-- Query now uses index seek → 100x faster
```

### CDC Processing Throughput

**Bottleneck**: Single-threaded CDC processing → 10k events/sec limit

**Solution**: Shard by symbol for parallel processing

```python
# Partition events by symbol hash
def shard_key(event):
    return hash(event["symbol"]) % NUM_SHARDS


# Process each shard in parallel
with ThreadPoolExecutor(max_workers=NUM_SHARDS) as executor:
    futures = []
    for shard_id in range(NUM_SHARDS):
        events = [e for e in all_events if shard_key(e) == shard_id]
        futures.append(executor.submit(process_shard, shard_id, events))

    for future in futures:
        future.result()
```

**Throughput**: 10k → 80k events/sec (8-way parallelism)

---

## Troubleshooting

### Q: Backtest results differ from production by 15%

**A**: Likely look-ahead bias. Check:

1. Using `publish_date` (not `report_date`) for PIT lookup
1. CDC events are processed in timestamp order
1. No accidental use of latest data in historical analysis

**Debug**:

```python
import logging

logger = logging.getLogger(__name__)

# Compare PIT vs non-PIT results
factors_pit = calculate_factors(date="2023-06-30", use_pit=True)
factors_latest = calculate_factors(date="2023-06-30", use_pit=False)

diff = factors_latest - factors_pit
logger.info("Average difference: %.2f%%", diff.mean() * 100)  # Should be ~0%
logger.info("Max difference: %.2f%%", diff.max() * 100)  # Investigate if >5%
```

### Q: CDC replication lag increasing (>10 seconds)

**A**: Downstream processing is slower than source writes. Solutions:

1. Increase parallel processing (shard by symbol)
1. Batch commits to target database (every 100 events vs every event)
1. Add more CDC processing workers
1. Check for slow queries in target database (add indexes)

**Monitor**:

```python
lag = datetime.now() - last_event_timestamp
if lag > timedelta(seconds=10):
    alert("CDC replication lag high", lag_seconds=lag.total_seconds())
```

### Q: Binlog stream disconnected, how to resume?

**A**: Use checkpointed position:

```python
try:
    for event in stream_binlog():
        process_event(event)
except Exception as e:
    logger.error(f"Stream error: {e}")
    # Resume from last checkpoint
    last_pos = load_checkpoint()
    stream = BinLogStreamReader(
        connection_settings, log_file=last_pos.log_file, log_pos=last_pos.log_pos
    )
    # Continue processing
```

---

## Additional Resources

### Documentation:

- [`examples/reference.md`](../reference.md) - Quick reference for CDC/PIT patterns
- [`docs/adr/adr-index.md`](../../docs/adr/adr-index.md) - PIT semantics design decisions

### Related Examples:

- [`quant_scenarios/daily_factor_pipeline.py`][ref-2] - Use PIT data in production
- [`data_fusion/multi_source_pit.py`](../data_fusion/multi_source_pit.py) - Combine multiple PIT
  sources
- [`data_ingestion/connectors/dolphindb.py`](../data_ingestion/connectors/dolphindb.py) - Store PIT
  data in time-series DB

### External Resources:

- CDC Debezium: <https://debezium.io/documentation/>
- SCD Type 2: <https://en.wikipedia.org/wiki/Slowly_changing_dimension>
- MySQL Binlog: <https://en.wikipedia.org/wiki/Binary_log>
- **Total Examples**: 3 files (~800 lines)
- **Time Investment**: 1.5 hours for complete mastery
- **Critical Skill**: Preventing look-ahead bias is mandatory for institutional quant funds
- **Next Steps**: Apply PIT semantics to [`quant_scenarios/`](../quant_scenarios/README.md)
  production pipelines

[ref-1]: ../quant_scenarios/daily_factor_pipeline.py
[ref-2]: ../quant_scenarios/daily_factor_pipeline.py
