FROM cr.yandex/mirror/library/alpine:latest
RUN apk add --no-cache python3 py3-flask py3-redis
WORKDIR /app
COPY app.py .
CMD ["python3", "app.py"]
