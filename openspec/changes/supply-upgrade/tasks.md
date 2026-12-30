## 1. Refresh the uv lock

- [x] 1.1 Run `uv lock --upgrade` in the lane and confirm `uv.lock` is the only tracked file changed; done when `git diff --stat` shows `uv.lock` only.
- [ ] 1.2 Run the repository's check command and proof as its governance declares; done when the checks pass on the lane head.
