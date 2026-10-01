"""
👑 ORQUESTRADOR MASTER LANGGRAPH: ECOSSISTEMA MULTI-AGENTE SOCIAL COMMERCE
Conecta Squad 1 (Supply & Critic) -> Squad 2 (Mídia & Critic) -> Squad 3 (Afiliados & Critic)
-> Human-in-the-Loop Interrupt -> Conclusão.
Persistência e Checkpointing determinístico no PostgreSQL/Supabase com fallback seguro para MemorySaver.
Implementa Auto-Correção e Loops de Reflexão (LLM-as-a-Judge / Self-Reflexion Loops).
"""

import os
import uuid
import logging
import urllib.parse
from typing import Any, Dict, List, Optional, TypedDict, Union
from langgraph.graph import StateGraph, START, END
from langgraph.checkpoint.memory import MemorySaver
from langgraph.types import interrupt, Command

from database.db import db_manager, DatabaseManager
from interfaces.telegram.bot import TelegramApprovalBot
from squads.squad_supply import (
    TrendHunterAgent,
    UnitEconomicsAgent,
    SupplyRiskCriticAgent,
    ProductTrendData,
    SupplierQuoteData,
    SupplyCriticEvaluation,
)
from squads.squad_media import (
    HookAndScriptwriterAgent,
    MultiPlatformSEOAgent,
    MediaCriticAgent,
    MediaCriticEvaluation,
)
from squads.squad_affiliates import (
    BayesianOutreachAgent,
    CreatorScoutAgent,
    AffiliateRiskCriticAgent,
    CreatorProfileData,
    AffiliateCriticEvaluation,
)
from tests.harness.mock_data import (
    get_mock_trends,
    get_mock_suppliers,
    get_mock_creators,
    MOCK_TRENDING_PRODUCT,
    MOCK_SUPPLIER_DATA,
)
from squads.trend_scrapers import AggregatedTrendMiner

logger = logging.getLogger(__name__)


# ============================================================================
# 1. ESQUEMA DE ESTADO DO LANGGRAPH (AGENT STATE)
# ============================================================================

class AgentState(TypedDict, total=False):
    # Identificação do Ciclo
    session_id: str
    current_step: str

    # Squad 1: Inteligência & Viabilidade + Crítico
    mined_product: Optional[Dict[str, Any]]
    pvs_score: float
    is_product_viable: bool
    unit_economics: Optional[Dict[str, Any]]
    supply_critic_evaluation: Optional[Dict[str, Any]]
    supply_revision_count: int
    supply_critique: Optional[str]

    # Squad 2: Mídia & Catálogo + Crítico
    generated_scripts: List[Dict[str, Any]]
    rendered_video_paths: List[str]
    seo_catalog_data: Optional[Dict[str, Any]]
    media_critic_evaluation: Optional[Dict[str, Any]]
    media_revision_count: int
    media_critique: Optional[str]

    # Squad 3: Afiliados & Criadores + Crítico
    prospected_creators: List[Dict[str, Any]]
    creators_approved_for_sample: List[Dict[str, Any]]
    affiliates_critic_evaluation: Optional[Dict[str, Any]]
    affiliates_revision_count: int
    affiliates_critique: Optional[str]

    # Human-in-the-loop State
    pending_approval_id: Optional[str]
    human_feedback: Optional[str]
    human_decision: Optional[str]
    is_human_approved: bool

    # Modelo Operacional MVP (AFFILIATE_DIRECT / OWN_INVENTORY)
    operational_mode: str
    affiliate_commission_rate_pct: float
    affiliate_net_commission_brl: float
    affiliate_storefront_links: Dict[str, str]
    requires_own_inventory: bool
    supplier_video_clips: List[str]

    # Feedback & Autoaprendizagem
    metrics_feedback: Optional[Dict[str, Any]]
    errors: List[str]


