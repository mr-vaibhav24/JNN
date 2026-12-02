# Build from the project folder:  docker build -f apps/api/Dockerfile .
FROM python:3.14-slim
COPY --from=ghcr.io/astral-sh/uv:0.13.12 /uv /usr/local/bin/uv
WORKDIR /jnn/apps/api
COPY apps/api/pyproject.toml apps/api/uv.lock ./
RUN uv sync --locked --no-dev --no-python-downloads && rm /usr/local/bin/uv
COPY apps/api ./
COPY database /jnn/database
RUN useradd --uid 10001 --no-create-home jnn
USER 10001
ENV PATH=/jnn/apps/api/.venv/bin:$PATH PYTHONUNBUFFERED=1 PYTHONDONTWRITEBYTECODE=1
CMD ["python", "-m", "uvicorn", "app.main:app", "--host", "127.0.0.1", "--port", "8000"]
