# Design: Retire empty exception shells

______________________________________________________________________

## Context

The repository still tracks empty exception registries and an empty doc-size exemption file even
though they no longer suppress any live waivers. That keeps shell governance surfaces alive after
the underlying debt is already gone.

______________________________________________________________________

## Goals / Non-Goals

**Goals:**

- Remove tracked exception registries and exemption files that carry zero live entries.
- Keep format-selection and section-governance loaders operational without requiring empty
  placeholder files at their default paths.
- Refresh docs and generated governance mapping so the official surface no longer advertises empty
  waiver shells as required artifacts.

**Non-Goals:**

- Change the underlying format, section-governance, or doc-size rule sets.
- Remove support for explicitly configured custom exception registries when a future waiver is
  genuinely needed.
- Expand `.txt` usage beyond the already-governed requirement/snapshot/runtime surfaces.

______________________________________________________________________

## Decisions

- Treat a missing default `format_exceptions.toml` registry as "no active format exceptions" when
  `format_selection.toml` has no explicit `txt.allowed_files`.
- Treat a missing default `section_governance_exceptions.toml` registry as "no active section
  waivers"; a missing non-default custom registry remains a configuration issue.
- Treat a missing `docs/.size_exemptions.txt` file as an empty path-exemption set and delete the
  tracked empty shell.
- Remove stale doc and governance-map references so required-surface inventories only list active
  policy files.

______________________________________________________________________

## Risks / Trade-offs

- [Risk] Optional-registry handling could mask a broken custom path. -> Mitigation: only tolerate a
  missing file for the default path; keep custom missing paths as errors.
- [Risk] Generated governance docs may still list retired files. -> Mitigation: regenerate the
  governance mapping in the same change.
- [Risk] Format-selection docs may drift from actual `.txt` policy. -> Mitigation: tighten the
  policy text and refresh the guide in the same batch.

______________________________________________________________________

## Migration Plan

1. Delete the empty tracked exception registries, sidecars, and doc-size exemption shell.
1. Update loaders, config layout policy, and docs so missing default waiver files mean zero
   exceptions.
1. Regenerate governance artifacts and run full policy validation.
