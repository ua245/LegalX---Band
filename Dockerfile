FROM python:3.11-slim

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt \
    && pip install --no-cache-dir 'band-sdk[langgraph]' langchain-openai

COPY config/ config/
COPY prompts/ prompts/
COPY backend/ backend/
COPY scripts/ scripts/

ENV PYTHONPATH=/app

CMD ["python", "-m", "backend.run_agents"]
