# base image
FROM python:3.12-slim AS base

# system setuo
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 
    

#  non-root user for the app to run as
RUN groupadd --system app && useradd --system --gid app --home /app app

WORKDIR /app

# dependencies
COPY requirements.txt ./
COPY src/app/requirements.txt src/app/requirements.txt
COPY src/synthetic/requirements.txt src/synthetic/requirements.txt
COPY src/ingestion/requirements.txt src/ingestion/requirements.txt
RUN pip install -r requirements.txt

COPY src/ ./src/


# drop root privileges before running the app.
USER app

EXPOSE 8000

# uvicorn binds to 0.0.0.0 so the container is reachable from outside.
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000", "--app-dir", "src"]