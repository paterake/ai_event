FROM python:3.12-slim
WORKDIR /app
COPY pyproject.toml uv.lock README.md ./
COPY src/ ./src/
COPY config/ ./config/
RUN pip install uv && uv sync --no-dev
EXPOSE 8080
CMD ["uv", "run", "uvicorn", "ai_rsvp.app:app", "--host", "0.0.0.0", "--port", "8080"]
