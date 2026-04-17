# Design: Stabilize Markdown Frontmatter And GitLab Compat

---

## Context

This change spans two operational surfaces. First, the repo `format_markdown` helper wraps
`mdformat`, so frontmatter preservation has to happen inside that wrapper before third-party
formatting runs. Second, hosted GitLab compatibility jobs share a bootstrap block in the tracked
template, so the legacy arm64 `duckdb` constraint has to live in the bootstrap path rather than in
ad hoc retry procedures.

The change adds no new public capability owner. It extends existing document lifecycle and proof
lane execution contracts with narrower, testable safeguards.

---

## Goals / Non-Goals

**Goals:**

- preserve valid leading YAML frontmatter through repo markdown formatting
- eliminate the known cold-cache `duckdb` source-build long tail on GitLab arm64 Python 3.7/3.8
- keep the rest of the Python compatibility matrix and local tool behavior unchanged

**Non-Goals:**

- widen or shrink runtime Python support
- change published package metadata for all downstream `duckdb` consumers
- replace `mdformat`, `uv`, or the hosted CI provider

---

## Official vs Repo-Local Boundary

- Official OpenSpec surfaces reused:

  - `openspec new change`
  - `openspec validate --changes`

- Repo-local extensions retained:

  - `di_effect_tooling.docs.mdformat.format_markdown` as the canonical wrapper around `mdformat`
  - `scripts.sync.sync_ci_templates` and `scripts.checks.check_ci_template_consistency` for hosted CI generation and drift proof

- Rejected parallel workflow:

  - broadening package-level `duckdb` version policy for every consumer was rejected because the
    problem is one hosted CI bootstrap tail on specific GitLab arm64 legacy lanes, not a general
    runtime compatibility failure

---

## Decisions

- Protect and restore frontmatter before and after `mdformat` instead of trying to repair the output
  later. Once `mdformat` has already reinterpreted the block as headings, post-processing no longer
  has enough structure to reconstruct the original metadata safely.
- Scope the `duckdb` pin to GitLab arm64 Python 3.7/3.8 bootstrap only. That keeps the fix aligned
  to the observed failure mode and avoids shrinking the dependency range for unaffected local or
  hosted environments.
- Store the constraint overlay under `.config/requirements/` so it remains a native pip/uv text
  surface while satisfying the repository format-selection policy.

---

## Risks / Trade-offs

- The CI bootstrap now carries one lane-specific dependency pin.
  Mitigation: keep it tracked in a dedicated file, limit it to `aarch64|arm64` plus Python 3.7/3.8,
  and validate template drift through tests and hosted CI checks.
- Leading `---` blocks with a later closing `---` are treated as frontmatter by the wrapper.
  Mitigation: keep detection limited to the file-start block only and cover the missing-closing case
  explicitly in regression tests.

---

## Migration Plan

- add the frontmatter protection helper and regression tests
- add the GitLab arm64 legacy compat constraints overlay and sync `.gitlab-ci.yml`
- refresh the compliance report and validate the active OpenSpec change
- monitor the next hosted `dev` and `master` pipelines for the constrained legacy compat lanes

---

## Open Questions

- If future `duckdb` releases restore stable arm64 wheels for Python 3.7/3.8, the GitLab-specific
  constraint can be retired after hosted proof confirms the long tail is gone.
