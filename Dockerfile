FROM python:3.13-slim

# Récupérer l'outil uv depuis son image officielle
COPY --from=ghcr.io/astral-sh/uv:latest /uv /bin/uv

WORKDIR /app
ENV UV_PYTHON_DOWNLOADS=0 UV_LINK_MODE=copy

# 1) D'abord les fichiers de dépendances seuls → cette couche reste en cache
COPY pyproject.toml uv.lock ./
RUN uv sync --locked --no-dev --no-install-project

# 2) Ensuite le code, qui change souvent
COPY src ./src
RUN uv sync --locked --no-dev

# Utiliser le .venv créé DANS l'image
ENV PATH="/app/.venv/bin:$PATH"

ARG APP_VERSION=dev
ENV APP_VERSION=$APP_VERSION

EXPOSE 8000
# 0.0.0.0 : écouter toutes les interfaces, sinon le Mac ne peut pas joindre l'API
CMD ["uvicorn", "supermarket_receipt_api.main:app", "--host", "0.0.0.0", "--port", "8000"]