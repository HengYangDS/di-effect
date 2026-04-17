# Proposal: Land Tao System Kernel Phase 7 (Self-Repair Loop)

## Rationale

**Phase 7: Self-Repair Loop** 是 Tao 系统落地的最后阶段。它通过集成 `Chronicle` 运行时和 `Inscription Ledger`，在仓库内建立一个永久的自我修复反馈环。任何偏离治理契约（包拓扑、文档规范、工作流准则）的行为都将被 Chronicle 捕获并触发自动修复或阻塞性报告。

---

## Scope

- **Chronicle Integration**: 激活 `di_effect_tooling.repo.chronicle` 运行时作为治理命令的元数据基底。
- **Inscription Integrity**: 实施对 `system/inscription_ledger.toml` 的完整性校验。
- **Auto-Healing Gates**: 将现有的 `check_*` 脚本演进为支持 `--heal` 模式的 Chronicle 兼容工具。

---

## Impact

- **Sustainability**: 确保仓库在长期演进中不会再次发生熵增。
- **Reliability**: 治理规则从静态检查变为动态反馈环。