# ============================================================================
# 2. NÓS DO GRAFO DE ESTADOS (STATEGRAPH NODES)
# ============================================================================

def node_squad1_supply(state: AgentState) -> Dict[str, Any]:
    """
    Nó do Squad 1 (Supply & Viabilidade):
    Avalia produto, calcula deterministamente Score PVS e Curva de Difusão de Bass.
    """
    logger.info("📦 Executando Nó: Squad 1 (Supply & Viabilidade)")
    mined = state.get("mined_product")

    if not mined:
        # Busca produtos recentes do banco para garantir DEDUPLICAÇÃO REAL
        recent_products = db_manager.list_products(limit=50)
        recent_names = [p.get("name", "").strip() for p in recent_products if p.get("name")]
        recent_names_set = {n.lower() for n in recent_names}

        # Minera candidatos das APIs e tendências agregadas ao vivo (Gemini AI + Web)
        candidates = AggregatedTrendMiner.mine_trending_products(limit=5, recent_names=recent_names)

        chosen = None
        for cand in candidates:
            c_dict = cand.model_dump() if hasattr(cand, "model_dump") else cand.dict()
            if c_dict.get("name", "").strip().lower() not in recent_names_set:
                chosen = c_dict
                break

        if not chosen and candidates:
            cand = candidates[0]
            chosen = cand.model_dump() if hasattr(cand, "model_dump") else cand.dict()

        if not chosen:
            chosen = {
                "name": "Mini Liquidificador Portátil Recarregável 6 Lâminas USB",
                "category": "Eletroportáteis / Cozinha & Fitness",
                "trend_source": "KALODATA_TIKTOK_SHOP",
                "sales_growth_7d_pct": 320.0,
                "sales_velocity_score": 90.0,
                "competitor_ad_longevity_days": 17,
                "average_rating": 4.78,
                "suggested_retail_price_brl": 89.90,
                "target_niches": ["Vida Saudável", "Sucos & Shakes", "Academia & Treino"],
            }

        mined = chosen

    trend_agent = TrendHunterAgent()
    economics_agent = UnitEconomicsAgent()

    trend_dict = {
        "id": mined.get("id") or str(uuid.uuid4()),
        "name": mined.get("name", "Produto Viral"),
        "category": mined.get("category", "Utilidades"),
        "trend_source": mined.get("trend_source", "KALODATA_TIKTOK_SHOP"),
        "sales_growth_7d_pct": float(mined.get("sales_growth_7d_pct", 350.0)),
        "sales_velocity_score": float(mined.get("sales_velocity_score", 90.0)),
        "competitor_ad_longevity_days": int(mined.get("competitor_ad_longevity_days", 14)),
        "average_rating": float(mined.get("average_rating", 4.8)),
        "suggested_retail_price_brl": float(mined.get("suggested_price", mined.get("suggested_retail_price_brl", 79.90))),
        "target_niches": mined.get("target_niches", []),
        "bass_diffusion": mined.get("bass_diffusion"),
    }

    if "acceleration_d2v_dt2" in mined and not trend_dict["bass_diffusion"]:
        accel_val = float(mined["acceleration_d2v_dt2"])
        trend_dict["bass_diffusion"] = {
            "sales_t0": 100.0,
            "sales_t1": 300.0,
            "sales_t2": 1100.0,
            "acceleration_d2v_dt2": accel_val,
            "lifecycle_phase": "EARLY_EXPANSION" if accel_val > 200 else ("GROWTH" if accel_val > 0 else "SATURATION"),
        }

    suggested = trend_dict["suggested_retail_price_brl"]
    encoded_keyword = urllib.parse.quote(trend_dict["name"])
    supplier_store = mined.get("supplier_store_name") or "Distribuidor Verificado Shopee Brasil"
    comm_rate = float(mined.get("affiliate_commission_rate_pct") or mined.get("affiliate_commission_pct") or 20.0)
    cost = float(mined.get("cost_price") or mined.get("cost_price_brl") or round(suggested * 0.28, 2))

    supplier_dict = {
        "supplier_id": f"supp_{uuid.uuid4().hex[:6]}",
        "supplier_name": supplier_store,
        "origin": mined.get("supplier_origin", "NATIONAL"),
        "cost_price_brl": cost,
        "shipping_cost_brl": float(mined.get("shipping_cost", 0.0)),
        "platform_tax_estimated_brl": float(mined.get("platform_tax_estimated", 0.0)),
        "delivery_time_days": int(mined.get("delivery_time_days", 3)),
        "supplier_rating": float(mined.get("supplier_rating", 4.9)),
        "supplier_url": mined.get("supplier_url") or f"https://shopee.com.br/search?keyword={encoded_keyword}",
        "operational_mode": "AFFILIATE_DIRECT",
        "affiliate_commission_rate_pct": comm_rate,
    }

    trend_data = trend_agent.parse_trend(trend_dict)
    supplier_quote = SupplierQuoteData(**supplier_dict)
    operational_mode = state.get("operational_mode") or (mined.get("operational_mode") if isinstance(mined, dict) else None) or "AFFILIATE_DIRECT"
    evaluation = economics_agent.evaluate_unit_economics(trend_data, supplier_quote, operational_mode=operational_mode)

    is_viable = evaluation.status == "APPROVED" and evaluation.pvs_score >= 75.0

    product_record = {
        "id": trend_dict["id"],
        "name": evaluation.product_name,
        "category": evaluation.category,
        "description": evaluation.description or mined.get("description"),
        "target_audience": evaluation.target_audience or mined.get("target_audience") or "Público Geral & Consumidores Práticos",
        "key_benefit": evaluation.key_benefit or mined.get("key_benefit"),
        "pain_point": evaluation.pain_point or mined.get("pain_point"),
        "trend_source": evaluation.trend_source,
        "pvs_score": evaluation.pvs_score,
        "cost_price": evaluation.cost_price_brl,
        "suggested_price": evaluation.suggested_retail_price_brl,
        "net_margin_pct": evaluation.gross_margin_pct,
        "supplier_origin": evaluation.supplier_origin,
        "supplier_name": supplier_store,
        "supplier_url": evaluation.supplier_url,
        "operational_mode": evaluation.operational_mode,
        "affiliate_commission_rate_pct": evaluation.affiliate_commission_rate_pct,
        "affiliate_net_commission_brl": evaluation.affiliate_net_commission_brl,
        "affiliate_storefront_links": evaluation.affiliate_storefront_links,
        "requires_own_inventory": evaluation.requires_own_inventory,
        "target_niches": trend_dict.get("target_niches", []),
        "status": "APPROVED" if is_viable else "REJECTED",
    }
    db_manager.save_product(product_record)

    return {
        "mined_product": product_record,
        "pvs_score": evaluation.pvs_score,
        "is_product_viable": is_viable,
        "unit_economics": evaluation.model_dump(),
        "operational_mode": evaluation.operational_mode,
        "affiliate_commission_rate_pct": evaluation.affiliate_commission_rate_pct,
        "affiliate_net_commission_brl": evaluation.affiliate_net_commission_brl,
        "affiliate_storefront_links": evaluation.affiliate_storefront_links,
        "requires_own_inventory": evaluation.requires_own_inventory,
        "current_step": "SQUAD1_COMPLETED" if is_viable else "REJECTED_BY_SQUAD1",
    }


