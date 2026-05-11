FROM python:3.12-slim

WORKDIR /opt/dagster/app

# hadolint ignore=DL3013
RUN pip install --no-cache-dir dagster==1.13.3 dagster-webserver==1.13.3 pyrsistent attrs cachetools lazy-object-proxy pluggy packaging typing-extensions typer pyyaml defusedxml sqlalchemy

ENTRYPOINT ["/opt/dagster/di-effect/di-effect", "tools", "dagster", "exec", "--"]
