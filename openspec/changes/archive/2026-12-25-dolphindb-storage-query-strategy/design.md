# Design: DolphinDB Storage and Query Strategy by Data Category

## Context

DR-0060 leaves to the owner the length of the service window and of the reproducibility
horizon. On 2026-12-26 the owner answered, then revised the window after the session's volume
analysis and a compression probe on DolphinDB 3.00.6 community edition: tick trades and tick
orders stay 10 years in DolphinDB (the history length, not a deletion point); 3-second
snapshots, minute bars and daily and lower-frequency data stay permanently in DolphinDB; the
reproducibility horizon is permanent; production requires HA and two replicas. The owner asked
for the complete storage and query strategy by data category, including DolphinDB best
practices, then questioned the first draft's partition strategy against DolphinDB's
per-partition size advice and the columnar storage of wide daily and financial tables.
DR-0078 records the answer and the corrected strategy; this design carries the measured
figures, the partition sizing and the capacity estimates behind it. No requirement, package or
behaviour changes.

The probe ran against DolphinDB 3.00.6 (community edition, LINUX_ABI ARM64, build 2026.07.07)
in a Docker container over loopback with 2 CPUs, on synthetic data generated on 2026-12-26:
tick 1,000,000 rows over 20 symbols and 6 columns (symbol, time, price, volume, side, seq);
snapshot 240,000 rows over 50 symbols and 30 columns (symbol, time, last, open, high and low
price, volume, amount, five bid and five ask price and volume levels); partition VALUE by
trade date. TSDB tables used sortColumns symbol, time; OLAP tables had no sort columns.
On-disk bytes per row were measured from the database's own directory under
`storage/CHUNKS/<db>`, after a cache flush; the redo log under `log/TSDBRedo` is temporary
disk and was excluded. The script and raw results are in
`build/evidence/dolphindb-compression/`: `compress_probe.py` and `compress_results.json`.

## Goals / Non-Goals

**Goals.** Record the owner's service window and reproducibility horizon; set the storage and
query strategy for each data category with DolphinDB best practices; state the production HA
and two-replica requirement and the capacity it implies.

**Non-Goals.** The initial valid-time horizon, the compliance-deletion period and the default
as-of basis; paid-licence billing; HA stream write rate; a DolphinDB server on a second host;
a physical second host or wide-area network; any requirement or package change.

## Measured results

| Table    | Engine and compression                                        | Bytes per row         |
| -------- | ------------------------------------------------------------- | --------------------- |
| tick     | TSDB default (LZ4)                                            | 17.08                 |
| tick     | TSDB tuned (time delta, price chimp, volume delta, seq delta) | 8.87                  |
| tick     | TSDB ZSTD                                                     | 8.72                  |
| tick     | TSDB all columns ZSTD                                         | 8.63                  |
| tick     | OLAP default / tuned / ZSTD                                   | 16.90 / 8.70 / 8.51   |
| snapshot | TSDB default / tuned / ZSTD                                   | 84.75 / 69.94 / 48.55 |
| snapshot | OLAP default / tuned / ZSTD                                   | 81.04 / 69.47 / 47.85 |
| tick     | Parquet snappy / zstd (lake comparison)                       | 12.04 / 9.86          |
| snapshot | Parquet snappy / zstd (lake comparison)                       | 61.26 / 51.48         |

Query timings on the 1,000,000-row tick table, default compression, median of five runs after
a cache clear: TSDB one-symbol one-hour range aggregation 1.13 ms against OLAP 2.54 ms; TSDB
group-by-symbol full scan 0.44 ms against OLAP 4.16 ms. Data was hot in cache; the numbers
are indicative, not a cold-disk benchmark.

## Decisions

- **TSDB for ticks, snapshots and narrow factor tables; OLAP for minute and daily bars,
  long-period aggregates and wide daily or financial tables; PKEY for reference data, entity
  mapping and CDC mirrors; IOT for latest values and state.** Compression is nearly equal
  between TSDB and OLAP; the reason is access: TSDB sorts by sortColumns and deduplicates by
  the sort key, so range queries by symbol and time and idempotent re-writes fit, and the
  probe's TSDB range query and group-by scan were faster than OLAP's. The official
  financial-data partition best-practice page uses OLAP for K-line data; columnar storage
  reads only the queried columns and a date-only partition holds all symbols without a
  sort-key limit.
