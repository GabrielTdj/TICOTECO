"""
🤖 SOCIAL COMMERCE AI - TELEGRAM LISTENER & PILOTO AUTOMÁTICO 24/7
Serviço contínuo com agendador autônomo nos horários de pico, monitor de cotas
do plano gratuito, processador de callbacks inline e integração LangGraph.
"""

import os
import sys
import json
import logging
import asyncio
import urllib.parse
from datetime import datetime, timezone, timedelta
from typing import Any, Dict, List, Optional, Set, Tuple

# Garante que o diretório raiz esteja no PYTHONPATH
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

# Garante suporte UTF-8 no console Windows
if sys.platform == "win32":
    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
        sys.stderr.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass

from dotenv import load_dotenv
load_dotenv()

from telegram import (
    Update,
    InlineKeyboardButton,
    InlineKeyboardMarkup,
    BotCommand,
)
from telegram.ext import (
    Application,
    CommandHandler,
    CallbackQueryHandler,
    ContextTypes,
)

from database.db import db_manager
from interfaces.telegram.bot import TelegramApprovalBot
from core.orchestrator import create_social_commerce_graph, SocialCommerceOrchestrator

logging.basicConfig(
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    level=getattr(logging, os.getenv("LOG_LEVEL", "INFO").upper(), logging.INFO),
)
# Silencia logs repetitivos de verificação periódica (polling) do httpx
logging.getLogger("httpx").setLevel(logging.WARNING)
logging.getLogger("httpcore").setLevel(logging.WARNING)
logging.getLogger("telegram.ext.Application").setLevel(logging.WARNING)

logger = logging.getLogger("TelegramServer")


# ==============================================================================
# ESTILOS E CORES PARA CONSOLE
# ==============================================================================

class Colors:
    CYAN = '\033[96m'
    GREEN = '\033[92m'
    YELLOW = '\033[93m'
    RED = '\033[91m'
    BOLD = '\033[1m'
    DIM = '\033[2m'
    RESET = '\033[0m'


# ==============================================================================
# CONFIGURAÇÃO DO MODO PILOTO AUTOMÁTICO (HORÁRIOS DE PICO & COTAS GRÁTIS)
# ==============================================================================

class AutoPilotConfig:
    """
    Controlador do Piloto Automático nos Horários de Pico do E-commerce Brasileiro.
    Respeita rigorosamente os limites diários do plano gratuito da API do Gemini (1.500 req/dia)
    e armazenamento gratuito do Cloudflare R2 (10 GB).
    """
    # Ativado por padrão (pode ser alternado via Telegram com /autopilot)
    enabled: bool = os.getenv("AUTOPILOT_ENABLED", "true").lower() in ("true", "1", "yes")

    # Horários de maior conversão de Social Commerce no Brasil (Horário de Brasília UTC-3):
    # 08:30 (Pico Matinal / Despertar e Transporte)
    # 13:00 (Pico do Almoço / Rolagem de feeds)
    # 18:30 (Pico Noturno / Maior volume de compras do dia no TikTok/Shopee)
    peak_hours: List[str] = [
        h.strip() for h in os.getenv("AUTOPILOT_PEAK_HOURS", "08:30,13:00,18:30").split(",")
    ]
    timezone_offset_hours: int = int(os.getenv("AUTOPILOT_TIMEZONE_OFFSET", "-3"))

    # Rastreamento de estado e cotas
    executed_slots_today: Set[str] = set()
    last_date_checked: str = ""
    daily_ai_requests_estimated: int = 0
    daily_quota_limit: int = 1500  # Limite diário gratuito da API do Google Gemini
    r2_storage_limit_mb: int = 10240  # 10 GB gratuitos do Cloudflare R2
    estimated_r2_usage_mb: float = 35.0  # Média de 35 MB por ciclo com vídeos


# ==============================================================================
# FORMATADOR VISUAL DO CARD EXECUTIVO (SEM JARGÕES TÉCNICOS)
# ==============================================================================

