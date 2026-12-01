# Tasks

## 1. Clients in `di-effect-adapters`

- [x] 1.1 Move the FTP and SFTP functions to `di_effect_adapters.storage.ftp` and `.sftp` with their
      tests, and point the object-store source and sink of `di-effect-data` at them; done when the
      moved tests and `test_object_store_register.py` pass and `di_effect_data.io.connectors.network`
      holds no `ftp` or `sftp` package.
- [x] 1.2 Add `di_effect_adapters.network.http` (`send_http_request`, `HttpStatusError`,
      `http_network_errors`) with its tests, and send the HTTP source's request through it; done when
      the 22 tests of `test_api.py` pass with each terminal error kept.
- [x] 1.3 Move `di_effect_data.io.storage.filesystem` to `di_effect_adapters.storage.filesystem` with
      its tests; done when they pass from the adapters test tree.
- [x] 1.4 Add `create_sqlite_connection` to `di_effect_adapters.database.backends.sqlite` with its
      tests, and open the RDBMS connector's SQLite fallback through it; done when its tests and the
      RDBMS connector tests pass and no module of `di-effect-data` imports `sqlite3`.

## 2. Records of the vendors

- [x] 2.1 Give the adapters registry the records `sftp`, `httpx` and `fsspec` and the manifest their
      extras; remove the data records `api`, `sftp`, `fsspec` and `ftp`, the `network` kind and
      `package_dependency_ids`, make the data record's package required, and remove the two data
      resolvers that lose their last callers; done when both registry tests and the vendor-import
      tests pass.
- [x] 2.2 Make the data extras `api` and `sftp` aliases of `di-effect-adapters[httpx]` and
      `di-effect-adapters[sftp]`, remove `fsspec`, and refresh `uv.lock`; done when the extras tests
      pass and `uv lock --check` passes with no third-party version changed.

## 3. Pages

- [x] 3.1 Amend DR-0040, DR-0041 and its appendix with the placement rule and every row that
      `decision-record-amendments` listed for them; done when each record states the rule, its
      "Evidence and Revisit" names no difference between the rule and the code, and it has one dated
      change-table line.
- [x] 3.2 Update the two data-platform guides, the READMEs of `di-effect-adapters`, `di-effect-data`
      and `packages/`, and the changelog; done when the documentation gates pass.

## 4. The whole

- [x] 4.1 Run the gates that run alone and the unit, property and integration suites on the lane's
      working tree; done when all pass on the tree that is committed.

## Workflow follow-up

- Record in the proposal of `ruling-and-code-repairs`, in a commit of its own after this Change's,
  that the second entry of U18 left it.
- The whole proof, the landing and the publication by ETHOS's flow; then the archive of this Change.