def node_supply_critic(state: AgentState) -> Dict[str, Any]:
    """
    Nó Crítico do Squad 1 (LLM-as-a-Judge):
    Audita a consistência do Score PVS (>= 75), margem (>= 50%) e Curva de Bass (d²V/dt² > 0).
    """
    logger.info("🛡️ Executando Nó: SupplyRiskCritic (LLM-as-a-Judge)")
    unit_econ = state.get("unit_economics") or {}
    critic = SupplyRiskCriticAgent()

    eval_result = critic.evaluate_supply_risk(unit_econ)
    is_approved = eval_result.verdict == "APPROVED" and eval_result.can_proceed

    revision_count = state.get("supply_revision_count", 0)
    if not is_approved:
        revision_count += 1

    return {
        "supply_critic_evaluation": eval_result.model_dump(),
        "supply_critique": eval_result.critique,
        "is_product_viable": is_approved,
        "supply_revision_count": revision_count,
        "current_step": "SUPPLY_CRITIC_APPROVED" if is_approved else "SUPPLY_CRITIC_REVISE",
    }


def node_squad2_media(state: AgentState) -> Dict[str, Any]:
    """
    Nó do Squad 2 (Mídia, Roteiros & SEO):
    Gera a Matriz dos 5 Ganchos com Flesch Score > 75 e SEO Omnichannel.
    Consome o feedback de crítica anterior se houver para auto-refinamento.
    """
    logger.info("🎬 Executando Nó: Squad 2 (Mídia & Roteiros)")
    prod = state.get("mined_product", {})
    prod_name = prod.get("name", "Produto Viral")
    prod_id = prod.get("id", str(uuid.uuid4()))
    media_critique = state.get("media_critique")
    target_aud = prod.get("target_audience") or "Público Geral & Consumidores Práticos"

    script_agent = HookAndScriptwriterAgent()
    matrix = script_agent.generate_5_hooks_matrix(
        product_name=prod_name,
        category=prod.get("category", "Utilidades"),
        target_audience=target_aud,
        description=prod.get("description"),
        key_benefit=prod.get("key_benefit"),
        pain_point=prod.get("pain_point"),
        critique=media_critique,
    )

    seo_agent = MultiPlatformSEOAgent()
    seo_pkg = seo_agent.generate_omnichannel_seo(
        product_name=prod_name,
        category=prod.get("category", "Utilidades"),
        suggested_price=float(prod.get("suggested_price", 79.90)),
        target_niches=prod.get("target_niches", ["Organização", "Casa e Cozinha", "Achadinhos"]),
    )

    # Atribui ID determinístico por tipo de gancho para evitar duplicações no banco caso haja repetições
    scripts_list = []
    for s in matrix.scripts:
        s_dict = s.model_dump()
        s_dict["id"] = f"{prod_id}_{s.hook_type.lower()}"
        scripts_list.append(s_dict)

    # Persiste roteiros no banco
    db_manager.save_video_scripts(prod_id, scripts_list)

    # Simula caminhos de renderização de vídeo R2
    rendered_paths = [
        f"https://cdn.socialcommerce.ai/videos/{prod_id}/hook_{s['hook_type'].lower()}.mp4"
        for s in scripts_list
    ]

    return {
        "generated_scripts": scripts_list,
        "rendered_video_paths": rendered_paths,
        "seo_catalog_data": seo_pkg.model_dump(),
        "current_step": "SQUAD2_COMPLETED",
    }


