# Design: Scope proof lanes to CI diffs

## Context

Hosted CI already computes provider-specific base/head refs for policy and documentation proof.
This change reuses that same diff boundary for two remaining whole-repository validation surfaces:

- hosted `precommit`
- raw `gitleaks` binary scans

The slice intentionally leaves the current OpenSpec MCP smoke bootstrap path unchanged so it stays
compatible with the live `proof-lane-execution` requirement already accepted on `dev`.

---

## Decisions

### Generate a changed-files manifest for hosted pre-commit lanes

Hosted `precommit` jobs now build `var/tmp/precommit/changed-files.txt`, export
`DI_EFFECT_CHANGED_FILES_MANIFEST`, and call `python -m scripts.run.run_scoped_pre_commit` with the
fast config.

Why:

- it reuses the repository's existing scoped pre-commit entrypoint
- it avoids introducing provider-specific wrapper scripts
- it keeps the change cross-platform at the project-script layer because only hosted CI shell
  fragments change

### Restrict raw gitleaks scans to the resolved commit range

Hosted `gitleaks` jobs keep the pre-commit hook invocation, but the raw binary now runs with
`--source . --log-opts` over `base..head`, falling back to the current commit when no base ref is
available.

Why:

- it removes whole-repository baseline coupling from the raw binary scan
- it still preserves a deterministic fallback for branch roots and shallow provider history

### Keep MCP smoke tokens unchanged in this slice

The CI template consistency policy continues to require the current repo-local MCP smoke bootstrap
commands.

Why:

- current live specs on `dev` still require that exact bootstrap path
- switching MCP smoke commands would mix two independent behavior changes into one slice

---

## Validation Plan

- sync generated GitHub and GitLab CI files
- run targeted CI-template consistency and sync tests without the global coverage gate
- run OpenSpec change completeness after the active change is scaffolded
