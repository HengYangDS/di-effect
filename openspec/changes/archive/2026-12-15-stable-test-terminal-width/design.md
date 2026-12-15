# Design: Render CLI Output at One Width in Tests

## Context

- The CLI writes its reports through `rich.print` (`di_effect_cli/console.py`), that is, through
  Rich's global console, which is created on first use and kept for the life of the process.
- In Rich 15.0.0, a console created while `COLUMNS` is set keeps that width; a console created
  without it reads `COLUMNS` at each render and, when there is no terminal, falls back to 80 columns
  (`Console.__init__` and `Console.size`). Two branches come first: a console on a terminal whose
  `TERM` is `dumb` or `unknown` renders at 80 columns whatever `COLUMNS` says (`is_dumb_terminal`), so
  a session run in a dumb terminal with colour forced, which makes the captured stream count as a
  terminal, still renders at 80.
- `tests/_cli_app.invoke` captures stdout, so a command run through it has no terminal and renders
  at 80 columns unless `COLUMNS` is set.
- `tests/_cli_output.py` defines `STABLE_TERMINAL_WIDTH = 240`, an invoker that applies it to a
  runner taking a `terminal_width`, and `unwrapped_plain_output`. Nothing calls any of them.
- The full proof of `test-output-homes` blocked on one test: the `init` preview's path, about 170
  characters under the proof's temporary root, wrapped at 80 columns and split the text the test
  matched. The same test had passed locally under a short temporary root.

## Goals / Non-Goals

Goal: every test renders Rich output at one width, whatever the terminal, the runner, the order of
the tests and the length of the temporary path.

Non-goals: the CLI's own layout; how the CLI renders in a real terminal; tests that assert line
breaks, of which there are none.

## Decisions

**D1. The width is declared once for the test session, in the pytest settings.** pytest-env, which
the settings already use for `TESTING` and `LOG_LEVEL`, sets `COLUMNS=240`. Setting the width only
inside `invoke` would not do: Rich's global console is created once per process, so it would keep
240 when first created inside `invoke` and 80 when first created by a test that prints directly,
and the outcome would depend on the order of the tests. The session variable reaches every console
and every way a test renders, `invoke`, `capsys` and child interpreters, under every runner that
reads the settings: Nox and ETHOS's proof among them. It also reaches the other readers of
`COLUMNS` in the session and its children, `shutil.get_terminal_size` among them: pytest's own
terminal writer and argparse's help in the example stacks lay out at 240 columns too. No test
asserts their line breaks; the width test and `tests/README.md` state the limit of the first
paragraph of Context: a dumb terminal renders at 80.

**D2. The settings require pytest-env.** Without the plugin, pytest only warns about the unknown
`env` option and the session renders at 80 columns again; listing it in `required_plugins` turns
that into an error.

**D3. 240 columns, the width the helpers already named.** It holds the temporary paths seen so far.
A test that matches a value which could still exceed it compares without whitespace, as the `init`
preview test does.

**D4. The unused helpers go.** Kept beside the setting, they would be a second way to choose the
width, and a dead one.

**D5. A test pins the session width.** It reads the width Rich's console reports, prints a line
longer than 80 columns through the CLI's printer, which must arrive unbroken, and reads the `env`
list the settings give pytest, so that a shell which exports `COLUMNS=240` of its own cannot hide
the entry's removal.

**D6. No specification delta.** No accepted requirement covers the test harness's rendering.

## Surveyed

Rich's own width handling (`COLUMNS`, `Console.size`), pytest-env, which the settings already load,
and the repository's existing helpers in `tests/_cli_output.py`. The setting uses the first two;
the helpers were written for a runner the tests no longer use.

## Risks / Trade-offs

- The setting overrides a developer's own `COLUMNS` inside a test session. A test that needs another
  width sets it for itself and builds its own console.
- A session run in a dumb terminal (`TERM=dumb`) with colour forced still renders Rich at 80
  columns, and the width test fails there. The setting covers the sessions the repository runs.
- A path longer than 240 columns would wrap again; the `init` preview test compares without
  whitespace, and a new test that matches a long value should do the same.

## Verification

- The width test fails with the `COLUMNS` entry removed from the settings and passes as written.
- The `init` preview test and the other CLI tests pass with a temporary root longer than 60
  characters.
- The unit tree passes.
