FROM python:3.12-slim
WORKDIR /app
COPY app.py wsgi.py ./
COPY static ./static
RUN useradd --uid 10001 --create-home appuser && mkdir /data && chown -R appuser:appuser /data
USER appuser
ENV BIND=0.0.0.0 PORT=8080 DATABASE_PATH=/data/marketnexus.sqlite3 PYTHONUNBUFFERED=1
EXPOSE 8080
VOLUME ["/data"]
CMD ["python","app.py"]
