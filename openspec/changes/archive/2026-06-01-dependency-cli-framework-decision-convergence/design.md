# Design: Dependency And CLI Framework Decision Convergence

---

## Context

The repository now has two policy-owned decision tracks:

- Cyclopts is an active leaf-command pilot and a global replacement candidate only after inventory,
  help, completion, exit-code, and benchmark proof.
- Pydantic is an optional runtime-present validation integration owned by
  `di-effect-stdlib[pydantic]`.

Cyclopts already uses structured proof gates in `cli_framework.toml`; Pydantic optionality still
relied on `promotion_requires` text plus owner and lock checks. That made the "optional until proof"
decision weaker than the CLI-framework decision, even though both are runtime-governance boundaries.

## Decisions

### Keep Pydantic optional

As of 2026-06-01, no live core invariant requires mandatory Pydantic. The active posture stays
`optional-runtime-present-validation`, owned by `di-effect-stdlib`, using Pydantic 2
`model_validate`.

### Make promotion gates structured

The policy now declares three promotion proof gates:

- `core-invariant`: proves a live core invariant and preserves owner/extra boundaries.
- `import-baseline`: proves mandatory Pydantic would not expand or blur the core runtime import
  baseline.
- `dependency-impact-benchmark`: proves lockfile, dependency, Python-minor, and startup impact.

Each gate names command-plane tools and an evidence scope. The checker resolves those tool ids
through the command-plane registry, so stale or fictional commands fail before merge.

### Keep Cyclopts bounded

This change does not add another Cyclopts command. The previous pilot expansion made real migration
progress; this batch closes the adjacent dependency decision gap instead of widening scope.

## Rejected Alternatives

- **Promote Pydantic now.** The promotion proof is not present.
- **Add another dependency policy file.** `optional_dependencies.toml` already owns this posture.
- **Use prose-only runbook guidance.** That would not stop a rollback that keeps words but loses
  executable proof.

## Proof

Focused proof runs policy helper tests and CI runtime policy composition. Closeout proof then runs
OpenSpec, docs, layout, skill, and changed-scope gates.