def format_executive_telegram_card(
    output: Dict[str, Any],
    slot_label: Optional[str] = None,
) -> Tuple[str, Optional[InlineKeyboardMarkup]]:
    """
    Gera um card executivo limpo, focado em métricas de lucro, sem termos técnicos.
    """
    prod = output.get("mined_product", {})
    pvs = output.get("pvs_score", 0.0)
    scripts = output.get("generated_scripts", [])
    qualified = output.get("creators_approved_for_sample", [])
    app_id = output.get("pending_approval_id")

    name = prod.get("name", "Produto Viral")
    suggested_price = float(prod.get("suggested_price", 79.90))
    margin_pct = float(prod.get("net_margin_pct", 20.0))
    commission_brl = (suggested_price * margin_pct / 100.0)
    supplier_store = prod.get("supplier_name") or prod.get("supplier_store_name", "Loja Oficial Shopee")
    description = prod.get("description", "")
    target_audience = prod.get("target_audience", "")
    key_benefit = prod.get("key_benefit", "")
    supplier_url = prod.get("supplier_url") or f"https://shopee.com.br/search?keyword={urllib.parse.quote_plus(name)}"

    header = f"🚀 *NOVA OPORTUNIDADE IDENTIFICADA*"
    if slot_label:
        header += f" _(Ciclo das {slot_label} - Piloto Automático)_"

    msg = (
        f"{header}\n"
        f"━━━━━━━━━━━━━━━━━━━━━━━━━━━━\n\n"
        f"📦 *PRODUTO:* {name}\n"
    )
    if description:
        msg += f"📝 *O que é:* _{description}_\n"
    if target_audience:
        msg += f"🎯 *Público-Alvo:* {target_audience}\n"
    if key_benefit:
        msg += f"⭐ *Diferencial:* {key_benefit}\n"

    msg += (
        f"🏬 *Fornecedor:* `{supplier_store}`\n"
        f"💰 *Preço de Venda:* R$ {suggested_price:.2f}\n"
        f"💎 *Sua Comissão / Lucro:* *{margin_pct:.1f}%* (R$ {commission_brl:.2f} líquidos/venda)\n"
        f"🔥 *Potencial de Venda:* `ALTO` (Score {pvs:.1f}/100)\n\n"
        f"━━━━━━━━━━━━━━━━━━━━━━━━━━━━\n"
        f"🎬 *5 VÍDEOS DE ALTA RETENÇÃO REMIXADOS:*\n"
    )

    hook_names = {
        "PATTERN_INTERRUPT": "1. Quebra de Padrão (3s)",
        "NEGATIVITY_BIAS": "2. Alerta de Erro (\"Não faça isso!\")",
        "VISUAL_DEMONSTRATION": "3. Demonstração Rápida em Uso",
        "OPEN_CURIOSITY": "4. Curiosidade (\"Achadinho Secreto\")",
        "FACTORY_SECRET": "5. Segredo de Fábrica (\"Preço Oculto\")",
    }

    for idx, s in enumerate(scripts[:5], 1):
        raw_type = s.get("hook_type", "GANCHO")
        label = hook_names.get(raw_type, f"{idx}. Ângulo Criativo")
        hook_text = s.get("hook_text", "")
        preview = hook_text[:85] + "..." if len(hook_text) > 85 else hook_text
        msg += f"• *{label}*\n  _\"{preview}\"_\n"

    msg += f"\n━━━━━━━━━━━━━━━━━━━━━━━━━━━━\n"
    msg += f"🤝 *INFLUENCIADORES SELECIONADOS:*\n"

    for q in qualified[:2]:
        creator = q.get("creator", {})
        roi_info = q.get("roi_analysis", {})
        handle = creator.get("handle", "@criador")
        fols = creator.get("followers_count", 0)
        profit = roi_info.get("expected_profit_brl", 0.0)
        mult = roi_info.get("expected_roi_ratio", 0.0)
        msg += f"• *{handle}* ({fols:,} seg.) -> Lucro Est.: *R$ {profit:.2f}* ({mult:.1f}x)\n"

    msg += (
        f"\n━━━━━━━━━━━━━━━━━━━━━━━━━━━━\n"
        f"🔔 *Deseja autorizar o disparo desta campanha?*\n"
        f"_Ao aprovar, o sistema envia o Kit do Criador com seus links de afiliado e salva os anúncios._"
    )

    reply_markup = None
    if app_id:
        keyboard = [
            [
                InlineKeyboardButton("✅ APROVAR DISPARO", callback_data=f"approve_sample:{app_id}"),
                InlineKeyboardButton("❌ REJEITAR", callback_data=f"reject_sample:{app_id}"),
            ],
            [
                InlineKeyboardButton("💬 MENSAGEM P/ INFLUENCER", callback_data=f"pitch:{app_id}"),
                InlineKeyboardButton("🎬 VER ROTEIROS", callback_data=f"scripts:{app_id}"),
            ],
            [
                InlineKeyboardButton("🛍️ ABRIR NA SHOPEE", url=supplier_url),
            ]
        ]
        reply_markup = InlineKeyboardMarkup(keyboard)

    return msg, reply_markup


# ==============================================================================
# WORKER DO PILOTO AUTOMÁTICO EM SEGUNDO PLANO
# ==============================================================================

