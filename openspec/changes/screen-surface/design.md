# Design: Close the Screen Surface Gaps

## Context

`proposal.md` states why the Change exists. The authority is the Screen Surface section of the
ETHOS product design contract (`docs/governance/product-design-contract.md` in the ETHOS
source): a repository names the exact modules that write its screen streams as `modules` under
`[screen]` in `.ethos/profile.toml`, and the repository paradigm reports a write to standard
output outside them as `screen-output` and a write to standard error outside them as
`structured-logging`; compact JSON on standard output is a gap even inside a declared module.

The scan at `78f049491` named ten gaps:

| File                                                                                      | Gap                                                  |
| ----------------------------------------------------------------------------------------- | ---------------------------------------------------- |
| `examples/data_platform/stacks/dolphinscheduler/quant_daily_export.py`                    | `screen-output`                                      |
| `examples/data_platform/stacks/dolphinscheduler/quant_daily_register.py`                  | `screen-output` (compact JSON), `structured-logging` |
| `examples/data_platform/stacks/prefect/quant_daily_flow.py`                               | `screen-output`, `structured-logging`                |
| `packages/di-effect-cli/src/di_effect_cli/doctor/output/serializers.py`                   | `screen-output`                                      |
| `packages/di-effect-cli/src/di_effect_cli/doctor/output/writers.py`                       | `screen-output`                                      |
| `packages/di-effect-cli/src/di_effect_cli/resources/catalog/sync.py`                      | `screen-output`                                      |
| `packages/di-effect-orchestration/src/di_effect_orchestration/runtime/task_invocation.py` | `screen-output` (compact JSON), `structured-logging` |

The installed ETHOS 0.2.0-beta.16 predates this detector; the gap scan is run from the ETHOS
source checkout while the Change is verified.

## Goals / Non-Goals

**Goals.** Remove the reported gaps: no compact JSON on standard output, no direct stream write
outside a shared presentation module, and one shared place for each kind of screen output.

**Non-Goals.** Declaring `[screen].modules` in `.ethos/profile.toml` (blocked, see Decisions),
restyling the CLI doctor and resource commands' existing JSON documents, adding `--json` flags
that commands do not have, changing exit codes, or changing the DolphinDB, Prefect or
DolphinScheduler projections these examples compile.

## Decisions

- **`[screen].modules` is not declared in this Change.** The repository pins ETHOS
  0.2.0-beta.16 (`.config/mise/config.toml`). Its `_ProfileModel` uses `extra="forbid"` and has
  no `screen` field, so appending `[screen]` to `.ethos/profile.toml` makes
  `repository_profile_from_text` return `invalid ('extra_forbidden:screen',)` and would break
  lane admission, status and proof under the pinned version. The Screen Surface reader landed in
  the ETHOS source after tag `v0.2.0-beta.17`; no installed ETHOS build carries
  `screen_output.py`. The declaration belongs to the Change that bumps the ETHOS pin to the
  release that reads it, and will name the presentation modules below.
- **Two shared stdlib presentation modules.** `di_effect_stdlib.presentation` owns standard
  output: `render_frame` (a `<command>: <state>` first line, then aligned `label : value` rows
  indented two spaces, `yes`/`no` for booleans, `-` for an absent value and compact JSON for
  mappings and sequences) and `render_document` (a JSON object indented two spaces in declared
  key order with one trailing newline), with `emit_frame`, `emit_document` and `write_stdout`.
  A frame wraps each row to the display width: the terminal width from
  `os.get_terminal_size(sys.stdout)`, then `COLUMNS`, then 80 columns, counting East Asian wide
  characters as two cells; continuation lines hang under the value column, output carries no
  ANSI escape and no line is cut. `di_effect_stdlib.logging.diagnostics`
  owns standard error: it configures Python `logging` on a dedicated `di_effect.diagnostics`
  logger whose handler writes to the current `sys.stderr` at emit time. A record renders as a
  human line (`<level>: <message> <key=value...>`) when standard error is a terminal and as one
  JSON line (`ts`, `level`, `message`, fields) otherwise; `LOG_FORMAT` (`human` or `json`)
  overrides. Levels are `error`, `warn`, `info` (default) and `debug`; the call site names the
  level. It is separate from `ConsoleOutput`, whose root configuration points at standard output
  for example logs, so one cannot redirect the other. `task_invocation` must not import
  `di_effect_cli` (a test blocks the package), and the stdlib is the shared dependency of
  orchestration and examples. `di_effect_cli/console.py`, `di_effect_cli/output.py` and
  `di_effect_cli/resources/reporting.py` already write standard output for the CLI.
