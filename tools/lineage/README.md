# Lineage Stack

Marquez and its database: the server that receives the OpenLineage run events the governance
package emits.

---

## Files

- [`docker-compose.marquez.yml`](docker-compose.marquez.yml): Marquez with the development
  configuration its image ships, its Postgres database, their healthchecks and the named volume.

---

## Start

From the repository root:

```bash
docker compose -f tools/lineage/docker-compose.marquez.yml up -d --wait
```

`--wait` returns when the Marquez API and its database answer. The API is published on
`127.0.0.1:5000`; set `DI_EFFECT_IT_MARQUEZ_PORT` in front of the command when that port is taken.
The Marquez image is built for `linux/amd64` only and runs emulated on other hosts.

---

## Stop

```bash
docker compose -f tools/lineage/docker-compose.marquez.yml down --volumes
```

---

## Proof

`nox -s services` starts this stack as a Compose project of its own on a free host port, runs
`tests/services/lineage` against it and removes it afterwards.
