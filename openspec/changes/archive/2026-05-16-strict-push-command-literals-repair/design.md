# Design: strict-push-command-literals-repair

---

## Approach

Import `build_command_plane_tool_text` from the command-plane registry execution helpers and build
the default parser command name from `repo.autonomy.coordination-status`.

## Alternatives

- Keeping the hard-coded command string was rejected because command literals should stay attached
  to the registry authority.
