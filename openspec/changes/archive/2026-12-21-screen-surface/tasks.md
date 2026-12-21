# Tasks

## 1. Presentation modules

- [x] 1.1 Add `di_effect_stdlib.presentation` with `render_frame`, `render_document`,
      `emit_frame`, `emit_document` and `write_stdout`. Done when its unit tests show the
      aligned frame, boolean and absent values, multiline continuation, indented document with
      declared key order and trailing newline, and the emit functions writing to standard
      output.
- [x] 1.2 Add `di_effect_stdlib.logging.diagnostics` with `configure_diagnostics`,
      `diagnostic_logger` and the stderr handler. Done when its unit tests show a human record
      on a terminal, one JSON line off a terminal, the `LOG_FORMAT` override, the four levels,
      structured fields, one handler after repeated configuration and the current standard
      error stream.
- [x] 1.3 Record in `design.md` why `[screen].modules` is not declared in this Change (pinned
      ETHOS 0.2.0-beta.16 refuses the section with `extra_forbidden:screen`; the reader landed
      after `v0.2.0-beta.17`) and the followed-up declaration. Done when `design.md` states the
      evidence and the follow-up Change.

## 2. Command surfaces

- [x] 2.1 Make `task invoke` emit the indented machine document for success, `--output-json` and
      refusal, and log failures through the diagnostics logger. Done when its tests parse the
      document from standard output and a file, read a refusal `problem` object with exit code
      1 and no output file, and see the error record on standard error.
- [x] 2.2 Render `quant_daily_register`, `quant_daily_export` and `quant_daily_flow deploy` as
      human frames and route their failures through the diagnostics logger. Done when the
      example tests see the command-and-state first line with aligned labelled fields and one
      error record for a missing environment or SDK.
- [x] 2.3 Route `resources/catalog/sync.py` standard output through `di_effect_cli.output.emit_line`
      and the doctor output serializers and writers through
      `di_effect_stdlib.presentation.write_stdout`. Done when the catalog, generation and doctor
      tests pass with unchanged plain text.

## 3. Checks

- [x] 3.1 Run the Screen Surface gap scan on the lane tree. Done when it reports `total 0`.
- [x] 3.2 Run the repository checks on the committed tree. Done when `mise run check`,
      `ethos lane format --check` and `openspec validate --all --strict --json` pass.
- [x] 3.3 Complete the independent review of the code change before archive. Done when its
      findings are answered in code or in the design.
