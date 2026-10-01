# ☁️ ARQUITETURA CLOUDFLARE: INFRAESTRUTURA EDGE 24/7

Este documento detalha a implementação da camada **Cloudflare**, garantindo que a operação fique 24h ativa com custo zero de infraestrutura e latência ultrabaixa.

---

## 🏗️ 1. Componentes Cloudflare no Ecossistema

```mermaid
graph TD
    subgraph CloudflareEcosystem [🌐 Ecossistema Cloudflare Edge]
        CW[1. Cloudflare Workers: Webhook Telegram & API Gateway]
        CRON[2. Cron Triggers: Agendador de Verificações 24/7]
        R2[3. Cloudflare R2: Armazenamento de Vídeos & Imagens - Zero Taxa Egress]
        D1[4. Cloudflare D1 / Queues: Fila de Tarefas & Eventos Assíncronos]
    end

    subgraph ExternalServices [🔌 Serviços Externos]
        TG[Telegram Bot API]
        PythonWorker[Motor de Agentes Python / LangGraph]
        Supabase[(PostgreSQL / Supabase)]
    end

    TG <-->|Webhook Instantâneo| CW
    CRON -->|Disparo Periódico| CW
    CW <-->|Enfileiramento| D1
    D1 <-->|Processamento de Lotes| PythonWorker
    PythonWorker -->|Upload de Vídeos Renderizados| R2
    CW <-->|Sincronização de Estado| Supabase
```

---

## ⚙️ 2. Papel de Cada Serviço Cloudflare

### 1. Cloudflare Workers (O Porteiro 24h & Webhook)
* **Função:** Recebe os cliques de aprovação (`[ ✅ Aprovar ]` / `[ ❌ Rejeitar ]`) do seu Telegram em milissegundos.
* **Vantagem:** Fica 100% online sem você precisar manter servidores caros ligados.
* **Plano:** Gratuito (até 100.000 requisições/dia).

### 2. Cloudflare Cron Triggers (O Despertador Automático)
* **Função:** Dispara rotinas a cada 1 hora ou 6 horas para checar novas tendências nas APIs e verificar o status de postagem de criadores parceiros.

### 3. Cloudflare R2 (Hospedagem dos Vídeos Gerados)
* **Função:** Armazena os vídeos renderizados (MP4) e fotos de catálogo em alta resolução.
* **O Grande Diferencial:** **Taxa zero de transferência (Zero Egress Fees)**. Ao contrário da Amazon AWS S3, a Cloudflare não cobra pelo tráfego de download dos seus vídeos quando as redes sociais forem baixá-los para postagem.

### 4. Cloudflare Queues / D1 (Fila de Tarefas)
* **Função:** Enfileira as tarefas mineradas durante a noite para que o motor de execução (Python/LangGraph) processe tudo sem perda de dados.

---

## 📄 3. Configuração do `wrangler.toml` (Arquivo de Configuração do Worker)

```toml
name = "social-commerce-edge-worker"
main = "src/index.ts"
compatibility_date = "2026-08-21"

# Agendador 24/7 (Executa a cada 2 horas)
[triggers]
crons = ["0 */2 * * *"]

# Bucket R2 para armazenar os vídeos dos anúncios
[[r2_buckets]]
binding = "MEDIA_BUCKET"
bucket_name = "social-commerce-videos"

# Variáveis de Ambiente Seguras
[vars]
TELEGRAM_BOT_NAME = "SocialCommerceAIBot"
ENVIRONMENT = "production"
```

---

## 🚀 4. Como esse Módulo se Conecta aos Agentes

1. O **Cloudflare Worker** recebe os dados e os comandos do Telegram.
2. Os dados de vídeo gerados pelo **Squad 2 (Mídia)** são enviados diretamente para o **Cloudflare R2**.
3. O link público e ultrarrápido do vídeo no R2 é enviado para o **Squad de Publicação** e para os **Influenciadores** baixarem e postarem.
