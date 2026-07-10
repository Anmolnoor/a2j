FROM python:3.12-slim

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY app ./app

ENV JOB_WORKSPACE=/workspace
ENV OLLAMA_BASE_URL=https://ollama.com/api
ENV OLLAMA_MODEL=glm-5.1:cloud
ENV OLLAMA_API_KEY=

EXPOSE 8000

CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
