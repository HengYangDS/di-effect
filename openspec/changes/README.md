# Changes

Change notes capture spec deltas and implementation impacts.

## When To Write A Change Note

- Any code change that affects behavior or module responsibilities.
- Any refactor that alters ownership boundaries.

---

## Naming

- Use `openspec/changes/active/YYYY-MM-DD-short-topic.md` (UTC date) for in-flight changes.

---

## Structure

- Use `openspec/changes/template.md` as the baseline.
- `openspec/changes/` is a control surface: keep only `README.md`, `template.md`, `active/`, and `archive/`.
- Store active change notes in `openspec/changes/active/`.
- Move closed historical notes to `openspec/changes/archive/YYYY-MM/` and keep stable links.
- Required metadata front matter: `id`, `status`, `owner`, `date`, `summary`, `links`, `ssot_refs`.
- Required sections: `Summary`, `Why`, `Impacted Modules`, `Spec Delta`, `Risks`, `Validation`,
  `Rollback`, `Migration Notes`, `Evidence`.

---

## Writing Quality

- `信`: every conclusion is backed by validation evidence.
- `达`: lead with concise summary, then details.
- `雅`: consistent terminology, short active sentences, avoid filler wording.
