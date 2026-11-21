# 🎬 TICOTECO — Autonomous Social Commerce & Video AI Auto-Pilot

[![Python](https://img.shields.io/badge/Python-3.14-blue?style=for-the-badge&logo=python)](https://www.python.org/)
[![LangGraph](https://img.shields.io/badge/Orchestrator-LangGraph-FF6F00?style=for-the-badge&logo=langchain)](https://langchain-ai.github.io/langgraph/)
[![MoviePy](https://img.shields.io/badge/Video_Engine-MoviePy_%2B_FFmpeg-green?style=for-the-badge&logo=ffmpeg)](https://zulko.github.io/moviepy/)
[![Edge TTS](https://img.shields.io/badge/Audio-Neural_TTS_pt--BR-purple?style=for-the-badge)](https://github.com/rany2/edge-tts)
[![Cloudflare](https://img.shields.io/badge/Storage-Cloudflare_R2_Zero_Egress-F38020?style=for-the-badge&logo=cloudflare)](https://workers.cloudflare.com/)
[![Telegram](https://img.shields.io/badge/Human--in--the--Loop-Telegram_Bot-2CA5E0?style=for-the-badge&logo=telegram)](https://telegram.org/)
[![Pytest](https://img.shields.io/badge/Tests-93%2F93_PASS_100%25-brightgreen?style=for-the-badge&logo=pytest)](https://pytest.org/)

> **TICOTECO** is an end-to-end autonomous social commerce and dropshipping engine. Driven by stateful multi-agent graphs (**LangGraph**), it mines viral trending products across **Mercado Livre Trends API**, **Shopee Search Suggest**, and **Google Trends**, validates unit economics with a **Product Viability Score (PVS >= 75)**, synthesizes neural Portuguese voiceovers via **Edge-TTS**, programmatically edits **9:16 vertical viral video remixes** with dynamic overlays and subtitles via **MoviePy + FFmpeg**, models affiliate creator ROI with **Bayesian mathematics**, handles Human-in-the-Loop approvals via **Telegram Bot**, and publishes to **Mercado Livre REST API** with real `item_id` tracking.

---

## 🏛️ Autonomous Graph Architecture (4 Squads)

```mermaid
flowchart TD
    subgraph Mining ["Squad 1: Real Product Discovery & Unit Economics"]
        MLTrends["Mercado Livre Trends API\nRotating User-Agents & Bearer Token"] --> Aggregator["Aggregated Trend Miner"]
        GoogleTrends["Google Trends Breakout Searches\npytrends integration"] --> Aggregator
        ShopeeScraper["Shopee Search Suggest API"] --> Aggregator
        Aggregator --> PVS["Viability Critic: PVS Score >= 75"]
    end

    subgraph MediaEng ["Squad 2: Multimodal Media Pipeline"]
        PVS --> Hooks["5 Pattern-Interrupt Hook Scripts"]
        Hooks --> TTS["Neural Voice Synthesis pt-BR\nEdge-TTS FranciscaNeural"]
        TTS --> MoviePy["MoviePy & FFmpeg Engine\n9:16 Fill-Crop & Dynamic Overlays"]
        MoviePy --> R2[("Cloudflare R2 Bucket\nZero Egress CDN")]
    end

    subgraph AffiliatesROI ["Squad 3: Bayesian Affiliate Outreach"]
        R2 --> RapidAPI["TikTok Scraper via RapidAPI\nReal Creator Profiles & Hashtag Feeds"]
        RapidAPI --> Bayes["Bayesian Expected Profit\nE[Profit] >= 3x Sample Cost"]
        Bayes --> ColdPitch["Personalized Pitch Generation"]
    end

    subgraph Governance ["Squad 4: Human Approval & Official Marketplace Publishing"]
        ColdPitch --> TelegramBot["Telegram Bot Webhook\nHuman-in-the-Loop Inline Buttons"]
        TelegramBot --> |"Approved"| MLPublisher["Mercado Livre REST API\nPOST /items with Bearer Token"]
        MLPublisher --> DB[("SQLite: published_items & logs")]
        TelegramBot --> |"Rejected"| Abort["Logged as Cancelled / Zero Spend"]
    end
```

---

## 🚀 Key Modules & Capabilities

### 🔍 1. Multi-Source Trend Mining (Squad 1)
- **Official Mercado Livre Trends:** Direct consumption of `https://api.mercadolibre.com/trends/MLB/{category_id}` with rotating desktop/mobile User-Agents and optional OAuth Bearer token.
- **Google Trends Breakout Searches:** `pytrends` integration detecting rising and breakout search terms in real-time.
- **Shopee Search Suggest API:** Captures autocomplete suggestions to identify emerging product categories.
- **Product Viability Score (PVS):** Deterministic multi-factor score — products below PVS 75 are automatically rejected before any spend occurs.

### 🎥 2. Programmatic 9:16 Video Rendering Pipeline (Squad 2)
- **Smart Aspect Ratio Crop:** Converts supplier clips to 9:16 smartphone vertical format with automatic center-focus cropping.
- **Dynamic Graphical Overlays:** `VideoOverlayDrawer` stamps high-contrast attention badges (*"ACHADINHO VIRAL"*), product feature callouts, and animated call-to-actions.
- **Natural Voiceover:** Real-time synthesis using Microsoft Edge Neural TTS with native Brazilian Portuguese intonation (`pt-BR-FranciscaNeural`).
- **Cloudflare R2 Distribution:** Automatically uploads generated MP4 videos to R2 storage with public streaming URLs and zero egress costs.
- **5 Pattern-Interrupt Hook Scripts:** Pre-built viral hook templates optimized for TikTok/Reels attention capture in the first 2 seconds.

### 📊 3. Bayesian Financial Safety Guardrail (Squad 3)
Calculates the exact Mathematical Expected Return before approving any product sample to influencers:

$$\mathbb{E}[\text{Lucro}] = (P_{\text{post}} \times P_{\text{viral}} \times \text{GMV} \times \text{Margem Líquida}) - \text{Custo Amostra}$$

- **Safety Constraint:** If $\mathbb{E}[\text{Lucro}] < 3 \times \text{Custo Amostra}$, the candidate is rejected automatically to preserve operational capital.
- **TikTok Creator Profiling:** `TikTokScraperApiClient` queries authentic hashtag feeds (`#achadinhos`, `#shopeebrasil`) via RapidAPI to extract real creators, engagement rates, and median video views — never invents fictional personas.

### 🤖 4. Human-in-the-Loop Telegram Interface (Squad 4)
- Critical cash-outflow actions (sending samples, ordering inventory) **pause the LangGraph state machine** using `interrupt()`.
- The bot posts the product photo, generated video link, supplier margin, and influencer stats with one-tap inline buttons: `[ Approve ]` and `[ Reject ]`.
- Approved items are published to Mercado Livre via real `POST https://api.mercadolibre.com/items` requests with Bearer token auth.
- All decisions are persisted to SQLite: `published_items` table stores live `item_id`s, `logs` table tracks errors and rejections.

---

## 🧪 Comprehensive Test Suite (93 Tests — 100% Pass Rate)

```bash
pytest tests/harness
```

### Test Suite Scorecard (17 Suites)

| Suite | Tests | Focus |
| :--- | :--- | :--- |
| `test_affiliate_direct_and_remix.py` | 9 | Affiliate outreach, video remix integration |
| `test_asset_collector.py` | 2 | Asset downloading and validation |
| `test_autopilot_scheduler.py` | 2 | Automated scheduling and cron triggers |
| `test_database_schemas.py` | 7 | SQLite migration contracts, table structures |
| `test_edge_config.py` | 2 | Cloudflare Workers edge configuration |
| `test_eval_critics_and_reflection.py` | 12 | AI critic evaluation and self-reflection loops |
| `test_eval_squad1_pvs.py` | 5 | Product Viability Score accuracy |
| `test_eval_squad2_hooks.py` | 5 | Video hook script generation quality |
| `test_eval_squad3_bayesian.py` | 12 | Bayesian math correctness, edge cases |
| `test_fulfillment_and_publishers.py` | 8 | Mercado Livre REST publishing, inventory |
| `test_harness_e2e_graph.py` | 6 | Full LangGraph end-to-end pipeline |
| `test_media_pipeline.py` | 4 | MoviePy video rendering, TTS audio |
| `test_mock_data.py` | 4 | Test fixture integrity |
| `test_outreach_dispatcher.py` | 2 | Cold pitch delivery and tracking |
| `test_telegram_interface.py` | 4 | Telegram bot inline buttons, callbacks |
| `test_trend_scrapers.py` | 6 | Mercado Livre, Shopee, Google Trends APIs |
| `test_utm_tracker.py` | 3 | UTM parameter tracking and attribution |

```
collected 93 items — 93 passed — 100%
```

---

## 🛠️ Tech Stack

| Layer | Technology | Details |
| :--- | :--- | :--- |
| **Core & State Machine** | Python 3.14, LangGraph, LangChain | Stateful multi-agent graphs with `interrupt()` |
| **AI & LLM** | Gemini API, OpenAI API | Content generation, critic evaluation |
| **Video & Audio** | MoviePy, FFmpeg, Edge-TTS, Pillow | 9:16 vertical video, neural voiceover |
| **Edge Routing** | Cloudflare Workers (TypeScript) | CDN, R2 storage integration |
| **Database & Storage** | SQLite, Cloudflare R2 | `social_commerce_local.db`, zero-egress CDN |
| **Marketplace** | Mercado Livre REST API | Real `POST /items` publishing with Bearer auth |
| **Human Interface** | Telegram Bot API (`python-telegram-bot`) | Inline keyboard approvals/rejections |
| **Data Sources** | Mercado Livre Trends, Shopee, Google Trends, RapidAPI | Multi-source trend aggregation |
| **Testing** | Pytest, Pytest-Asyncio | 93 tests, 17 suites |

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
# Telegram Human-in-the-Loop
TELEGRAM_BOT_TOKEN=your_telegram_bot_token
TELEGRAM_ADMIN_CHAT_ID=your_chat_id

# AI Engines
GEMINI_API_KEY=your_gemini_api_key
OPENAI_API_KEY=your_openai_api_key

# TikTok Creator Scraping
RAPIDAPI_KEY=your_rapidapi_key

# Marketplace Publishing
MERCADOLIVRE_ACCESS_TOKEN=your_ml_token

# Cloudflare R2 Storage
CLOUDFLARE_R2_ACCESS_KEY_ID=your_r2_key
CLOUDFLARE_R2_SECRET_ACCESS_KEY=your_r2_secret
CLOUDFLARE_R2_BUCKET_NAME=your_bucket
CLOUDFLARE_R2_ENDPOINT=your_r2_endpoint
```

### 4. Running the Pipeline
```bash
python main.py
```

### 5. Running the Test Suite
```bash
pytest tests/harness
```

---

## 📄 License
MIT License. Developed by [@GabrielTdj](https://github.com/GabrielTdj).
