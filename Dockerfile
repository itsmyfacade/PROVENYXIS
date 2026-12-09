FROM python:3.12-slim
WORKDIR /app
COPY pyproject.toml README.md ./
COPY src ./src
COPY frontend ./frontend
RUN pip install --no-cache-dir -e ".[dev,documents]"
EXPOSE 8100
CMD ["python", "-m", "uvicorn", "atlas.api:app", "--app-dir", "src", "--host", "0.0.0.0", "--port", "8100"]
