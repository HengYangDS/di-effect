# Design: Stabilize hosted proof-lane follow-ups

## Context

Current `dev` already carries the compatible hosted MCP smoke preparation fix, but the surrounding
hosted GitLab proof lanes still expose a few narrow regressions:

1. the policy lane can advertise artifact paths that do not exist when optional generators skip;
1. shared hosted GitLab validation can fail in hosted CI when `glab` is unusable and the only
   remaining fallback is Docker-backed `gitlab-ci-local`;
1. the non-scheduled docs lane still runs repository-wide Markdown integrity gates; and
1. the GitLab policy lane depends on `actionlint` through shared hosted-CI validation without
   ensuring it is installed first.

The right move is to repair the current `dev` surfaces directly instead of replaying the larger
shared branch stack.

______________________________________________________________________

## Decisions

1. Keep the change independent of the shared convergence branch.
   The fixes target current `dev` only and use a new OpenSpec delta instead of reusing the active
   shared-branch change folder.
1. Seed hosted policy artifact paths before optional generators run.
   Placeholder files keep GitLab artifact publication stable without forcing unrelated generators to
   emit synthetic payloads.
1. Treat hosted `validator=auto` fallback as skippable only for unavailable CI-safe backends.
   Hosted CI should not auto-select Docker-backed `gitlab-ci-local` unless Docker is actually
   usable there; explicit validator requests still keep their existing failure semantics.
1. Limit non-scheduled hosted docs proof to changed documentation paths.
   Scheduled audits remain full-repository, while change-scoped proof should only pay for changed
   Markdown/reStructuredText paths and skip when none changed.
1. Bootstrap `actionlint` in the GitLab policy lane.
   The policy lane can invoke shared hosted GitHub workflow validation, so it needs the GitHub
   validator runtime available before policy execution starts.

______________________________________________________________________

## Consequences

- Hosted GitLab proof lanes become more resilient without changing local developer commands.
- The docs lane stops tripping over unrelated baseline debt during change-scoped verification.
- Hosted CI reports an intentional skip when no CI-safe GitLab validator backend exists instead of
  presenting that environment limitation as a product defect.
- The fix remains cross-platform at the project-script layer because the new logic stays in Python;
  the shell snippets remain confined to Linux GitLab CI templates that already target Linux
  runners.
