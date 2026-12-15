FROM python:3.12-slim-bookworm AS base
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
RUN groupadd --gid 10001 cybershield && useradd --uid 10001 --gid 10001 --no-create-home cybershield
COPY app.py questions.py schema.sql ./
COPY templates ./templates
COPY static ./static
COPY deploy/docker/entrypoint.py /app/container_entrypoint.py
STOPSIGNAL SIGINT
USER 10001:10001
EXPOSE 5000
ENTRYPOINT ["python", "/app/container_entrypoint.py"]
CMD ["python", "app.py"]

FROM base AS test
USER root
COPY requirements-dev.txt .
RUN pip install --no-cache-dir -r requirements-dev.txt
COPY tests ./tests
USER 10001:10001
CMD ["python", "-m", "pytest", "-q", "-p", "no:cacheprovider"]

FROM base AS runtime
