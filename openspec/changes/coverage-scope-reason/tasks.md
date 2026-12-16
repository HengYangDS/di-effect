# Tasks

## 1. Record the reason

- [x] 1.1 Add a comment above `noxfile.py ethos-role=tooling` in `.gitattributes` saying that Nox
      runs the file and that the repository tests import it. Done when every role line in the file
      has its reason above it.

## 2. Check

- [x] 2.1 Read `git check-attr ethos-role -- noxfile.py` and run the format checks on the Change's
      files. Done when the role is `tooling` and both checks pass.
