# Design: workflow-runtime-noop-provider-removal

---

## Decision

Workflow runtime provider resolution only accepts supported concrete runtime providers. If a work
provider does not have a native runtime and no explicit supported runtime override is supplied, the
resolver raises a configuration error.

The planning registry no longer contains a no-op runtime provider that maps init, execution, and
commit steps to help-command placeholders.

---

## Rejected Alternatives

- Keep the no-op provider as a dry-run strategy.

  Rejected because dry-run behavior is already represented by workflow planning and commit flags;
  a runtime provider should represent real runtime authority.
- Keep no-op only for explicit overrides.

  Rejected because it leaves the retired execution surface available and keeps tests normalizing
  successful placeholder execution.
