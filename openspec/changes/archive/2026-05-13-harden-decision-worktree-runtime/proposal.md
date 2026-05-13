# Proposal: Harden Decision And Worktree Runtime Binding

---

## Why

Two decision-governance mechanisms still need runtime hardening.

First, `di-effect repo task-worktree create` can run from the primary checkout while initializing a
linked task worktree. The post-create commands run with `cwd` set to the linked worktree, but the
inherited wrapper environment can still point `DI_EFFECT_REPO_ROOT`, `PYTHONPATH`, or
`DI_EFFECT_PYTHON` at the primary checkout. That makes the target command re-enter the wrong module
root and fail with a current-checkout activation error.

Second, `di-effect docs decision update` owns semantic ADR/DEC version writes. It already guards
source version, dry-run, and evidence quality, but its generated Markdown must also stay canonical.
Decision authority should not require manual cleanup after the authoring command runs.

---

## What Changes

In scope:

- Bind task-worktree post-create commands to the target worktree runtime environment.
- Clear inherited current-interpreter bindings so the target worktree wrapper chooses its own host
  environment.
- Keep decision update output canonical: no trailing frontmatter whitespace, a blank line between
  frontmatter and H1, and normalized `Decision Change Ledger` table rows.
- Record the mechanized DEC version changes and refresh generated decision artifacts.

Out of scope:

- Changing task branch naming, closeout semantics, or GitLab projection rules.
- Replacing ADR/DEC prose authoring with generated rationale.
- Changing the existing semantic version, source-version, or evidence-quality rules.

---

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `control-plane-coordination`: subject=task-worktree-post-create-runtime; reuse=extend;
  change=task-worktree post-create commands MUST execute through the target worktree command-plane
  runtime rather than inherited primary-checkout bindings; facet:surface=cli;
  facet:lifecycle=runtime,validation; facet:authority=repo-local
- `document-lifecycle`: subject=decision-update-canonical-rendering; reuse=extend;
  change=decision update MUST emit canonical frontmatter and ledger table formatting when advancing
  ADR/DEC semantic versions; facet:surface=docs,cli; facet:lifecycle=authoring,validation;
  facet:authority=repo-local

If one work item spans multiple independent live capability invariants, split it into separate
changes or separately classified change units before implementation.

---

## Evidence Plan

- Focused worktree post-create command tests for target-root environment binding.
- Focused decision update tests for canonical frontmatter and ledger rendering.
- Real `di-effect repo task-worktree create` reuse run from the task worktree.
- ADR/DEC metadata, artifacts, integrity, code-link, registry, toctree, ruff, mypy, and changed-scope
  validation before closeout.
