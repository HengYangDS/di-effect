---
subject: di-effect:decision:dolphindb-storage-query-strategy
role: decision
state: canonical
decision_id: DR-0078
decision_status: accepted
date: 2026-12-26
relations:
  current_owner: ../../openspec/specs/data-platform/spec.md
  updates: DR-0060
  updated_by: [DR-0080, DR-0082]
---

# DR-0078: Service Window and Reproducibility Horizon Answered, With the DolphinDB Storage and Query Strategy by Data Category

## Context

DR-0060 leaves to the owner the length of the service window and of the reproducibility
horizon. On 2026-12-26 the owner answered that the service window depends on the data type
(high-frequency tick and snapshot data usually one year, 3-second and minute data five to ten
years, daily and lower-frequency data twenty years or more or kept in full) and that the
reproducibility horizon is permanent. After the session's volume analysis and a compression
probe on DolphinDB 3.00.6, the owner revised the window: tick trades and tick orders stay 10
years in DolphinDB, 3-second snapshots, minute bars and daily and lower-frequency data stay
permanently in DolphinDB, and the reproducibility horizon is permanent. The owner stated that
"10 years" is the history length in DolphinDB and not a deletion point beyond it, that
production requires HA and two replicas, and asked for the complete storage and query strategy
by data category, including DolphinDB best practices. The owner then questioned the first
draft's partition strategy: whether it was optimal, noting that DolphinDB's official
documentation advises on the size of each partition, asking why the daily table was not
partitioned by year, and whether wide daily and financial tables need day or month partitions
at all since columnar storage reads only the queried columns. The draft's daily tick and
snapshot partitions by trade date alone were 22 to 37 GB and 2 to 5 GB uncompressed, far above
the official 1 GB upper bound, and its wide daily and financial tables were partitioned by day
or month, far below the 100 MB lower bound. This record carries the corrected partition
strategy. The owner then stated that tables are split by product and exchange, asked whether
COMPO partitions and HASH are uneven, noted the 1, 5 and 30 minute tiers and asked that all
tiers share one partition scheme, asked whether HASH bucket counts should be powers of two
and for an empirical formula, and asked that wide daily and financial tables partition by
year.

The compression and query probe ran against DolphinDB 3.00.6 community edition in a Docker
container over loopback with 2 CPUs, on synthetic data: 1,000,000 tick rows over 20 symbols
and 6 columns, and 240,000 snapshot rows over 50 symbols and 30 columns, partitioned by trade
date. With default LZ4 compression a tick row took 17.08 bytes and a snapshot row 84.75; with
time delta, price chimp and volume delta compression the tick row took 8.87 bytes; with ZSTD
the snapshot row took 48.55 bytes. Parquet ZSTD took 9.86 bytes per tick row and 51.48 per
snapshot row. TSDB answered a one-symbol one-hour range query in 1.13 ms against 2.54 ms on
OLAP, and a group-by-symbol full scan in 0.44 ms against 4.16 ms.

## Decision

**The service window is the DolphinDB history length by data category, and the reproducibility
horizon is permanent.** Tick trades and tick orders stay 10 years in DolphinDB; 3-second
snapshots, minute bars and daily and lower-frequency data stay permanently in DolphinDB; the
reproducibility horizon is permanent for all data. The lake keeps every version permanently
and compliance deletion is the one exception (DR-0059). Tick older than 10 years lives in the
lake and is warmed back to DolphinDB on demand; the lake is never written back to DolphinDB
except by a warm-back (DR-0060). Still left to the owner: the initial valid-time horizon, the
compliance-deletion period and the default as-of basis; the owner deferred the paid-licence
billing on 2026-12-26.

**Storage by data category.**

- **Tick trades and tick orders.** Tables are split by product and exchange (stocks, options,
  futures; Shanghai and Shenzhen). TSDB engine, COMPO partition by VALUE on trade date and
  HASH on symbol; the bucket count comes from the table's own daily uncompressed volume by
  the formula below: HASH 25 per exchange stock table and 50 for a merged market table, as
  the official page gives; options and futures tables take their own count (the official page
  gives 20 for options snapshots and 10 for futures snapshots). Tables of one product and
  exchange share the partition scheme and database, so they are co-located for joins.
  sortColumns symbol and time, keepDuplicates ALL, compression time delta, price chimp,
  volume delta, seq delta, side lz4. History in DolphinDB: 10 years. Exported to the lake and
  kept permanently.
