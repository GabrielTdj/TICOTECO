# 🚀 ROTEIRO DE IMPLEMENTAÇÃO PASSO A PASSO (ANTIGRAVITY BLUEPRINT)

Este roteiro orienta a execução técnica no Antigravity, dividido em fases incrementais para garantir validação e estabilidade contínua.

---

## 📅 Visão Geral das Fases

```
┌─────────────────────────────────────────────────────────────┐
│ FASE 1: Fundação & Fila de Aprovação (Telegram + DB)       │
│ • Configuração do Supabase / PostgreSQL                     │
│ • Bot do Telegram com botões inline de aprovação            │
└──────────────────────────────┬──────────────────────────────┘
                               │
                               ▼
┌─────────────────────────────────────────────────────────────┐
│ FASE 2: Squad 1 - Motor de Inteligência & Score PVS         │
│ • Agente Minerador (Scrapers / APIs)                        │
│ • Agente de Viabilidade com cálculo PVS >= 75              │
└──────────────────────────────┬──────────────────────────────┘
                               │
                               ▼
┌─────────────────────────────────────────────────────────────┐
│ FASE 3: Squad 2 - Fábrica de Conteúdo & Omnichannel         │
│ • Roteiros com a Matriz dos 5 Ganchos e Flesch Score        │
│ • Pipeline de Mídia (TTS + Legendas + FFmpeg)               │
│ • Gerador de Catálogo SEO (TikTok, Shopee, ML, YouTube)     │
└──────────────────────────────┬──────────────────────────────┘
                               │
                               ▼
┌─────────────────────────────────────────────────────────────┐
│ FASE 4: Squad 3 - Máquina de Afiliados (ROI Bayesiano)      │
│ • Caçador de Criadores & Cálculo E[Lucro]                   │
│ • Disparo da fila de aprovação no Telegram para Amostras    │
└──────────────────────────────┬──────────────────────────────┘
                               │
                               ▼
┌─────────────────────────────────────────────────────────────┐
│ FASE 5: Grafo Unificado no LangGraph & Autoaprendizagem     │
│ • Integração total dos 3 Squads no StateGraph               │
│ • Checkpoints persistentes e Feedback Loop de Vendas        │
└─────────────────────────────────────────────────────────────┘
```

---

## 🛠️ Ordem Exata de Comandos e Prompts para Iniciar no Antigravity

Quando for iniciar a fase prática de código, envie os comandos nesta ordem:

### Passo 1: Inicialização do Workspace & Cloudflare Edge
> *"Crie a estrutura de diretórios do projeto com pastas para `squads/`, `core/`, `database/`, `media_pipeline/`, `interfaces/telegram/` e a pasta `cloudflare_edge/` para o Worker e R2 Storage."*

### Passo 2: Configuração da Borda Cloudflare (Workers + R2)
> *"Configure o serviço `cloudflare_edge/wrangler.toml` e o webhook do Telegram no Cloudflare Worker para garantir operação 24/7 e armazenamento de vídeos no R2 sem custos de tráfego (Zero Egress)."*

### Passo 3: Banco de Dados & Fila de Eventos
> *"Crie o módulo `database/db.py` com as conexões e migrações SQL baseadas no arquivo `data_contracts_schemas.md`."*

### Passo 4: Telegram Bot & Human-in-the-loop
> *"Implemente o serviço `interfaces/telegram/bot.py` integrado ao Webhook para envio de alertas e botões inline `[ ✅ Aprovar Amostra ]` e `[ ❌ Rejeitar ]`."*

### Passo 5: Squad 1 (Minerador & PVS)
> *"Construa o `squads/squad_supply.py` com o algoritmo de pontuação PVS e filtro de Curva de Bass usando os prompts do `master_prompts_squads.md`."*

### Passo 6: Squad 2 (Roteiros & Renderizador de Vídeo)
> *"Implemente o `squads/squad_media.py` com geração dos 5 tipos de ganchos, renderização automatizada com MoviePy/FFmpeg e upload direto para o Cloudflare R2."*

### Passo 7: Squad 3 (Afiliados & ROI Bayesiano)
> *"Implemente o `squads/squad_affiliates.py` com a fórmula do Valor Esperado de Retorno antes de disparar aprovações no Telegram."*

### Passo 8: Orquestrador Master (LangGraph StateGraph)
> *"Una todos os Squads no `core/orchestrator.py` usando LangGraph com checkpoints no PostgreSQL e pontos de interrupção `interrupt()`."*
