FROM python:3.12-slim-bookworm
RUN apt-get update && apt-get install -y --no-install-recommends ffmpeg fonts-hosny-amiri fonts-noto-core fontconfig && rm -rf /var/lib/apt/lists/*
ENV XDG_CACHE_HOME=/tmp/cache
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY *.py ./
USER 65534
CMD ["uvicorn","server:app","--host","0.0.0.0","--port","8000"]