def node_media_critic(state: AgentState) -> Dict[str, Any]:
    """
    Nó Crítico do Squad 2 (LLM-as-a-Judge):
    Inspeciona os roteiros gerados, valida a pontuação de Flesch (>= 75.0),
    a presença dos 5 ganchos e as chamadas para ação (CTA).
    Se houver falha, orienta a reescrita (máximo de 3 tentativas).
    """
    logger.info("🛡️ Executando Nó: MediaCritic (LLM-as-a-Judge)")
    scripts = state.get("generated_scripts", [])
    prod = state.get("mined_product", {})
    prod_name = prod.get("name", "Produto Viral")
    revision_count = state.get("media_revision_count", 0)

    critic = MediaCriticAgent()
    eval_result = critic.evaluate_scripts(scripts, product_name=prod_name)
    eval_result.iteration_count = revision_count + 1

    is_approved = eval_result.verdict == "APPROVED"
    new_revision_count = revision_count + (0 if is_approved else 1)

    updated_scripts = scripts
    if not is_approved and eval_result.corrected_scripts:
        updated_scripts = eval_result.corrected_scripts

    return {
        "media_critic_evaluation": eval_result.model_dump(),
        "media_critique": eval_result.improvement_critique,
        "media_revision_count": new_revision_count,
        "generated_scripts": updated_scripts,
        "current_step": "MEDIA_CRITIC_APPROVED" if is_approved else "MEDIA_CRITIC_REVISE",
    }