- **3-second snapshots.** Tables split by product and exchange like ticks. TSDB engine, COMPO
  partition by VALUE on trade date and HASH on symbol, HASH 8 for a merged 5,000-stock table
  at the estimated 2 to 5 GB a day so each partition holds 0.25 to 0.63 GB uncompressed, and
  HASH 4 per exchange table at half that volume; re-derive the bucket count from the measured
  daily uncompressed volume. sortColumns symbol and time, keepDuplicates ALL, compression
  time delta, price and amount chimp, volume columns delta (or ZSTD). History in DolphinDB:
  permanent. Exported to the lake and kept permanently.
- **Minute bars at the 1, 5 and 30 minute tiers.** All tiers share one partition scheme and
  one database, so the tables are co-located and compared directly: OLAP engine, VALUE
  partition by trade date, as the official best-practice page gives for minute K-line data.
  The scheme follows the largest tier: 1-minute bars are about 72 MB uncompressed a day for
  5,000 stocks, near the 100 MB guide; 5-minute bars about 14 MB and 30-minute bars about
  2.4 MB a day, below the guide, but the shared scheme keeps 240 partitions a year and the
  metadata small. Compression time delta, OHLC chimp, volume delta, amount chimp. History in
  DolphinDB: permanent. Exported to the lake and kept permanently.
- **Daily and lower-frequency bars.** OLAP engine, RANGE partition by trade date with yearly
  boundaries (a month sequence stepped by twelve, as the official best-practice page gives),
  about 70 to 100 MB uncompressed a year for 5,000 stocks. Compression time delta, OHLC
  chimp, volume delta, amount chimp. History in DolphinDB: permanent. Exported to the lake and
  kept permanently.
- **Wide daily and financial tables and long-period aggregates.** OLAP engine, RANGE partition
  by trade or report date with yearly boundaries, the same yearly scheme as daily bars, not
  by day or month. Columnar storage reads only the queried columns inside each partition, so
  day or month partitions of a few megabytes would cut no column reads and would add
  metadata and small-file cost; a yearly financial partition of tens of megabytes is
  accepted because the table has only a few dozen partitions over its life. The 1 GB upper
  bound may be exceeded for a table of hundreds of columns because a query reads only its
  columns. Time delta and chimp or ZSTD on numeric columns. History in DolphinDB: permanent.
  Exported to the lake.
- **Reference data, entity mapping and upstream database mirrors.** PKEY engine with a primary
  key; records with the same primary key keep the latest one; partial column update since
  3.00.5. Exported to the lake as needed.
- **Latest values and state.** IOT engine; the current state only, with history in TSDB or the
  lake.
- **Narrow factor tables.** TSDB engine, COMPO partition by year (RANGE on trade date with
  yearly boundaries) and by factor name, as the official best-practice page gives for daily
  factors; sortColumns symbol and time with sortKeyMappingFunction [hashBucket{, 500}] on
  symbol, keepDuplicates ALL, time delta and chimp on values. History in DolphinDB: permanent.
  Exported to the lake.
- **Intraday stream tables.** HA stream tables in a Raft group, with a key column for a keyed
  HA stream table; HA stream table writes may repeat and rely on key-column deduplication.
- **The lake (DuckLake).** Exported older history, raw ODS landing, cross-source comparison and
  revision, and research-derived data; Parquet with ZSTD; one writer per table; snapshot
  expiry off (the reproducibility horizon is permanent); read by DuckDB, Polars and agents.
- **The archive lake.** Frozen, read-only Parquet with a manifest and the reconciliation that
  reports a disagreeing partition without changing it.

**Query strategy.**

- **In-window time-series queries and backtests.** DolphinDB SQL; for TSDB put the partition
  column and the sort key columns in the WHERE clause so that partition pruning and the sort
  key filter apply, and on a COMPO date-and-symbol partition also filter on symbol so that the
  hash bucket prunes; check the plan with HINT_EXPLAIN; for PKEY use the indexed columns.
