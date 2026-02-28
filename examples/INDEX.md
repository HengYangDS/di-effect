# di-effect Examples - Interactive Index

## Smart navigation for all 39+ examples organized by use case, difficulty, and time investment

---

## 🎯 Quick Navigator

### I want to learn...

- 🔰 [Dependency Injection basics](#dependency-injection) → Start here
- 🚂 [Building data pipelines](#data-pipelines) → Core skill
- 📊 [Quantitative finance workflows](#quantitative-finance) → Real-world scenarios
- ✅ [Error handling without exceptions](#error-handling) → Production patterns
- ⚡ [Performance optimization](#performance) → Advanced topics
- 🔍 [Data governance & quality](#governance) → Enterprise features

---

## 📋 By Difficulty Level

### 🟢 Beginner (Start Here)

#### No prerequisites required - perfect for first-time users

| Example                | Time  | What You'll Learn                       | Run Command                                      |
| ---------------------- | ----- | --------------------------------------- | ------------------------------------------------ |
| **injector_basics.py** | 10min | Register services, resolve dependencies | `python -m examples.foundations.injector_basics` |
| **result_basics.py**   | 10min | Handle errors with Result[E,T]          | `python -m examples.foundations.result_basics`   |
| **effect_basics.py**   | 15min | Context-dependent computation           | `python -m examples.foundations.effect_basics`   |
| **hello_di.ipynb**     | 20min | Interactive DI tutorial with exercises  | Jupyter: `notebooks/quickstart/hello_di.ipynb`   |

**Total**: ~55 minutes for solid foundation

### 🟡 Intermediate (Build Skills)

#### Prerequisites: Complete beginner examples

| Example                      | Time  | What You'll Learn                   | Difficulty Boost                |
| ---------------------------- | ----- | ----------------------------------- | ------------------------------- |
| **injector_dependencies.py** | 15min | Complex dependency graphs           | Beginner + dependency chains    |
| **result_patterns.py**       | 15min | Railway-oriented programming        | Beginner + composition          |
| **effect_patterns.py**       | 20min | Effect chains and workflows         | Beginner + context management   |
| **pipeline.py**              | 20min | Declarative pipeline DSL            | Beginner + spec/plan/runner     |
| **cdc_to_pit.py**            | 25min | CDC events to PIT tables            | Beginner + CDC concepts         |
| **first_pipeline.ipynb**     | 30min | Build data transformation pipelines | Beginner + interactive building |

**Total**: ~2 hours for intermediate proficiency

### 🔴 Advanced (Master Level)

#### Prerequisites: Complete beginner + intermediate

| Example                       | Time  | What You'll Learn                  | Complexity Factors                  |
| ----------------------------- | ----- | ---------------------------------- | ----------------------------------- |
| **daily_factor_pipeline.py**  | 45min | Complete E2E quantitative workflow | CDC, PIT, DolphinDB, quality checks |
| **quality_lineage.py**        | 30min | Data quality + lineage tracking    | DataHub integration, metadata       |
| **lazy_dependencies.py**      | 20min | Breaking circular dependencies     | Advanced DI patterns                |
| **injector_async.py**         | 25min | Async dependency resolution        | Concurrency, parallel execution     |
| **production_patterns.ipynb** | 45min | Production-ready patterns          | Retry, checkpoints, monitoring      |

**Total**: ~3 hours for advanced mastery

---

## 📚 By Learning Path

### Path 1: Pure Dependency Injection (4-5 hours)

#### For developers new to DI or coming from other frameworks

```mermaid
%%{init: {"theme": "neutral", "flowchart": {"nodeSpacing": 24, "rankSpacing": 28, "padding": 4, "curve": "basis", "htmlLabels": true}, "themeVariables": {"fontSize": "12px"}}}%%
flowchart TB
  s1["injector_basics.py (10m)"]
  s2["hello_di.ipynb (20m)"]
  s3["injector_dependencies.py (15m)"]
  s4["injector_scopes.py (15m)"]
  s5["injector_providers.py (20m)"]
  s6["lazy_dependencies.py (20m)"]
  s7["injector_async.py (25m)"]
  s8["markers_advanced.py (20m)"]
  s1 --> s2 --> s3 --> s4 --> s5 --> s6 --> s7 --> s8
```

**Outcome**: Master all DI patterns in di-effect

### Path 2: Functional Programming (3-4 hours)

#### For developers interested in FP patterns in Python

```mermaid
%%{init: {"theme": "neutral", "flowchart": {"nodeSpacing": 24, "rankSpacing": 28, "padding": 4, "curve": "basis", "htmlLabels": true}, "themeVariables": {"fontSize": "12px"}}}%%
flowchart TB
  s1["result_basics.py (10m)"]
  s2["result_patterns.py (15m)"]
  s3["result_patterns.ipynb (20m)"]
  s4["effect_basics.py (15m)"]
  s5["effect_patterns.py (20m)"]
  s6["computation_basics.py (15m)"]
  s7["factory.py (20m)"]
  s1 --> s2 --> s3 --> s4 --> s5 --> s6 --> s7
```

**Outcome**: Master Result/Effect monads and railway-oriented programming

### Path 3: Data Engineering (6-8 hours)

#### For data engineers building ETL/ELT pipelines

```mermaid
%%{init: {"theme": "neutral", "flowchart": {"nodeSpacing": 24, "rankSpacing": 28, "padding": 4, "curve": "basis", "htmlLabels": true}, "themeVariables": {"fontSize": "12px"}}}%%
flowchart TB
  s1["pipeline.py (20m)"]
  s2["first_pipeline.ipynb (30m)"]
  s3["pipeline_steps.py (25m)"]
  s4["data_ingestion/ (90m)"]
  s5["multi_source_fusion.py (30m)"]
  s6["quality_lineage.py (30m)"]
  s7["production_patterns.ipynb (45m)"]
  rdbms["rdbms_connector.py"]
  redis["redis_snapshot.py"]
  ddb["dolphindb_timeseries.py"]
  object_store["object_store.py"]
  s1 --> s2 --> s3 --> s4 --> s5 --> s6 --> s7
  s4 --> rdbms
  s4 --> redis
  s4 --> ddb
  s4 --> object_store
```

**Outcome**: Build production-grade data pipelines

### Path 4: Quantitative Finance (8-10 hours)

#### For quants and financial engineers

```mermaid
%%{init: {"theme": "neutral", "flowchart": {"nodeSpacing": 24, "rankSpacing": 28, "padding": 4, "curve": "basis", "htmlLabels": true}, "themeVariables": {"fontSize": "12px"}}}%%
flowchart TB
  s1["Glossary (10m)"]
  s2["cdc_to_pit.py (25m)"]
  s3["binlog_realtime.py (30m)"]
  s4["fundamental_pit.py (30m)"]
  s5["daily_factor_pipeline.py (45m)"]
  s6["minute_bars.py (30m)"]
  s7["tick_snapshot.py (30m)"]
  s8["streaming.py (40m)"]
  s1 --> s2 --> s3 --> s4 --> s5 --> s6 --> s7 --> s8
```

**Outcome**: Build production quant data platform

---

## 🎯 By Use Case

### Dependency Injection

| Example                  | Level | Time  | Key Feature                       |
| ------------------------ | ----- | ----- | --------------------------------- |
| injector_basics.py       | 🟢    | 10min | Service registration & resolution |
| injector_dependencies.py | 🟡    | 15min | Dependency graph construction     |
| injector_scopes.py       | 🟡    | 15min | SINGLETON vs TRANSIENT lifecycle  |
| injector_providers.py    | 🟡    | 20min | Factory functions & providers     |
| injector_async.py        | 🔴    | 25min | Async/concurrent resolution       |
| lazy_dependencies.py     | 🔴    | 20min | Circular dependency breaking      |
| markers_advanced.py      | 🔴    | 20min | Param[T], Value[str], ConfigKey   |

### Error Handling

| Example                   | Level | Time  | Key Feature                 |
| ------------------------- | ----- | ----- | --------------------------- |
| result_basics.py          | 🟢    | 10min | Success/Failure types       |
| result_patterns.py        | 🟡    | 15min | map/flat_map composition    |
| effect_basics.py          | 🟢    | 15min | Effect[R,E,T] basics        |
| effect_patterns.py        | 🟡    | 20min | Effect chains & workflows   |
| production_patterns.ipynb | 🔴    | 45min | Retry, recovery, monitoring |

### Data Pipelines

| Example                 | Level | Time  | Key Feature                   |
| ----------------------- | ----- | ----- | ----------------------------- |
| pipeline.py             | 🟡    | 20min | Pipeline DSL fundamentals     |
| pipeline_hello_world.py | 🟢    | 10min | Simplest pipeline             |
| pipeline_steps.py       | 🟡    | 25min | @step decorator patterns      |
| spec_plan_runner.py     | 🟡    | 25min | Spec/Plan/Runner separation   |
| first_pipeline.ipynb    | 🟡    | 30min | Interactive pipeline building |

### Data Ingestion

| Example                 | Level | Time  | Data Source             |
| ----------------------- | ----- | ----- | ----------------------- |
| database.py             | 🟡    | 15min | Generic SQL databases   |
| rdbms_connector.py      | 🟡    | 20min | MySQL/PostgreSQL/Oracle |
| redis_snapshot.py       | 🟡    | 15min | Redis cache snapshots   |
| dolphindb_timeseries.py | 🔴    | 25min | DolphinDB time-series   |
| object_store.py         | 🟡    | 20min | S3/OSS/MinIO            |
| memmap_storage.py       | 🔴    | 20min | Memory-mapped files     |
| hybrid_storage.py       | 🔴    | 25min | Multi-tier storage      |

### CDC & PIT (Quantitative Finance Core)

| Example                  | Level | Time  | Key Feature                |
| ------------------------ | ----- | ----- | -------------------------- |
| cdc_to_pit.py            | 🟡    | 25min | CDC → PIT conversion       |
| binlog_realtime.py       | 🔴    | 30min | MySQL binlog CDC           |
| fundamental_pit.py       | 🔴    | 30min | Financial fundamentals PIT |
| daily_factor_pipeline.py | 🔴    | 45min | Complete E2E with factors  |

### Quantitative Finance

| Example                  | Level | Time  | Scenario                         |
| ------------------------ | ----- | ----- | -------------------------------- |
| daily_factor_pipeline.py | 🔴    | 45min | Daily A-share factor calculation |
| minute_bars.py           | 🔴    | 30min | Minute-level bar aggregation     |
| tick_snapshot.py         | 🔴    | 30min | Tick-level data processing       |
| fundamental_pit.py       | 🔴    | 30min | Financial statement PIT          |

See [quant_scenarios/README.md](quant_scenarios/README.md) for complete documentation.

### Orchestration

| Example             | Level | Time  | Key Feature                         |
| ------------------- | ----- | ----- | ----------------------------------- |
| factor_scheduler.py | 🔴    | 30min | Multi-service orchestration with DI |

See [orchestration/README.md](orchestration/README.md) for Airflow/Dagster integration patterns.

### Data Fusion

| Example                | Level | Time  | Key Feature                      |
| ---------------------- | ----- | ----- | -------------------------------- |
| multi_source_fusion.py | 🔴    | 30min | Multi-source conflict resolution |
| multi_source_pit.py    | 🔴    | 40min | Fusion + CDC/PIT zipper          |
| multi_sink.py          | 🟡    | 10min | Fan-out to multiple destinations |

See [data_fusion/README.md](data_fusion/README.md) for vendor consolidation patterns.

### Governance & Quality

| Example                | Level | Time  | Key Feature                       |
| ---------------------- | ----- | ----- | --------------------------------- |
| quality_lineage.py     | 🔴    | 40min | Quality checks + lineage tracking |
| hotpath_monitoring.py  | 🟡    | 20min | Critical path SLA monitoring      |
| datahub_integration.py | 🟡    | 10min | DataHub catalog emission          |

See [governance_and_quality/README.md](governance_and_quality/README.md) for complete governance
patterns.

### Advanced Production

| Example          | Level | Time  | Key Feature                      |
| ---------------- | ----- | ----- | -------------------------------- |
| monitoring.py    | 🟡    | 25min | Multi-layer monitoring with CDC  |
| governance.py    | 🔴    | 40min | Complete governance workflow     |
| streaming.py     | 🔴    | 35min | Kafka micro-batches + PIT parity |
| compliance.py    | 🟡    | 20min | PII redaction + cost guardrails  |
| feature_store.py | 🔴    | 30min | ML feature store integration     |

See [advanced_production/README.md](advanced_production/README.md) for 5-stage production
architecture.

### Performance

| Example                      | Level | Time  | Optimization                    |
| ---------------------------- | ----- | ----- | ------------------------------- |
| injector_scopes.py           | 🟡    | 15min | SINGLETON for expensive objects |
| streaming.py                 | 🔴    | 40min | Real-time stream processing     |
| memmap_storage.py            | 🔴    | 20min | Memory-mapped I/O               |
| 04_production_patterns.ipynb | 🔴    | 45min | Profiling & optimization        |

---

## ⏱️ By Time Investment

### Quick Wins (10-15 minutes)

Perfect for lunch break learning:

- injector_basics.py
- result_basics.py
- pipeline_hello_world.py
- database.py
- redis_snapshot.py

### Standard Session (20-30 minutes)

Ideal for focused learning session:

- effect_patterns.py
- pipeline.py
- cdc_to_pit.py
- quality_lineage.py
- minute_bars.py
- 03_first_pipeline.ipynb

### Deep Dive (40-60 minutes)

For comprehensive understanding:

- daily_factor_pipeline.py (45min)
- 04_production_patterns.ipynb (45min)
- streaming.py (40min)

---

## 🎓 By Learning Objective

### "I want to understand dependency injection"

**Start**: injector_basics.py + hello_di.ipynb **Practice**: injector_dependencies.py →
injector_scopes.py **Master**: lazy_dependencies.py + markers_advanced.py

**Total**: 4-5 hours

### "I want to build data pipelines"

**Start**: pipeline_hello_world.py + first_pipeline.ipynb **Practice**: pipeline_steps.py →
spec_plan_runner.py **Master**: daily_factor_pipeline.py + production_patterns.ipynb

**Total**: 4-5 hours

### "I want to avoid look-ahead bias in backtesting"

**Start**: Read CDC/PIT glossary **Learn**: cdc_to_pit.py → binlog_realtime.py **Apply**:
fundamental_pit.py → daily_factor_pipeline.py

**Total**: 3-4 hours

### "I want production-ready error handling"

**Start**: result_basics.py + result_patterns.ipynb **Learn**: effect_basics.py → effect_patterns.py
**Apply**: production_patterns.ipynb

**Total**: 2-3 hours

### "I want to integrate with DataHub"

**Prerequisites**: pipeline.py + quality_lineage.py **Learn**: datahub_integration.py **Apply**:
governance_and_quality/\* examples

**Total**: 2 hours

---

## 🔍 By Technology Stack

### MySQL/PostgreSQL

- rdbms_connector.py
- binlog_realtime.py
- daily_factor_pipeline.py

### Redis

- redis_snapshot.py
- hybrid_storage.py

### DolphinDB

- dolphindb_timeseries.py
- daily_factor_pipeline.py (factor computation)

### S3/MinIO/OSS

- object_store.py
- multi_sink.py

### Airflow/Dagster

- factor_scheduler.py (orchestration with DI)
- spec_plan_runner.py (adapter pattern)

### DataHub

- datahub_integration.py
- quality_lineage.py

---

## 📊 Difficulty Matrix

### By Concept Complexity

```mermaid
%%{init: {"theme": "neutral", "flowchart": {"nodeSpacing": 24, "rankSpacing": 28, "padding": 4, "curve": "basis", "htmlLabels": true}, "themeVariables": {"fontSize": "12px"}}}%%
flowchart TB
  root["Complexity"]

  subgraph low["Low (🟢)"]
    l1["Dependency Injection basics"]
    l2["Result Success/Failure"]
    l3["Simple pipelines"]
    l4["File I/O"]
  end

  subgraph mid["Medium (🟡)"]
    m1["Dependency graphs"]
    m2["Effect composition"]
    m3["Multi-step pipelines"]
    m4["Database connectors"]
    m5["Basic CDC"]
  end

  subgraph high["High (🔴)"]
    h1["Async DI resolution"]
    h2["CDC/PIT conversion"]
    h3["Real-time streaming"]
    h4["Multi-source fusion"]
    h5["Production patterns"]
  end

  root --> l1
  root --> m1
  root --> h1
```

---

## 🎯 Recommended Learning Sequences

### Weekend Warrior (2 days, 8-10 hours total)

**Saturday** (4-5 hours):

1. Morning: Foundations (injector_basics → result_basics → effect_basics)
2. Afternoon: Pipelines (pipeline.py → first_pipeline.ipynb)
3. Evening: Practice exercises in notebooks

**Sunday** (4-5 hours):

1. Morning: Data Engineering (data_ingestion/\*)
2. Afternoon: CDC/PIT (cdc_to_pit.py → binlog_realtime.py)
3. Evening: Production (production_patterns.ipynb)

**Outcome**: Ready to build production pipelines

### Week-Long Deep Dive (5 days, 2 hours/day)

**Monday**: DI fundamentals (injector_basics → injector_dependencies → injector_scopes) **Tuesday**:
FP patterns (result_basics → effect_basics → effect_patterns) **Wednesday**: Pipelines (pipeline.py
→ pipeline_steps.py → first_pipeline.ipynb) **Thursday**: Data sources (data_ingestion/\* →
multi_source_fusion.py) **Friday**: Production (daily_factor_pipeline.py →
production_patterns.ipynb)

**Outcome**: Complete mastery of di-effect

### One Month to Expert (4 weeks, 3-4 hours/week)

**Week 1**: Foundations + Notebooks **Week 2**: Pipelines + Data Ingestion **Week 3**: CDC/PIT +
Quant Scenarios **Week 4**: Governance + Production Patterns

**Outcome**: Expert-level proficiency

---

## 🔗 Quick Links

- **Glossary**: [examples/README.md](README.md#glossary-quantitative-finance-terms)
- **Quick Reference**: [REFERENCE.md](REFERENCE.md)
- **Troubleshooting**: [notebooks/README.md](notebooks/README.md#troubleshooting)
- **Performance Tips**: [examples/README.md](README.md#performance-tips)

---

## 💡 Pro Tips

### Tip 1: Follow the Difficulty Progression

Don't jump to 🔴 advanced examples without completing 🟢 beginner examples.

### Tip 2: Use Notebooks for Exploration

When learning new concepts, start with notebooks (01-04) before diving into Python examples.

### Tip 3: Run Examples, Don't Only Read

Execute every example with `python -m examples.path.to.file` for muscle memory.

### Tip 4: Modify and Break

Best way to learn is breaking examples and fixing them.

### Tip 5: Check Related Examples

Use the "Related Examples" footer in each file to navigate to connected topics.

---

## 🆘 Need Help?

1. **Can't find right example**: Use this index or [REFERENCE.md](REFERENCE.md)
2. **Example fails to run**: Check
   [notebooks/README.md troubleshooting](notebooks/README.md#troubleshooting)
3. **Concept unclear**: Read docstrings in the file (all examples have detailed docs)
4. **Still stuck**: Open GitHub issue with `examples` label

**Last Updated**: 2026-02-21 **Examples Count**: 39+ files across 9 categories **Total Learning
Time**: 12-15 hours for complete mastery
