FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    POETRY_VERSION=2.2.1 \
    POETRY_VIRTUALENVS_CREATE=false \
    POETRY_NO_INTERACTION=1

RUN pip install --no-cache-dir "poetry==$POETRY_VERSION"

WORKDIR /app

COPY pyproject.toml poetry.lock* /app/
RUN poetry install --only main --no-root

COPY . /app
ARG RUN_TESTS=0
RUN if [ "$RUN_TESTS" = "1" ]; then python manage.py test; else echo "Skipping tests on image build"; fi

EXPOSE 8000

CMD ["sh", "/app/entrypoint.sh"]
