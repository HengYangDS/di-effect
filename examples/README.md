# di-effect Examples - 量化数据平台完整学习路径

**通过真实的量化金融场景学习 di-effect 数据平台框架。**

---

## 🎯 快速开始

```bash
# 安装核心包
pip install -e packages/di-effect-core
pip install -e packages/di-effect-data

# 运行第一个例子
python -m examples.foundations.injector_basics

# 运行完整的量化Pipeline
python -m examples.quant_scenarios.quant_daily_e2e
```

---

## 📚 学习路径图谱

### 推荐学习顺序（按依赖关系）

```
第一层：核心契约 (foundations/)
├─ DI基础 → Result错误处理 → Effect延迟计算 → Computation包装
└─ 为后续Pipeline和业务场景打基础

第二层：Pipeline DSL (dsl_and_pipelines/) ⭐核心
├─ Pipeline入门 → Spec/Plan/Runner协议 → 元数据策略
└─ 理解di-effect的核心设计理念

第三层：数据接入 (data_ingestion/)
├─ RDBMS → Redis → DolphinDB → 对象存储
└─ 掌握各种数据源的接入方式

第四层：CDC/PIT (cdc_and_pit/) ⭐量化核心
├─ CDC概念 → CDC→PIT转换 → Binlog CDC
└─ 避免未来函数，构建时点数据

第五层：量化场景 (quant_scenarios/) ⭐实战
├─ A股日频 → A股分钟 → 因子计算E2E
└─ 完整的业务场景

第六层：数据融合 (data_fusion/)
├─ 多源融合 → 多源PIT → 多Sink
└─ 处理复杂的数据整合需求

第七层：治理与质量 (governance_and_quality/)
├─ 数据质量 → 血缘追踪 → DataHub集成
└─ 企业级数据治理

第八层：生产编排 (orchestration/)
├─ 本地运行 → Airflow导出 → Adapter一致性
└─ 生产环境部署

第九层：高级主题 (advanced_production/)
├─ 实时流处理 → 成本优化 → 合规审计
└─ 高级生产能力
```

---

## 📂 目录结构

### foundations/ - 核心契约基础

**学习重点**：DI、Result、Effect、Computation核心概念

| 文件 | 概念 | 依赖 | 场景 | 代码量 |
|------|------|------|------|--------|
| `injector_basics.py` | DI基础 | 无 | 通用服务 | ~100行 |
| `injector_dependencies.py` | 依赖图 | injector_basics | 依赖链 | ~120行 |
| `injector_scopes.py` | 生命周期 | injector_basics | SINGLETON/TRANSIENT | ~130行 |
| `injector_async.py` | 异步DI | injector_scopes | 并发解析 | ~140行 |
| `result_basics.py` | Result基础 | 无 | 错误处理 | ~120行 |
| `result_patterns.py` | Result组合 | result_basics | Railway模式 | ~130行 |
| `effect_basics.py` | Effect基础 | result_patterns | 延迟计算 | ~140行 |
| `effect_patterns.py` | Effect组合 | effect_basics | Effect链 | ~230行 |
| `computation_basics.py` | Computation | effect_basics | 函数包装 | ~130行 |
| `markers_advanced.py` | 高级标记 | injector_basics | Param/Value/ConfigKey | ~150行 |
| `lazy_dependencies.py` | 循环依赖 | injector_basics | Lazy[T] | ~140行 |
| `factory.py` | 工厂模式 | injector_basics | Protocol+DI | ~170行 |

**时间投入**: ~2小时

---

### dsl_and_pipelines/ - Pipeline DSL核心 ⭐

**学习重点**：Spec/Plan/Runner协议，di-effect的核心设计

| 文件 | 核心概念 | 依赖 | 重要性 | 代码量 |
|------|----------|------|--------|--------|
| `pipeline.py` | Pipeline DSL基础 | foundations/computation_basics | ⭐⭐ | ~150行 |

**关键文件**（需要深度学习）：
- `pipeline.py`: 理解Pipeline DSL的核心构建方式
- 依赖：foundations/ 所有核心概念

**时间投入**: ~1小时

---

### data_ingestion/ - 数据接入层

**学习重点**：各种数据源的接入方式

