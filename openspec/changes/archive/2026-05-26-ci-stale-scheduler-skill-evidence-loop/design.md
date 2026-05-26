# Design

## First-Principles Boundary

The incident had three separate truths:

- the repository and job scripts were executable under the local GitLab emulator;
- the remote runner could accept jobs after retry;
- the original remote pipelines were stale in `created` before runner assignment.

Those truths should stay separate. A green emulator proves repository/job-script validity. A retried
remote pipeline proves the provider scheduler and runner accepted jobs during the diagnostic retry.
A stale `created` observation with null runner and null queued-duration facts proves the original
pipeline did not reach runner assignment.

## Chosen Shape

- Keep `var/evidence/ci/remote-pipelines.events.jsonl` as the compact fact stream.
- Extend the existing remote CI parser to retain assignment fields as source detail.
- Keep residual detection conservative: stuck `created` still needs explicit residual booleans or
  concrete age/timestamp evidence.
- Preserve discovery-loop detail only for bounded new-skill discovery phrases. This improves
  actionability without making every broad meta-skill phrase noisy.
- Update proof cases instead of adding a new skill.

## Why Not A New Skill

The subject already has owners:

- `di-effect-ci-runtime-parity-diagnosis` owns remote hosted CI/emulator/runtime parity diagnosis.
- `di-effect-skill-portfolio-governance` owns skill evidence parser semantics and opportunity
  projection.

A new skill would split authority and increase routing ambiguity. The smaller correction is to make
the existing owners more evidence-complete.

## P0-P7 Closure Mapping

| Plan item | Mechanism closure                                                                                       |
| --------- | ------------------------------------------------------------------------------------------------------- |
| P0        | Remote CI evidence preserves `created/null runner/null queued_duration` and cancel/retry recovery facts |
| P1        | New-skill discovery meta evidence preserves matched source detail                                       |
| P2        | JSONL remains bounded fact stream; no new query store is introduced                                     |
| P3        | Skill proof adds stale scheduler and discovery-detail cases                                             |
| P4        | Meta-skill evidence stays in the `evaluate` family instead of a catch-all skill                         |
| P5        | CI guidance separates emulator proof from remote scheduler proof                                        |
| P6        | Quality-gate guidance classifies Vale duplicate output as local gate-output noise unless remote-only    |
| P7        | OpenSpec change, specs, tests, archive, closeout, and remote CI evidence provide governance closure     |