- **Tick older than 10 years.** Read from the lake with DuckDB or Polars, or warm back the
  needed day to DolphinDB first; the Arrow path was measured in DR-0072 and DR-0073.
- **Snapshots, minute bars and daily and lower-frequency data.** DolphinDB SQL (permanent in
  the window); the lake copy serves agents, cross-source comparison and revision.
- **Long-period aggregates and wide daily or financial tables.** OLAP SQL; select only the
  needed columns, which columnar storage reads without the others.
- **Reference data and latest values.** PKEY point lookups; IOT latest-value reads.
- **Factors.** TSDB narrow factor tables; OLAP for wide factor matrices.
- **The lake.** DuckDB, Polars and agents read Parquet; snapshot ids are read pins; the read
  modes final, provisional, as_of(k), pinned(snapshot) and audit follow DR-0059; a pinned read
  past the reproducibility horizon fails closed, which with a permanent horizon happens only
  after compliance deletion.
- **Access.** In DolphinDB the table is the smallest grant unit, a sensitive column is masked
  for users without a column-scoped TABLE_SENSITIVE_VIEW, and a row restriction needs an
  administrator-written function view granted VIEW_EXEC (DR-0075); the lake catalog boundary is
  DR-0074; O3 is answered no first-slice requirement (DR-0076).
- **Export.** After a trading-day partition closes, the lake-side exporter pulls the partition
  by Arrow in one DuckLake transaction with manifest rows, a high-water mark and a fingerprint
  (DR-0060); no dual write.

**DolphinDB best practices.**

- **Partition size and shape.** Each partition holds 100 MB to 1 GB of uncompressed data; a
  smaller partition multiplies partitions and their metadata in the controller's memory and
  small-file reads, and a larger one strains a worker's memory (about S/8W of a data node's
  free memory) and per-partition parallelism. The size counts the whole row, not the columns a
  query reads; a wide table of hundreds of columns may exceed the upper bound because columnar
  storage reads only the queried columns. Tick and snapshot therefore partition by trade date
  and a symbol hash: 6 to 10 billion tick events a day are about 22 to 37 GB uncompressed, so
  HASH 50 gives 0.44 to 0.74 GB a partition, and 2 to 5 GB of snapshots a day give 0.25 to
  0.63 GB with HASH 8. Minute bars (about 72 MB a day) and daily bars (about 70 to 100 MB a
  year) follow the official daily and yearly RANGE partitions. The partition count follows the
  size: tick 240 days by 50 buckets is 12,000 partitions a year and 120,000 over the 10-year
  window, held there by setRetentionPolicy; the first COMPO level is the trade date, so
  retentionDimension 0 applies to the tick table.
- **Partition count formula.** Size a table on its own daily uncompressed volume D, the rows
  of a time bucket times the uncompressed bytes per row. Choose the time granularity T (day,
  month, year) so that D(T) falls in 100 MB to 1 GB and use VALUE or RANGE on the time
  column alone. If D(day) exceeds 1 GB, use COMPO [VALUE tradeDate, HASH(SYMBOL, N)] with
  N = ceil(D(day) / 1 GB), then check D(day) / N stays at or above 100 MB. If D(day) is
  below 100 MB, widen T to month or year; a table that stays below 100 MB at yearly
  granularity keeps the yearly partition because it has only a few dozen partitions. Worked
  cases at the stated assumptions: tick 22 to 37 GB a day gives N = 25 per exchange or 50
  merged; snapshots 2 to 5 GB a day give N = 4 per exchange or 8 merged; 1-minute, 5-minute
  and 30-minute bars share the daily partition at 72, 14 and 2.4 MB a day; daily bars, wide
  daily tables and financial tables take the yearly partition. N need not be a power of two;
  the official examples use 25, 50, 20 and 10. Round N to a convenient integer.
- **HASH skew.** A HASH partition balances distinct symbol values, not event volume; active
  symbols carry far more events, and the official page warns that hash partitioning does not
  guarantee equal partition sizes when values are skewed. Check bucket volumes after loading;
  if a bucket passes the 1 GB bound, replace the symbol hash with a RANGE partition cut by
  cumulative volume (cutPoints), or give the busiest symbols their own LIST or RANGE
  partition. The official best-practice page accepts HASH 25 and 50 for tick and snapshot
  tables.