def node_squad3_affiliates(state: AgentState) -> Dict[str, Any]:
    """
    Nó do Squad 3 (Afiliados & ROI Bayesiano):
    Identifica criadores, calcula E[Lucro] e aplica a Trava de Segurança Financeira (3x Custo).
    """
    logger.info("🤝 Executando Nó: Squad 3 (Afiliados & ROI Bayesiano)")
    prod = state.get("mined_product", {})
    prod_name = prod.get("name", "Produto Viral")

    prospected = state.get("prospected_creators")
    if not prospected:
        category = prod.get("category", "Utilidades")
        target_niches = prod.get("target_niches", [])
        prospected = CreatorScoutAgent.scout_creators_for_product(
            product_name=prod_name,
            category=category,
            target_niches=target_niches,
            count=3,
        )

    agent = BayesianOutreachAgent(min_roi_multiplier=3.0)
    output = agent.process_creators_pool(
        creators=prospected,
        product_name=prod_name,
    )

    # Persiste criadores no banco
    for res in output.creators_results:
        c_dict = res.creator.model_dump()
        c_dict["expected_roi_ratio"] = res.roi_analysis.expected_roi_ratio
        db_manager.save_affiliate_creator(c_dict)

    qualified_creators = [q.model_dump() for q in output.qualified_for_sample]

    approval_id = None
    if qualified_creators:
        target_creator = qualified_creators[0]["creator"]
        roi_info = qualified_creators[0]["roi_analysis"]
        telegram_bot = TelegramApprovalBot(is_test_mode=True)
        profit = float(roi_info.get("expected_profit_brl", 0.0))
        roi_ratio = float(roi_info.get("expected_roi_ratio", 0.0))
        scripts = state.get("generated_scripts", [])
        approval_id, _ = telegram_bot.request_sample_approval(
            creator=target_creator,
            product=prod,
            expected_profit=profit,
            expected_roi_ratio=roi_ratio,
            scripts=scripts,
        )

    return {
        "prospected_creators": [r.model_dump() for r in output.creators_results],
        "creators_approved_for_sample": qualified_creators,
        "pending_approval_id": approval_id,
        "current_step": "SQUAD3_COMPLETED" if qualified_creators else "NO_AFFILIATES_QUALIFIED",
    }


def node_affiliates_critic(state: AgentState) -> Dict[str, Any]:
    """
    Nó Crítico do Squad 3 (LLM-as-a-Judge):
    Valida a conformidade da Trava de Segurança Financeira (E[Lucro] >= 3 * Custo_Amostra)
    antes de autorizar o interrupt do Telegram.
    """
    logger.info("🛡️ Executando Nó: AffiliateRiskCritic (LLM-as-a-Judge)")
    qualified = state.get("creators_approved_for_sample", [])
    critic = AffiliateRiskCriticAgent(min_roi_multiplier=3.0)

    evaluations = []
    strictly_approved = []

    for q in qualified:
        eval_res = critic.evaluate_creator_risk(q)
        evaluations.append(eval_res.model_dump())
        if eval_res.can_proceed_to_telegram_interrupt:
            strictly_approved.append(q)

    is_all_safe = len(strictly_approved) > 0

    return {
        "affiliates_critic_evaluation": {
            "evaluations": evaluations,
            "all_safe": is_all_safe,
            "qualified_count": len(strictly_approved),
        },
        "creators_approved_for_sample": strictly_approved,
        "current_step": "AFFILIATES_CRITIC_APPROVED" if is_all_safe else "AFFILIATES_CRITIC_BLOCKED",
    }