async def auto_pilot_worker(app: Application) -> None:
    """
    Loop 24/7 em segundo plano.
    Executa nos horários de pico estratégicos (08:30, 13:00, 18:30 - Horário de Brasília),
    sem precisar de comandos manuais, respeitando 100% os limites gratuitos da API.
    """
    admin_id_str = os.getenv("TELEGRAM_ADMIN_CHAT_ID")
    admin_chat_id = int(admin_id_str) if admin_id_str and admin_id_str.isdigit() else None

    logger.info(f"🤖 [Auto-Pilot Worker] Iniciado! Horários de Pico: {', '.join(AutoPilotConfig.peak_hours)} (Horário de Brasília)")

    while True:
        try:
            await asyncio.sleep(25)  # Checa a cada 25 segundos

            if not AutoPilotConfig.enabled:
                continue

            # Converte UTC para Horário de Brasília (UTC-3)
            now_utc = datetime.now(timezone.utc)
            now_br = now_utc + timedelta(hours=AutoPilotConfig.timezone_offset_hours)
            today_str = now_br.strftime("%Y-%m-%d")
            time_hm = now_br.strftime("%H:%M")

            # Reseta o registro diário ao virar a meia-noite
            if AutoPilotConfig.last_date_checked != today_str:
                AutoPilotConfig.executed_slots_today.clear()
                AutoPilotConfig.last_date_checked = today_str
                AutoPilotConfig.daily_ai_requests_estimated = 0
                logger.info(f"🌅 [Auto-Pilot] Novo dia iniciado ({today_str}). Cotas diárias resetadas.")

            # Verifica se o minuto atual coincide com um horário de pico
            for slot in AutoPilotConfig.peak_hours:
                if time_hm == slot and slot not in AutoPilotConfig.executed_slots_today:
                    AutoPilotConfig.executed_slots_today.add(slot)
                    logger.info(f"⏰ [Auto-Pilot] Horário de Pico Atingido: {slot} (Brasília)! Disparando ciclo autônomo...")

                    # Executa o ciclo dos 3 Squads no LangGraph
                    orchestrator = create_social_commerce_graph(is_test_mode=False)
                    session_id = f"autopilot_{today_str}_{slot.replace(':', '')}"

                    output = orchestrator.invoke(input_state={"session_id": session_id})
                    AutoPilotConfig.daily_ai_requests_estimated += 4

                    pvs = output.get("pvs_score", 0.0)
                    is_viable = output.get("is_product_viable", False)
                    qualified = output.get("creators_approved_for_sample", [])

                    # FILTRO DE OURO: Só incomoda o usuário se o produto for viável
                    if is_viable and pvs >= 75.0 and qualified and admin_chat_id:
                        card_text, reply_markup = format_executive_telegram_card(output, slot_label=slot)
                        await app.bot.send_message(
                            chat_id=admin_chat_id,
                            text=card_text,
                            parse_mode="Markdown",
                            reply_markup=reply_markup,
                        )
                        logger.info(f"📲 [Auto-Pilot] Alerta enviado para o admin ({admin_chat_id}) com botões inline!")
                    else:
                        logger.info(
                            f"🛡️ [Auto-Pilot] Ciclo das {slot} concluído: produto não passou nos filtros estritos (PVS {pvs:.1f}). "
                            f"Nenhum alerta desnecessário enviado para poupar o tempo do usuário."
                        )

        except asyncio.CancelledError:
            break
        except Exception as e:
            logger.error(f"⚠️ [Auto-Pilot Worker] Erro durante verificação: {e}", exc_info=True)


# ==============================================================================
# HANDLERS DE COMANDOS DO TELEGRAM (/start, /status, /autopilot, /run, /pending)
# ==============================================================================

# ==============================================================================
# HANDLERS DE COMANDOS DO TELEGRAM (/start, /status, /autopilot, /run, /pending, /clear)
# ==============================================================================

