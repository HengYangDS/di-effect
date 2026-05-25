# Proposal: Remote CI Dependency Evidence

---

## Why

Remote CI diagnostics already capture scheduler stalls such as GitLab pipelines that remain in
`created`. New retained evidence patterns surfaced after retrying stuck pipelines: jobs ran on the
runner, then failed either while fetching external dependencies from PyPI or Debian mirrors, or
inside repo-local OpenSpec MCP smoke after the tool-call timeout budget. Without a structured parser
path and retained smoke logs, those operational facts depend on chat memory and job trace
inspection.

The smallest repair is to extend the existing remote CI evidence lane. This keeps ownership on
`di-effect-ci-runtime-parity-diagnosis` and avoids creating another skill or evidence registry.

---

## What Changes

In scope:

- Extend remote CI JSONL evidence mining from scheduler-only residuals to hosted runtime residuals
  such as dependency fetch failures and OpenSpec MCP smoke timeouts.
- Preserve compact job-level fields such as pipeline id, job id, dependency source, failure pattern,
  smoke phase, timeout budget, retry action, and recovered status.
- Scope hosted OpenSpec MCP smoke to the OpenSpec service, retain MCP smoke logs as CI artifacts,
  and make timeout failures name the server, phase, and log path.
- Add proof, spec, and reference guidance for the new evidence shape.

Out of scope:

- No new skill, registry, CI provider, marketplace flow, or task authority.
- No runner image rebuild, dependency mirror rollout, or cache policy redesign in this change.
- No change to GitLab branch publication rules.

---

## Capabilities

### New Capabilities

No new capabilities.

### Modified Capabilities

- `agent-surface-contracts`: subject=remote-ci-skill-evidence; reuse=extend; change=route structured
  remote CI runtime residuals to the existing CI runtime parity skill evidence lane;
  facet:surface=skills
- `proof-lane-execution`: subject=hosted-openspec-mcp-smoke; reuse=extend; change=retain hosted
  OpenSpec smoke logs and make timeout diagnostics actionable; facet:surface=cli

---

## Impact

- Affected code/tests:

  - `packages/di-effect-tooling/src/di_effect_tooling/repo/opportunity/evidence/remote_ci.py`
  - `packages/di-effect-tooling/src/di_effect_tooling/mcp/runtime/operations/smoke/run.py`
  - `packages/di-effect-tooling/src/di_effect_tooling/repo/opportunity/skill_evidence.py`
  - `tests/unit/di_effect_tooling/test_mcp_smoke.py`
  - `tests/unit/di_effect_tooling/repo/opportunity/test_skill_evidence.py`
  - `tests/unit/di_effect_tooling/repo/ci/test_gitlab_bootstrap_paths.py`
  - `.config/tooling/mcp/runtime.toml`
  - `.config/ci/github-actions.yml.template`
  - `.config/ci/gitlab-ci.yml.template`
  - `.github/workflows/ci.yml`
  - `.gitlab-ci.yml`
  - `.config/ci/README.md`
  - `.config/tooling/repo/skill_proofs.yaml`
  - `skills/di-effect-ci-runtime-parity-diagnosis/references/ci_runtime_parity_reference.md`
  - `openspec/specs/agent-surface-contracts/spec.md`
  - `openspec/specs/proof-lane-execution/spec.md`

- Interfaces, migrations, or operational risks:

  - Existing scheduler evidence remains in the same JSONL file and report row.
  - The parser stays structured; it does not scrape raw CI logs or call provider APIs.
  - Hosted policy jobs retain bounded MCP smoke logs under `var/tools/mcp/smoke`.
