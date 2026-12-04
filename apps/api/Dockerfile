# syntax=docker/dockerfile:1
FROM python:3.12-slim
WORKDIR /app/apps/api
COPY apps/api/requirements.txt ./requirements.txt
RUN --mount=type=secret,id=proxy_ca,required=false \
    if [ -f /run/secrets/proxy_ca ]; then export PIP_CERT=/run/secrets/proxy_ca; fi; \
    python -m pip install --no-cache-dir -r requirements.txt
COPY apps/api/app ./app
COPY apps/api/gunicorn.conf.py ./gunicorn.conf.py
COPY services/worker /app/services/worker
COPY tools/migrate.py tools/bootstrap_first_admin.py /app/tools/
COPY database/migrations /app/database/migrations
COPY contracts/runtime-openapi.yaml contracts/alert-types.json contracts/datastreams.json /app/contracts/
EXPOSE 5000
CMD ["gunicorn","--config","gunicorn.conf.py","app:create_app()"]
