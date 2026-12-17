# Tasks

## 1. The records

- [x] 1.1 Bring the 43 old-form records' front matter to the contract keys and order. Done when
      each lists only `subject`, `role`, `state`, `decision_id`, `decision_status`, `date` and
      `relations`, in that order, with `subject: di-effect:decision:<topic>` from the file's topic.
- [x] 1.2 Bring DR-0054's front matter to the same form and name the deciding role in its
      Evidence and Revisit. Done when the front matter reads so and the section says "The
      repository owner took the decision on 2026-12-16."

## 2. The checks

- [x] 2.1 Run `ethos lane format --check` on the changed files and `openspec validate --strict`.
      Done when all pass.