| 数据源 | 文件 | 场景 | 技术要点 | 代码量 |
|--------|------|------|----------|--------|
| RDBMS | `rdbms_poc.py` | MySQL/PostgreSQL | 连接池，SQL查询 | ~180行 |
| Redis | `redis_snapshot_poc.py` | 实时快照 | Pipeline批量读取 | ~160行 |
| DolphinDB | `dolphindb_to_memmap_poc.py` | 时序数据 | 列式存储，分区 | ~220行 |
| Memmap | `memmap_poc.py` | 内存映射 | 高性能读写 | ~150行 |
| 对象存储 | `object_store_ingestion_poc.py` | S3/OSS | 对象存储 | ~200行 |
| 跨存储 | `db_object_store_poc.py` | DB→对象存储 | 数据迁移 | ~190行 |
| DataFrame | `dataframe_io.py` | Pandas集成 | DataFrame I/O | ~140行 |
| Database | `database.py` | 数据库工厂 | 连接管理 | ~150行 |

**时间投入**: ~2小时

---

### cdc_and_pit/ - CDC与时点数据 ⭐量化核心

**学习重点**：Change Data Capture 和 Point-in-Time 拉链表

**为什么重要**：量化回测必须避免未来函数，PIT是核心技术

| 文件 | 核心概念 | 依赖 | 场景 | 代码量 |
|------|----------|------|------|--------|
| `cdc_pit_poc.py` | CDC→PIT基础 | data_ingestion/rdbms | A股日频PIT | ~300行 |
| `binlog_cdc_pit_poc.py` | Binlog CDC | cdc_pit_poc | 实时CDC | ~530行 |

**关键技术**：
- CDC事件流：`normalize_cdc_events()`
- 水位线：`build_watermark()`
- 拉链算法：`apply_cdc_events()`
- Checkpoint：`FileCheckpointStore`

**时间投入**: ~2.5小时

---

### quant_scenarios/ - 量化业务场景 ⭐实战

**学习重点**：端到端的真实量化场景

| 场景 | 文件 | 数据频率 | 流程 | 代码量 |
|------|------|----------|------|--------|
| A股日频E2E | `quant_daily_e2e.py` | 日频 | MySQL→CDC/PIT→因子→DolphinDB+CSV | ~1940行 |
| A股基本面PIT | `a_share_fundamental_pit_poc.py` | 低频 | 三大报表PIT | ~650行 |
| A股分钟数据 | `a_share_minute_poc.py` | 分钟 | 日内高频因子 | ~760行 |
| A股Tick快照 | `a_share_tick_snapshot_poc.py` | Tick | Level2行情 | ~820行 |

**quant_daily_e2e.py 完整流程**：
```python
1. 数据接入：MySQL读取A股日线数据
2. CDC处理：normalize_cdc_events() 规范化事件
3. PIT转换：apply_cdc_events() 构建拉链表
4. 因子计算：基于PIT数据计算因子
5. 质量检查：resolve_quality_checks() 数据质量校验
6. 多Sink输出：
   - DolphinDB: dolphindb_sink() 存储时序数据
   - CSV: file_sink() 导出CSV
7. 可视化：export_mermaid() 生成Pipeline图
```

**时间投入**: ~4小时

---

### data_fusion/ - 数据融合

**学习重点**：多源数据整合

| 文件 | 场景 | 技术要点 | 代码量 |
|------|------|----------|--------|
| `multi_source_fusion_poc.py` | 多源融合 | Wind+聚源+彭博 | ~510行 |
| `multi_source_pit_poc.py` | 多源PIT | 多源时点对齐 | ~480行 |
| `multi_sink_poc.py` | 多Sink | 并行写入多目标 | ~300行 |

**时间投入**: ~2小时

---

### governance_and_quality/ - 数据治理

**学习重点**：企业级数据治理能力

| 文件 | 功能 | 技术 | 代码量 |
|------|------|------|--------|
| `data_map_quality_lineage_poc.py` | 质量+血缘 | 数据地图 | ~580行 |
| `data_map_hot_path_health_poc.py` | 健康监控 | 热路径监控 | ~470行 |
| `datahub_emit_poc.py` | DataHub集成 | 元数据推送 | ~230行 |

**时间投入**: ~2小时

---

### orchestration/ - 生产编排

**学习重点**：Pipeline导出到生产编排系统

