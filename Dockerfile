FROM python:3.12-slim

WORKDIR /app
COPY server.py /app/server.py

ENV PORT=8080
ENV DATA_DIR=/app/data
EXPOSE 8080

CMD ["python", "-u", "/app/server.py"]
