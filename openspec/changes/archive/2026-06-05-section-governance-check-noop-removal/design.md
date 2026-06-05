# Design: section-governance-check-noop-removal

---

## Decision

Section-governance check mode is the default mode. Operators and policy lanes express it by omitting
`--fix`; `--check` is no longer a parser option for `sections` or `root-sections`.

Residue-boundary treats retired section-governance default-check command spellings and the previous
compatibility help text as active-source residue.

---

## Rejected Alternatives

- Keep `--check` as a harmless alias.

  Rejected because it preserves an executable compatibility surface after check-only defaulting is
  already canonical.

- Remove `--check` from every command in the repo.

  Rejected because many command surfaces still use `--check` as a real mode switch. This change is
  intentionally scoped to section-governance default-check no-ops.
