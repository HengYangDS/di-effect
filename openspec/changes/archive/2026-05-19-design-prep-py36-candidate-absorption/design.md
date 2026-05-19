# Design: Design-Prep Py36 Candidate Absorption

---

## Context

The execution capsule now reports governance and capability slices as landed. The remaining
actionable design-prep work is the py36 candidate queue. A terminal account over the retained
design-prep worktree reports 153 queued py36 candidates, all requiring OpenSpec handling. Only three
paths still exist in current `dev`; direct diffs show the retained versions would remove live
semantic-plane documentation or weaken strict lint-gate behavior.

---

## Decisions

- Use `.config/tooling/repo/design_prep_resolutions.toml` as the source of truth because the
  existing terminal/slice reports already consume it as a read-only, machine-readable policy.
- Match the py36 candidate batch with `match_classification`, `match_top_level`, and
  `match_requires_openspec` filters so useful design facts and post-LTS entries cannot be closed by
  broad package or test prefixes.
- Prefer exact-path rules for live files and semantic contract relocations. Use prefix rules only
  for retired path families such as `di_effect_cli.agents`, `di_effect_tooling.docos`, old flat repo
  helpers, and `tests/unit/scripts`.
- Mark relocated contract facts as `absorbed` only where live namespaced modules provide the current
  authority. Mark stale or regressive retained variants as `rejected`.
- Keep design-prep deletion blocked. The worktree remains locked and deferred post-LTS material
  remains visible for future planning.

---

## Retrospective Notes

- The useful distinction is not "py36-compatible means copy now." It means "eligible for current LTS
  review." Current authority can still reject a retained file when it would recreate retired
  topology or weaken proof gates.
- The agentic efficiency gain comes from closing stale retained paths as data, not from another
  prose explanation. The capsule and slice reports can now move to the next bounded queue without
  requiring a long chat-local memory replay.
- The locked design-prep worktree remains a quarry, not a source of executable truth. Future
  absorption should continue through filtered rules, OpenSpec deltas, and focused proof closure.
