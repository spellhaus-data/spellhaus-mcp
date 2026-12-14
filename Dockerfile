FROM python:3.11-slim

WORKDIR /app

COPY LICENSE pyproject.toml README.md spellhaus_mcp.py ./

RUN pip install --no-cache-dir --no-deps .

ENTRYPOINT ["python3", "/app/spellhaus_mcp.py"]
