# Build from the repo root so vendor/demo-kit is in the context:
#   docker build -f apps/demo/Dockerfile .
FROM python:3.12-slim

WORKDIR /app

COPY apps/demo/requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY apps/demo/app.py apps/demo/settings.py apps/demo/clients.py ./
COPY apps/demo/domain ./domain
COPY apps/demo/export ./export
COPY apps/demo/panels ./panels
COPY apps/demo/routes ./routes
COPY apps/demo/api ./api
COPY apps/demo/ingest ./ingest
COPY apps/demo/session ./session
COPY apps/demo/usage ./usage
COPY apps/demo/static ./static
COPY apps/demo/templates ./templates
COPY apps/demo/seed ./seed
COPY apps/demo/samples ./samples
COPY vendor/demo-kit ./vendor/demo-kit

ENV PYTHONUNBUFFERED=1
EXPOSE 8080

CMD ["uvicorn", "app:app", "--host", "0.0.0.0", "--port", "8080"]
