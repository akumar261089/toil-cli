FROM python:3.11-slim
RUN apt-get update && apt-get install -y \
    git \
    curl \
    ripgrep \
    nodejs \
    npm \
    golang-go \
    && rm -rf /var/lib/apt/lists/*
RUN pip install pytest ruff tree-sitter
# Install Playwright
RUN pip install playwright
RUN playwright install chromium --with-deps
RUN useradd -m -u 1000 sandbox
WORKDIR /workspace
USER sandbox
