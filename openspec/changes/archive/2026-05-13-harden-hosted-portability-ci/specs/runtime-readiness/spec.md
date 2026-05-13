# Delta for Runtime Readiness

---

## ADDED Requirements

### Requirement: Dev Toolchain Readiness Is Interpreter-Aware

The dev-toolchain readiness check MUST evaluate required modules and formatter probes according to
the active interpreter's version-compatible requirements profile instead of applying one modern
host-tool set to every supported Python version.

#### Scenario: legacy interpreter omits modern-only modules

- GIVEN the active interpreter is older than the Python marker for a dev tool in
  `requirements-dev.txt`
- WHEN `di-effect repo check runtime dev-toolchain` collects required modules
- THEN the check MUST omit that module from the missing-module list
- AND the command MUST continue to validate modules that are compatible with the active interpreter

#### Scenario: modern interpreter remains strict

- GIVEN the active interpreter satisfies the Python markers for modern dev tools
- WHEN `di-effect repo check runtime dev-toolchain` runs
- THEN the check MUST require those modern modules
- AND it MUST keep formatter runtime probes enabled for interpreters that install mdformat