- **HASH column.** DolphinDB hash-partitions integer, LONG, time, SYMBOL and STRING columns,
  so a sequence number or an intraday time could be the second COMPO level. Quantitative
  research reads the panel by date range across all symbols or a large universe, not one
  symbol at a time, so the hash column is chosen for balanced buckets and co-location, not
  for single-symbol pruning. The symbol column keeps the same symbol's rows of the tick,
  order and snapshot tables in one bucket, so joins on symbol and time are co-located, and it
  matches the official best-practice page; a filter on a small universe still prunes. A hash
  on the sequence number (LONG) gives more even buckets than symbol under the active-stock
  skew; a hash on sequence number or intraday time does not prune time ranges or symbol
  filters, suits replay-ordered or full-market-only access, and breaks co-location by symbol
  across tables. When symbol volume is skewed, a RANGE partition cut by cumulative volume
  (cutPoints) balances the buckets while keeping co-location and symbol pruning.
- **One scheme per table family.** Tables that are joined or compared (the 1, 5 and 30 minute
  bars; the tick, order and snapshot tables of one exchange and product) share one partition
  scheme and one database so that they are co-located; the scheme follows the largest table
  of the family.
- **Sort columns.** At most four, the last being the time column; keep sort-key combinations
  per partition at or below 1,000. A symbol-hashed tick or snapshot partition holds about 100
  to 625 symbols, under the limit, so it needs no sortKeyMappingFunction; a date-partitioned
  table that holds all 5,000 symbols in one partition (daily factors) uses
  sortKeyMappingFunction [hashBucket{, 500}] on symbol. Check the distribution with
  getTSDBSortKeyEntry.
- **Engine per data type.** TSDB for tick, snapshot and factor data: sort columns give
  sort-key filtering and deduplication and the probe's range query and group-by scan were
  faster than OLAP's. OLAP for minute and daily K-line data, wide daily and financial tables
  and long-period aggregates, as the official best-practice page gives: columnar storage reads
  only the queried columns and a date-only partition holds all symbols without a sort-key
  limit.
- **Compression.** compressMethods per column: delta for time and integer sequence columns;
  chimp for DOUBLE columns with at most three decimals (prices, amounts); lz4 as the default;
  zstd for a higher ratio at about half the speed; SYMBOL for repeated strings (dictionary
  encoding, fewer than 2^21 unique values per partition).
- **Duplicates and level files.** keepDuplicates ALL is the default and suits append-only
  tick data; use LAST or FIRST where an idempotent re-append may repeat a sort key; TSDB
  compacts level files automatically, and triggerTSDBCompaction reduces a high level-file
  count.
- **Tiered storage.** setRetentionPolicy with hoursToColdVolume moves older data of the window
  to cold volumes (coldVolumes, local HDD paths or S3) in DolphinDB's own format, read-only
  after migration; the background check runs hourly and each database once a day, migrating
  the band [now − hoursToColdVolume − 10 days, now − hoursToColdVolume) and deleting the
  band [now − retentionHours − 10 days, now − retentionHours); older data is not deleted
  automatically and needs dropPartition. retentionHours sets the window length and must
  exceed hoursToColdVolume by more than seven days and be divisible by the partition
  granularity. For permanent data set retentionHours large; for the 10-year tick window it
  is 87,600 hours. The cloud cold volume is documented only for S3 through the AWS plugin
  (s3AccessKeyId, s3SecretAccessKey, s3Region and s3Endpoint for an S3-compatible endpoint,
  with preloadModules=plugins::awss3); Alibaba Cloud OSS offers an S3-compatible endpoint,
  but DolphinDB's documentation does not list OSS and it was not measured.
- **Production HA and two replicas.** controller.cfg sets dfsHAMode=Raft,
  dfsReplicationFactor=2 and dfsReplicaReliabilityLevel=1 with at least three controllers and
  data nodes on at least two machines; dfsRecoveryWaitTime re-replicates after a node failure;
  streamingHAMode=raft and streamingRaftGroups with at least three data nodes per group serve
  HA stream tables; haStreamTable with a key column makes a keyed HA stream table; subscribe
  with reconnect=true; persistenceDir and streamingHALogDir hold the stream persistence.
