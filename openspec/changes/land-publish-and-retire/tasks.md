# Tasks

## 1. Write the delivery step

- [x] 1.1 In "Propose and land a change", add the last step: the closeout in the main checkout, then
      readiness, the probed receipt and its apply through `ethos publish`. Done when the step reads
      as one ordered sequence and every flag matches the CLI's own help.
- [x] 1.2 State in that step that each ref comes from the readiness of the root the publication runs
      in, not from the lane's. Done when the step names the difference the two roots show.
- [x] 1.3 State the failure branch beside it: a publication that did not apply pushes nothing and
      starts no pipeline, so its exit decides whether to wait. Done when the step says what to do on
      a non-zero exit.
- [x] 1.4 In "Close a work lane", add the first step: copy the proof log from the lane into the main
      checkout, and say that retirement removes the worktree's ignored files. Done when the section
      runs from the copy to the retirement without a gap.

## 2. Check the edited documents

- [x] 2.1 Run the repository's Markdown check and the Prettier check on `CONTRIBUTING.md`. Done when
      both exit zero.
