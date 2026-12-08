# Neha's natural voice (Indic Parler-TTS). Build from the project folder:
#   docker build -f apps/voice/Dockerfile .
# Built for a server with an NVIDIA graphics card (PyTorch with CUDA 12.6, about 5 GB).
# The card's driver comes from the server (NVIDIA Container Toolkit); nothing else is needed here.
# Without a card (very slow, only to try it): --build-arg GROUPS="--group model"
# The model is not in the image. It comes from the models folder of the server.
FROM python:3.12-slim
ARG GROUPS="--group gpu"
COPY --from=ghcr.io/astral-sh/uv:0.13.12 /uv /usr/local/bin/uv
RUN apt-get update && apt-get install -y --no-install-recommends git \
    && rm -rf /var/lib/apt/lists/*
WORKDIR /jnn/apps/voice
COPY apps/voice/pyproject.toml apps/voice/uv.lock ./
RUN uv sync --locked --no-dev $GROUPS --no-python-downloads && rm /usr/local/bin/uv \
    && apt-get purge -y git && apt-get autoremove -y
COPY apps/voice ./
RUN useradd --uid 10001 --no-create-home jnn
USER 10001
ENV PATH=/jnn/apps/voice/.venv/bin:$PATH PYTHONUNBUFFERED=1 PYTHONDONTWRITEBYTECODE=1 HF_HOME=/tmp/hf
CMD ["python", "-m", "uvicorn", "--factory", "voice.main:create_app", "--host", "127.0.0.1", "--port", "8003"]