- **Partition size and shape.** DolphinDB's data partition page recommends 100 MB to 1 GB of
  uncompressed data per partition (below: many partitions and their metadata in the
  controller's memory; above: worker memory about S/8W and lost parallelism; wide tables may
  exceed the upper bound because a query reads only its columns). Tables are split by
  product and exchange; each table's bucket count comes from its own daily uncompressed
  volume D by the formula N = ceil(D / 1 GB), keeping D / N at or above 100 MB. Tick and
  snapshot use COMPO partition by trade date and HASH on symbol: 6 to 10 billion tick events
  a day are 22 to 37 GB uncompressed, so HASH 50 merged gives 0.44 to 0.74 GB a partition
  and HASH 25 per exchange table half that; 2 to 5 GB of snapshots a day give 0.25 to 0.63
  GB with HASH 8 merged or HASH 4 per exchange. The 1, 5 and 30 minute bars share one daily
  OLAP VALUE partition by trade date, following the largest tier (1-minute bars about 72 MB
  a day; 5-minute about 14 MB; 30-minute about 2.4 MB) so the tiers stay co-located. Daily
  bars use OLAP RANGE by year (about 70 to 100 MB a year), the official scheme. Wide daily
  and financial tables partition by year, not by day or month, because columnar storage
  reads only the queried columns and a day is a few megabytes. HASH balances distinct
  symbols, not event volume, so bucket volumes are checked after loading and a skewed bucket
  is handled by a RANGE partition cut by cumulative volume (cutPoints). HASH on symbol, not on
  sequence number or intraday time: quantitative research scans the panel by date range
  across the market or a large universe, so the hash column is chosen for balanced buckets
  and co-location, not single-symbol pruning; a symbol hash keeps the same symbol's rows of
  tick, order and snapshot tables in one bucket for co-located joins, while a sequence or
  time hash gives more even buckets but breaks co-location by symbol. N need not be a power
  of two (the official examples use 25, 50, 20 and 10). The first COMPO level is the trade
  date, so setRetentionPolicy retentionDimension 0 applies to the tick table; 240 days by 50
  buckets is 12,000 tick partitions a year and 120,000 over the 10-year window.
- **Turn compression on per column.** Time and integer sequence columns use delta; DOUBLE
  price and amount columns with at most three decimals use chimp; other columns use lz4 or
  zstd; SYMBOL uses dictionary encoding. Tuned compression halves tick bytes per row and ZSTD
  cuts snapshot bytes per row by about 43 percent against default LZ4.
- **Sort key mapping.** A symbol-hashed tick or snapshot partition holds about 100 to 625
  symbols, under the 1,000 sort-key combinations per partition, so it needs no mapping; a
  date-partitioned table that holds all 5,000 symbols in one partition (daily factors) uses
  sortKeyMappingFunction=[hashBucket{, 500}] on symbol. The last sort column is the time
  column.
- **Tiered storage inside the window.** setRetentionPolicy with hoursToColdVolume moves older
  data of the window to cold volumes in DolphinDB's own format, read-only after migration;
  retentionHours sets the window length and must exceed hoursToColdVolume by more than seven
  days. For permanent data retentionHours is set large; for the 10-year tick window it is
  87,600 hours.
- **Production HA and two replicas.** controller.cfg sets dfsHAMode=Raft,
  dfsReplicationFactor=2 and dfsReplicaReliabilityLevel=1 with at least three controllers;
  streamingHAMode=raft and streamingRaftGroups with at least three data nodes per group for
  HA stream tables; haStreamTable with a key column for a keyed HA stream table. Capacity
  doubles for the two replicas.
- **Capacity estimates.** Tick 10 years: 12 to 21 TB single copy (6 to 10 billion rows a day,
  240 days a year, 8.7 bytes a row), 24 to 42 TB with two replicas. Snapshot: 0.28 TB a year
  single copy, 0.56 TB a year with two replicas. Minute bars: about 2 to 3 GB a year. Daily
  and lower: negligible. The estimates rest on synthetic data and stated assumptions and are
  not measured on real market data.
- **The lake stays the permanent authority outside the window.** Tick older than 10 years is
  served from DuckLake by DuckDB or Polars or warmed back to DolphinDB; the lake keeps every
  version permanently; compliance deletion is the one exception (DR-0059).

## Risks / Trade-offs

- Synthetic data: real ticks have more columns (order id, channel, sequence), so per-row bytes
  are larger; real prices repeat more, which may compress better. The estimates are order of
  magnitude only.
- The probe was single-node, community edition, hot cache; no cold-volume read or HA replica
  was measured.
- The redo log is temporary disk outside the table size; its steady size was not measured.
- The quant-platform-blueprint's "Target: Retention" table is a target design and does not
  carry this policy; the accepted policy is DR-0078.

## Open questions

None for this record. The initial valid-time horizon, the compliance-deletion period and the
default as-of basis stay with the owner.
