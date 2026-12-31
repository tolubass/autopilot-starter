FROM python:3.12-slim

WORKDIR /app
COPY pyproject.toml README.md ./
COPY src ./src
RUN pip install --no-cache-dir ".[api]"

# Your private files (config/profile.yaml, .env, data/) are NOT copied into the image: mount them at run time.
ENV AUTOPILOT_DATA_DIR=/data
VOLUME ["/data", "/app/config"]

CMD ["python", "-m", "autopilot", "doctor"]
