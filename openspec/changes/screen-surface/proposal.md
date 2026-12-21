# Proposal: Close the Screen Surface Gaps

## Why

The ETHOS Screen Surface contract requires command results to be rendered as a human frame or
an indented machine document, diagnostics to go through the structured logger, and each
repository to name the exact modules that write its screen streams. On 2026-12-21 the
cross-repository conformance scan at `78f049491` reported ten gaps for di-effect: seven
`screen-output` and three `structured-logging`. `task invoke` prints compact JSON and writes
exceptions straight to stderr, `quant_daily_register` prints a compact JSON summary and writes
errors to stderr, two more example commands write streams directly, and three CLI modules write
standard output outside a shared presentation module.

## What Changes

- Add shared presentation modules: `di_effect_stdlib.presentation` renders a human frame or an
  indented machine document to standard output, and `di_effect_stdlib.logging.diagnostics`
  configures Python `logging` once on standard error, a human record on a terminal and one JSON
  object per line otherwise, with `LOG_FORMAT` (`human` or `json`) overriding the choice and
  levels `error`, `warn`, `info`, `debug`.
- Make `di-effect orchestration task invoke` emit one indented machine document on standard
  output with `schema_version` and `ok` first, also for `--output-json` files and for refusals,
  where a refusal carries a `problem` object of title, evidence, impact and fix; failures log
  through the diagnostics logger and write no output file.
- Replace the compact JSON summary of `quant_daily_register` and the raw stream writes of the
  three stack examples with a human frame that names the command and its state first, and route
  their error reporting through the diagnostics logger.
- Route the standard output writes of the CLI doctor output serializers and writers and the
  resource catalog sync through the shared `stdout` writer.

The `[screen].modules` declaration in `.ethos/profile.toml` waits for the ETHOS release that
reads it: the repository pins ETHOS 0.2.0-beta.16, whose profile model refuses the `[screen]`
section (`extra_forbidden:screen`), and the Screen Surface reader landed after tag
`v0.2.0-beta.17`. Adding the section now would invalidate the profile under the pinned ETHOS.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

None. No bound capability spec owns CLI screen output; this Change sets `skip_specs: true` and
proves the behaviour with tests and the conformance scan.

## Impact

- `packages/di-effect-stdlib/src/di_effect_stdlib/presentation.py` (new) and
  `packages/di-effect-stdlib/src/di_effect_stdlib/logging/diagnostics.py` (new), with their tests
- `packages/di-effect-orchestration/src/di_effect_orchestration/runtime/task_invocation.py` and
  its tests
- `packages/di-effect-cli/src/di_effect_cli/doctor/output/serializers.py`,
  `packages/di-effect-cli/src/di_effect_cli/doctor/output/writers.py` and
  `packages/di-effect-cli/src/di_effect_cli/resources/catalog/sync.py`
- `examples/data_platform/stacks/dolphinscheduler/quant_daily_export.py`,
  `quant_daily_register.py` and `examples/data_platform/stacks/prefect/quant_daily_flow.py`, with
  the example tests
- `task invoke` output changes shape: callers that parse standard output read a document whose
  first keys are `schema_version` and `ok`. The example scripts' console text changes from one
  line to a short frame; exit codes stay the same.
