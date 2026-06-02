# ─── Stage 1: build dependencies into a venv ─────────────────────────────────
FROM python:3.12-slim AS builder

WORKDIR /build

RUN python -m venv /opt/venv
ENV PATH="/opt/venv/bin:$PATH"

# Install deps first (layer cache: only re-runs if pyproject.toml changes)
COPY pyproject.toml README.md ./
COPY src/ src/
RUN pip install --no-cache-dir --upgrade pip && \
    pip install --no-cache-dir .

# ─── Stage 2: test (builder + dev deps + test files) ─────────────────────────
FROM builder AS test

COPY tests/ tests/
RUN pip install --no-cache-dir ".[dev]"

# ─── Stage 3: lean runtime image ─────────────────────────────────────────────
FROM python:3.12-slim AS runtime

ENV PATH="/opt/venv/bin:$PATH" \
    PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

# Non-root user for security
RUN useradd --create-home --shell /bin/bash --uid 1001 swarm

WORKDIR /app

COPY --from=builder /opt/venv /opt/venv
COPY --chown=swarm:swarm scenarios/ scenarios/

USER swarm

EXPOSE 8000

# Default: API server. Override for CLI: docker run ... disaster-swarm bogota
ENTRYPOINT ["disaster-swarm-api"]
CMD []
