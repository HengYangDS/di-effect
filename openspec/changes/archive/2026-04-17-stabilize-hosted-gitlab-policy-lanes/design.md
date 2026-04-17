# Design: Stabilize hosted GitLab policy lanes

---

## Context

Hosted GitLab proof already owns diff resolution, artifact seeding, and repo-local tool bootstrap.
This slice keeps that ownership and closes three clean-runner gaps that are currently outside the
local emulator signal:

- MCP runtime bootstrap omitted one unpublished repo-local dependency
- hosted `precommit` placed transient caches under repo-root `.cache/*`
- hosted `gitleaks` lacked the approved false-positive fingerprints for policy registry keys
- hosted MCP smoke forwarded repo-specific diff-scope flags into the generic CLI unchanged
- MCP service-evidence scope overreached into local YouTrack wrapper helpers while missing
  normalized `.config/tooling/mcp/*` paths after git diff normalization

---

## Goals / Non-Goals

**Goals:**

- make hosted GitLab `policy`, `precommit`, and `gitleaks` proof deterministic from repository
  state alone
- keep the fix inside tracked repo-local runtime and CI surfaces
- preserve strict proof behavior while removing false bootstrap failures

**Non-Goals:**

- introduce a GitLab-only wrapper workflow outside the tracked proof lanes
- publish internal packages externally just to satisfy hosted CI
- redesign the broader MCP packaging model in this slice

---

## Official vs Repo-Local Boundary

- Official OpenSpec surfaces reused:

  - `openspec new change`
  - `openspec status --change ...`
  - `openspec instructions ...`

- Repo-local extensions retained:

  - `.config/tooling/mcp/runtime.toml` remains the tracked MCP runtime override surface
  - `.gitlab-ci.yml` remains the hosted GitLab execution surface currently consumed by the runner
  - `.gitleaksignore` remains the approved false-positive allowlist

- Rejected parallel workflow:

  - do not create a GitLab-only bootstrap wrapper or publish `di-effect-contracts` externally;
    the repository already has the correct local authority surfaces and only needs them completed

---

## Decisions

- Add `di-effect-contracts` to the tracked MCP runtime `repo_packages` set so hosted
  `sync_local_mcp_config --ensure-venv` installs the local package before `di-effect-tooling` and
  `di-effect-cli`.
- Keep hosted pip and uv caches under `var/cache/*` in `.gitlab-ci.yml` so runner-created package
  archives do not appear as repo-visible inputs to governance checks.
- Record the approved policy-registry gitleaks fingerprints in `.gitleaksignore` instead of
  weakening the global gitleaks rule set or excluding the whole registry path.
- Keep `run_youtrack_admin_recovery.py` on a private helper entrypoint and call it directly; do not
  use a public/private alias shim.
- Make `scripts/run/run_mcp_smoke.py` consume `--required-services-from-diff`, `--base`, and
  `--head` itself, derive the generic server list from changed paths, and only forward supported
  arguments to `di_effect_tooling.mcp smoke`.
- Keep MCP service-evidence scope focused on real MCP/runtime contract surfaces by recognizing the
  normalized `config/tooling/mcp/*` path form and excluding local `run_youtrack_*` wrapper-only
  helper scripts from hosted live-service requirements.

---

## Risks / Trade-offs

- `.gitlab-ci.yml` is already out of sync with `.config/ci/gitlab-ci.yml.template`; this slice
  fixes the live hosted surface first and leaves template parity as explicit follow-up residue.
- Fingerprint ignores stay commit-specific. New false positives with different fingerprints will
  still require review instead of being silently suppressed.
- Hosted proof no longer uses local YouTrack wrapper-only edits as a proxy for live provider smoke.
  Direct provider/runtime surfaces under `tools/youtrack/`, `work_tracking/`, and generic
  `run_work_tracking_*` entrypoints remain covered.

---

## Migration Plan

- land the runtime, CI, allowlist, helper-name, and MCP diff-scope fixes together
- validate locally with targeted MCP bootstrap, gitleaks, and fast pre-commit checks
- publish the follow-up and confirm hosted GitLab `policy`, `precommit`, and `gitleaks` lanes pass
- reconcile `.gitlab-ci.yml` template drift in a separate change if the live and generated surfaces
  still need to converge

---

## Open Questions

- Should the pre-existing `.gitlab-ci.yml` template drift be folded into a follow-up proof-lane
  change once this hosted failure is cleared?
- If hosted runners continue to hit intermittent PyPI timeouts, do we need explicit network retry
  hardening in addition to the cache-path fix?
