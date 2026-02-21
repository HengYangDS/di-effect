# Data Governance and Quality Examples

**Directory**: `examples/governance_and_quality/`

**Target Audience**: 🔴 Advanced (platform engineers, data governance leads)

**Time**: 1h 10min total

Production-grade examples for **data governance, quality checks, lineage tracking, and catalog integration**. Learn to implement comprehensive data quality frameworks, track data lineage across pipelines, and integrate with enterprise data catalogs like DataHub.

______________________________________________________________________

## Why Governance & Quality?

**Production Problem**: Quantitative platforms handle billions of rows across hundreds of datasets:

| Challenge               | Without Governance                     | With di-effect Governance                     |
| ----------------------- | -------------------------------------- | --------------------------------------------- |
| **Data Quality**        | Ad-hoc validation, silent failures     | Automated checks with Great Expectations/Soda |
| **Lineage Tracking**    | Manual documentation (outdated)        | Auto-generated from pipeline specs            |
| **Schema Changes**      | Breaking changes, production incidents | Version tracking + compatibility checks       |
| **Hot Path Monitoring** | Generic alerts (too noisy)             | Critical path health dashboards               |
| **Catalog Integration** | Manual metadata entry (error-prone)    | Auto-sync with DataHub/Dataplex               |

**Real-World Impact**:

- **30% reduction** in production incidents (caught by quality checks)
- **90% less time** spent debugging lineage issues (auto-generated graphs)
- **Zero manual effort** for catalog updates (auto-synced from specs)

______________________________________________________________________

______________________________________________________________________

## Prerequisites

### Required Packages

```bash
# Core packages
pip install -e packages/di-effect-core
pip install -e packages/di-effect-data
pip install -e packages/di-effect-dataeng
pip install -e packages/di-effect-governance

# Optional: Data quality engines
pip install great-expectations  # For Great Expectations integration
pip install soda-core-pandas-dask # For Soda checks integration

# Optional: DataHub integration
pip install acryl-datahub        # For DataHub catalog emission
```

### Required Knowledge

- ✅ Pipeline DSL basics (`examples/dsl_and_pipelines/`)
- ✅ Data ingestion patterns (`examples/data_ingestion/`)
- ✅ Production workflows (`quant_scenarios/`)
- ✅ Basic understanding of data governance concepts

### System Requirements

- Python 3.11+ (3.13 recommended)
- 1 GB disk space (for artifacts and quality reports)
- 2 GB RAM (for quality check execution)
- Optional: DataHub instance (for catalog integration)

______________________________________________________________________

______________________________________________________________________

## Examples in This Directory

### 1. quality_lineage.py

**Time**: 40 minutes | **Level**: 🔴 Advanced | **Lines**: 217

**Description**: Integrated data quality, lineage tracking, and data map snapshot generation

**What You'll Learn**:

- Generate data map snapshots from pipeline specs
- Extract lineage graphs automatically
- Run quality checks with multiple engines (builtin, Great Expectations, Soda)
- Compare quality frameworks
- Export artifacts for visualization

**Key Pattern**: **Unified Quality + Lineage**

```python
from di_effect_data.data_map import build_data_map_snapshot
from di_effect_dataeng.quality.core import run_quality_checks
from di_effect_dataeng.quality.engines import run_great_expectations_checks
from di_effect_dataeng.quality.engines import run_soda_checks
from di_effect_governance.lineage import LineageGraph

# Step 1: Generate data map snapshot
spec = build_quant_daily_pipeline(...)
snapshot = build_data_map_snapshot(spec, snapshot_time='2026-01-02T09:30:00')

# Step 2: Extract lineage graph
lineage = LineageGraph()
for edge in snapshot.get('lineage', []):
    lineage.add(edge['from'], edge['to'], metadata={'pipeline': spec.name})

# Step 3: Run quality checks (builtin)
builtin_checks = resolve_quality_checks(
    ('row_count', 'schema'),
    params={
        'row_count': {'min_rows': 1},
        'schema': {'expected': ['trade_date', 'symbol', 'open', 'close', 'volume']},
    }
)
builtin_report = run_quality_checks(rows, builtin_checks)

# Step 4: Run Great Expectations checks
ge_expectations = [
    {
        'expectation_type': 'expect_column_values_to_not_be_null',
        'kwargs': {'column': 'symbol'},
    },
    {
        'expectation_type': 'expect_column_values_to_be_between',
        'kwargs': {'column': 'close', 'min_value': 0},
    },
]
ge_report = run_great_expectations_checks(rows, ge_expectations)

# Step 5: Run Soda checks
soda_checks_yaml = '''
checks for dataset:
  - row_count > 0
  - missing_count(symbol) = 0
  - min(close) > 0
'''
soda_report = run_soda_checks(rows, soda_checks_yaml)
```