- **Capacity.** Two replicas double the single-copy figures. Single copy: tick 10 years about
  12 to 21 TB (6 to 10 billion rows a day, 240 days a year, 8.7 bytes a row), two replicas
  about 24 to 42 TB; snapshot 0.28 TB a year, two replicas 0.56 TB a year; minute bars about 2
  to 3 GB a year; daily and lower negligible. The redo log under log/TSDBRedo is temporary
  disk outside the table size. The estimates rest on synthetic data and the stated
  assumptions.

## Alternatives Rejected

- **OLAP for ticks and snapshots.** Compression is nearly equal (8.70 against 8.87 bytes per
  tick row), but OLAP has no sort columns and no sort-key deduplication; the probe's TSDB
  range query and group-by scan were faster.
- **Tick and snapshot partitioned by trade date alone.** A day is 22 to 37 GB of ticks or 2 to
  5 GB of snapshots uncompressed, far above the 1 GB upper bound: worker memory and
  per-partition parallelism suffer. The COMPO date-and-symbol-hash partition brings each
  partition into the 100 MB to 1 GB range.
- **Wide daily and financial tables partitioned by day or month.** A day is a few megabytes,
  below the 100 MB lower bound; columnar storage reads only the queried columns in any case,
  so finer partitions add metadata and small-file cost without cutting reads.
- **HASH bucket counts as powers of two.** DolphinDB does not require it; the official
  examples use 25, 50, 20 and 10.
- **A separate partition granularity per minute tier.** 1-minute daily, 5-minute monthly and
  30-minute yearly would put the tiers in different databases and break co-location; the
  tiers share the daily scheme.
- **TSDB for minute and daily bars.** The official best-practice page uses OLAP for K-line
  data; columnar scan fits range queries, and a date-only partition would hold all 5,000
  symbols and need a sort-key mapping.
- **Default LZ4 only.** Tick took 17.08 bytes per row against 8.87 tuned; snapshot 84.75
  against 48.55 with ZSTD.
- **Deleting tick after 10 years.** It contradicts the permanent reproducibility horizon; the
  10 years is the DolphinDB history length and the lake keeps all.
- **A single replica.** Production requires HA and two replicas.
- **Keeping all tick in DolphinDB forever.** Tick stays 10 years in DolphinDB; older history is
  served from the lake or warmed back.

## Consequences and Boundary

DR-0060 is updated in part: `relations.updated_by` lists DR-0061, DR-0065, DR-0067, DR-0068,
DR-0069, DR-0070, DR-0071, DR-0072, DR-0073, DR-0074, DR-0075, DR-0076 and DR-0078; its
"Left to the owner" sentence marks the service window and the reproducibility horizon as
answered by this record and leaves the initial valid-time horizon, the compliance-deletion
period and the default as-of basis with the owner; and the passage DR-0078 adds under Evidence
and Revisit carries "(Added to by DR-0078.)" with its link. The rest of DR-0060 stays in
force. The quant-platform-blueprint's "Target: Retention" table is a target design and does
not carry this policy; the accepted policy is this record. No requirement, package or
behaviour changes.

Still unmeasured: HA stream write rate; licence billing for a paid edition (deferred by the
owner); the DolphinDB server on a second host; and a physical second host or wide-area
network.

## Evidence and Revisit

