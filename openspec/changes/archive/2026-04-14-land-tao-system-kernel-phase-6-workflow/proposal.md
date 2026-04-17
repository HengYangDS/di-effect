# Proposal: Land Tao System Kernel Phase 6 (Workflow & Runtime Convergence)

## Rationale

**Phase 6: Workflow & Runtime Convergence** 旨在标准化仓库的突变路径和运行时环境。通过强制使用 `git worktree` 和 Docker 容器，消除由于环境不一致带来的“在我的机器上能运行”问题，并简化多任务并行的隔离性。

---

## Scope

- **Worktree Substrate**: 标准化 `task/*` 分支与本地 `worktree` 的映射。
- **Docker-First Runtime**: 更新 `justfile` 和环境引导脚本，优先使用 Docker 容器执行测试和任务。
- **Tooling Retirement**: 逐步退役依赖本地全局环境的旧工具（如 YouTrack 插件、特定的 pyenv 路径）。

---

## Impact

- **Developer Experience**: 显著降低环境搭建成本，任务切换零冲突。
- **Consistency**: 所有 CI/CD 环境与本地开发环境完全对齐。
