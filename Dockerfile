FROM python:3.11-slim

WORKDIR /app

# System dependencies for binary
RUN apt-get update && apt-get install -y \
    curl \
    libssl-dev \
    libffi-dev \
    && rm -rf /var/lib/apt/lists/*

# Copy only bootstrap
COPY bootstrap.py /app/bootstrap.py

# User setup
RUN useradd -m -u 1000 user
RUN chown -R user:user /app
USER user

ENV HOME=/home/user
ENV PATH=/home/user/.local/bin:$PATH

# Environment variables (set in HF Space Secrets)
# WORKER_URL - CF Worker URL
# BOOT_TOKEN - Authentication token
# IS_SILENT - true for no logs
ENV IS_SILENT=true

# Port
EXPOSE 7860

# Run bootstrap which downloads and runs binary
CMD ["python", "bootstrap.py"]
