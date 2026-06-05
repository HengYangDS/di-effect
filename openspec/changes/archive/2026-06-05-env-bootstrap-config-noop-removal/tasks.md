# Tasks: env-bootstrap-config-noop-removal

---

## Status

- State: archived
- Progress: 6/6 completed
- Last Updated: 2026-06-05

---

## Implementation

- [x] Remove no-op shared config/logging options from the internal host-env control parser.
- [x] Remove no-op shared config/logging options from the internal requirements control parser.
- [x] Add focused tests proving the internal parsers reject retired no-op options.
- [x] Add focused tests proving internal parser help does not advertise retired no-op options.
- [x] Extend residue-boundary to reject active bootstrap config no-op markers.
- [x] Update live and archived OpenSpec evidence for the new boundary.
