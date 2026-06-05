# terminal-contract-text-boundary-repair Design

## Boundary

`collect_terminal_framework_overclaim_issues()` is a scanner over active repository documentation.
It needs line numbers, not whole-file text. The canonical boundary for that shape is
`di_effect_stdlib.io.text.read_lines`, which also keeps encoding behavior in the shared text IO
layer.

## Rejected Alternatives

- Keeping `Path.read_text(...).splitlines()` and suppressing the policy warning would weaken the
  text-boundary rule exactly where repository scanners need consistency.
- Introducing a local wrapper would create another alias surface. The existing stdlib helper is the
  SSOT for this read pattern.
