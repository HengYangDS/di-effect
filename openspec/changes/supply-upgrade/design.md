## Context

C-48 moves every governed repository's pinned third-party supply to its latest stable release,
respecting the 24-hour release age (R-1). di-effect's pinned tools (mise) are current; its
`uv.lock` holds packages with newer releases admitted by the repository's own
`exclude-newer = "24 hours"` setting.

## Goals / Non-Goals

Goals: refresh the stale locked packages with `uv lock --upgrade`. Non-goals: changing tool
versions, the ETHOS pin, source code, or dependency constraints.

## Decisions

- Refresh with `uv lock --upgrade` under the repository's own uv configuration, so the declared
  release-age setting is applied by uv itself. If a moved release fails the repository's own
  checks, the failing package is held with a reason in a separate Change rather than pinning
  the whole upgrade.

## Risks / Trade-offs

Some moved releases are major versions (croniter 7 → 8, numpy 2.5 → 2.6, pyarrow 26 → 27) that
remain inside their declared constraints; the repository's proof decides whether they pass.
