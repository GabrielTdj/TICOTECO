# ==============================================================================
# SOCIAL COMMERCE AI - DOCKER CONTAINER DE PRODUÇÃO
# ==============================================================================
FROM python:3.11-slim

# Evita que o Python gere arquivos .pyc e força flush imediato nos logs
ENV PYTHONDONTWRITEBYTECODE=1
ENV PYTHONUNBUFFERED=1
ENV DEBIAN_FRONTEND=noninteractive

WORKDIR /app

# Instala dependências do sistema operacional necessárias para FFmpeg e renderização
RUN apt-get update && apt-get install -y --no-install-recommends \
    ffmpeg \
    libsm6 \
    libxext6 \
    curl \
    ca-certificates \
    && rm -rf /var/lib/apt/lists/*

# Instala dependências Python
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copia o código-fonte do projeto
COPY . .

# Cria diretórios de dados e exportações
RUN mkdir -p database exports/marketplace_payloads

# Comando padrão: Inicia o servidor Telegram Bot 24/7
CMD ["python", "server.py"]
