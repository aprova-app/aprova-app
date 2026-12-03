ARG PYTHON_VERSION=3.12-slim
FROM python:${PYTHON_VERSION}

ARG APP_HOME=/app
ARG APT_PACKAGES="gcc libpq-dev"

ARG PYTHONDONTWRITEBYTECODE=1
ARG PYTHONUNBUFFERED=1

ENV PYTHONDONTWRITEBYTECODE=${PYTHONDONTWRITEBYTECODE}
ENV PYTHONUNBUFFERED=${PYTHONUNBUFFERED}

WORKDIR ${APP_HOME}

RUN apt-get update && \
    apt-get install -y --no-install-recommends ${APT_PACKAGES} && \
    rm -rf /var/lib/apt/lists/*

COPY requirements.txt .

RUN pip install --no-cache-dir -r requirements.txt

COPY . .