The owner answered on 2026-12-26 (05:05 CST): "按照量化金融场景来看，服务窗口取决于数据类型，高频逐笔快照等，通常 1 年，3秒、分钟频看 5～10年，日频及更低频率，则一般 20 年以上或保留所有。可复现长度应该是永久". The owner revised on 2026-12-26 (05:18 CST): "如果逐笔成交、委托放 10 年，快照、分钟线、日频等放永久呢"; clarified (05:23 CST): "放 10 年是指在 DolphinDB 里面的历史长度，不是指超出的删除"; stated (05:43 CST): "DolphinDB 在生产上要求 HA 和双副本"; and asked (05:42 CST) for the storage and query strategy by data category including DolphinDB best practices. The owner questioned the partition strategy on 2026-12-26: "分区策略是最优么？" (06:22 CST), "DolphinDB 官方文档上对每个分区大小好像有建议" (06:23 CST), "日频表分区为何不是按年" (06:28 CST), "宽的日频/财务表真的需要按日/月么？" (06:28 CST) and "毕竟是列存，按需取用指标" (06:28 CST). The owner asked about tiered storage on 2026-12-26 (06:53 CST): "DolphinDB 的存储冷热是怎么个机制？详细讲讲"; stated (06:55 CST): "按照品种和交易所，会存到不同的表"; asked (06:56 CST): "组合分区和 HASH 会不会不均匀"; noted (06:57 CST): "另外，分钟频有 1, 5, 30 几个档位"; asked (06:57 CST): "另外，HASH 组数最好是 2 的幂次？"; asked (06:59 CST): "需要给个经验公式吧" and "宽的日频、财务表也按年分区吧"; and stated (07:01 CST): "不同分钟频，要采用同一分区策略". The owner asked on 2026-12-26 (07:23 CST): "冷存放 OSS 支持么？其次，HASH 只能是股票代码么，sequence number 不行么，或者日内时间戳？为什么组合分区只考虑股票代码"; and noted (07:39 CST): "量化策略一般不按票查吧". The Change `dolphindb-storage-query-strategy` records the answer. The probe ran on 2026-12-26 against DolphinDB 3.00.6 (LINUX_ABI ARM64, build 2026.07.07) in a Docker container over loopback; the script and raw results are in the ignored local evidence directory `build/evidence/dolphindb-compression/`: `compress_probe.py` and `compress_results.json`. Documentation read: the DolphinDB TSDB storage engine and "TSDB Explained" pages (sort columns, sortKeyMappingFunction, keepDuplicates, level-file compaction), the compressMethods pages for OLAP and TSDB, the setRetentionPolicy and tiered storage pages, the HA cluster deployment page (dfsHAMode, dfsReplicationFactor, dfsReplicaReliabilityLevel), the streaming HA page (streamingHAMode, streamingRaftGroups, haStreamTable), the distributed query optimization page (partition pruning, HINT_EXPLAIN), the 3.00.6 data partition page (100 MB to 1 GB uncompressed per partition, S/8W worker memory, the wide-table exception, partition count and controller memory, co-location) and the financial-data partition best-practice page (tick and snapshot COMPO by trade date with HASH 25 per exchange or 50 merged, OLAP K-line data with daily and yearly RANGE partitions, daily factors RANGE by year and VALUE by factor name with hashBucket 500), and the 3.00.6 tiered storage page (volumes, coldVolumes, expiry; coldVolumes local or S3; hourly check with each database checked once a day; the 10-day migration and deletion bands; read-only after migration), the AWS plugin page (account endpoint, isHttp), the function configuration page (s3AccessKeyId, s3SecretAccessKey, s3Region, s3Endpoint, preloadModules=plugins::awss3), and Alibaba Cloud OSS's AWS SDK access page (S3-compatible endpoint s3.oss-{region}.aliyuncs.com, RAM AccessKey, path-style addressing and chunked-encoding settings).

Revisit when the owner answers the remaining items; when the paid licence is in use and the
HA stream write rate is measured; when a DolphinDB 3.x release changes stream tables, storage
engines or compression; when real data volume differs from the estimates; or when another
DR-0060 gate reports.

On 2026-12-26 the owner asked to dig deeper into DolphinDB's unproven items and mechanisms. A second probe on DolphinDB 3.00.6 community edition in a single-machine cluster container confirmed the tiered-storage mechanism on 35 migrated partitions and added the coldVolumes local path form and the missing warm-back; the record also carries the HA stream table mechanism with DolphinDB's own benchmark and the OSS cold-volume status. (Added to by [DR-0080](dr-0080-dolphindb-ha-stream-and-unproven-items.md).)

On 2026-12-26 the owner answered the remaining items this record left open: the initial
valid-time horizon is permanent, the compliance-deletion period is deferred, the default
as-of basis is the platform's known_from, the second COMPO level keeps HASH(SYMBOL), and
the licence is covered by existing procurement for a trial or official licence. (Added to by
[DR-0082](dr-0082-dolphindb-owner-answers.md).)