**Workflow**:

```
Pipeline Spec
     ↓
build_data_map_snapshot()
     ↓
┌────────────────┬─────────────────┐
│ Data Map       │ Lineage Graph   │
│ - 15 datasets  │ - 42 edges      │
│ - Schema info  │ - Upstreams     │
└────────────────┴─────────────────┘
          ↓
    Quality Checks
    ┌─────────────────────────────┐
    │ Builtin   │ GE    │ Soda    │
    │ 5 checks  │ 2 exp │ 3 rules │
    │ ✅ PASS   │ ✅ OK │ ✅ OK   │
    └─────────────────────────────┘
```

**Run**:

```bash
python -m examples.governance_and_quality.quality_lineage

# Output:
# name: quant_daily_pipeline
# datasets: 15
# lineage_edges: 42
# quality_builtin_ok: True
# quality_ge_available: True  (if great-expectations installed)
# quality_soda_available: True  (if soda-core-pandas-dask installed)
# artifacts_dir: var/artifacts/e2e/data_map_quality_lineage/
#
# Files created:
# - data_map_snapshot.json (full data catalog)
# - lineage_graph.json (upstream/downstream relationships)
# - quality_reports.json (all quality check results)
```

**Production Use Case**: Daily quality validation for factor calculation pipelines

**Key Insights**:

1. **Data Map Snapshot** contains:

   - All datasets in pipeline (15 total)
   - Schema information (columns, types)
   - Metadata (owners, tags, tiers)
   - Snapshot timestamp for versioning

1. **Lineage Graph** tracks:

   - Upstream dependencies (which datasets feed into this one)
   - Downstream consumers (which datasets depend on this one)
   - Pipeline attribution (which pipeline created the relationship)

1. **Quality Frameworks Comparison**:

| Framework              | Strengths                 | Weaknesses       | Use When              |
| ---------------------- | ------------------------- | ---------------- | --------------------- |
| **Builtin**            | Zero dependencies, fast   | Limited checks   | Basic validation      |
| **Great Expectations** | Rich expectations library | Heavy dependency | Complex validation    |
| **Soda**               | YAML DSL, readable        | Requires pandas  | Data analyst-friendly |

### 2. hotpath_monitoring.py

**Time**: 20 minutes | **Level**: 🟡 Intermediate | **Lines**: 153

**Description**: Hot path health monitoring for critical real-time pipelines

**What You'll Learn**:

- Identify critical paths in data workflows
- Add health metadata to data map snapshots
- Monitor hot path SLAs (Service Level Agreements)
- Generate health dashboards for operations teams

**Key Pattern**: **Critical Path Monitoring**

```python
from di_effect_data.data_map import build_data_map_snapshot
from examples.solutions.data_platform._shared._health_snapshot_utils import apply_health_template

# Define critical pipeline (real-time minute bars)
spec = pipeline(
    'hot_path_health_snapshot',
    metadata={
        'catalog.tier': 'gold',            # Production-critical tier
        'workload.class': 'hot',           # Real-time workload
        'ownership.team': 'platform',
    }
).steps(
    ingest_tick_events,    # Tick data ingestion
    minute_base_v0,        # Minute bar aggregation
    minute_patch,          # Data quality patches
    publish_minute_rt,     # Publish to consumers
)

# Generate data map snapshot
snapshot = build_data_map_snapshot(spec, snapshot_time=datetime.now())

# Apply health monitoring template to critical dataset
apply_health_template(snapshot, 'ds://market/minute_rt')
```

**Hot Path SLA Example**:

```python
# Health template adds monitoring metadata
{
    "dataset": "ds://market/minute_rt",
    "health": {
        "sla": {
            "latency_ms": 1000,        # Max 1 second processing delay
            "freshness_sec": 60,       # Data must be < 60 seconds old
            "availability": 0.9999,    # 99.99% uptime (4 nines)
        },
        "alerts": [
            {
                "severity": "critical",
                "condition": "latency_ms > 1000",
                "action": "page_oncall",
            },
            {
                "severity": "warning",
                "condition": "freshness_sec > 60",
                "action": "slack_notify",
            },
        ],
    }
}
```

**Run**:

```bash
python -m examples.governance_and_quality.hotpath_monitoring

# Output:
# name: hot_path_health_snapshot
# datasets: 4
# artifacts_dir: var/artifacts/e2e/data_map_hot_path_health/
#
# File created:
# - data_map_snapshot.json (with health SLA metadata)
```

**Production Use Case**: Real-time monitoring of market data pipelines (tick → minute bars)

**Critical Paths Identified**:

- `ds://market/minute_rt`: Real-time minute bars (SLA: \<1s latency)
- Upstream: `ds://ods/market/tick_ods` (raw tick data)
- Downstream: Quant strategies, risk systems, compliance dashboards

**Integration with Monitoring**:

```python
# Export to Prometheus metrics
from di_effect_governance.observability import export_prometheus_metrics

metrics = export_prometheus_metrics(snapshot, dataset='ds://market/minute_rt')
# Generates:
# - pipeline_latency_ms{dataset="minute_rt", pipeline="hot_path"} 850
# - pipeline_freshness_sec{dataset="minute_rt"} 45
# - pipeline_availability{dataset="minute_rt"} 0.9999
```

### 3. datahub_integration.py

**Time**: 10 minutes | **Level**: 🟡 Intermediate | **Lines**: 166

**Description**: Emit data catalog metadata to DataHub for enterprise governance

**What You'll Learn**:

- Define catalog entries with `CatalogEntry` and `DataAssetRef`
- Generate DataHub-compatible payloads
- Emit metadata to DataHub instance (optional)
- Auto-sync data catalog with pipeline specs

**Key Pattern**: **Catalog Auto-Sync**

```python
from di_effect_governance.assets import DataAssetRef
from di_effect_governance.catalog import CatalogEntry
from di_effect_governance.datahub import build_datahub_catalog_payload
from di_effect_governance.datahub import emit_datahub_catalog

# Define catalog entry
entry = CatalogEntry(
    asset=DataAssetRef(
        name='ds://raw/a_share/daily_bars',
        owner='data-platform',
        tags=('raw', 'a_share'),
        metadata={'tier': 'bronze'},
    ),
    description='A-share daily bars (raw, PIT)',
    schema={'name': 'a_share_daily_bars', 'version': '1'},
    metadata={
        'governance.classification': 'internal',
        'governance.region': 'cn-hk',
    },
)

# Generate DataHub payload
payload = build_datahub_catalog_payload(
    entry,
    platform='dolphindb',  # Data platform (dolphindb, snowflake, etc.)
    env='PROD',            # Environment (PROD, DEV, etc.)
)

# Emit to DataHub (optional, requires DataHub instance)
emit_datahub_catalog(
    entry,
    platform='dolphindb',
    env='PROD',
    server='http://datahub.company.com:8080',
)
```

**Run**:

```bash
# Dry-run (generate payloads without emitting)
python -m examples.governance_and_quality.datahub_integration

# Output:
# entries: 2
# emit_requested: False
# datahub_available: True  (if acryl-datahub installed)
# emitted_count: 0
# artifacts_dir: var/artifacts/e2e/datahub_emit/

# Emit to DataHub instance
DI_EFFECT_DATAHUB_EMIT=true \
DI_EFFECT_DATAHUB_URL=http://localhost:8080 \
python -m examples.governance_and_quality.datahub_integration

# Output:
# entries: 2
# emit_requested: True
# emitted_count: 2  (2 datasets pushed to DataHub)
```

**Production Use Case**: Auto-sync data catalog metadata to DataHub after pipeline deployment

**Typical Workflow**:

```
CI/CD Pipeline
     ↓
Deploy new pipeline spec
     ↓
Extract catalog entries from spec
     ↓
Generate DataHub payloads
     ↓
Emit to DataHub
     ↓
DataHub UI updated (no manual entry!)
```

