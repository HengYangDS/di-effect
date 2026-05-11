FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1
ENV PYTHONUNBUFFERED=1

RUN pip install --no-cache-dir --upgrade pip \
    && pip install --no-cache-dir \
        attrs \
        cachetools \
        defusedxml \
        fastapi \
        lazy-object-proxy \
        packaging \
        pluggy \
        pymysql \
        pyrsistent \
        pyyaml \
        sqlalchemy \
        typer \
        typing-extensions \
        uvicorn

RUN pip install --no-cache-dir 'dolphindb>=3.0.3.0' || true

WORKDIR /opt/di-effect
ENTRYPOINT ["/opt/di-effect/di-effect"]
