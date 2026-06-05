## MODIFIED Requirements

### Requirement: Host Env Contract And Manager Are Self-Hosting

The repository kernel MUST keep the canonical host-env contract loader and manager runnable from a
bare interpreter using only the Python standard library and bootstrap-safe package owners in the
checked-out repository tree.

#### Scenario: bootstrap kernels reject shared config no-op controls

- GIVEN the internal bootstrap-safe host-env and requirements control kernels sit behind the public
  `di-effect env` command plane
- WHEN an operator calls those internal kernels directly with `--config`, `--config-section`, or
  `--log-json`
- THEN argparse MUST reject the unsupported option instead of accepting it as a compatibility no-op
- AND command-plane config controls MUST remain owned by the public Cyclopts command surfaces that
  actually apply shared config and logging behavior