def node_human_approval_interrupt(state: AgentState) -> Dict[str, Any]:
    """
    Nó de Governança Human-in-the-Loop (Trava de Segurança Financeira):
    Dispara solicitação no Telegram e pausa a execução com interrupt() nativo.
    Retoma após o recebimento da decisão humana.
    """
    logger.info("🛡️ Executando Nó: Human-in-the-Loop Telegram Approval")
    approved_creators = state.get("creators_approved_for_sample", [])
    prod = state.get("mined_product", {})

    target_creator = approved_creators[0]["creator"] if approved_creators else {"handle": "@criador", "followers_count": 10000, "niche": prod.get("category", "Utilidades")}
    roi_info = approved_creators[0]["roi_analysis"] if approved_creators else {}
    approval_id = state.get("pending_approval_id")

    if not approval_id:
        telegram_bot = TelegramApprovalBot(is_test_mode=True)
        profit = float(roi_info.get("expected_profit_brl", 0.0))
        roi_ratio = float(roi_info.get("expected_roi_ratio", 0.0))
        scripts = state.get("generated_scripts", [])
        approval_id, _ = telegram_bot.request_sample_approval(
            creator=target_creator,
            product=prod,
            expected_profit=profit,
            expected_roi_ratio=roi_ratio,
            scripts=scripts,
        )

    # Dispara interrupção nativa do LangGraph
    human_response = interrupt({
        "type": "SAMPLE_SHIPMENT",
        "pending_approval_id": approval_id,
        "creator_handle": target_creator.get("handle"),
        "product_name": prod.get("name"),
        "expected_roi_ratio": roi_info.get("expected_roi_ratio"),
        "operational_mode": state.get("operational_mode", "AFFILIATE_DIRECT"),
        "requires_own_inventory": False,
        "sample_cost": target_creator.get("sample_cost_brl", 30.0),
    })

    # Ao retomar (resume), processa a decisão
    decision = "APPROVED"
    if isinstance(human_response, dict):
        decision = human_response.get("human_decision", human_response.get("decision", "APPROVED"))
    elif isinstance(human_response, str):
        decision = human_response

    is_approved = (decision.upper() == "APPROVED")

    # Atualiza banco de dados
    if approval_id:
        db_manager.resolve_pending_approval(approval_id, "APPROVED" if is_approved else "REJECTED")
    if is_approved:
        db_manager.update_creator_sample_status(target_creator.get("handle"), "APPROVED")
    else:
        db_manager.update_creator_sample_status(target_creator.get("handle"), "NOT_SENT")

    return {
        "pending_approval_id": approval_id,
        "human_decision": decision,
        "is_human_approved": is_approved,
        "current_step": "HUMAN_APPROVED" if is_approved else "HUMAN_REJECTED",
    }


def node_dispatch_and_finalize(state: AgentState) -> Dict[str, Any]:
    """
    Nó Finalizador:
    Consolida as operações do ciclo e marca o status final de execução.
    """
    logger.info("🏁 Executando Nó: Finalização & Despacho")
    is_viable = state.get("is_product_viable", True)
    is_approved = state.get("is_human_approved", False)

    if not is_viable:
        final_step = "REJECTED_BY_SQUAD1"
    elif is_approved:
        final_step = "COMPLETED"
    elif state.get("human_decision") == "REJECTED":
        final_step = "REJECTED_BY_HUMAN"
    elif not state.get("creators_approved_for_sample"):
        final_step = "NO_AFFILIATES_QUALIFIED"
    else:
        final_step = "COMPLETED"

    return {
        "current_step": final_step,
    }


