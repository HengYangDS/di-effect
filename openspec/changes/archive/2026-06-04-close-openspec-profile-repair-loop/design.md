# Design: close-openspec-profile-repair-loop

---

## Context

The desired OpenSpec model separates normative ownership from derived evidence:

- `openspec/specs/<capability>/spec.md` owns the live capability contract.
- `openspec/specs/<capability>/capability.toml` owns capability-local routing metadata.
- `.config/tooling/repo/openspec_dynamic_facets.toml` owns valid dynamic facet axes and values.
- `di-effect repo openspec routing-signals` derives evidence from proposals and live metadata.
- profile repair candidates derive maintenance advice from facet pressure.

The remaining gap is operational: maintainers need one stable command and runbook that turn the
derived evidence into an actionable queue without creating a second ownership surface.

---

## Goals / Non-Goals

**Goals:**

- Provide a read-only `profile-repair plan` command.
- Materialize JSON and Markdown artifacts for agent and human review.
- Keep warning-only checks visible for active pressure, high-history pressure, and unused axes.
- Document when to update a capability profile, review the facet registry, or ignore historical
  pressure.

**Non-Goals:**

- Generate automatic patch edits.
- Fail builds on historical facet pressure.
- Add central facet-capability ownership truth.
- Replace official OpenSpec lifecycle commands.

---

## Decisions

- The plan command builds directly from `build_routing_signal_snapshot(root)` instead of reading a
  possibly stale artifact. This keeps the plan reproducible and avoids an artifact dependency chain.
- JSON keeps the complete candidate queue. Markdown is bounded for routine review.
- Warning-only gates are encoded in the plan payload and printed in Markdown. They do not change the
  process exit code.
- Each candidate includes a `ssot_path` and `next_step` so maintainers know where a legitimate
  repair belongs.

---

## Risks / Trade-offs

- Risk: warnings are ignored because they do not fail. Mitigation: expose counts in the command
  summary and artifacts so scheduled runs can track drift.
- Risk: maintainers treat generated next steps as automatic edits. Mitigation: runbook and command
  output state that all repairs require an explicit OpenSpec change.
- Risk: command-plane catalog updates drift from generated inventories. Mitigation: focused
  command-help tests cover the new command path.

---

## Migration Plan

- Add planner helpers that group and annotate existing profile repair candidates.
- Add the CLI command and command-plane registry binding.
- Add a runbook page and registry reference.
- Add focused tests and run OpenSpec gates.
- Archive the change and close out the task worktree through the local closeout flow.

---

## Open Questions

- None.