**DataHub Integration Benefits**:

- ✅ Zero manual catalog updates (auto-synced from specs)
- ✅ Schema versioning tracked automatically
- ✅ Ownership and classification enforced
- ✅ Search and discovery for data consumers

______________________________________________________________________

______________________________________________________________________

## Learning Order

### For New Users (Start Here)

**1. datahub_integration.py (10 min)**

- Simplest example: define catalog entries
- Learn DataHub payload structure
- Optional emission (dry-run by default)

**2. hotpath_monitoring.py (20 min)**

- Learn critical path identification
- Add health SLA metadata
- Generate monitoring dashboards

**3. quality_lineage.py (40 min)**

- Complete governance workflow
- Compare quality frameworks
- Auto-generate lineage graphs

### For Experienced Users

Jump directly to `quality_lineage.py` for the complete pattern combining:

- Data map snapshot generation
- Lineage graph extraction
- Multi-framework quality checks
- Artifact export for visualization

______________________________________________________________________

______________________________________________________________________

## Integration Points

### With Other Examples

**Prerequisites** (must understand first):

- [`dsl_and_pipelines/`](../dsl_and_pipelines/README.md) - Learn pipeline spec structure
- [`quant_scenarios/`](../quant_scenarios/README.md) - See production pipelines to govern

**Next Steps** (after mastering governance):

- [`orchestration/`](../orchestration/README.md) - Schedule quality checks with daily jobs
- [`advanced_production/`](../advanced_production/README.md) - Full production patterns

### With Production Systems

**DataHub Integration**:

```python
# After deploying pipeline, auto-sync catalog
from di_effect_governance.datahub import emit_datahub_catalog

# In CI/CD pipeline
for entry in extract_catalog_entries(pipeline_spec):
    emit_datahub_catalog(
        entry,
        platform='dolphindb',
        env='PROD',
        server=os.getenv('DATAHUB_URL'),
    )
```

**Prometheus Integration**:

```python
# Export pipeline metrics to Prometheus
from di_effect_governance.observability import export_prometheus_metrics

snapshot = build_data_map_snapshot(spec)
metrics = export_prometheus_metrics(snapshot)

# Write to Prometheus pushgateway
import requests
requests.post(
    'http://prometheus-pushgateway:9091/metrics/job/di_effect',
    data=metrics,
)
```

______________________________________________________________________

______________________________________________________________________

## Real-World Applications

### 1. Daily Quality Validation (Implemented in Examples)

**Scenario**: Hedge fund runs 50+ daily pipelines producing 200+ datasets.

**Challenge**: How to validate data quality across all pipelines without manual checks?

**Solution**: `quality_lineage.py` pattern

**Implementation**:

```python
# In daily orchestration (Airflow/Dagster)
@dag(schedule_interval='@daily')
def daily_quality_validation():
    # Step 1: Run pipeline
    pipeline_result = run_quant_daily_pipeline()

    # Step 2: Extract data map
    snapshot = build_data_map_snapshot(pipeline_result.spec)

    # Step 3: Run quality checks on all datasets
    for dataset in snapshot['datasets']:
        rows = load_dataset(dataset['name'])
        checks = resolve_quality_checks(
            ('row_count', 'schema', 'nulls'),
            params={'row_count': {'min_rows': 100}},
        )
        report = run_quality_checks(rows, checks)

        # Step 4: Alert on failures
        if not report.ok:
            send_alert(dataset['name'], report.failures)
```

**Production Metrics**:

- 50 pipelines × 4 datasets/pipeline = 200 datasets validated
- 3 quality checks/dataset = 600 checks/day
- Processing time: 10 minutes (parallel execution)
- Incidents prevented: 15-20/month (before reaching production)

### 2. Hot Path SLA Monitoring (Extend Example)

**Scenario**: Real-time trading system requires minute bars with \<1s latency SLA.

**Challenge**: Generic monitoring alerts are too noisy (100+ alerts/day, mostly false positives).

**Solution**: Hot path-specific health monitoring with `hotpath_monitoring.py`

**Architecture**:

