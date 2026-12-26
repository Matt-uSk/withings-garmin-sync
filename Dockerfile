FROM python:3.12-slim

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY *.py LICENSE ./

VOLUME ["/data"]

ENV PYTHONUNBUFFERED=1 \
    GARMIN_SESSION_FILE=/data/garmin_session \
    SYNC_INTERVAL=7200

HEALTHCHECK --interval=10m --start-period=5m CMD ["python", "healthcheck.py"]

CMD ["python", "entrypoint.py"]
