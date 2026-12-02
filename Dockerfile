FROM python:3.12-slim
WORKDIR /app
RUN apt-get update && apt-get install -y --no-install-recommends ffmpeg g++ cmake && rm -rf /var/lib/apt/lists/*
COPY . .
RUN pip install --no-cache-dir '.[visual,test]'
CMD ["python","-m","pytest","-q"]
