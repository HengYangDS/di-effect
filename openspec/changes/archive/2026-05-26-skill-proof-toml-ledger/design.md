# Design: Skill Proof TOML Ledger

---

## Decision

Use TOML for the skill-proof ledger.

The ledger is local repository policy: it is human-authored, reviewed in diffs, consumed by
repository tooling, and not mandated by an external ecosystem. The repository format-selection
policy already names TOML as the default for human-authored configuration and policy. YAML would be
valid only for tool-bound surfaces such as CI, OpenSpec metadata, or skill host interfaces.

---

## Why Not YAML

YAML is readable for nested case lists, but that advantage is not enough here. Full YAML includes
features that weaken proof authority:

- anchors and aliases can hide duplicated proof content;
- merge keys can make suite shape non-local;
- duplicate keys can overwrite proof data depending on parser behavior;
- implicit scalar coercion can turn plain-language acceptance text into booleans or timestamps.

A custom strict YAML subset could block those features, but that would add a private YAML dialect.
TOML removes the dialect need and aligns with the existing format-selection policy.

---

## Shape

The TOML ledger keeps the same semantic payload:

- top-level `version`
- `[suites.<skill>]` tables
- `[[suites.<skill>.cases]]` arrays of case tables
- string fields for prompts and acceptance
- string arrays for expected skills, forbidden skills, pre-reads, validation commands, and
  supporting skills

The generated TOML is more line-heavy than the YAML file, but it keeps the source of truth in the
format already chosen for human-authored repo policy.

---

## Format Gate

The broad `.config/` YAML allowlist remains necessary for tool-bound YAML files. To make this
migration enforceable without breaking unrelated tool files, format selection gains exact path-level
rejects. The retired proof-ledger YAML path becomes a rejected exact file with migration guidance to
`skill_proofs.toml`.

---

## Rejected Alternatives

- Strict YAML subset: rejected because it preserves the wrong format and adds parser code.
- JSON: rejected because this is not machine output, schema, lock, or snapshot data.
- JSONL: rejected because proof suites are owner-scoped ledger entries, not append-only facts.
- Per-skill proof files: rejected because prior design already centralized proof to avoid split
  authority.
