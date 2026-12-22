# Tasks

## 1. The bind

- [x] 1.1 Pin `github:HengYangDS/ethos` to 0.2.0-beta.18 in `.config/mise/config.toml` and
      regenerate `.config/mise/mise.lock`. Done when `mise install --locked` installs beta.18 and
      `mise exec -- ethos --version` reports it.
- [x] 1.2 Declare `[screen] modules` in `.ethos/profile.toml` with the modules that write the
      screen streams. Done when the lane runtime reads the profile and the Screen Surface scan
      reports no gap.
- [x] 1.3 Read which interpreter the `behavior` gate runs under beta.18 and record the release in
      `test_interpreter_matrix.py`. Done when the reading names the first declared interpreter and
      the test passes.

## 2. Check the change

- [x] 2.1 Run the repository unit tests and the Markdown, configuration and format checks. Done
      when all pass.
