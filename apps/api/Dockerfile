FROM python:3.12-slim AS models
COPY download_models.py /
RUN python /download_models.py

FROM python:3.12-slim
WORKDIR /srv/api
ENV PYTHONUNBUFFERED=1 PYTHONDONTWRITEBYTECODE=1 HF_HUB_OFFLINE=1
COPY requirements.txt .
RUN --mount=type=cache,target=/root/.cache/pip pip install --timeout 120 -r requirements.txt && useradd -m api
COPY --from=models /models /models
COPY --chown=api:api . .
RUN find app migrations tests download_models.py -name '*.py' -exec chmod 644 {} +
USER api
CMD ["uvicorn","app.main:app","--host","0.0.0.0","--no-access-log"]