| 文件 | 编排系统 | 核心能力 | 代码量 |
|------|----------|----------|--------|
| `web_flask.py` | Flask/WSGI | Web集成 | ~130行 |

**Adapter Contract (ADR-035)**：
- 本地运行 vs 编排系统导出的**语义一致性**
- PipelineSpec → Airflow DAG / Dagster Job
- 保持Result边界和确定性

**时间投入**: ~1.5小时

---

### advanced_production/ - 高级生产主题

**学习重点**：生产环境的高级能力

| 主题 | 文件 | 场景 | 代码量 |
|------|------|------|--------|
| 监控 | `stage1_monitoring_poc.py` | Pipeline监控 | ~400行 |
| 治理 | `stage2_governance_poc.py` | 数据治理 | ~450行 |
| 流式 | `stage3_streaming_poc.py` | 实时流处理 | ~500行 |
| 合规 | `stage4_compliance_cost_poc.py` | 合规+成本 | ~380行 |
| 特征工程 | `stage5_feature_store_poc.py` | 特征存储 | ~420行 |

**时间投入**: ~3小时

---

## 🎓 学习建议

### 新手路径 (第1-4周)

**Week 1**: foundations/
- 理解DI、Result、Effect核心概念
- 每天1-2个例子，边看边运行

**Week 2**: dsl_and_pipelines/
- 深度理解Spec/Plan/Runner协议 ⭐最重要
- pipeline.py 至少看3遍，动手修改

**Week 3**: data_ingestion/ + cdc_and_pit/
- 理解数据接入
- 深度学习CDC/PIT，这是量化的核心

**Week 4**: quant_scenarios/
- 运行 quant_daily_e2e.py
- 理解端到端流程

### 进阶路径 (第5-8周)

**Week 5-6**: data_fusion/ + governance_and_quality/
- 数据融合和治理

**Week 7**: orchestration/
- 学习生产编排

**Week 8**: advanced_production/
- 高级生产主题

### 专家路径

- 深入研究 [docs/ssot/](../docs/ssot/) 设计文档
- 阅读 ADR-034 (Pipeline DSL), ADR-035 (Adapter Contract)
- 贡献新的量化场景示例

---

## 📊 覆盖度矩阵

### 核心API覆盖 (100%)

| API | 基础例子 | 量化场景应用 | 状态 |
|-----|----------|--------------|------|
| Injector | injector_basics.py | 所有Pipeline | ✅ |
| Result[E,T] | result_basics.py | 数据校验，错误处理 | ✅ |
| Effect[R,E,T] | effect_basics.py | PIT查询，延迟计算 | ✅ |
| Computation | computation_basics.py | Pipeline Step | ✅ |
| PipelineSpec | pipeline.py | 所有量化场景 | ✅ |
| Spec/Plan/Runner | pipeline.py | quant_daily_e2e.py | ✅ |

### 量化场景覆盖

| 场景 | 例子 | 数据源 | 频率 | 状态 |
|------|------|--------|------|------|
| A股日频 | quant_daily_e2e.py | MySQL | 日 | ✅ |
| A股分钟 | a_share_minute_poc.py | DolphinDB | 分钟 | ✅ |
| A股Tick | a_share_tick_snapshot_poc.py | Redis | Tick | ✅ |
| 基本面PIT | a_share_fundamental_pit_poc.py | RDBMS | 季度 | ✅ |
| CDC/PIT | cdc_pit_poc.py | MySQL Binlog | 实时 | ✅ |
| 多源融合 | multi_source_fusion_poc.py | 多源 | 混合 | ✅ |
| 数据治理 | data_map_quality_lineage_poc.py | - | - | ✅ |
| 实时流 | stage3_streaming_poc.py | Kafka | 实时 | ✅ |

---

## 🔧 技术栈

### 核心依赖
- `di-effect-core`: DI、Result、Effect核心
- `di-effect-data`: Pipeline DSL、CDC/PIT
- `di-effect-dataeng`: 数据工程扩展

### 数据源
- MySQL/PostgreSQL (RDBMS)
- Redis (快照)
- DolphinDB (时序数据库)
- 对象存储 (S3/OSS)

### 编排系统
- Airflow
- Dagster
- 本地Runner

---

## 📖 参考文档

