FROM dockerproxy.com/library/python:3.10-slim

WORKDIR /opt/dagster/app

RUN pip install --no-cache-dir dagster dagster-webserver pyrsistent attrs cachetools lazy-object-proxy pluggy packaging typing-extensions

COPY entrypoint.sh /opt/dagster/entrypoint.sh
RUN chmod +x /opt/dagster/entrypoint.sh

ENTRYPOINT ["/opt/dagster/entrypoint.sh"]
