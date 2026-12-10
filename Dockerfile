FROM python:3.12-slim
WORKDIR /app
COPY pyproject.toml README.md ./
COPY src ./src
COPY frontend ./frontend
COPY scripts ./scripts
RUN pip install --no-cache-dir -e ".[dev,documents]"
EXPOSE 8100
CMD ["sh", "-c", "python scripts/seed_public_demo.py && python -m uvicorn provenyxis.api:app --app-dir src --host 0.0.0.0 --port ${PORT:-8100}"]
