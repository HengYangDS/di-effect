# Design: Retire empty section-governance baseline shell

______________________________________________________________________

## Context

The repository still tracks `resources/locks/section-governance.baseline.json` even though the
stored summary is entirely zero. Default policy and reporting flows pass that file as a required
baseline only to preserve an empty shell.

______________________________________________________________________

## Goals / Non-Goals

**Goals:**

- Remove the zero-entry tracked section-governance baseline file.
- Stop default policy and governance-reporting flows from depending on that file.
- Preserve explicit custom baseline support for manual regression comparisons.

**Non-Goals:**

- Change section-governance violation semantics or exception behavior.
- Remove the tracked format-compliance diff baseline in the same batch.
- Add a replacement tracked baseline format.

______________________________________________________________________

## Decisions

- Default section-governance policy now leaves `trend_baseline` blank, which disables default
  baseline injection in `run_policy` and weekly reporting.
- Governance-reporting policy keeps a `baseline_path` field for override compatibility, but the
  default value is blank and loads as `None`.
- Full policy execution still fails on live section-governance violations directly; it no longer
  passes a zero summary baseline just to reassert the same zero-debt invariant.
- Explicit CLI or override-provided baseline paths remain supported and continue to surface missing
  files as caller errors.

______________________________________________________________________

## Risks / Trade-offs

- [Risk] Some default reporting flow may still assume a baseline argument is always present. ->
  Mitigation: make weekly-report command assembly conditional and add unit coverage for the no-
  baseline path.
- [Risk] Generated docs and allowlists may drift after removing the tracked file. -> Mitigation:
  refresh sync-generated docs and run full policy validation in the same change.
- [Risk] Future contributors may reintroduce the file to satisfy historical expectations. ->
  Mitigation: update the live proof-baseline spec so zero-entry section-governance baselines retire
  instead of persisting as shells.

______________________________________________________________________

## Migration Plan

1. Remove the tracked zero-entry section-governance baseline file and blank the default baseline
   settings.
1. Update policy/reporting command assembly, allowlists, and tests for optional default baselines.
1. Refresh generated docs and run full policy validation before archiving the change.