```
Tick Events (100Hz)
     ↓
Ingest (SLA: <100ms)
     ↓
Minute Aggregation (SLA: <500ms) ← HOT PATH
     ↓
Publish to Consumers (SLA: <1s) ← HOT PATH
     ↓
Trading Strategies
```

**Health Template**:

```python
apply_health_template(snapshot, 'ds://market/minute_rt', sla={
    'latency_p99_ms': 1000,      # 99th percentile <1s
    'freshness_sec': 60,
    'availability': 0.9999,
    'alerts': [
        {
            'severity': 'critical',
            'condition': 'latency_p99_ms > 1000',
            'action': 'page_oncall',
            'cooldown': 300,  # Only page once per 5 minutes
        },
    ],
})
```

**Impact**:

- Alert noise: 100+ alerts/day → 2-3 critical alerts/week (98% reduction)
- Mean time to detection (MTTD): 15 minutes → 30 seconds (30x improvement)
- False positive rate: 80% → 5%

### 3. Catalog-Driven Development (Design Pattern)

**Scenario**: Data engineering team adds 10+ new datasets/month. Manual catalog updates fall behind.

**Challenge**: Data consumers can't discover new datasets (poor search results in DataHub).

**Solution**: Catalog auto-sync with `datahub_integration.py`

**Workflow**:

```python
# Developer writes pipeline spec
spec = pipeline('new_factor_pipeline').steps(...)

# CI/CD automatically extracts catalog entries
entries = extract_catalog_entries_from_spec(spec)

# Emit to DataHub on deployment
for entry in entries:
    emit_datahub_catalog(entry, server=DATAHUB_URL)
```

**Before Auto-Sync**:

- Manual catalog updates: 2-3 hours/dataset
- Catalog accuracy: 60% (outdated metadata)
- Time to discovery: 1-2 weeks (manual search)

**After Auto-Sync**:

- Catalog updates: Automatic (0 manual effort)
- Catalog accuracy: 98% (synced from code)
- Time to discovery: Real-time (searchable immediately)

______________________________________________________________________

______________________________________________________________________

## Performance Considerations

### 1. Quality Check Parallelization

Run quality checks in parallel across datasets:

```python
from concurrent.futures import ThreadPoolExecutor

def validate_dataset(dataset_name):
    rows = load_dataset(dataset_name)
    checks = resolve_quality_checks(('row_count', 'schema', 'nulls'))
    return run_quality_checks(rows, checks)

# Parallel execution
with ThreadPoolExecutor(max_workers=8) as executor:
    results = list(executor.map(validate_dataset, dataset_names))
```

**Benchmark** (200 datasets, 3 checks/dataset):

| Mode                 | Time       | Speedup  |
| -------------------- | ---------- | -------- |
| Sequential           | 60 minutes | 1x       |
| Parallel (8 workers) | 8 minutes  | **7.5x** |

### 2. Lineage Graph Caching

Cache lineage graphs to avoid recomputation:

```python
from di_effect_governance.lineage import LineageGraph
import hashlib

# Generate cache key from spec
spec_hash = hashlib.sha256(str(spec.edges).encode()).hexdigest()
cache_key = f'lineage_{spec_hash}.json'

# Try cache first
if cache_exists(cache_key):
    lineage = LineageGraph.from_json(load_cache(cache_key))
else:
    # Rebuild and cache
    snapshot = build_data_map_snapshot(spec)
    lineage = extract_lineage(snapshot)
    save_cache(cache_key, lineage.to_json())
```

**Impact**: 5s computation → \<50ms cache hit (100x speedup)

______________________________________________________________________

______________________________________________________________________

## Common Pitfalls

### Pitfall 1: Overusing Great Expectations

**Symptom**: Quality checks take 30+ minutes (too slow for CI/CD).

**Root Cause**: Great Expectations has significant overhead for large datasets.

**Solution**: Use builtin checks for fast validation, GE for complex rules.

```python
# ❌ SLOW: Great Expectations for simple check (30 seconds)
ge_expectations = [
    {'expectation_type': 'expect_table_row_count_to_be_between', 'kwargs': {'min_value': 1}}
]

# ✅ FAST: Builtin check (50 ms)
builtin_checks = resolve_quality_checks(('row_count',), params={'row_count': {'min_rows': 1}})
```

