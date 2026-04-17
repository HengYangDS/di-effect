# Design: Audit forbidden remote branch publication residue

## Context

The branch-promotion model is already explicit:

- `task/*` is local execution state
- `integration/*` is local proof state
- `submit/*` is the only developer-publishable remote review branch

That model is enforced on new publication through the shared evaluator and pre-push hook. The
missing surface is historical audit: once a forbidden branch role already exists in locally tracked
remote refs, contributors need a local-first way to identify it and clean it up.

---

## Decisions

### 1. Put branch-role residue classification in the package layer

The new logic lives in
`di_effect_tooling.repo.branch_promotion.remote_audit`. That keeps branch-role classification under
the same package that already owns publication and promotion policy, instead of duplicating
branch-prefix logic inside a script.

### 2. Reuse the canonical publication evaluator for issue text

The audit helper derives issue text from
`collect_push_publication_violations(local_branch='', remote_branch=...)`. That keeps remediation
language aligned with the tracked publication policy and avoids a third wording dialect around
local-only branches.

### 3. Audit local remote-tracking refs only

The helper reads `refs/remotes/<remote>/*` via `git for-each-ref`. It does not fetch, prune, or
delete anything. This keeps the workflow local-first and offline-safe, while still surfacing the
canonical cleanup command for the operator to run explicitly.

### 4. Keep the script entrypoint thin

`python -m scripts.git.audit_forbidden_remote_branches` is only responsible for CLI options, JSON
serialization, summary rendering, and `--strict` exit semantics. All branch-role decisions stay in
the package layer.

---

## Consequences

- The repository gains a local proof surface for “why is there still a remote `task/*` branch?”
- Historical residue becomes reviewable without requiring GitLab UI or network mutation.
- Cleanup remains explicit and reversible because the audit never deletes or rewrites refs on its
  own.
