# 📑 PRD & ARQUITETURA SISTÊMICA: ECOSSISTEMA MULTI-AGENTE DE SOCIAL COMMERCE

## 1. 🎯 Visão Geral do Produto & Objetivos de Negócio

* **Objetivo Primário:** Criar uma operação autônoma de comércio digital que minera produtos de alta demanda, calcula viabilidade matemática, cadastra em múltiplos canais, gera vídeos virais com IA e escala vendas através de uma rede automatizada de criadores afiliados.
* **Modelo de Negócio:** Dropshipping Híbrido (Nacional para agilidade de entrega + Internacional para margens elevadas) distribuído em **4 canais simultâneos**:
  1. *TikTok Shop:* Venda por impulso social + exército de afiliados.
  2. *Shopee Vídeo:* Venda por impulso + forte confiança de entrega nacional.
  3. *Mercado Livre (Anúncios + Clips):* Venda por busca ativa (zero dependência de influenciadores).
  4. *YouTube Shopping (Shorts + Reviews):* Venda perpétua (*Evergreen*) de longo prazo e validação de confiança.

---

## 2. ☁️ Infraestrutura & Harness de Execução (Stack SOTA)

O sistema opera no modelo **"Nuvem Leve 24/7 + Motor de Execução Resiliente"**:

```mermaid
graph TD
    subgraph EdgeLayer [1. Camada de Borda 24/7 - Cloudflare & Nuvem]
        CW[Cloudflare Workers: Webhooks do Telegram + Cron Triggers 24h]
        DB[(Supabase / PostgreSQL: Fila de Eventos, Checkpoints & Memória)]
    end

    subgraph AgentHarness [2. Harness de Execução - LangGraph Framework]
        LG[LangGraph StateGraph: Orquestrador com Persistência & Checkpointing]
        Mem[Memória Semântica & Vetorial: Feedback Loop de Vendas]
    end

    subgraph UserInterface [3. Camada de Controle & Notificação]
        TG[Telegram Bot: Aprovações Financeiras Human-in-the-Loop]
    end

    subgraph MediaPipeline [4. Pipeline de Processamento de Mídia]
        FF[FFmpeg / MoviePy: Edição Dinâmica de Vídeo]
        TTS[Neural TTS: Vozes Sintéticas Ultra-Realistas]
        Sub[Whisper: Legendas Dinâmicas Sincronizadas]
    end

    CW <-->|Eventos & Comandos| DB
    CW <-->|Interface Instantânea| TG
    DB <--> LG
    LG --> Mem
    LG --> MediaPipeline
```

### Tecnologias Escolhidas:
* **Orquestrador de Agentes (Harness):** `LangGraph` (Python). Permite grafos de estado com pontos de interrupção nativos (`interrupt()`) para pausas de aprovação humana e recuperação automática em caso de desligamento.
* **Camada 24h Online:** `Cloudflare Workers` (JavaScript/TypeScript) + `Supabase (PostgreSQL)`.
* **Motor de Mídia:** `FFmpeg` + `MoviePy` + `Edge-TTS/ElevenLabs` + `OpenAI Whisper` para legendas dinâmicas.

---

## 3. 👥 Matriz de Esquadrões & Agentes (Squad Architecture)

A inteligência é dividida em **3 Squads Especializados** supervisionados por um **Diretor Geral (Orquestrador Master)**:

```
                      ┌────────────────────────────────────────┐
                      │    👑 ORQUESTRADOR MASTER & CÉREBRO    │
                      └──────────────────┬─────────────────────┘
                                         │
        ┌────────────────────────────────┼────────────────────────────────┐
        ▼                                ▼                                ▼
┌──────────────────────┐      ┌──────────────────────┐      ┌──────────────────────┐
│  📦 SQUAD 1: SUPPLY   │      │   🎬 SQUAD 2: MÍDIA  │      │ 🤝 SQUAD 3: AFILIADOS│
├──────────────────────┤      ├──────────────────────┤      ├──────────────────────┤
│ • Trend Hunter       │      │ • Hook & Scriptwriter│      │ • Creator Scout      │
│ • Unit Economics     │      │ • Media Assembler    │      │ • Bayesian Outreach  │
│ • Bass Lifecycle     │      │ • Multi-SEO Publisher│      │ • Tracking & CRM     │
└──────────────────────┘      └──────────────────────┘      └──────────────────────┘
```

---

## 4. 🔬 Framework Científico Embarcado (Modelos Matemáticos)

| Modelo Científico | Aplicação Prática no Sistema | Critério de Decisão |
| :--- | :--- | :--- |
| **Score PVS (Product Viability Score)** | Avaliação multidimensional do produto garimpado. | $\text{PVS} \ge 75 \rightarrow$ Aprovado automaticamente. |
| **Curva de Difusão de Bass** | Identificação da fase do ciclo de vida da tendência. | $\frac{d^2V}{dt^2} > 0 \rightarrow$ Expansão; $\le 0 \rightarrow$ Travar amostras. |
| **Thompson Sampling (MAB)** | Alocação probabilística de ganchos de vídeo. | 70% nos ganchos com maior $\alpha$ (vendas); 30% em exploração. |
| **Valor Esperado Bayesiano** | Seleção matemática de influenciadores para envio de amostras. | $E[\text{Lucro}] > 3 \times \text{Custo da Amostra}$. |
| **Psicometria Flesch-Kincaid** | Otimização neurolinguística da linguagem do roteiro. | Pontuação $> 75$ (vocabulário simples, foco no Sistema 1). |

---

## 5. 🛡️ Políticas de Autonomia & Fronteira de Risco (*Human-in-the-Loop*)

```
┌─────────────────────────────────────────────────────────────┐
│ 🟢 ZONA AUTÔNOMA (100% Execução da IA / Custo R$ 0,00)      │
│ • Mineração contínua em todas as fontes de dados            │
│ • Cálculo de custos, margens e simulação de lucros          │
│ • Criação de títulos, descrições e SEO para 4 plataformas   │
│ • Montagem e renderização dos vídeos com IA                 │
│ • Postagem de vídeos nos perfis próprios                    │
│ • Prospecção fria e envio de propostas para criadores       │
│ • Ajuste contínuo dos prompts via dados de vendas passadas  │
└─────────────────────────────────────────────────────────────┘
                              │
                              ▼
┌─────────────────────────────────────────────────────────────┐
│ 🟡 ZONA DE APROVAÇÃO HUMANA (Disparo via Bot do Telegram)   │
│ 1. [Envio de Amostra Física]: Disparado quando um criador   │
│    com E[Lucro] validado aceita a parceria (gera frete/item)│
│ 2. [Validação de Preço Final]: Confirmação de margem mínima │
│    antes do primeiro anúncio ir ao ar                       │
└─────────────────────────────────────────────────────────────┘
```
