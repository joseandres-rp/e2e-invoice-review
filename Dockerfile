# One image with the screens and the API. `.dockerignore` lists what may enter it.

FROM node:24.24.0-slim AS frontend
WORKDIR /build
RUN npm install --global pnpm@12.31.0
COPY frontend/package.json frontend/pnpm-lock.yaml frontend/pnpm-workspace.yaml ./
RUN pnpm install --frozen-lockfile
COPY frontend/ ./
RUN pnpm build

FROM python:3.12.16-slim
# Libraries that Microsoft's SQL driver needs.
RUN apt-get update \
    && apt-get install --yes --no-install-recommends libgssapi-krb5-2 libkrb5-3 libltdl7 \
    && rm -rf /var/lib/apt/lists/*
COPY --from=ghcr.io/astral-sh/uv:0.14.0 /uv /usr/local/bin/uv

WORKDIR /srv/backend
ENV PATH="/srv/backend/.venv/bin:$PATH" PYTHONUNBUFFERED=1
COPY backend/pyproject.toml backend/uv.lock ./
RUN uv sync --locked --no-dev --no-cache --compile-bytecode
COPY backend/app ./app
COPY --from=frontend /build/dist /srv/frontend/dist

# Run as a normal user that can't change the app.
RUN useradd --system app
USER app
EXPOSE 8000
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
