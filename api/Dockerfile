FROM cr.yandex/mirror/library/python:3.11-slim
WORKDIR /app
RUN pip install --no-cache-dir flask redis psutil requests-unixsocket
COPY app.py .
CMD ["python3", "app.py"]