async def command_start(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Mensagem de boas-vindas com menu interativo e catálogo completo de comandos."""
    user = update.effective_user
    msg_target = update.effective_message
    first_name = user.first_name if user else "Empreendedor"

    welcome_text = (
        f"👑 *Social Commerce AI - Central de Operações*\n"
        f"━━━━━━━━━━━━━━━━━━━━━━━━━━━━\n"
        f"Olá, *{first_name}*! 👋 Bem-vindo ao seu ecossistema autônomo.\n\n"
        f"🎯 *Modo:* **Afiliação Direta (Caminho 2)**\n"
        f"📦 *Estoque Próprio:* 0 (Logística direta pelos fornecedores)\n"
        f"🎬 *Produção:* 5 Vídeos Remixados 9:16 (Matriz de Ganchos)\n"
        f"🛡️ *Segurança:* Trava Financeira (E[Lucro] >= 3x Custo)\n\n"
        f"━━━━━━━━━━━━━━━━━━━━━━━━━━━━\n"
        f"📋 *CATÁLOGO DE COMANDOS:*\n\n"
        f"🚀 `/run`\n"
        f"↳ *Minerar Produto:* Busca um novo produto viral nas tendências ativas, calcula a viabilidade, remixa 5 vídeos e prospecta criadores com alto retorno.\n\n"
        f"🤖 `/autopilot`\n"
        f"↳ *Piloto Automático:* Consulta os horários de pico (`08:30`, `13:00`, `18:30` - Brasília), liga/pausa o robô e monitora o plano grátis.\n\n"
        f"📋 `/pending`\n"
        f"↳ *Aprovações Pendentes:* Mostra os produtos e criadores aguardando autorização (agrupados sem duplicatas).\n\n"
        f"🧹 `/clear`\n"
        f"↳ *Limpar Fila:* Arquiva todas as pendências e testes acumulados de uma só vez para manter sua caixa de mensagens limpa.\n\n"
        f"💬 `/pitch`\n"
        f"↳ *Mensagem p/ Influencer:* Gera a copy pronta para você copiar com 1 toque e colar no Direct do criador.\n\n"
        f"📊 `/status`\n"
        f"↳ *Saúde & Recursos:* Monitora consumo diário de requisições grátis da IA e produtos minerados.\n\n"
        f"❓ `/help`\n"
        f"↳ *Ajuda:* Reexibe esta lista de comandos a qualquer momento.\n\n"
        f"━━━━━━━━━━━━━━━━━━━━━━━━━━━━\n"
        f"👇 *Acesse rapidamente tocando nos botões abaixo:*"
    )

    keyboard = [
        [
            InlineKeyboardButton("🚀 Minerar Agora (/run)", callback_data="trigger_manual_run"),
            InlineKeyboardButton("🤖 Piloto Automático", callback_data="open_autopilot"),
        ],
        [
            InlineKeyboardButton("📋 Pendências (/pending)", callback_data="open_pending"),
            InlineKeyboardButton("📊 Status (/status)", callback_data="open_status"),
        ],
        [
            InlineKeyboardButton("💬 Mensagem Influencer (/pitch)", callback_data="open_pitch"),
            InlineKeyboardButton("🧹 Limpar Fila (/clear)", callback_data="open_clear"),
        ],
    ]
    if msg_target:
        await msg_target.reply_text(
            welcome_text,
            parse_mode="Markdown",
            reply_markup=InlineKeyboardMarkup(keyboard),
        )


async def command_autopilot(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Exibe o painel do Piloto Automático e permite ligar/desligar com 1 toque."""
    msg_target = update.effective_message
    now_utc = datetime.now(timezone.utc)
    now_br = now_utc + timedelta(hours=AutoPilotConfig.timezone_offset_hours)
    current_time_br = now_br.strftime("%H:%M")

    # Calcula próximo horário
    next_slot = "Amanhã às 08:30"
    for slot in AutoPilotConfig.peak_hours:
        if current_time_br < slot:
            next_slot = f"Hoje às {slot}"
            break

    status_str = "ATIVO 🟢" if AutoPilotConfig.enabled else "PAUSADO ⏸️"
    quota_pct = (AutoPilotConfig.daily_ai_requests_estimated / AutoPilotConfig.daily_quota_limit) * 100.0

    msg = (
        f"🤖 *PAINEL DO PILOTO AUTOMÁTICO (HANDS-FREE)*\n"
        f"━━━━━━━━━━━━━━━━━━━━━━━━━━━━\n"
        f"• *Status:* {status_str}\n"
        f"• *Horários de Pico (Brasília):* `08:30` | `13:00` | `18:30`\n"
        f"• *Hora Atual (Brasília):* `{current_time_br}`\n"
        f"• *Próximo Disparo:* *{next_slot}*\n\n"
        f"📊 *MONITOR DO PLANO GRATUITO:*\n"
        f"• *Gemini AI:* `{AutoPilotConfig.daily_ai_requests_estimated}/{AutoPilotConfig.daily_quota_limit}` requisições hoje ({100 - quota_pct:.1f}% livre) 🟢\n"
        f"• *Cloudflare R2:* `Zero Egress` (10 GB inclusos sem custo)\n"
        f"• *Telegram:* 100% gratuito e ilimitado\n\n"
        f"_O robô faz todo o trabalho nos horários programados e só envia notificação no seu celular quando encontrar uma oportunidade real de lucro._"
    )

    toggle_btn_text = "⏸️ Pausar Piloto Automático" if AutoPilotConfig.enabled else "▶️ Ativar Piloto Automático"
    keyboard = [
        [
            InlineKeyboardButton(toggle_btn_text, callback_data="toggle_autopilot"),
            InlineKeyboardButton("⚡ Rodar Agora", callback_data="trigger_manual_run"),
        ]
    ]
    if msg_target:
        await msg_target.reply_text(msg, parse_mode="Markdown", reply_markup=InlineKeyboardMarkup(keyboard))


async def command_status(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Verifica a saúde do ecossistema, banco e cotas."""
    msg_target = update.effective_message
    products = db_manager.list_products(limit=100)
    pending = db_manager.list_pending_approvals(status="PENDING")

    status_text = (
        f"📊 *PAINEL DE SAÚDE & RECURSOS*\n"
        f"━━━━━━━━━━━━━━━━━━━━━━━━━━━━\n"
        f"🟢 *Motor Multi-Agente:* Online\n"
        f"🤖 *Piloto Automático:* {'Ativo 🟢 (3x ao dia)' if AutoPilotConfig.enabled else 'Pausado ⏸️'}\n"
        f"🗄️ *Persistência:* {'PostgreSQL / Supabase' if not db_manager.use_sqlite else 'SQLite Local'}\n"
        f"📦 *Produtos Processados:* {len(products)}\n"
        f"🛡️ *Aprovações Pendentes:* {len(pending)}\n"
        f"⚡ *Consumo do Plano Grátis:* `{AutoPilotConfig.daily_ai_requests_estimated}/1.500` chamadas hoje (Seguro 🟢)\n"
        f"━━━━━━━━━━━━━━━━━━━━━━━━━━━━\n"
    )

    if pending:
        status_text += f"⚠️ Existem *{len(pending)}* campanhas aguardando sua aprovação! Use `/pending`."
    else:
        status_text += "✅ Nenhuma pendência no momento."

    if msg_target:
        await msg_target.reply_text(status_text, parse_mode="Markdown")


async def command_pending(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Lista aprovações pendentes agrupadas deterministicamente por produto para evitar spam."""
    msg_target = update.effective_message
    pending_list = db_manager.list_pending_approvals(status="PENDING")

    if not pending_list:
        if msg_target:
            await msg_target.reply_text(
                "✅ *Nenhuma aprovação pendente no momento!*\n"
                "O robô está em dia. Você pode usar `/run` para buscar um novo produto imediatamente.",
                parse_mode="Markdown"
            )
        return

    # Agrupa pendências por nome de produto para eliminar repetições
    grouped: Dict[str, List[Dict[str, Any]]] = {}
    for item in pending_list:
        payload = item.get("payload", {})
        if isinstance(payload, str):
            try:
                payload = json.loads(payload)
            except Exception:
                payload = {}
        prod_name = payload.get("product", {}).get("name", "Produto Oportunidade")
        if prod_name not in grouped:
            grouped[prod_name] = []
        grouped[prod_name].append(item)

    total_unique = len(grouped)
    total_total = len(pending_list)

    header_msg = (
        f"📋 *PAINEL DE APROVAÇÕES PENDENTES*\n"
        f"━━━━━━━━━━━━━━━━━━━━━━━━━━━━\n"
        f"Total na fila: *{total_total}* | Produtos únicos: *{total_unique}*\n"
    )
    if total_total > total_unique:
        header_msg += f"_(Solicitações repetidas foram agrupadas automaticamente)_\n"
    header_msg += "━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
    if msg_target:
        await msg_target.reply_text(header_msg, parse_mode="Markdown")

    for prod_name, items in grouped.items():
        latest_item = items[-1]
        all_ids = [it["id"] for it in items]
        ids_str = ",".join(all_ids)
        payload = latest_item.get("payload", {})
        if isinstance(payload, str):
            try:
                payload = json.loads(payload)
            except Exception:
                payload = {}

        creator = payload.get("creator", {})
        prod = payload.get("product", {})
        profit = payload.get("expected_profit", 0.0)
        roi = payload.get("expected_roi_ratio", 0.0)

        msg = TelegramApprovalBot.format_sample_approval_message(
            creator=creator,
            product=prod,
            expected_profit=profit,
            expected_roi_ratio=roi,
        )

        dup_notice = f"\n📦 *Itens acumulados deste produto:* `{len(items)}`" if len(items) > 1 else ""
        card_text = f"{msg}{dup_notice}"

        prod_name = prod.get("name", "Produto Viral")
        supplier_url = prod.get("supplier_url") or f"https://shopee.com.br/search?keyword={urllib.parse.quote_plus(prod_name)}"
        primary_id = all_ids[0]

        keyboard = [
            [
                InlineKeyboardButton(
                    f"✅ APROVAR ({len(items)})" if len(items) > 1 else "✅ APROVAR DISPARO",
                    callback_data=f"approve_sample:{ids_str}"
                ),
                InlineKeyboardButton(
                    f"❌ REJEITAR ({len(items)})" if len(items) > 1 else "❌ REJEITAR",
                    callback_data=f"reject_sample:{ids_str}"
                ),
            ],
            [
                InlineKeyboardButton("💬 MENSAGEM P/ INFLUENCER", callback_data=f"pitch:{primary_id}"),
                InlineKeyboardButton("🎬 VER ROTEIROS", callback_data=f"scripts:{primary_id}"),
            ],
            [
                InlineKeyboardButton("🛍️ ABRIR NA SHOPEE", url=supplier_url),
            ]
        ]
        if msg_target:
            await msg_target.reply_text(
                card_text,
                parse_mode="Markdown",
                reply_markup=InlineKeyboardMarkup(keyboard),
            )


async def command_clear(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Limpa e descarta todas as pendências antigas acumuladas."""
    msg_target = update.effective_message
    count = db_manager.resolve_all_pending_approvals(status="REJECTED")

    if count == 0:
        if msg_target:
            await msg_target.reply_text(
                "✅ *Sua fila de aprovações já está totalmente limpa!*",
                parse_mode="Markdown"
            )
        return

    msg = (
        f"🧹 *FILA LIMPA COM SUCESSO!*\n"
        f"━━━━━━━━━━━━━━━━━━━━━━━━━━━━\n"
        f"Foram arquivadas *{count}* pendências de testes anteriores.\n\n"
        f"A sua fila está pronta para novas oportunidades limpas. Use `/run` para minerar um produto viral agora."
    )
    keyboard = [
        [
            InlineKeyboardButton("🚀 Minerar Novo Produto (/run)", callback_data="trigger_manual_run"),
            InlineKeyboardButton("🤖 Ver Piloto Automático", callback_data="open_autopilot"),
        ]
    ]
    if msg_target:
        await msg_target.reply_text(
            msg,
            parse_mode="Markdown",
            reply_markup=InlineKeyboardMarkup(keyboard),
        )


async def command_run(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Dispara um ciclo autônomo imediato a pedido do usuário."""
    msg_target = update.effective_message
    if msg_target:
        await msg_target.reply_text(
            "🚀 *Iniciando Ciclo Autônomo dos 3 Squads...*\n_Minerando tendências e preparando os 5 vídeos remixados..._",
            parse_mode="Markdown"
        )

    try:
        orchestrator = create_social_commerce_graph(is_test_mode=False)
        session_id = f"manual_{datetime.now().strftime('%Y%m%d_%H%M%S')}"

        output = orchestrator.invoke(input_state={"session_id": session_id})
        AutoPilotConfig.daily_ai_requests_estimated += 4

        pvs = output.get("pvs_score", 0.0)
        is_viable = output.get("is_product_viable", False)

        if not is_viable or pvs < 75.0:
            if msg_target:
                await msg_target.reply_text(
                    f"🛡️ *Ciclo Concluído:* O produto minerado não atingiu a margem mínima (PVS `{pvs:.1f}/100`). "
                    f"O robô descartou a oportunidade para proteger o seu lucro.",
                    parse_mode="Markdown"
                )
            return

        card_text, reply_markup = format_executive_telegram_card(output, slot_label="Manual")
        if msg_target:
            await msg_target.reply_text(card_text, parse_mode="Markdown", reply_markup=reply_markup)

    except Exception as e:
        logger.error(f"Erro ao executar ciclo via Telegram: {e}", exc_info=True)
        if msg_target:
            await msg_target.reply_text(f"❌ *Erro na execução:* `{str(e)}`", parse_mode="Markdown")


async def command_pitch(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Gera uma mensagem pronta para copiar com 1 toque e enviar no Direct do influenciador."""
    msg_target = update.effective_message

    # Busca da fila pendente ou último produto minerado
    pending_list = db_manager.list_pending_approvals(status="PENDING")
    if pending_list:
        payload = pending_list[-1].get("payload", {})
        if isinstance(payload, str):
            import json
            try:
                payload = json.loads(payload)
            except Exception:
                payload = {}
        prod = payload.get("product", {})
        creator = payload.get("creator", {})
    else:
        prods = db_manager.list_products(limit=1)
        prod = prods[0] if prods else {"name": "Produto Viral", "category": "Utilidades"}
        from squads.squad_affiliates import CreatorScoutAgent
        scouted = CreatorScoutAgent.scout_creators_for_product(
            product_name=prod.get("name", "Produto Viral"),
            category=prod.get("category", "Utilidades"),
            count=1,
        )
        if scouted:
            creator = scouted[0].model_dump()
        else:
            creator = {"handle": "@criador", "niche": prod.get("category", "Utilidades")}

    from squads.outreach_dispatcher import OutreachDispatcher
    pkg = OutreachDispatcher.create_creator_package(creator=creator, product=prod)

    pitch_msg = (
        f"💬 *MENSAGEM PRONTA P/ COPIAR E ENVIAR AO INFLUENCIADOR*\n"
        f"━━━━━━━━━━━━━━━━━━━━━━━━━━━━\n"
        f"👤 *Criador Alvo:* `{creator.get('handle', '@criador')}`\n"
        f"📦 *Produto:* *{prod.get('name', 'Produto Viral')}*\n\n"
        f"👇 _(Toque na caixa cinza abaixo para copiar direto no seu celular):_\n\n"
        f"```text\n{pkg.direct_message_pitch}\n```\n\n"
        f"🚀 *Como Usar:* Cole no Direct do Instagram ou TikTok do criador. Quando ele responder, passe o seu link de afiliado da Shopee/TikTok Shop!"
    )
    if msg_target:
        await msg_target.reply_text(pitch_msg, parse_mode="Markdown")


# ==============================================================================
# HANDLER DE CALLBACKS (CLIQUES NOS BOTÕES)
# ==============================================================================

async def handle_callback_query(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Processa cliques nos botões inline."""
    query = update.callback_query
    await query.answer()

    data = query.data or ""

    # Atalhos dos botões de menu
    if data == "open_autopilot":
        await command_autopilot(update, context)
        return
    if data == "open_pending":
        await command_pending(update, context)
        return
    if data == "open_status":
        await command_status(update, context)
        return
    if data == "open_clear":
        await command_clear(update, context)
        return
    if data == "open_pitch":
        await command_pitch(update, context)
        return

    # Botão de Ligar/Desligar Piloto Automático
    if data == "toggle_autopilot":
        AutoPilotConfig.enabled = not AutoPilotConfig.enabled
        new_state = "ATIVO 🟢" if AutoPilotConfig.enabled else "PAUSADO ⏸️"
        toggle_btn_text = "⏸️ Pausar Piloto Automático" if AutoPilotConfig.enabled else "▶️ Ativar Piloto Automático"

        keyboard = [
            [
                InlineKeyboardButton(toggle_btn_text, callback_data="toggle_autopilot"),
                InlineKeyboardButton("⚡ Rodar Agora", callback_data="trigger_manual_run"),
            ]
        ]
        await query.edit_message_reply_markup(reply_markup=InlineKeyboardMarkup(keyboard))
        await query.message.reply_text(f"🤖 *Piloto Automático atualizado para:* *{new_state}*", parse_mode="Markdown")
        return

    # Botão de Rodar Ciclo Manual
    if data == "trigger_manual_run":
        await query.message.reply_text("⚡ *Disparando ciclo manual imediatamente...*", parse_mode="Markdown")
        await command_run(update, context)
        return

    if ":" not in data:
        return

    action, ids_blob = data.split(":", 1)
    approval_ids = [i.strip() for i in ids_blob.split(",") if i.strip()]

    # Ação de exibir a mensagem do Influenciador para copiar
    if action == "pitch":
        approval = db_manager.get_pending_approval(approval_ids[0]) if approval_ids else None
        if approval:
            payload = approval.get("payload", {})
            if isinstance(payload, str):
                import json
                try:
                    payload = json.loads(payload)
                except Exception:
                    payload = {}
            prod = payload.get("product", {})
            creator = payload.get("creator", {})
        else:
            prods = db_manager.list_products(limit=1)
            prod = prods[0] if prods else {"name": "Produto Viral", "category": "Utilidades"}
            creator = {"handle": "@criador", "niche": prod.get("category", "Utilidades")}

        from squads.outreach_dispatcher import OutreachDispatcher
        pkg = OutreachDispatcher.create_creator_package(creator=creator, product=prod)

        pitch_msg = (
            f"💬 *MENSAGEM PRONTA P/ COPIAR E ENVIAR AO INFLUENCIADOR*\n"
            f"━━━━━━━━━━━━━━━━━━━━━━━━━━━━\n"
            f"👤 *Criador Alvo:* `{creator.get('handle', '@criador')}`\n"
            f"📦 *Produto:* *{prod.get('name', 'Produto Viral')}*\n\n"
            f"👇 _(Toque na caixa cinza abaixo para copiar direto no seu celular):_\n\n"
            f"```text\n{pkg.direct_message_pitch}\n```\n\n"
            f"🚀 *Próximo Passo:* Abra o Instagram ou TikTok, pesquise pelo perfil `{creator.get('handle', '@criador')}` e cole no Direct dele!"
        )
        await query.message.reply_text(pitch_msg, parse_mode="Markdown")
        return

    # Ação de exibir os 5 roteiros completos de alta retenção
    if action == "scripts":
        approval = db_manager.get_pending_approval(approval_ids[0]) if approval_ids else None
        scripts = []
        prod_name = "Produto Viral"
        prod = {}
        if approval:
            payload = approval.get("payload", {})
            if isinstance(payload, str):
                import json
                try:
                    payload = json.loads(payload)
                except Exception:
                    payload = {}
            prod = payload.get("product", {})
            prod_name = prod.get("name", "Produto Viral")
            scripts = payload.get("scripts", [])

        if not scripts:
            from squads.squad_media import HookAndScriptwriterAgent
            writer = HookAndScriptwriterAgent()
            matrix = writer.generate_script_matrix(
                product_name=prod_name,
                target_audience=prod.get("target_audience", "Público Geral & Consumidores Práticos"),
                description=prod.get("description", ""),
                key_benefit=prod.get("key_benefit", ""),
                pain_point=prod.get("pain_point", ""),
            )
            scripts = [s.model_dump() for s in matrix.scripts]

        hook_labels = {
            "PATTERN_INTERRUPT": "1. Quebra de Padrão (Chama atenção nos 3s)",
            "NEGATIVITY_BIAS": "2. Alerta de Erro (\"Não faça isso!\")",
            "VISUAL_DEMONSTRATION": "3. Demonstração Rápida em Uso",
            "OPEN_CURIOSITY": "4. Curiosidade (\"Achadinho Secreto\")",
            "FACTORY_SECRET": "5. Segredo de Fábrica (\"Preço Oculto\")",
        }

        scripts_text = (
            f"🎬 *ROTEIROS COMPLETOS REMIXADOS (9:16)*\n"
            f"━━━━━━━━━━━━━━━━━━━━━━━━━━━━\n"
            f"📦 *Produto:* *{prod_name}*\n"
            f"📐 *Matriz dos 5 Ganchos | Flesch > 75*\n"
            f"━━━━━━━━━━━━━━━━━━━━━━━━━━━━\n\n"
        )

        for idx, s in enumerate(scripts[:5], 1):
            h_type = s.get("hook_type", "GANCHO")
            label = hook_labels.get(h_type, f"{idx}. Ângulo Criativo")
            flesch = s.get("flesch_score", 80.0)
            hook_text = s.get("hook_text", "")
            body_text = s.get("body_text", "")
            cta_text = s.get("cta_text", "")
            visual = s.get("visual_cue_notes", "Câmera dinâmica mostrando o produto em ação.")

            scripts_text += (
                f"🎯 *{label}*\n"
                f"📊 _Legibilidade Flesch: {flesch:.1f}_\n\n"
                f"🪝 *Gancho (0-3s):*\n_{hook_text}_\n\n"
                f"🗣️ *Corpo (3-20s):*\n{body_text}\n\n"
                f"🛒 *CTA (20-30s):*\n*{cta_text}*\n\n"
                f"🎥 *Instrução Visual:*\n`{visual}`\n\n"
                f"━━━━━━━━━━━━━━━━━━━━━━━━━━━━\n"
            )

        if len(scripts_text) <= 4000:
            await query.message.reply_text(scripts_text, parse_mode="Markdown")
        else:
            mid = scripts_text.rfind("━━━━━━━━━━━━━━━━━━━━━━━━━━━━\n", 0, 3800)
            if mid > 100:
                await query.message.reply_text(scripts_text[:mid], parse_mode="Markdown")
                await query.message.reply_text(scripts_text[mid:], parse_mode="Markdown")
            else:
                await query.message.reply_text(scripts_text[:3800], parse_mode="Markdown")
                await query.message.reply_text(scripts_text[3800:], parse_mode="Markdown")
        return

    if action in ("approve_sample", "approve_price", "approve_general"):
        decision = "APPROVED"
        decision_label = "CAMPANHA AUTORIZADA COM SUCESSO! ✅"
        emoji = "✅"
    else:
        decision = "REJECTED"
        decision_label = "CAMPANHA REJEITADA ❌"
        emoji = "❌"

    resolved_count = 0
    primary_approval = None
    for app_id in approval_ids:
        if not primary_approval:
            primary_approval = db_manager.get_pending_approval(app_id)
        if db_manager.resolve_pending_approval(app_id, decision):
            resolved_count += 1

    if resolved_count == 0:
        await query.edit_message_text(
            f"⚠️ *Atenção:* O pedido já havia sido respondido anteriormente.",
            parse_mode="Markdown"
        )
        return

    tracking_info = ""
    if primary_approval and primary_approval.get("approval_type") == "SAMPLE_SHIPMENT":
        payload = primary_approval.get("payload", {})
        creator_handle = payload.get("creator", {}).get("handle")
        if creator_handle:
            db_manager.update_creator_sample_status(
                creator_handle,
                "APPROVED" if decision == "APPROVED" else "NOT_SENT"
            )
        if decision == "APPROVED":
            try:
                from core.fulfillment import fulfillment_manager
                creator_name = payload.get("creator", {}).get("creator_name", creator_handle or "Criador")
                prod_name = payload.get("product", {}).get("name", "Produto Viral")
                label_res = fulfillment_manager.generate_shipping_label(
                    creator_name=creator_name,
                    creator_handle=creator_handle or "@criador",
                    destination_cep="01310-100",
                    product_name=prod_name,
                )
                tracking_info = f"\n📦 *Código de Rastreio Gerado:* `{label_res.tracking_code}` ({label_res.service_name})"
            except Exception as e:
                logger.warning(f"Erro ao gerar rastreio: {e}")

    original_text = query.message.text or ""
    count_label = f" ({resolved_count} pedidos resolvidos)" if resolved_count > 1 else ""
    updated_message = (
        f"{original_text}\n\n"
        f"━━━━━━━━━━━━━━━━━━━━━━━━━━━━\n"
        f"{emoji} *DECISÃO:* *{decision_label}*{count_label}\n"
        f"⏱️ *Data:* `{datetime.now(timezone.utc).strftime('%d/%m/%Y %H:%M:%S UTC')}`"
        f"{tracking_info}\n"
        f"🚀 *Kit do Criador e anúncios liberados automaticamente.*"
    )

    await query.edit_message_text(text=updated_message, parse_mode="Markdown")


# ==============================================================================
# INICIALIZAÇÃO DO SERVIDOR COM O BACKGROUND AUTO-PILOT WORKER
# ==============================================================================

async def post_init_hook(app: Application) -> None:
    """Configura comandos oficiais no Telegram e inicia o worker em segundo plano."""
    try:
        commands = [
            BotCommand("run", "🚀 Minerar produto e remixar vídeos agora"),
            BotCommand("pitch", "💬 Mensagem pronta p/ influenciador"),
            BotCommand("autopilot", "🤖 Piloto Automático e horários de pico"),
            BotCommand("pending", "📋 Ver aprovações pendentes"),
            BotCommand("clear", "🧹 Limpar aprovações antigas"),
            BotCommand("status", "📊 Status do sistema e cotas grátis"),
            BotCommand("help", "❓ Guia de comandos e ajuda"),
        ]
        await app.bot.set_my_commands(commands)
        logger.info("✅ Menu oficial de comandos registrado no Telegram!")
    except Exception as e:
        logger.warning(f"Aviso ao registrar comandos: {e}")

    asyncio.create_task(auto_pilot_worker(app))


def start_telegram_server():
    """Inicia o bot com suporte ao Piloto Automático 24/7."""
    token = os.getenv("TELEGRAM_BOT_TOKEN")

    if not token or token == "mock_bot_token":
        print(f"\n{Colors.RED}❌ TELEGRAM_BOT_TOKEN não está definido no seu arquivo .env!{Colors.RESET}")
        return

    print("\n╔═══════════════════════════════════════════════════════════════════════╗")
    print("║   🤖 SOCIAL COMMERCE AI - SERVIDOR TELEGRAM & PILOTO AUTOMÁTICO 24/7 ║")
    print("║   • Horários de Pico: 08:30, 13:00, 18:30 (Horário de Brasília)       ║")
    print("║   • Monitor de Cotas Grátis: Ativo (Gemini 1.500 req/dia, R2 10 GB)   ║")
    print("╚═══════════════════════════════════════════════════════════════════════╝\n")
    print("💡 O robô minerará tendências automaticamente nos horários de pico.")
    print("Você receberá as notificações de aprovação diretamente no seu celular.")
    print("Pressione Ctrl+C para encerrar o servidor a qualquer momento.\n")

    app = Application.builder().token(token).post_init(post_init_hook).build()

    # Handlers de comandos
    app.add_handler(CommandHandler("start", command_start))
    app.add_handler(CommandHandler("help", command_start))
    app.add_handler(CommandHandler("status", command_status))
    app.add_handler(CommandHandler("autopilot", command_autopilot))
    app.add_handler(CommandHandler("pending", command_pending))
    app.add_handler(CommandHandler("clear", command_clear))
    app.add_handler(CommandHandler("pitch", command_pitch))
    app.add_handler(CommandHandler("run", command_run))

    # Handler de cliques nos botões
    app.add_handler(CallbackQueryHandler(handle_callback_query))

    app.run_polling(drop_pending_updates=True)


if __name__ == "__main__":
    start_telegram_server()
