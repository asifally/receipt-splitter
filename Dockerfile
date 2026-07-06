FROM python:3.14-slim

WORKDIR /app

# Install uv directly into the container layer
COPY --from=ghcr.io/astral-sh/uv:latest /uv /uvx /bin/

# Copy dependencies first to leverage caching
COPY pyproject.toml uv.lock ./
RUN uv pip install --system -r pyproject.toml

# Copy application script
COPY app.py ./

EXPOSE 8501

# Bind globally so Docker can route traffic outside the container
CMD ["streamlit", "run", "app.py", "--server.port=8501", "--server.address=0.0.0.0"]