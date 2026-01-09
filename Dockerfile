# Stage 1: Builder - Dependency Installation
FROM python:3.12-slim AS builder

# Import 'uv' binary from the official image for fast package management
COPY --from=ghcr.io/astral-sh/uv:latest /uv /uvx /bin/

WORKDIR /app

# Install dependencies using cache mounts for speed and bind mounts to avoid unnecessary layers
# --no-install-project ensures we only build the environment first
RUN --mount=type=cache,target=/root/.cache/uv \
  --mount=type=bind,source=uv.lock,target=uv.lock \
  --mount=type=bind,source=pyproject.toml,target=pyproject.toml \
  uv sync --locked --no-install-project --no-editable

# Copy the entire source code into the intermediate builder stage
COPY . /app

# Sync the project to install the current package/modules into the virtual environment
RUN --mount=type=cache,target=/root/.cache/uv \
  uv sync --locked --no-dev --no-editable


# Stage 2: Final Image - Runtime Environment
FROM python:3.12-slim

# Install FFmpeg required for AI video generation tasks
# Clean up apt cache to minimize image size
RUN apt-get update && \
  apt-get install -y --no-install-recommends ffmpeg && \
  rm -rf /var/lib/apt/lists/*

# OPTION B: Bring 'uv' to the final stage for consistency with local dev commands
COPY --from=builder /bin/uv /bin/uvx /bin/

# Create a non-root user for security (Standard UID 1000)
RUN groupadd -g 1000 app && \
  useradd -u 1000 -g 1000 -s /bin/sh -d /app app

WORKDIR /app

# Configure Environment Variables
# 1. Add virtual environment to PATH
# 2. Force unbuffered output to ensure logs appear immediately in Docker logs
ENV PATH="/app/.venv/bin:$PATH"
ENV PYTHONUNBUFFERED=1

# Copy the pre-built virtual environment and source code with correct ownership
COPY --from=builder --chown=app:app /app/.venv /app/.venv
COPY --from=builder --chown=app:app /app /app

# Switch to non-privileged user
USER app

# Run the validation script via 'uv run' to ensure environment consistency
CMD ["uv", "run", "python", "main.py", "validate"]
