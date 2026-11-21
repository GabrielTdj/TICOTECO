# 🎬 TICOTECO — Piloto Automático de Social Commerce e Remixes de Vídeo 9:16

[![Python](https://img.shields.io/badge/Python-3.14_%7C_3.11%2B-blue?style=for-the-badge&logo=python)](https://www.python.org/)
[![LangGraph](https://img.shields.io/badge/Orchestrator-LangGraph-FF6F00?style=for-the-badge&logo=langchain)](https://langchain-ai.github.io/langgraph/)
[![MoviePy](https://img.shields.io/badge/Video_Engine-MoviePy_%2B_FFmpeg-green?style=for-the-badge&logo=ffmpeg)](https://zulko.github.io/moviepy/)
[![Edge TTS](https://img.shields.io/badge/Audio-Neural_TTS_pt--BR-purple?style=for-the-badge)](https://github.com/rany2/edge-tts)
[![Cloudflare](https://img.shields.io/badge/Storage-Cloudflare_R2_Zero_Egress-F38020?style=for-the-badge&logo=cloudflare)](https://workers.cloudflare.com/)
[![Telegram](https://img.shields.io/badge/Human--in--the--Loop-Telegram_Bot-2CA5E0?style=for-the-badge&logo=telegram)](https://telegram.org/)
[![Pytest](https://img.shields.io/badge/Tests-93%2F93_PASS_100%25-brightgreen?style=for-the-badge&logo=pytest)](https://pytest.org/)

> ### 🇺🇸 Executive Summary (English)
> **TICOTECO** is an autonomous end-to-end social commerce and dropshipping engine orchestrating multi-agent state machines via **LangGraph**. It continuously mines viral breakout products across **Mercado Livre Trends API**, **Shopee Search Suggest**, and **Google Trends**, validates unit economics with a deterministic Product Viability Score (PVS $\ge$ 75), synthesizes neural Brazilian Portuguese voiceovers with **Edge-TTS**, and programmatically edits **9:16 vertical viral video remixes** with dynamic graphic overlays using **MoviePy + FFmpeg**. It models influencer sample ROI through **Bayesian expected return mathematics**, enforces cash-outflow governance through **Human-in-the-Loop Telegram approvals**, and publishes approved products directly to the **Mercado Livre official catalog via REST API**. Verified by a comprehensive suite of **93 tests across 17 test suites passing at 100%**.

---

## 💼 O Caso de Negócio & Oportunidade de Mercado

### 1. O Risco de Capital no Social Commerce
A venda de produtos físicos em redes sociais (TikTok, Instagram Reels, Shopee e Mercado Livre) cresce a taxas exponenciais, mas pequenas e médias operações de e-commerce quebram rapidamente devido a dois gargalos:
- **Perda de Capital em Produtos Sem Demanda:** Empreendedores compram estoque ou investem em anúncios para produtos que já perderam tração ou cuja margem unitária é corroída por taxas de frete e devoluções.
- **Desperdício de Amostras com Influenciadores:** Enviar amostras físicas de produtos para influenciadores sem análise de probabilidade gera prejuízos acumulados — muitos criadores recebem o produto e nunca postam, ou postam para um público que não converte em vendas.
- **Produção Manual de Vídeo Lenta:** A edição manual de vídeos verticais com legendas, áudio e ganchos de retenção demora horas para cada produto, impedindo a escala rápida de testes de catálogo.

### 2. A Solução TICOTECO
O **TICOTECO** transforma a operação em um ciclo autônomo com rigor matemático:
1. **Mineração Antecipada:** Identifica termos com pico de busca repentino no Mercado Livre e Shopee antes que o produto fique saturado.
2. **Filtro de Viabilidade Econômica (PVS):** Só avança produtos com margem líquida suficiente e preço competitivo (Score PVS $\ge 75$).
3. **Fábrica de Vídeos 9:16:** Edita cortes verticais em segundos com locução neural realista e badges chamativos (*"Achadinho Viral"*).
4. **Alocação Bayesiana de Amostras:** Só autoriza o envio de produtos para influenciadores quando o valor esperado de lucro supera em 3 vezes o custo da amostra.
5. **Aprovação Humana e Publicação Oficial:** O gestor aprova a operação pelo celular via Telegram e o produto é listado no Mercado Livre com link oficial.

---

## 🏛️ Arquitetura do Grafo Autônomo (4 Esquadrões no LangGraph)

```mermaid
flowchart TD
    subgraph Esquadrao1 ["Esquadrão 1: Mineração Real de Tendências & Viabilidade"]
        MLTrends["Mercado Livre Trends API\nUser-Agents Rotativos & OAuth"] --> Agregador["Agregador de Tendências Multicanal"]
        GoogleTrends["Google Trends Breakout Searches\nIntegração com pytrends"] --> Agregador
        ShopeeSuggest["Shopee Search Suggest API\nAutocompletes de Busca em Alta"] --> Agregador
        Agregador --> PVS["Crítico de Viabilidade Unitária\nFiltro Estrito: Score PVS >= 75"]
    end

    subgraph Esquadrao2 ["Esquadrão 2: Pipeline Multimodal de Mídia"]
        PVS --> Ganchos["Geração de 5 Scripts com Ganchos de Retenção"]
        Ganchos --> TTS["Síntese de Voz Neural pt-BR\nEdge-TTS (FranciscaNeural)"]
        TTS --> MotorVideo["Motor MoviePy & FFmpeg\nCorte Vertical 9:16 + Overlays Dinâmicos"]
        MotorVideo --> R2[("Cloudflare R2 Bucket\nDistribuição CDN com Zero Custo de Egress")]
    end

    subgraph Esquadrao3 ["Esquadrão 3: Prospecção de Influenciadores & ROI Bayesiano"]
        R2 --> RapidAPI["TikTok Scraper via RapidAPI\nPerfis Reais de Criadores & Feeds de Hashtags"]
        RapidAPI --> Bayes["Modelo de Valor Esperado Bayesiano\nE[Lucro] >= 3x Custo da Amostra"]
        Bayes --> Pitch["Geração de Pitch Personalizado"]
    end

    subgraph Esquadrao4 ["Esquadrão 4: Governança Humana & Publicação de Catálogo"]
        Pitch --> BotTelegram["Webhook Telegram Bot\nHuman-in-the-Loop com Teclado Inline"]
        BotTelegram --> |"Aprovado pelo Gestor"| PublicadorML["Mercado Livre REST API\nPOST /items com Bearer Token"]
        PublicadorML --> DB[("SQLite Local\nTabelas: published_items & logs")]
        BotTelegram --> |"Rejeitado pelo Gestor"| Abortar["Abortado com Custo Zero de Caixa"]
    end
```

### Decisões Técnicas Fundamentadas (Trade-offs)
- **LangGraph para Máquinas de Estado Cíclicas:** O fluxo de social commerce requer loops de repetição (ex: se o produto for reprovado, o agente volta e busca outro) e pontos de pausa formal (*Human-in-the-Loop* com `interrupt()`). O LangGraph provê persistência de estado e controle determinístico sem loops infinitos de agentes reativos.
- **Processamento de Vídeo Headless com MoviePy + FFmpeg:** Permite renderizar vídeos verticais em lote direto no servidor sem interface gráfica, redimensionando automaticamente takes horizontais de fornecedores para o formato 9:16 com foco central e carimbando overlays gráficos dinâmicos (`VideoOverlayDrawer`).
- **Cloudflare R2 para Armazenamento Audiovisual:** Vídeos MP4 gerados são carregados diretamente para um bucket R2, garantindo que a entrega de vídeos para visualização e download tenha **zero custo de taxa de transferência (zero egress)**.

---

## 🚀 Módulos & Capacidades em Produção

### 🔍 1. Mineração Multicanal de Tendências (Esquadrão 1)
- **API Oficial Mercado Livre Trends:** Consulta direta de `https://api.mercadolibre.com/trends/MLB/{category_id}` com rotação de User-Agents móveis e desktop para evitar rate-limits.
- **Pico de Buscas no Google Trends:** Integração via `pytrends` para detectar produtos com crescimento de busca superior a 300% nas últimas 48 horas.
- **Shopee Search Suggest:** Extrai as sugestões automáticas de busca do consumidor brasileiro em tempo real.
- **Product Viability Score (PVS):** Fórmula ponderada que avalia margem bruta, peso logístico, volume de buscas e concorrência ativa. Produtos com score abaixo de 75 são descartados sem consumo de recursos subsequentes.

### 🎥 2. Motor Audiovisual Vertical 9:16 (Esquadrão 2)
- **Recorte Inteligente:** Converte gravações brutas de produtos para o padrão vertical de stories/reels/TikTok com enquadramento centralizado.
- **Overlays Dinâmicos de Atenção:** Insere badges de alto contraste (*"🔥 ACHADINHO VIRAL"*, *"MELHOR CUSTO-BENEFÍCIO"*), chamadas de ação animadas e preços.
- **Locução Neural em Português do Brasil:** Síntese em tempo real com intonação natural via Microsoft Edge Neural TTS utilizando a voz de estúdio `pt-BR-FranciscaNeural`.
- **Biblioteca de Ganchos de Retenção:** 5 estruturas comprovadas de abertura para capturar a atenção nos primeiros 2 segundos de reprodução.

### 📊 3. Guardrail Financeiro Bayesiano (Esquadrão 3)
Antes de recomendar o envio de qualquer produto de presente para influenciadores parceiros, o sistema calcula o **Retorno Matemático Esperado**:

$$\mathbb{E}[\text{Lucro}] = \left( P_{\text{post}} \times P_{\text{viral}} \times \text{GMV}_{\text{médio}} \times \text{Margem Líquida} \right) - \text{Custo da Amostra}$$

- **Onde:**
  - $P_{\text{post}}$: Probabilidade histórica do criador publicar após receber o produto.
  - $P_{\text{viral}}$: Probabilidade do vídeo atingir tração algorítmica (mediana de visualizações).
  - $\text{GMV}_{\text{médio}}$: Volume bruto de mercadoria estimado gerado pelo perfil.
  - $\text{Custo da Amostra}$: Custo unitário do produto somado ao frete de envio.
- **Regra de Bloqueio de Capital:** Se $\mathbb{E}[\text{Lucro}] < 3 \times \text{Custo da Amostra}$, o influenciador é desqualificado preventivamente para blindar o fluxo de caixa.
- **Mineração de Criadores Reais:** Consulta a API do TikTok via RapidAPI para extrair criadores ativos em hashtags como `#achadinhos` e `#shopeebrasil` com engajamento comprovado, eliminando personas fictícias.

### 🤖 4. Interface Human-in-the-Loop no Telegram (Esquadrão 4)
- Ações críticas de saída financeira pausam a máquina de estados através da função `interrupt()` do LangGraph.
- O robô envia no canal privado do gestor: a foto do produto minerado, o link do vídeo MP4 gerado, a margem unitária calculada e o card do influenciador com botões inline:
  - `[ ✅ APROVAR ENVIO ]`
  - `[ ❌ REJEITAR ]`
- Itens aprovados disparam requisições `POST https://api.mercadolibre.com/items` com autenticação OAuth Bearer, salvando o `item_id` ativo no banco SQLite.

---

## 🧪 Matriz de Testes & Evidências (93 Testes — 100% Pass)

A estabilidade de ponta a ponta é garantida por **93 testes automatizados** no framework Pytest:

```bash
pytest tests/harness
```

### Detalhamento das 17 Suítes de Teste
| Suíte de Teste | Quantidade | Escopo de Validação |
| :--- | :--- | :--- |
| `test_affiliate_direct_and_remix.py` | 9 testes | Fluxo de prospecção de afiliados e remix de vídeo |
| `test_asset_collector.py` | 2 testes | Download, higienização e validação de clipes de mídia |
| `test_autopilot_scheduler.py` | 2 testes | Agendamento cron e orquestração de disparos periódicos |
| `test_database_schemas.py` | 7 testes | Integridade dos esquemas SQLite (`published_items`, `logs`) |
| `test_edge_config.py` | 2 testes | Contratos de configuração das rotas de borda Cloudflare |
| `test_eval_critics_and_reflection.py`| 12 testes | Ciclos de autorreflexão e crítica dos agentes |
| `test_eval_squad1_pvs.py` | 5 testes | Precisão matemática do Product Viability Score (PVS) |
| `test_eval_squad2_hooks.py` | 5 testes | Qualidade e diversidade dos ganchos de retenção de vídeo |
| `test_eval_squad3_bayesian.py` | 12 testes | Casos de borda e cálculos do modelo Bayesiano de ROI |
| `test_fulfillment_and_publishers.py` | 8 testes | Publicação oficial de catálogo na API do Mercado Livre |
| `test_harness_e2e_graph.py` | 6 testes | Grafo LangGraph completo executando do início ao fim |
| `test_media_pipeline.py` | 4 testes | Renderização de vídeo via MoviePy e síntese Edge-TTS |
| `test_mock_data.py` | 4 testes | Integridade e consistência das fixtures de teste |
| `test_outreach_dispatcher.py` | 2 testes | Disparo e rastreamento de mensagens para criadores |
| `test_telegram_interface.py` | 4 testes | Handlers de callback do Telegram e botões de aprovação |
| `test_trend_scrapers.py` | 6 testes | Resiliência dos raspadores do Mercado Livre, Shopee e Google |
| `test_utm_tracker.py` | 3 testes | Atribuição de cliques e parâmetros UTM em campanhas |

```
============================== 93 passed in 100% ==============================
```

---

## 🛠️ Stack Tecnológica

| Camada | Tecnologia | Especificação Técnica |
| :--- | :--- | :--- |
| **Linguagem Central** | Python 3.14 (compatível 3.11+) | Tipagem estrita com Pydantic v2 e validação em runtime |
| **Orquestrador de Grafos** | LangGraph + LangChain | Grafos cíclicos de estado com controle `interrupt()` |
| **Processamento de Vídeo** | MoviePy 2 + FFmpeg + Pillow | Renderização programática de vídeo vertical 9:16 |
| **Síntese de Áudio** | Edge-TTS | Locução neural de estúdio brasileira (`pt-BR-FranciscaNeural`) |
| **Armazenamento Audiovisual**| Cloudflare R2 | Storage de alta disponibilidade com zero custo de tráfego de saída |
| **Banco de Dados Local** | SQLite (`social_commerce_local.db`)| Persistência de itens publicados, métricas e histórico de logs |
| **Interface de Gestão** | Telegram Bot API | Bot interativo com teclados inline para aprovação instantânea |
| **Marketplaces Integrados** | Mercado Livre REST API | Publicação oficial de anúncios e sincronização de catálogo |
| **Suíte de Testes** | Pytest + Pytest-Asyncio | 93 testes cobrindo todos os esquadrões de agentes |

---

## 🚦 Guia de Execução Local

### 1. Pré-requisitos
- Python 3.11+ (testado no Python 3.14)
- FFmpeg instalado e configurado nas variáveis de ambiente (`PATH`)

### 2. Instalação do Ambiente Virtual
```bash
git clone https://github.com/GabrielTdj/TICOTECO.git
cd TICOTECO
python -m venv .venv

# No Windows:
.\.venv\Scripts\activate

# No Linux/macOS:
source .venv/bin/activate

pip install -r requirements.txt
```

### 3. Configuração de Variáveis de Ambiente
Crie o arquivo `.env` com base no modelo `.env.example`:
```env
# Interface de Aprovação Humana (Telegram)
TELEGRAM_BOT_TOKEN=seu_token_de_bot_telegram
TELEGRAM_ADMIN_CHAT_ID=seu_chat_id_numerico

# Motores de Inteligência Artificial
GEMINI_API_KEY=sua_chave_gemini
OPENAI_API_KEY=sua_chave_openai

# Raspador de Criadores do TikTok
RAPIDAPI_KEY=sua_chave_rapidapi

# Publicação no Mercado Livre
MERCADOLIVRE_ACCESS_TOKEN=seu_token_oauth_ml

# Armazenamento em Nuvem (Cloudflare R2)
CLOUDFLARE_R2_ACCESS_KEY_ID=sua_chave_r2
CLOUDFLARE_R2_SECRET_ACCESS_KEY=seu_segredo_r2
CLOUDFLARE_R2_BUCKET_NAME=nome_do_bucket
CLOUDFLARE_R2_ENDPOINT=https://seu_account_id.r2.cloudflarestorage.com
```

### 4. Executar os Testes Automatizados
```bash
pytest tests/harness
```

### 5. Iniciar o Piloto Automático
```bash
python main.py
```

---

## 👤 Autoria & Engenharia

Projeto concebido, arquitetado e desenvolvido por **Gabriel (@GabrielTdj)** como demonstração de engenharia de software e inteligência artificial aplicada ao comércio digital: integrando grafos de decisão cíclicos com LangGraph, edição programática de vídeo em lote e governança financeira Bayesiana com supervisão humana em tempo real.

---

## 📄 Licença
Distribuído sob licença MIT. Desenvolvido por [@GabrielTdj](https://github.com/GabrielTdj).
