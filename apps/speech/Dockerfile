# Build from the project folder:  docker build -f apps/speech/Dockerfile .
# The models are not in the image. They come from the models folder of the server.
# For IndicConformer (JNN_SPEECH_EARS=indic-conformer) add PyTorch:
#   docker build -f apps/speech/Dockerfile --build-arg GROUPS="--group conformer" .
FROM python:3.14-slim
ARG GROUPS=""
COPY --from=ghcr.io/astral-sh/uv:0.13.12 /uv /usr/local/bin/uv
WORKDIR /jnn/apps/speech
COPY apps/speech/pyproject.toml apps/speech/uv.lock ./
RUN uv sync --locked --no-dev $GROUPS --no-python-downloads && rm /usr/local/bin/uv
COPY apps/speech ./
RUN useradd --uid 10001 --no-create-home jnn
USER 10001
ENV PATH=/jnn/apps/speech/.venv/bin:$PATH PYTHONUNBUFFERED=1 PYTHONDONTWRITEBYTECODE=1 HF_HOME=/tmp/hf
CMD ["python", "-m", "uvicorn", "--factory", "speech.main:create_app", "--host", "127.0.0.1", "--port", "8002"]