# ============================================================================
# 3. CONSTRUÇÃO DO GRAFO DE ESTADOS (STATEGRAPH BUILDER)
# ============================================================================

def build_social_commerce_graph() -> StateGraph:
    """
    Constrói a topologia do StateGraph com nós de crítica e loops de auto-reflexão:
    START -> squad1_supply -> supply_critic
       -> (se APPROVED) -> squad2_media -> media_critic
          -> (se REVISE e < 3 tentativas) -> squad2_media (Reflexão)
          -> (se APPROVED) -> squad3_affiliates -> affiliates_critic
             -> (se APPROVED & há criadores) -> human_approval_interrupt -> dispatch_finalize -> END
    """
    workflow = StateGraph(AgentState)

    # 1. Adicionar Nós Principais e Críticos
    workflow.add_node("squad1_supply", node_squad1_supply)
    workflow.add_node("supply_critic", node_supply_critic)
    workflow.add_node("squad2_media", node_squad2_media)
    workflow.add_node("media_critic", node_media_critic)
    workflow.add_node("squad3_affiliates", node_squad3_affiliates)
    workflow.add_node("affiliates_critic", node_affiliates_critic)
    workflow.add_node("human_approval_interrupt", node_human_approval_interrupt)
    workflow.add_node("dispatch_finalize", node_dispatch_and_finalize)

    # 2. Definir Topologia e Roteamento Condicional
    workflow.add_edge(START, "squad1_supply")
    workflow.add_edge("squad1_supply", "supply_critic")

    def route_after_supply_critic(state: AgentState) -> str:
        supply_eval = state.get("supply_critic_evaluation") or {}
        if supply_eval.get("verdict") == "APPROVED" and state.get("is_product_viable", False):
            return "squad2_media"
        return "dispatch_finalize"

    workflow.add_conditional_edges(
        "supply_critic",
        route_after_supply_critic,
        {
            "squad2_media": "squad2_media",
            "dispatch_finalize": "dispatch_finalize",
        },
    )

    workflow.add_edge("squad2_media", "media_critic")

    def route_after_media_critic(state: AgentState) -> str:
        media_eval = state.get("media_critic_evaluation") or {}
        verdict = media_eval.get("verdict", "APPROVED")
        revision_count = state.get("media_revision_count", 0)

        if verdict == "APPROVED":
            return "squad3_affiliates"
        elif revision_count < 3:
            logger.info(f"🔁 MediaCritic solicitou revisão (Tentativa {revision_count}/3). Retornando para squad2_media.")
            return "squad2_media"
        else:
            logger.warning("⚠️ MediaCritic esgotou limite de 3 revisões. Encaminhando para finalização.")
            return "dispatch_finalize"

    workflow.add_conditional_edges(
        "media_critic",
        route_after_media_critic,
        {
            "squad3_affiliates": "squad3_affiliates",
            "squad2_media": "squad2_media",
            "dispatch_finalize": "dispatch_finalize",
        },
    )

    workflow.add_edge("squad3_affiliates", "affiliates_critic")

    def route_after_affiliates_critic(state: AgentState) -> str:
        if state.get("creators_approved_for_sample"):
            return "human_approval_interrupt"
        return "dispatch_finalize"

    workflow.add_conditional_edges(
        "affiliates_critic",
        route_after_affiliates_critic,
        {
            "human_approval_interrupt": "human_approval_interrupt",
            "dispatch_finalize": "dispatch_finalize",
        },
    )

    workflow.add_edge("human_approval_interrupt", "dispatch_finalize")
    workflow.add_edge("dispatch_finalize", END)

    return workflow


# ============================================================================
# 4. WRAPPER DO ORQUESTRADOR MASTER COM PERSISTÊNCIA & RESUME
# ============================================================================

