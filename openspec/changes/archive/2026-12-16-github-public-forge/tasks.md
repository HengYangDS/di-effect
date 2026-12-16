# Tasks

## 1. Switch the peer

- [x] 1.1 Replace the `gitlab` peer in `.ethos/release.toml` with a `github` peer in the role
      `public_distribution`. Done when the file declares only that peer.
- [x] 1.2 Remove the GitLab projection, its parameters, its runner, its source contract and
      `.gitlab-ci.yml`, and name the workflow alone in the tests that list the pipelines. Done when
      `ethos lane project --check` reports no drift and no tracked governing file names GitLab.

## 2. Record the decision

- [x] 2.1 Write DR-0054, withdraw DR-0052 to its line in the index, and update `CONTRIBUTING.md`
      and the comments that named both forges. Done when the decision records name GitHub as the
      one forge.

## 3. Check the change

- [x] 3.1 Run the repository unit tests and the Markdown, configuration and format checks. Done when
      all pass.
- [x] 3.2 Scan the whole history of the lane head for secrets with the repository's gitleaks rules.
      Done when every finding is classified and every credential among them is revoked, or
      confirmed revoked, by the owner.
