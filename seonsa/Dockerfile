# 선사시대 서버 (파이썬 표준 라이브러리만 사용)
FROM python:3.12-slim
WORKDIR /app
COPY *.py ./
COPY game ./game
COPY data ./data
COPY admin ./admin
COPY static ./static
ENV PYTHONUNBUFFERED=1 \
    SEONSA_HOST=0.0.0.0 \
    SEONSA_PORT=8080 \
    SEONSA_SAVE=/data/world.json
EXPOSE 8080
CMD ["python", "server.py"]
