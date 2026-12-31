FROM python:3.12-slim
WORKDIR /srv
COPY v2/app /srv/app
USER 10001:10001
ENTRYPOINT ["python","-m","app.services"]
