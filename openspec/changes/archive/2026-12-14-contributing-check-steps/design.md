# Design

## Context

See `proposal.md` — Why. What shapes the approach:

- ETHOS owns lanes, admission, proof and landing, and the documents installed with it state those
  rules; `AGENTS.md` names the guide `ethos status --json` reports as the operating contract. This
  document therefore states what a person does in this repository and points at ETHOS for the flow,
  rather than restating ETHOS's rules.
- Both failures are already recorded in the repository: the archived Change
  `openspec/changes/archive/2026-12-14-audit-policy-format/` quotes the `config-quality` message, and
  `2026-12-14-supply-audit-records/` quotes the `dependency-audit` one. This Change does not restate
  what they cost.

## Goals / Non-Goals

**Goals:**

- A reader who follows the document runs, before archiving, the checks that the last two full proofs
  were the first to fail.
- A reader who reaches a lane retirement finds the residue that refuses it, and the order that clears
  or reviews it.
- The document states this repository's one interpreter instead of a count that has changed.

**Non-Goals:**

- Restating an ETHOS command's rules, which the installed guide owns.
- Adding a check, a session, a script or a CI step. Nothing here runs unattended.

## Decisions

### D1 — The pre-archive checks sit in the landing flow, not the check section

They are due when a Change is archived, and that moment exists only in "Propose and land a
change". The check section above them already lists every session and what a pass proves, so this
step names the three commands and the gate each one answers, and leaves the table to say the rest.

### D2 — The proof's Ruff is described, and its rule list is not copied

The `static` gate runs Ruff with `--isolated` and `--ignore-noqa` under ETHOS's own settings. A copy
of that rule list here would be a second declaration, and it would drift the first time ETHOS
changes one. The sentence a person needs is narrower and stays true: this repository's Ruff settings
and a `# noqa` do not reach that gate.

### D3 — The closeout is an instruction, not a new command

The retirement refuses ignored content and refuses a nested repository, and it names both in its own
message. What the repository can add is the order to clear them and the one fact that is not visible
from the message: pytest's `--basetemp` sits under `build/runtime/work/nox/`, so a test that builds
its own repository leaves the `.git` there. A script would have to decide what is disposable, and
that decision is what the retirement's receipt exists to record.

## Risks / Trade-offs

- **The step names three commands that a later change renames.** Each is a session name already
  documented in the same file, next to the table that describes it, so a rename breaks both together
  and the drift is visible where it happens.
- **A reader removes `var` because the section names it.** The section says to remove the paths the
  preview names and gives `var` as a usual owner, not as a fixed list; the preview decides, and a
  path it does not name stays.
