# Tasks: Fix Hosted Docs Markdownlint Bootstrap

---

## Status

- State: implemented
- Progress: 22/22 completed
- Last Updated: 2026-05-12

---

## Change Preparation

- [x] 0.1 Classify the hosted docs failure as command-resolution drift rather than markdown content
  drift.
- [x] 0.2 Route the invariant to `proof-lane-execution`.
- [x] 0.3 Confirm local closeout must run the rendered hosted docs job, not only focused markdown
  checks.

---

## Implementation

- [x] 1.1 Resolve markdownlint commands through shared npx command discovery.
- [x] 1.2 Preserve local executable preference while adding tracked npx fallback behavior.
- [x] 1.3 Tighten required npx command resolution with a non-optional type contract.
- [x] 1.4 Initialize docs job artifacts before hosted docs checks.
- [x] 1.5 Record the hosted docs emulator gate in CI docs and the CI drift triage skill reference.
- [x] 1.6 Repair copied linked-worktree git metadata during hosted GitLab local emulation.
- [x] 1.7 Make hosted changed-path filters fail closed instead of swallowing git failures.
- [x] 1.8 Align GitLab cache initialization with declared `cli_commands.json` cache paths.
- [x] 1.9 Add a command-plane changed-scope path projection for shell gates consuming frontloaded
  governance facts.
- [x] 1.10 Carry GitLab local governance-facts scope into rendered hosted docs-job emulation.
- [x] 1.11 Harden pip/uv bootstrap warnings with early cache initialization, explicit uv link mode,
  and no deprecated pip python-version-warning flag.
- [x] 1.12 Re-own restored GitLab cache directories before pip bootstrap.
- [x] 1.13 Make optional lychee checks use a quiet executable probe with explicit skip fallback.

---

## Validation

- [x] 2.1 Add focused regression tests for markdownlint command construction and shared npx command
  resolution.
- [x] 2.2 Add hosted CI template regression tests for linked-worktree repair, cache path alignment,
  and fail-closed changed-path filters.
- [x] 2.3 Add regression coverage for frontloaded docs scope and warning-hardening CI bootstrap.
- [x] 2.4 Add regression coverage for quiet optional lychee fallback.
- [x] 2.5 Run the rendered hosted GitLab docs job locally.

  Evidence:

  - `./di-effect ci gitlab-local --pipeline-file .gitlab-ci.yml --job docs`
  - Result: `PASS docs`
  - Markdownlint evidence: `markdownlint-cli2 v0.16.0`, 18 file(s), 0 error(s).
  - Warning classification: remaining `xdg-utils` manpage `update-alternatives` message is external
    Debian package post-install noise; optional `lychee` absence is an explicit skipped
    non-mandatory check.

- [x] 2.6 Run local closeout gates including GitLab local `ci_fast` and GitHub `act` fast.

  Evidence:

  - `./di-effect ci gitlab-local --pipeline-file .config/ci/gitlab-ci.local.yml --job ci_fast`
  - Result: `PASS ci_fast`, `881 passed`.
  - `./di-effect ci act --job ci-fast`
  - Result: job succeeded, `881 passed`.
  - GitLab log evidence: MCP smoke client re-exec used
    `/builds/cfi-data-foundation/di-effect/var/venvs/mcp/bin/python`.
  - GitHub act warning classification: remaining `actions/setup-python@v5` `punycode` deprecation
    comes from the action/runtime stack, not a repository bootstrap failure.
