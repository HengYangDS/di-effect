# Governance Mapping

- Source: subject-native policy routing
- Subjects: 10
- Contracts: 10
- Transitions: 30
- Principles: 11
- Active exceptions: 1

---

## Subjects

| Subject              | Contract                | Owner                                                                                                                                                                                                                  | Proof sets                                                                  |
| -------------------- | ----------------------- | ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | --------------------------------------------------------------------------- |
| `repo.kernel`        | `kernel-governance`     | `system/**`                                                                                                                                                                                                            | `principle-registry-validate`, `principle-coverage-validate`                |
| `repo.openspec`      | `openspec-truth`        | `openspec/specs/**`, `openspec/changes/**`, `openspec/config.yaml`, `openspec/schemas/**`                                                                                                                              | `spec-deltas`, `openspec-change-completeness`, `openspec-artifact-paths`    |
| `repo.mcp`           | `mcp-assembly`          | `.config/tooling/mcp/**`, `tools/mcp/**`, `packages/di-effect-tooling/src/di_effect_tooling/mcp/**`                                                                                                                    | `mcp-render-contract`                                                       |
| `repo.work`          | `work-control`          | `.config/tooling/repo/work_tracking*`, `packages/di-effect-tooling/src/di_effect_tooling/work_tracking/**`                                                                                                             | `work-tracking-provider-contract`, `work-tracking-static`                   |
| `repo.runtime`       | `runtime-shells`        | `.githooks/**`, `justfile`, `tools/**`, `.config/ci/**`, `.gitlab-ci.yml`, `.github/**`                                                                                                                                | `execution-boundary`, `cross-platform-fast`                                 |
| `repo.collaboration` | `collaboration-runtime` | `AGENTS.md`, `.config/tooling/control_plane/**`, `rules/agents/**`, `skills/**`, `packages/di-effect-cli/src/di_effect_cli/control_plane/**`, `packages/di-effect-tooling/src/di_effect_tooling/repo/control_plane/**` | `agent-backend-contract`, `execution-boundary`, `handoff-recovery-contract` |
| `repo.docs`          | `docos-governance`      | `docs/_meta/**`, `docs/**`, `rules/**`, `README.md`                                                                                                                                                                    | `doc-fast`, `doc-registry-sync`                                             |
| `repo.policy`        | `repoos-governance`     | `.config/tooling/repo/**`, `.config/tooling/automation/**`                                                                                                                                                             | `policy-local`, `policy-full`                                               |
| `repo.proof`         | `proof-fabric`          | `tests/**`, `docs/guides/reference/runbook-registry.md`, `packages/di-effect-tooling/src/di_effect_tooling/**/checks/**`                                                                                               | `policy-local`, `type-fast`                                                 |
| `repo.capability`    | `capability-landscape`  | `packages/**`, `examples/**`, `resources/**`                                                                                                                                                                           | `resource-schema`, `type-fast`                                              |

---

## Principles

| Principle                     | Subjects                                                                   | Proof sets                                                              |
| ----------------------------- | -------------------------------------------------------------------------- | ----------------------------------------------------------------------- |
| `identity-invariant`          | `repo.openspec`, `repo.docs`, `repo.policy`, `repo.mcp`, `repo.capability` | `principle-registry-validate`, `mcp-render-contract`, `resource-schema` |
| `ownership-invariant`         | `repo.kernel`, `repo.openspec`, `repo.docs`, `repo.policy`, `repo.work`    | `principle-coverage-validate`, `work-tracking-static`                   |
| `projection-invariant`        | `repo.docs`, `repo.policy`, `repo.mcp`, `repo.proof`                       | `doc-registry-sync`, `mcp-render-contract`                              |
| `function-preservation`       | `repo.openspec`, `repo.capability`, `repo.proof`                           | `spec-deltas`, `type-fast`                                              |
| `structural-compression`      | `repo.capability`, `repo.proof`, `repo.collaboration`                      | `type-fast`, `policy-local`                                             |
| `explicit-contracts`          | `repo.capability`, `repo.mcp`, `repo.runtime`, `repo.collaboration`        | `execution-boundary`, `mcp-render-contract`, `type-fast`                |
| `proof-first-quality`         | `repo.proof`, `repo.capability`, `repo.collaboration`                      | `spec-deltas`, `doc-fast`, `type-fast`                                  |
| `evidence-first-optimization` | `repo.capability`, `repo.proof`, `repo.runtime`                            | `policy-local`, `type-fast`                                             |
| `semantic-fidelity`           | `repo.docs`, `repo.policy`, `repo.collaboration`                           | `doc-fast`, `agent-backend-contract`                                    |
| `tool-first`                  | `repo.policy`, `repo.proof`, `repo.runtime`                                | `principle-registry-validate`, `principle-coverage-validate`            |
| `exception-discipline`        | `repo.kernel`, `repo.policy`                                               | `principle-registry-validate`, `principle-coverage-validate`            |

---

## Active Exceptions

| Exception                              | Subject       | Contract            | Stage     |
| -------------------------------------- | ------------- | ------------------- | --------- |
| `tool-first.external-backend-adoption` | `repo.policy` | `repoos-governance` | scheduled |
