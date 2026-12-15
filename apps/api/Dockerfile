FROM python:3.12-slim
WORKDIR /srv/api
ENV PYTHONUNBUFFERED=1 PYTHONDONTWRITEBYTECODE=1
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt && useradd -m api
COPY --chown=api:api . .
RUN find app migrations tests -name '*.py' -exec chmod 644 {} +
USER api
CMD ["uvicorn","app.main:app","--host","0.0.0.0","--no-access-log"]
