# Design

## First-Principles Boundary

Append-only JSONL is a fact stream, not a prompt document. Chronicle is the judged execution record,
not a free-form search index. A local emulator success proves repository and job-script validity; it
does not prove that a hosted provider assigned the original pipeline. A remote retry that receives
runner assignment and succeeds proves scheduler recovery for that provider state.

The smallest durable mechanism is therefore:

- keep JSONL as the local append-only fact stream;
- consume large streams through bounded row reads;
- classify live opportunities only from unresolved evidence;
- keep recovered incidents available as facts without turning them into skill-growth pressure;
- require proof cases and CI evidence to carry the conclusion.

## Chosen Shape

- Reuse `tail_jsonl_mappings` for approved remote CI evidence files.
- Keep the existing text parser entrypoint for unit-level compatibility, but delegate row semantics
  to one row-based parser.
- Derive compact source detail for unresolved stale-created incidents:
  `classification=gitlab_scheduler_assignment_residual`, `repo_script_status=emulator_proven`,
  `runner_status=runner_ready`, and `recommended_action=cancel-and-retry` when the facts justify it.
- Treat `recovered_status=success|passed` with a concrete recovery action as a closure signal for
  live opportunity projection.
- Strengthen references and proof cases rather than adding a new skill.

## P0-P7 Closure Mapping

| Plan item | Mechanism closure                                                                                                       |
| --------- | ----------------------------------------------------------------------------------------------------------------------- |
| P0        | Unresolved stale-created evidence now derives root cause, excludes repo/job-script failure, and recommends cancel/retry |
| P1        | Remote CI evidence mining reads bounded JSONL rows and documents when query projections are justified                   |
| P2        | New-skill discovery remains a bounded `evaluate` meta-skill signal with source detail                                   |
| P3        | Skill proofs cover closed scheduler recovery, JSONL fact-stream boundaries, and relation behavior                       |
| P4        | Meta-skill governance stays in `di-effect-skill-portfolio-governance`; no monolithic meta skill is added                |
| P5        | Local GitLab emulator proof remains repository/job-script proof, not scheduler proof                                    |
| P6        | Performance guidance requires evidence before adding `orjson` or a query datastore                                      |
| P7        | OpenSpec, tests, skill gates, policy, closeout, push, and remote CI provide governance closure                          |

## Why Not A Datastore Change Now

JSONL is still the correct write-side primitive for append-only local facts: it is durable,
streamable, merge-simple, and debuggable. The rejected pattern is not JSONL itself; it is treating a
large stream as a single prompt-sized document. Query projections such as SQLite or DuckDB become
justified only when a repeated query needs random access, joins, or long-window analytics that tail
or streaming helpers cannot satisfy.

`orjson` follows the same rule. It can be an optimization behind canonical stdlib JSON helpers after
profiling proves JSON parse time is the bottleneck. It must not appear as a second public JSON API.
