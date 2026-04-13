# Tool Capability Contract (OpenSpec)

- **Status**: Active
- **Last Updated**: 2026-03-21

## 目的

本文件定义 OpenSpec 在本项目中的唯一能力边界、调用路径与验收标准。

______________________________________________________________________

## 范围与定位

1. OpenSpec 是唯一 SDD 工具链入口。
1. 规范治理依赖 OpenSpec CLI + 仓库内规范检查脚本。
1. 不再保留外部 drift adapter 作为活动执行链路。

______________________________________________________________________

## 调用路径

1. CLI 主入口：`openspec` 或 `npx @fission-ai/openspec`。
1. 仓库探针入口：`python -m scripts.run.run_spec_toolchain_probe`。
1. MCP 入口：`openspec` 暴露 `openspec`、`spec_bridge_status`、`spec_toolchain_probe`。

______________________________________________________________________

## 禁行模式

1. 禁止在活动链路中重新引入非 OpenSpec 的 SDD 工具执行步骤。
1. 禁止在关键门禁流程中依赖临时/私有的外部规范适配脚本。

______________________________________________________________________

## 验收标准

1. `run_spec_toolchain_probe` 仅包含 OpenSpec + repo spec delta gate，且输出 `status=pass`。
1. `check_agentic_toolchain_runtime` 通过，且运行时镜像/compose 不包含已移除的外部 drift adapter 服务。
1. MCP smoke（`openspec`）可发现并调用 OpenSpec 相关工具。

______________________________________________________________________

## 证据命令

```bash
python -m scripts.run.run_spec_toolchain_probe --report-json var/artifacts/openspec/spec_toolchain_probe.live.json --continue-on-failure
python -m scripts.checks.check_agentic_toolchain_runtime
python -m di_effect_tooling.mcp smoke --use-ai-config --servers openspec --timeout 20
```
