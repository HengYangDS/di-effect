# Design: extend-agentic-longrun-resume-context

---

## Context

The first long-run checkpoint change introduced:

- `var/artifacts/autonomy/longrun/latest_checkpoint.json`
- `di-effect repo autonomy longrun`
- compact checkpoint summaries

The next missing action is read-only recovery. Existing summaries are already compact enough for a
default resume card, so this change reuses the same projection instead of adding a second schema.

---

## Decisions

- Use `--resume-from <checkpoint.json>` on the existing command rather than adding another command.
- Treat `--resume-from` as read-only: it loads and emits the checkpoint but does not write a new
  checkpoint or append an event.
- Keep JSON output unchanged so automation can consume the exact stored checkpoint.

---

## Risks / Trade-offs

- The command does not validate stale evidence refs beyond loading the JSON mapping. That deeper
  verification belongs in follow-up proof/evidence gates.
