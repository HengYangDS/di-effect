# Changes

Change notes capture spec deltas and implementation impacts.

## When To Write A Change Note

- Any code change that affects behavior or module responsibilities.
- Any refactor that alters ownership boundaries.

---

## Naming

- Use `YYYY-MM-DD-short-topic.md` (UTC date).

---

## Structure

- Use `changes/template.md` as the baseline.
- Required metadata front matter: `id`, `status`, `owner`, `date`, `summary`, `links`, `ssot_refs`.
- Required sections: `Summary`, `Why`, `Impacted Modules`, `Spec Delta`, `Risks`, `Validation`,
  `Rollback`, `Migration Notes`, `Evidence`.

---

## Writing Quality

- `信`: every conclusion is backed by validation evidence.
- `达`: lead with concise summary, then details.
- `雅`: consistent terminology, short active sentences, avoid filler wording.
