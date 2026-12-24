FROM python:3.12-slim
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 CINDER_HOST=0.0.0.0 CINDER_PORT=8000
WORKDIR /app
COPY requirements.txt ./
RUN python -m pip install --no-cache-dir --upgrade pip && python -m pip install --no-cache-dir -r requirements.txt
COPY main.py ./
COPY src ./src
COPY web ./web
RUN groupadd --system --gid 10001 cinder && useradd --system --uid 10001 --gid cinder --no-create-home cinder && chown -R cinder:cinder /app
USER 10001:10001
EXPOSE 8000
CMD ["python", "main.py"]