### 核心设计文档
- [docs/ARCHITECTURE.md](../docs/ARCHITECTURE.md) - 架构总览
- [docs/ssot/guides/data-platform/02_OVERVIEW.md](../docs/ssot/guides/data-platform/00_INTRO/02_OVERVIEW.md) - Dao→Fa→Shu→Yong
- [docs/ssot/guides/data-platform/13_SPEC_PLAN_RUNNER.md](../docs/ssot/guides/data-platform/13_SPEC_PLAN_RUNNER.md) - Spec/Plan/Runner协议

### ADR (Architecture Decision Records)
- ADR-023: Result类型定义
- ADR-028: 错误通道策略
- ADR-034: Pipeline DSL规范 ⭐
- ADR-035: 编排适配器契约 ⭐

### API文档
- [packages/di-effect-core/](../packages/di-effect-core/)
- [packages/di-effect-data/](../packages/di-effect-data/)

---

## 💡 最佳实践

### 1. Pipeline设计
```python
# ✅ 好的设计：明确的Spec声明
@pipeline('a_share_daily')
.schedule('0 2 * * *')
.retries(3)
.timeout_s(1800)
.metadata({
    'owner.team': 'quant-platform',
    'data.domain': 'market-data',
    'run.context.required': True,
})
```

### 2. 错误处理
```python
# ✅ 业务错误用Result
def validate_price(price: float) -> Result[str, float]:
    if price < 0:
        return Failure(error='Price cannot be negative')
    return Success(value=price)

# ✅ 平台错误用Exception
def connect_db() -> Connection:
    if not connection_available():
        raise ConnectionError('Database unavailable')
    return connection
```

### 3. CDC/PIT使用
```python
# ✅ 正确：使用PIT避免未来函数
pit_price = query_pit(symbol='600000.SH', as_of='2023-01-15')

# ❌ 错误：直接查最新值（未来函数）
latest_price = query_latest(symbol='600000.SH')
```

---

## 🤝 贡献指南

### 添加新例子

1. **选择合适的目录**
   - 核心概念 → foundations/
   - Pipeline相关 → dsl_and_pipelines/
   - 量化场景 → quant_scenarios/

2. **命名规范**
   - 描述性名称：`a_share_daily_pipeline.py`
   - 避免数字前缀：❌ `01_pipeline.py`

3. **文件结构**
```python
\"\"\"简短描述

详细说明：
- 概念：核心概念
- 依赖：前置例子
- 场景：业务场景
- 运行：python -m examples.category.filename
\"\"\"

# Imports
# Constants
# Functions/Classes
# main()
if __name__ == '__main__':
    main()
```

4. **代码质量**
   - 100-500行为宜
   - 详细注释
   - 可独立运行
   - 真实业务场景

---

## ❓ FAQ

**Q: 我应该从哪里开始？**
A: 从 `foundations/injector_basics.py` 开始，按照学习路径图谱顺序学习。

**Q: 必须学完foundations才能看量化场景吗？**
A: 建议先学foundations和dsl_and_pipelines，理解核心概念后再看量化场景会更容易理解。

**Q: quant_daily_e2e.py太长了（1940行），怎么学？**
A: 这是完整的生产级代码。建议先看前200行理解结构，然后分段学习：数据接入→CDC→PIT→因子→输出。

**Q: 为什么强调CDC/PIT？**
A: 量化回测必须避免未来函数。PIT（Point-in-Time）确保你只使用历史上某时点真实可得的数据，这是量化的核心要求。

**Q: 例子太多了，有快速路径吗？**
A: 快速路径（~8小时）：
1. foundations/injector_basics.py (30min)
2. foundations/result_basics.py (30min)
3. dsl_and_pipelines/pipeline.py (1h)
4. cdc_and_pit/cdc_pit_poc.py (2h)
5. quant_scenarios/quant_daily_e2e.py (4h)

**Q: 如何运行需要外部依赖的例子（MySQL/Redis/DolphinDB）？**
A: 检查examples目录下的 `.env.integration.example`，配置相应的连接信息。或使用Docker快速启动依赖。

---

## 📞 获取帮助

- **Issues**: https://github.com/cfi-data-foundation/di-effect/issues
- **Docs**: [docs/](../docs/)
- **SSOT**: [docs/ssot/](../docs/ssot/)

---

**总计**: 53个例子 | ~7000+行代码 | 覆盖从入门到生产的完整路径

祝学习愉快！🚀