class SocialCommerceOrchestrator:
    """
    Orquestrador Master do Ecossistema:
    Encapsula o StateGraph compilado com checkpointer, facilitando chamadas síncronas/assíncronas
    e a retomação transparente de interrupções (Human-in-the-Loop).
    """

    def __init__(self, checkpointer: Optional[Any] = None, is_test_mode: bool = True):
        self.is_test_mode = is_test_mode
        self.checkpointer = checkpointer or MemorySaver()
        self.workflow_builder = build_social_commerce_graph()
        self.graph = self.workflow_builder.compile(checkpointer=self.checkpointer)
        self._current_threads: Dict[str, str] = {}

    def invoke(
        self,
        input_state: Dict[str, Any],
        config: Optional[Dict[str, Any]] = None,
        thread_id: Optional[str] = None,
    ) -> Dict[str, Any]:
        """
        Executa o grafo até o final ou até encontrar um ponto de interrupção (interrupt).
        """
        session_id = input_state.get("session_id") or thread_id or f"session_{uuid.uuid4().hex[:8]}"
        cfg = config or {"configurable": {"thread_id": session_id}}
        
        self._current_threads[session_id] = cfg["configurable"]["thread_id"]

        full_input: AgentState = {
            "session_id": session_id,
            "current_step": "STARTED",
            "operational_mode": input_state.get("operational_mode", "AFFILIATE_DIRECT"),
            "requires_own_inventory": False,
            "is_product_viable": False,
            "supply_revision_count": 0,
            "media_revision_count": 0,
            "affiliates_revision_count": 0,
            "generated_scripts": [],
            "rendered_video_paths": [],
            "prospected_creators": [],
            "creators_approved_for_sample": [],
            "is_human_approved": False,
            "errors": [],
            **input_state,
        }

        output = self.graph.invoke(full_input, config=cfg)

        if "__interrupt__" in output and output["__interrupt__"]:
            output["current_step"] = "WAITING_TELEGRAM_APPROVAL"
            interrupt_val = output["__interrupt__"][0].value
            if isinstance(interrupt_val, dict) and "pending_approval_id" in interrupt_val:
                output["pending_approval_id"] = interrupt_val["pending_approval_id"]

        return output

    def resume(
        self,
        current_state_or_config: Union[Dict[str, Any], str],
        human_decision: Union[Dict[str, Any], str],
        config: Optional[Dict[str, Any]] = None,
    ) -> Dict[str, Any]:
        """
        Retoma a execução do grafo a partir do ponto de interrupção (interrupt).
        human_decision pode ser string ("APPROVED" / "REJECTED") ou dict ({"human_decision": "APPROVED"}).
        """
        if isinstance(current_state_or_config, dict):
            session_id = current_state_or_config.get("session_id", "default_thread")
            thread_id = self._current_threads.get(session_id, session_id)
            cfg = config or {"configurable": {"thread_id": thread_id}}
        else:
            cfg = config or {"configurable": {"thread_id": current_state_or_config}}

        decision_payload = human_decision if isinstance(human_decision, dict) else {"human_decision": human_decision}
        
        output = self.graph.invoke(Command(resume=decision_payload), config=cfg)
        return output

    def get_state(self, config: Dict[str, Any]) -> Any:
        """Obtém o snapshot atual do estado do grafo."""
        return self.graph.get_state(config)


def create_social_commerce_graph(
    is_test_mode: bool = True,
    checkpointer: Optional[Any] = None,
) -> SocialCommerceOrchestrator:
    """Factory helper que instancia e retorna o Orquestrador Master configurado."""
    return SocialCommerceOrchestrator(checkpointer=checkpointer, is_test_mode=is_test_mode)


__all__ = [
    "AgentState",
    "SocialCommerceOrchestrator",
    "create_social_commerce_graph",
    "build_social_commerce_graph",
    "node_squad1_supply",
    "node_supply_critic",
    "node_squad2_media",
    "node_media_critic",
    "node_squad3_affiliates",
    "node_affiliates_critic",
    "node_human_approval_interrupt",
    "node_dispatch_and_finalize",
]
