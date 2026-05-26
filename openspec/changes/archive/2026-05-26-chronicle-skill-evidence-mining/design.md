# Design: Chronicle Skill Evidence Mining

---

## Decision

Mine Chronicle as a bounded evidence input to `skill-scan`, but do not treat it as a text file.

Chronicle rows may contain operational payloads, path lists, and machine state. The scanner only
needs recent text-bearing fields that can carry skill-gap evidence. The implementation therefore
parses a bounded tail window through canonical JSONL helpers and projects selected scalar fields
into compact evidence text before applying the existing skill evidence taxonomy.

---

## Shape

- Add a small Chronicle evidence parser under the existing portfolio-owned evidence package.
- Keep the approved stream explicit: `var/system/chronicle.jsonl`.
- Use a smaller Chronicle tail window than generic evidence JSONL so local Chronicle files do not
  become prompt-sized inputs.
- Extract only compact scalar text fields from the top level and `payload`.
- Reuse the existing text classifiers for unknown skill, uncovered path, and meta-skill signals.

---

## Rejected Alternatives

- Add a new skill: rejected because this is a discovery-loop input gap owned by the current skill
  portfolio governance mechanism.
- Use raw tail JSONL text: rejected because it can include large machine payloads and path lists.
- Add a database/index: rejected because current evidence only requires recent bounded discovery
  signals, not random access or joins.
