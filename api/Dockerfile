FROM cr.yandex/mirror/library/python:3.11-slim
WORKDIR /app
RUN pip install --no-cache-dir flask redis gunicorn
COPY app.py .
CMD ["gunicorn", "-w", "2", "--threads", "2", "-b", "0.0.0.0:5000", "--access-logfile", "-", "app:app"]