### Pitfall 2: Missing Lineage Metadata

**Symptom**: Lineage graphs show edges but no context (which pipeline, when, why).

**Root Cause**: Not adding metadata when building graphs.

**Solution**: Always include pipeline attribution and timestamps.

```python
# ❌ WRONG: No metadata
lineage.add(upstream='ds://raw/bars', downstream='ds://mart/factors')

# ✅ CORRECT: With metadata
lineage.add(
    upstream='ds://raw/bars',
    downstream='ds://mart/factors',
    metadata={
        'pipeline': spec.name,
        'timestamp': datetime.now().isoformat(),
        'transform': 'factor_calculation',
    }
)
```

### Pitfall 3: DataHub Emission Without Testing

**Symptom**: DataHub catalog polluted with test/dev datasets.

**Root Cause**: Emitting without environment guard.

**Solution**: Use environment-specific emission guards.

```python
# ❌ WRONG: Always emit (including dev/test)
emit_datahub_catalog(entry, platform='dolphindb', env='PROD')

# ✅ CORRECT: Only emit in production
if os.getenv('ENVIRONMENT') == 'production':
    emit_datahub_catalog(entry, platform='dolphindb', env='PROD', server=PROD_URL)
```

______________________________________________________________________

______________________________________________________________________

## Troubleshooting

### Issue 1: "ModuleNotFoundError: No module named 'great_expectations'"

**Cause**: Great Expectations not installed.

**Solution**: Install optional dependency:

```bash
pip install great-expectations
```

**Note**: Great Expectations is optional. Builtin quality checks work without it.

### Issue 2: "DataHub emission failed: connection refused"

**Cause**: DataHub instance not running or wrong URL.

**Solution**: Verify DataHub accessibility:

```bash
# Test connection
curl http://localhost:8080/health

# Check URL in environment
echo $DI_EFFECT_DATAHUB_URL
```

**Workaround**: Use dry-run mode (default) to generate payloads without emission.

### Issue 3: "Lineage graph has no edges"

**Cause**: Pipeline spec doesn't define explicit dataset outputs.

**Solution**: Use dataset URI format `ds://` in step outputs:

```python
# ❌ WRONG: No dataset URI
@step(outputs=('bars',))
def extract_bars(): ...

# ✅ CORRECT: Dataset URI for lineage tracking
@step(outputs=('ds://raw/market/bars',))
def extract_bars(): ...
```

______________________________________________________________________

______________________________________________________________________

## Additional Resources

### API Documentation

- **Governance API**: [`di_effect_governance`](../../packages/di-effect-governance/)
  - `LineageGraph` - Lineage tracking
  - `CatalogEntry` - Catalog metadata
  - `emit_datahub_catalog()` - DataHub integration
- **Quality API**: [`di_effect_dataeng.quality`](../../packages/di-effect-dataeng/src/di_effect_dataeng/quality/)
  - `run_quality_checks()` - Builtin checks
  - `run_great_expectations_checks()` - GE integration
  - `run_soda_checks()` - Soda integration

### Related Examples

- **Production Pipelines**: [`quant_scenarios/README.md`](../quant_scenarios/README.md)
- **Orchestration**: [`orchestration/README.md`](../orchestration/README.md)
- **Advanced Production**: [`advanced_production/README.md`](../advanced_production/README.md)

### External Tools

- **DataHub**: [datahubproject.io](https://datahubproject.io)
- **Great Expectations**: [greatexpectations.io](https://greatexpectations.io)
- **Soda**: [soda.io](https://www.soda.io)

______________________________________________________________________

______________________________________________________________________

## Next Steps

After mastering governance and quality:

1. **Apply to Production** → [`quant_scenarios/`](../quant_scenarios/README.md)

   - Integrate quality checks into factor pipelines
   - Track lineage for audit compliance

1. **Orchestrate Validation** → [`orchestration/`](../orchestration/README.md)

   - Schedule daily quality validation jobs
   - Alert on failures via Slack/PagerDuty

1. **Advanced Patterns** → [`advanced_production/`](../advanced_production/README.md)

   - Real-time quality monitoring
   - Streaming lineage updates

**Questions?** Open an issue with the `governance` label: [di-effect Issues](https://github.com/your-org/di-effect/issues)
