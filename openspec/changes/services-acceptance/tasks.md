# Tasks

## 1. Decision record

- [x] 1.1 Write DR-0110 in the record form. Done when it records the gate, why a proof gate
      rather than a scheduled task, the opt-in paths left out, and the decisions index lists it.

## 2. Gate

- [x] 2.1 Add the `services-acceptance` gate to `.ethos/profile.toml` and to
      `proof.code_correctness_gates`. Done when `ethos status --json` accepts the profile and
      the proof declares the gate.
- [x] 2.2 Add the unit test named in the spec delta. Done when it pins the gate's command,
      network policy, timeout and membership in the proof's gate list.

## 3. Documentation

- [x] 3.1 Update CONTRIBUTING and the tools README. Done when each says the full proof runs the
      `services` session and the opt-in paths stay manual.

## 4. Checks

- [x] 4.1 Run OpenSpec validation, Ruff, Prettier, the type check and the repository unit
      tests, and run the `services` session once on this host through the ticket queue. Done
      when all pass.

## 5. Review fixes

- [x] 5.1 Resolve the independent review finding: reword DR-0110 so no inline code span reads as a command invocation (the docs-registry decision gate refused two).
