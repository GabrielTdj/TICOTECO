# 🎬 TICOTECO — Autonomous Social Commerce & Video AI Auto-Pilot

[![Python](https://img.shields.io/badge/Python-3.14-blue?style=for-the-badge&logo=python)](https://www.python.org/)
[![LangGraph](https://img.shields.io/badge/Orchestrator-LangGraph-FF6F00?style=for-the-badge&logo=langchain)](https://langchain-ai.github.io/langgraph/)
[![MoviePy](https://img.shields.io/badge/Video_Engine-MoviePy_%2B_FFmpeg-green?style=for-the-badge&logo=ffmpeg)](https://zulko.github.io/moviepy/)
[![Edge TTS](https://img.shields.io/badge/Audio-Neural_TTS_pt--BR-purple?style=for-the-badge)](https://github.com/rany2/edge-tts)
[![Cloudflare](https://img.shields.io/badge/Storage-Cloudflare_R2_Zero_Egress-F38020?style=for-the-badge&logo=cloudflare)](https://workers.cloudflare.com/)
[![Telegram](https://img.shields.io/badge/Human--in--the--Loop-Telegram_Bot-2CA5E0?style=for-the-badge&logo=telegram)](https://telegram.org/)
[![Pytest](https://img.shields.io/badge/Tests-93%2F93_PASS_100%25-brightgreen?style=for-the-badge&logo=pytest)](https://pytest.org/)

> **TICOTECO** is an end-to-end autonomous social commerce and dropshipping engine. Driven by stateful multi-agent graphs (**LangGraph**), it mines viral trending products across Mercado Livre Trends, Shopee, and Google Trends, validates unit economics, synthesizes neural Portuguese voiceovers, programmatically edits vertical **9:16 viral video remixes with dynamic overlays and subtitles**, models affiliate creator ROI with Bayesian mathematics, and handles Human-in-the-Loop approvals via Telegram with official Mercado Livre REST catalog publishing.

---

## 🏛️ Autonomous Graph Architecture

```mermaid
flowchart TD
    subgraph Mining [Squad 1: Real Product Discovery & Unit Economics]
        MLTrends[Mercado Livre Trends API\nRotating User-Agents & Bearer Token] --> Aggregator[Aggregated Trend Miner]
        GoogleTrends[Google Trends Breakout Searches\npytrends integration] --> Aggregator
        ShopeeScraper[Shopee Search Suggest API] --> Aggregator
        Aggregator --> PVS[Viability Critic: PVS Score >= 75]
    end

    subgraph MediaEng [Squad 2: Multimodal Media Pipeline]
        PVS --> Hooks[5 Pattern-Interrupt Hook Scripts]
        Hooks --> TTS[Neural Voice Synthesis pt-BR\nEdge-TTS FranciscaNeural]
        TTS --> MoviePy[MoviePy & FFmpeg Engine\n9:16 Fill-Crop & Dynamic Overlays]
        MoviePy --> R2[(Cloudflare R2 Bucket\nZero Egress CDN)]
    end

    subgraph AffiliatesROI [Squad 3: Bayesian Affiliate Outreach]
        R2 --> RapidAPI[TikTok Scraper via RapidAPI\nReal Creator Profiles & Hashtag Feeds]
        RapidAPI --> Bayes[Bayesian Expected Profit E[Profit] >= 3x Sample Cost]
        Bayes --> ColdPitch[Personalized Pitch Generation]
    end

    subgraph Governance [Squad 4: Human Approval & Official Marketplace Publishing]
        ColdPitch --> TelegramBot[Telegram Bot Webhook\nHuman-in-the-Loop Inline Buttons]
        TelegramBot -->|Approved| MLPublisher[Mercado Livre REST API\nPOST /items with Bearer Token]
        MLPublisher --> DB[(SQLite: published_items & logs)]
        TelegramBot -->|Rejected| Abort[Logged as Cancelled / Zero Spend]
    end
```

---

## 🚀 Key Modules & Capabilities

### 🎥 1. Programmatic 9:16 Video Rendering Pipeline
- **Smart Aspect Ratio Crop:** Converts supplier clips to 9:16 smartphone vertical format with automatic center-focus cropping.
- **Dynamic Graphical Overlays:** `VideoOverlayDrawer` stamps high-contrast attention badges (*"🔥 ACHADINHO VIRAL"*), product feature callouts, and animated call-to-actions.
- **Natural Voiceover:** Real-time synthesis using Microsoft Edge Neural TTS with native Brazilian Portuguese intonation (`pt-BR-FranciscaNeural`).
- **Cloudflare R2 Distribution:** Automatically uploads generated MP4 videos to R2 storage with public streaming URLs.

### 📊 2. Bayesian Financial Safety Guardrail
Calculates the exact Mathematical Expected Return before approving any product sample to influencers:

$$\mathbb{E}[\text{Lucro}] = (P_{\text{post}} \times P_{\text{viral}} \times \text{GMV} \times \text{Margem Líquida}) - \text{Custo Amostra}$$

- **Safety Constraint:** If $\mathbb{E}[\text{Lucro}] < 3 \times \text{Custo Amostra}$, the candidate is rejected automatically to preserve operational capital.

### 🌐 3. Real-World Connectors & Data Feeds
- **Official Mercado Livre Trends:** Direct consumption of `https://api.mercadolibre.com/trends/MLB/{category_id}` with rotating desktop/mobile User-Agents and optional OAuth Bearer token.
- **TikTok Scraper via RapidAPI:** `TikTokScraperApiClient` queries authentic hashtag feeds (`#achadinhos`, `#shopeebrasil`) to extract living creators, engagement rates, and median video views without inventing personas.
- **Official Mercado Livre REST Publisher:** `publish_item_to_mercado_livre` performs real `POST https://api.mercadolibre.com/items` requests, storing live `item_id`s in `published_items` and tracking errors in `logs`.

### 🤖 4. Human-in-the-Loop Telegram Interface
- Critical cash-outflow actions (sending samples, ordering physical inventory) pause the LangGraph state machine using `interrupt()`.
- The bot posts the product photo, generated video link, supplier margin, and influencer stats with one-tap inline buttons: `[ ✅ APROVAR ]` and `[ ❌ REJEITAR ]`.

---

## 🧪 Comprehensive Evaluation Harness

The system includes 17 test suites covering all squads, SQLite migrations, UTM trackers, and media rendering:

```bash
pytest tests/harness
```

### Test Suite Scorecard
```
collected 93 items
tests/harness/test_affiliate_direct_and_remix.py .........               [100%]
tests/harness/test_asset_collector.py ..                                 [100%]
tests/harness/test_autopilot_scheduler.py ..                             [100%]
tests/harness/test_database_schemas.py .......                           [100%]
tests/harness/test_edge_config.py ..                                     [100%]
tests/harness/test_eval_critics_and_reflection.py ............           [100%]
tests/harness/test_eval_squad1_pvs.py .....                              [100%]
tests/harness/test_eval_squad2_hooks.py .....                            [100%]
tests/harness/test_eval_squad3_bayesian.py ............                  [100%]
tests/harness/test_fulfillment_and_publishers.py ........                [100%]
tests/harness/test_harness_e2e_graph.py ......                           [100%]
tests/harness/test_media_pipeline.py ....                                [100%]
tests/harness/test_mock_data.py ....                                     [100%]
tests/harness/test_outreach_dispatcher.py ..                             [100%]
tests/harness/test_telegram_interface.py ....                            [100%]
tests/harness/test_trend_scrapers.py ......                              [100%]
tests/harness/test_utm_tracker.py ...                                    [100%]

============================== 93 passed in 100% ==============================
```

---

## 🛠️ Tech Stack

- **Core & State Machine:** Python 3.14, LangGraph, LangChain, Pydantic v2
- **Video & Audio Processing:** MoviePy, FFmpeg, Edge-TTS, Pillow (PIL)
- **Edge Routing:** Cloudflare Workers (TypeScript)
- **Database & Storage:** SQLite (`social_commerce_local.db`), Cloudflare R2
- **Human Interface:** Telegram Bot API (`python-telegram-bot`)
- **Testing:** Pytest, Pytest-Asyncio

---

## 🚦 Getting Started

### 1. Prerequisites
- Python 3.11+
- FFmpeg installed and available on `PATH`

### 2. Installation
```bash
git clone https://github.com/GabrielTdj/TICOTECO.git
cd TICOTECO
python -m venv .venv
source .venv/bin/activate  # On Windows: .\.venv\Scripts\activate
pip install -r requirements.txt
```

### 3. Environment Variables
Copy `.env.example` to `.env` and configure your API tokens:
```env
TELEGRAM_BOT_TOKEN=your_telegram_bot_token
TELEGRAM_ADMIN_CHAT_ID=your_chat_id
GEMINI_API_KEY=your_gemini_api_key
RAPIDAPI_KEY=your_rapidapi_key
MERCADOLIVRE_ACCESS_TOKEN=your_ml_token
CLOUDFLARE_R2_ACCESS_KEY_ID=your_r2_key
CLOUDFLARE_R2_SECRET_ACCESS_KEY=your_r2_secret
```

### 4. Running the Pipeline
```bash
python main.py
```

---

## 📄 License
MIT License. Developed by [@GabrielTdj](https://github.com/GabrielTdj).