- **`task invoke` emits a machine document always.** The command is driven by external
  orchestrators that read its standard output, so standard output is the machine document on
  every invocation, refusal included: a JSON object indented two spaces with `schema_version`
  (integer 1), `ok`, then `task_id`, `callable`, `io_kind`, `result` in that order, and one
  trailing newline. A refusal has `ok: false` and a `problem` object of title, evidence, impact
  and fix; the impact says the task did not complete or its result was not written. `--output-json`
  writes the same document to the file and nothing to standard output; a failure writes no file
  and still writes the refusal document to standard output, including a failure to write the
  output file. The failure message also goes to the diagnostics logger on standard error with
  `task` and `callable` attributes. Exit code 1 on failure, 2 on usage error (unchanged).
- **The example commands render a human frame.** `quant_daily_export`, `quant_daily_register`
  and `quant_daily_flow deploy` write a frame whose first line is `<command>: ok`, followed by
  aligned `label : value` rows; `quant_daily_register` lists the summary's keys sorted.
  Failures and missing environment log one error record through the diagnostics logger and
  keep their exit codes (2 for register, 1 for flow run).
- **CLI stdout writes go through `write_stdout` or `emit_line`.** `resources/catalog/sync.py`
  calls `di_effect_cli.output.emit_line` instead of writing `sys.stdout`; that helper writes to
  the current `sys.stdout` and applies `DI_EFFECT_LOG_JSON`, while
  `resources/reporting.emit_line` writes through a cached `ConsoleOutput` bound to the stream it
  was built with. The doctor output serializers and writers call
  `di_effect_stdlib.presentation.write_stdout`. Plain output text and exit codes stay the same.
- **Diagnostics read `LOG_FORMAT` only.** The contract names `LOG_FORMAT` for the logger and the
  CLI's `DI_EFFECT_LOG_JSON` for CLI output lines; the two settings are independent, and both
  `LOG_FORMAT` and `COLUMNS` are declared in `system/surfaces.toml`. Tests that parse diagnostic
  records clear `LOG_FORMAT` so an ambient setting does not change their shape.

## Risks / Trade-offs

- **The conformance scan reports `total 0` without a `[screen]` declaration only because the
  current detector treats all non-test stdout/stderr writes that match its patterns as gaps and
  the Change removes them.** Once the repository bumps ETHOS to a release with Screen Surface,
  the same scan will report the undeclared presentation modules as gaps until that bump Change
  adds `[screen].modules`. Until then no check enforces the presentation list; the unit tests
  and code review hold it.
- **`task invoke` standard output changes shape.** Callers that parsed the old flat object still
  find `task_id`, `callable`, `io_kind` and `result`; they now also see `schema_version` and
  `ok` first. The repository's DolphinScheduler adapter template pipes the command without
  parsing its output, and the docs describe the command's arguments only. A refusal now prints
  a document on standard output where it printed nothing before; exit code 1 remains the
  failure signal.
- **Human records on a terminal differ from plain lines.** A person at a terminal sees
  `<level>: <message>` instead of the bare message. Non-terminal consumers see one JSON line,
  which tests and orchestrators parse.
- **Doctor and resource commands keep their existing documents.** Their JSON payloads are
  already indented; bringing every command's payload to the `schema_version`/`ok` shape is a
  wider contract change outside the reported gaps. Two output paths stay outside the shared
  modules until the `[screen]` declaration lands: `doctor/output/writers.py` renders `-` through
  `rich_print`, and `doctor/extensions/inspection.py` writes standard error through `rich_print`.
- **Refusal evidence is unredacted.** `problem.evidence` is the exception text on standard
  output, the same text the failure wrote to standard error before; a task that raises with a
  secret in its message still exposes it on both streams.

## Verification

- The gap scan `scan_screen_gaps.py` from the ETHOS source reports `total 0` on the lane tree.
- New unit tests cover the presentation module (frame alignment, boolean, absent and nested
  values, multiline continuation, wrapping to `COLUMNS` with hanging indent, terminal width
  before `COLUMNS`, East Asian wide characters, document indent, key order and trailing newline,
  emit functions) and the diagnostics module (human on terminal, JSON off terminal, `LOG_FORMAT`
  override, levels, attributes, exception message, one handler on repeated configuration,
  current stream), plus the updated `task invoke`, example and catalog sync output, including
  the unwritable `--output-json` refusal and tests that run under an ambient `LOG_FORMAT`.
- `mise run fix`, `mise run check` and the ETHOS proof pass on the Change's commit.
- The Change sets `skip_specs: true` because no bound capability spec owns CLI screen output;
  `openspec validate --all --strict --json` passes.
