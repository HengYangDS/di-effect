# Design: CLI Cyclopts Registry Catalog Closure

---

## Context

Cyclopts remains a bounded leaf pilot while Typer remains the active root command-plane framework.
The previous migration updated command registry metadata and pilot policy, but one catalog test
still treated `repo.check.dependencies.optional-extras` as a callable command. Hosted portability
lanes caught that stale expectation because local changed-scope tests did not include the catalog
contract for CLI framework and registry payload edits.

---

## Goals / Non-Goals

**Goals:**

- Make the stale callable expectation correct for migrated Cyclopts pilot commands.
- Ensure changed-scope selection includes the catalog, pilot registration, and policy loader
  contract tests for CLI framework policy changes.
- Ensure command-plane registry payload changes select the focused registry contract tests.

**Non-Goals:**

- Replace Typer globally.
- Add another command-plane authority layer.
- Expand changed-scope selection into a full-suite fallback for config edits.

---

## Official vs Repo-Local Boundary

- Official OpenSpec surfaces reused:

  - The official change lifecycle remains the active proposal, delta spec, validation, and archive
    flow.

- Repo-local extensions retained:

  - Changed-scope test selection remains a repo-local proof-routing helper.
  - CLI framework policy remains under `.config/tooling/repo/cli_framework.toml`.
  - Command-plane registry data remains under the CLI package-owned registry payloads.

- Rejected parallel workflow:

  - A new CI-only workaround is rejected because the defect is proof-routing drift, not hosted
    runner behavior.

---

## Decisions

- Extend existing changed-scope surface mapping instead of adding a separate manifest: the owner is
  still changed-scope target selection, and the affected files are a small stable set.
- Select focused contract tests instead of the whole `di_effect_tooling` unit suite: the catalog,
  Cyclopts pilot, and CLI framework policy tests directly prove the failed invariant.
- Keep the command-kind assertion tied to the canonical command-plane constants, so the test checks
  contract vocabulary rather than raw strings.

---

## Risks / Trade-offs

- Risk: changed-scope runs for CLI framework policy edits become slightly broader. Mitigation: the
  added targets are four focused test files, not a package-wide fallback.

---

## Migration Plan

- Update changed-scope surface target mapping.
- Update the stale catalog test expectation.
- Add changed-scope selection tests for CLI framework policy and registry payload paths.
- Validate focused tests and policy gates before archive and closeout.

---

## Open Questions

- None.
