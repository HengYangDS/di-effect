# Design: tox-surface-command-plane-cleanup

## Decision

Keep `tox.ini` as the tox-matrix runtime projection and make `di-effect test tox-matrix` the only
public command row for matrix execution guidance.

## Rationale

The repository still uses tox internally inside the package-owned Docker matrix runtime. Removing
`tox.ini` would delete an active projection rather than historical residue. The residue is the
public bare `tox` command cell, which bypasses command-plane routing.

## Policy Shape

The command-literal rule rejects Markdown command-table cells that expose bare tox and keeps the
existing rejection for direct tox option invocations and Python module tox invocations. This avoids
flagging prose that describes the internal tox lint environment while still preventing public
command rows from becoming a second entrypoint.
