FROM python:3.12-slim
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY . .
RUN useradd -m apkdetect && mkdir -p /app/data && chown -R apkdetect /app/data
USER apkdetect
ENV APKDETECT_HOST=0.0.0.0 APKDETECT_PORT=8000
EXPOSE 8000
VOLUME ["/app/data"]
CMD ["python", "run.py", "--no-browser"]
