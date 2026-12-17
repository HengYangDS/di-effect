# Tasks

## 1. The bind

- [x] 1.1 Pin `github:HengYangDS/ethos` to 0.2.0-beta.16 in `.config/mise/config.toml` and
      regenerate `.config/mise/mise.lock`. Done when `mise install --locked` installs beta.16 and
      `mise exec -- ethos --version` reports it.
- [x] 1.2 Read which interpreter the `behavior` gate runs under beta.16 and record the release in
      `test_interpreter_matrix.py`. Done when the reading names the first declared interpreter and
      the test passes.

## 2. The record

- [x] 2.1 Restore DR-0052 with `decision_status: superseded` and `superseded_by: DR-0054`, and link
      it from the index row. Done when ETHOS's docs registry reports no gap for it.

## 3. Check the change

- [x] 3.1 Run the repository unit tests and the Markdown, configuration and format checks. Done when
      all pass.
