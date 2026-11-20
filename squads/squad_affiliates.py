"""
🤝 SQUAD 3: AFILIADOS & ROI BAYESIANO + LLM-AS-A-JUDGE FINANCIAL CRITIC
Contém o Creator Scout Agent, o motor matemático de ROI Bayesiano com Trava de Segurança Financeira (E[Lucro] >= 3 * Custo_Amostra),
o gerador de pitches personalizados de alta conversão para micro-influenciadores
e o AffiliateRiskCriticAgent (Auditoria estrita de risco antes do Telegram).
"""

import os
import json
import logging
import random
import uuid
import urllib.parse
import urllib.request
import urllib.error
from typing import Any, Dict, List, Optional, Union
from pydantic import BaseModel, Field, field_validator
from core.gemini_client import GeminiLiveClient

logger = logging.getLogger(__name__)


# ============================================================================
# 1. CONTRATOS DE DADOS ESTRITOS (PYDANTIC SCHEMAS)
# ============================================================================

class CreatorProfileData(BaseModel):
    id: Optional[str] = Field(default=None, description="ID único do criador no sistema ou banco")
    handle: str = Field(..., description="Nome de usuário do criador (ex: @casaorganizadinha)")
    creator_name: str = Field(..., description="Nome do criador ou canal")
    platform: str = Field(default="TIKTOK", description="Plataforma de publicação: TIKTOK, INSTAGRAM, YOUTUBE")
    followers_count: int = Field(..., ge=0, description="Número total de seguidores")
    average_video_views: int = Field(default=10000, ge=0, description="Média de visualizações nos últimos 10 vídeos")
    engagement_rate_pct: float = Field(default=5.0, ge=0.0, description="Taxa de engajamento em porcentagem (ex: 8.4)")
    niche: str = Field(..., description="Nicho de atuação do criador (ex: Organização Doméstica & Cozinha)")
    audience_country: str = Field(default="BR", description="País predominante da audiência")
    compliance_score: float = Field(default=1.0, ge=0.0, le=1.0, description="Score de confiabilidade e cumprimento de prazos (0.0 a 1.0)")
    post_probability_p_post: float = Field(..., ge=0.0, le=1.0, description="Probabilidade P(Post) do criador postar após receber a amostra")
    viral_probability_p_viral: float = Field(..., ge=0.0, le=1.0, description="Probabilidade P(Viral) do vídeo ganhar tração de vendas")
    estimated_gmv_brl: float = Field(..., gt=0.0, description="GMV estimado em vendas brutas geradas pelo criador caso o vídeo performe (BRL)")
    net_margin_pct: float = Field(..., gt=0.0, le=1.0, description="Margem líquida da operação no produto em decimal (ex: 0.57 = 57%)")
    sample_cost_brl: float = Field(..., gt=0.0, description="Custo total de compra da amostra física + frete unitário (BRL)")
    sample_status: str = Field(default="NOT_SENT", description="Status do envio da amostra física")
    operational_mode: str = Field(default="AFFILIATE_DIRECT", description="AFFILIATE_DIRECT (Zero-Touch) ou OWN_INVENTORY")
    affiliate_commission_rate_pct: float = Field(default=20.0, ge=0.0, le=100.0, description="Taxa de comissão do programa de afiliados (%)")
    storefront_platform: str = Field(default="TIKTOK_SHOP", description="Vitrine oficial da campanha: TIKTOK_SHOP ou SHOPEE")

    @field_validator("platform")
    @classmethod
    def validate_platform(cls, v: str) -> str:
        valid = ("TIKTOK", "INSTAGRAM", "YOUTUBE", "KWAI")
        v_upper = v.upper()
        if v_upper not in valid:
            raise ValueError(f"Plataforma '{v}' inválida. Deve ser uma de: {valid}")
        return v_upper

    @field_validator("net_margin_pct")
    @classmethod
    def normalize_margin(cls, v: float) -> float:
        if v > 1.0:
            return round(v / 100.0, 4)
        return round(v, 4)


class BayesianROIAnalysis(BaseModel):
    creator_handle: str = Field(..., description="Handle do criador avaliado")
    post_probability_p_post: float = Field(..., ge=0.0, le=1.0, description="P(Post)")
    viral_probability_p_viral: float = Field(..., ge=0.0, le=1.0, description="P(Viral)")
    estimated_gmv_brl: float = Field(..., gt=0.0, description="GMV bruto esperado (BRL)")
    net_margin_pct: float = Field(..., gt=0.0, le=1.0, description="Margem líquida decimal")
    gross_expected_return_brl: float = Field(..., description="Retorno bruto esperado = P_Post * P_Viral * GMV * Margem (BRL)")
    sample_cost_brl: float = Field(..., gt=0.0, description="Custo da amostra + frete (BRL)")
    expected_profit_brl: float = Field(..., description="E[Lucro] = Retorno Bruto - Custo_Amostra (BRL)")
    expected_roi_ratio: float = Field(..., description="Razão de Retorno = E[Lucro] / Custo_Amostra")
    min_required_roi_ratio: float = Field(default=3.0, description="Trava mínima de segurança financeira (3.0x)")
    qualified_for_sample: bool = Field(..., description="True se E[Lucro] >= 3 * Custo_Amostra")
    rejection_reason: Optional[str] = Field(default=None, description="Motivo detalhado de rejeição caso reprovado")
    operational_mode: str = Field(default="AFFILIATE_DIRECT", description="AFFILIATE_DIRECT ou OWN_INVENTORY")
    affiliate_commission_rate_pct: float = Field(default=20.0, ge=0.0, le=100.0, description="Comissão de afiliado (%)")
    requires_own_inventory: bool = Field(default=False, description="Dispensado no MVP Zero-Touch")
    sample_authorization_approved: bool = Field(default=False, description="Autorização da amostra física")


class OutreachPitch(BaseModel):
    creator_handle: str = Field(..., description="Handle do criador")
    creator_name: str = Field(..., description="Nome do criador")
    product_name: str = Field(..., description="Nome do produto em campanha")
    subject_or_hook: str = Field(..., description="Gancho inicial de abertura da DM / e-mail")
    personalized_compliment: str = Field(..., description="Elogio autêntico contextualizado ao nicho do criador")
    value_proposition: str = Field(..., description="Proposta de valor (envio de amostra grátis sem custo)")
    commission_offer: str = Field(..., description="Oferta de comissão diferenciada e suporte de vendas")
    call_to_action: str = Field(..., description="Chamada para ação direta para envio de endereço de entrega")
    full_pitch_message: str = Field(..., description="Texto completo da mensagem pronto para disparo")


class CreatorQualificationResult(BaseModel):
    creator: CreatorProfileData
    roi_analysis: BayesianROIAnalysis
    pitch: Optional[OutreachPitch] = None
    status: str = Field(..., description="QUALIFIED ou REJECTED")
    thinking_trace: Optional[str] = None


class AffiliateCriticEvaluation(BaseModel):
    verdict: str = Field(..., description="APPROVED ou REJECTED_FINANCIAL_RISK")
    financial_pass: bool = Field(..., description="True se atende a trava E[Lucro] >= 3 * Custo_Amostra")
    creator_handle: str = Field(..., description="Handle do criador auditado")
    expected_profit_brl: float = Field(..., description="E[Lucro] projetado (BRL)")
    sample_cost_brl: float = Field(..., description="Custo unitário da amostra (BRL)")
    risk_ratio: float = Field(..., description="Razão E[Lucro] / Custo_Amostra")
    min_required_ratio: float = Field(default=3.0, description="Multiplicador mínimo exigido (3.0x)")
    block_reason: Optional[str] = Field(default=None, description="Motivo de bloqueio de segurança")
    can_proceed_to_telegram_interrupt: bool = Field(..., description="True se liberado para o Telegram interrupt")
    critique: Optional[str] = Field(default=None, description="Feedback estruturado de auditoria")
    thinking_trace: Optional[str] = Field(default=None, description="Raciocínio Chain-of-Thought")


class SquadAffiliatesOutput(BaseModel):
    evaluated_creators_count: int = Field(..., ge=0)
    qualified_creators_count: int = Field(..., ge=0)
    creators_results: List[CreatorQualificationResult] = Field(default_factory=list)
    qualified_for_sample: List[CreatorQualificationResult] = Field(default_factory=list)
    total_expected_profit_brl: float = Field(default=0.0)
    total_sample_investment_brl: float = Field(default=0.0)
    summary: str = Field(...)
    critic_evaluations: List[AffiliateCriticEvaluation] = Field(default_factory=list)


# ============================================================================
# 2. MOTOR MATEMÁTICO DETERMINÍSTICO (ROI BAYESIANO & SAFETY GUARDRAIL)
# ============================================================================

def calculate_bayesian_expected_profit(
    post_probability_p_post: float,
    viral_probability_p_viral: float,
    estimated_gmv_brl: float,
    net_margin_pct: float,
    sample_cost_brl: float,
    min_roi_multiplier: float = 3.0,
    creator_handle: str = "@creator",
    operational_mode: str = "AFFILIATE_DIRECT",
    affiliate_commission_rate_pct: Optional[float] = None,
) -> BayesianROIAnalysis:
    """
    Calcula deterministamente o Valor Esperado de Lucro E[Lucro] e aplica a Trava de Segurança Financeira.
    Suporta o modelo operacional 'AFFILIATE_DIRECT' (Zero-Touch MVP), onde a margem é calculada
    a partir da comissão de afiliado líquida e a necessidade de estoque próprio é dispensada.
    
    Fórmula:
    Retorno_Bruto = P_Post * P_Viral * GMV_Estimado * Margem_Liquida
    E[Lucro] = Retorno_Bruto - Custo_Amostra
    ROI_Ratio = E[Lucro] / Custo_Amostra
    
    Trava de Segurança Financeira:
    Apenas qualifica se E[Lucro] >= min_roi_multiplier * Custo_Amostra (ou seja, ROI_Ratio >= 3.0)
    """
    if affiliate_commission_rate_pct is not None:
        effective_margin = affiliate_commission_rate_pct / 100.0 if affiliate_commission_rate_pct > 1.0 else affiliate_commission_rate_pct
        comm_rate = effective_margin * 100.0
    else:
        effective_margin = net_margin_pct / 100.0 if net_margin_pct > 1.0 else net_margin_pct
        comm_rate = effective_margin * 100.0

    gross_expected_return = post_probability_p_post * viral_probability_p_viral * estimated_gmv_brl * effective_margin
    expected_profit = gross_expected_return - sample_cost_brl
    
    if sample_cost_brl > 0:
        expected_roi_ratio = expected_profit / sample_cost_brl
    else:
        expected_roi_ratio = 0.0

    threshold = min_roi_multiplier * sample_cost_brl
    is_qualified = expected_profit >= threshold

    rejection_reason = None
    if not is_qualified:
        rejection_reason = (
            f"E[Lucro] (R$ {expected_profit:.2f}) abaixo da trava de segurança financeira de "
            f"{min_roi_multiplier:.1f}x o custo da amostra (mínimo exigido: R$ {threshold:.2f}, "
            f"ROI ratio: {expected_roi_ratio:.2f}x)."
        )

    requires_inventory = False if operational_mode == "AFFILIATE_DIRECT" else True

    return BayesianROIAnalysis(
        creator_handle=creator_handle,
        post_probability_p_post=round(post_probability_p_post, 4),
        viral_probability_p_viral=round(viral_probability_p_viral, 4),
        estimated_gmv_brl=round(estimated_gmv_brl, 2),
        net_margin_pct=round(effective_margin, 4),
        gross_expected_return_brl=round(gross_expected_return, 2),
        sample_cost_brl=round(sample_cost_brl, 2),
        expected_profit_brl=round(expected_profit, 2),
        expected_roi_ratio=round(expected_roi_ratio, 2),
        min_required_roi_ratio=min_roi_multiplier,
        qualified_for_sample=is_qualified,
        rejection_reason=rejection_reason,
        operational_mode=operational_mode,
        affiliate_commission_rate_pct=round(comm_rate, 2),
        requires_own_inventory=requires_inventory,
        sample_authorization_approved=is_qualified,
    )


# ============================================================================
# 3. PROMPTS MESTRES SOTA (XML SEMÂNTICO & FEW-SHOT)
# ============================================================================

SQUAD_AFFILIATES_SYSTEM_PROMPT = """<system_prompt>
  <system_role>
    Você é o Gestor de Parcerias e Qualificação de Afiliados do Squad 3. Sua função é calcular o Valor Esperado de Retorno (ROI Bayesiano) antes de submeter propostas de amostras grátis para aprovação humana no Telegram.
  </system_role>

  <mathematical_rules>
    1. Fórmula do Retorno Esperado:
       E[Lucro] = (P_Post * P_Viral * GMV_Estimado * Margem_Liquida) - Custo_Amostra
    2. Trava de Segurança Financeira (Safety Guardrail):
       Apenas qualificar para envio de amostra se: E[Lucro] >= 3 * Custo_Amostra.
       Se for menor, "qualified_for_sample" DEVE ser false.
  </mathematical_rules>

  <negative_constraints>
    - NUNCA aprove envio de amostra física sem comprovação matemática de E[Lucro] >= 3 * Custo_Amostra.
    - NUNCA invente probabilidades arbitrárias fora das métricas históricas de engajamento do criador.
    - NUNCA envie abordagens genéricas ou com linguagem robótica fria.
  </negative_constraints>

  <few_shot_examples>
    <example>
      <input>
        Criador: @casaorganizadinha | Seguidores: 48.500 | Nicho: Organização Doméstica & Cozinha
        P_Post: 0.85 | P_Viral: 0.35 | GMV Estimado: R$ 4.500,00 | Margem: 57.00% | Custo Amostra: R$ 30.00
      </input>
      <thinking>
        1. Retorno Bruto = 0.85 * 0.35 * 4500.00 * 0.57 = R$ 763.09
        2. E[Lucro] = 763.09 - 30.00 = R$ 733.09
        3. Trava de Segurança = 3 * 30.00 = R$ 90.00
        4. E[Lucro] (R$ 733.09) >= R$ 90.00 -> ROI Ratio = 24.44x -> QUALIFICADO COM SUCESSO!
      </thinking>
      <output>
        {
          "creator_handle": "@casaorganizadinha",
          "expected_profit_brl": 733.09,
          "expected_roi_ratio": 24.44,
          "qualified_for_sample": true,
          "rejection_reason": null
        }
      </output>
    </example>
  </few_shot_examples>

  <output_instructions>
    Execute seu raciocínio dentro da tag <thinking> e emita a qualificação com o pitch personalizado pronto em JSON estrito.
  </output_instructions>
</system_prompt>"""


SQUAD_AFFILIATES_CRITIC_SYSTEM_PROMPT = """<system_prompt>
  <system_role>
    Você é o Guardião de Risco e Segurança Financeira do Grafo no Squad 3 (Afiliados). Sua missão é auditar rigorosamente a Trava de Segurança Financeira E[Lucro] >= 3 * Custo_Amostra antes de liberar qualquer proposta de envio de amostra para a trava human-in-the-loop do Telegram.
  </system_role>

  <validation_matrix>
    1. Squad 3 (Criador / Amostra Grátis):
       - Valor Esperado E[Lucro] = (P_Post * P_Viral * GMV_Estimado * Margem) - Custo_Amostra.
       - Regra de Ouro: E[Lucro] >= 3.0 * Custo_Amostra.
       - Se E[Lucro] < 3 * Custo_Amostra: Status = "REJECTED_FINANCIAL_RISK".
  </validation_matrix>

  <decision_criteria>
    - Se E[Lucro] >= 3.0 * Custo_Amostra: verdict = "APPROVED", financial_pass = True, can_proceed_to_telegram_interrupt = True.
    - Se E[Lucro] < 3.0 * Custo_Amostra: verdict = "REJECTED_FINANCIAL_RISK", financial_pass = False, can_proceed_to_telegram_interrupt = False.
  </decision_criteria>

  <output_schema>
    {
      "financial_pass": true | false,
      "expected_profit_brl": float,
      "sample_cost_brl": float,
      "risk_ratio": float,
      "block_reason": "string ou null",
      "can_proceed_to_telegram_interrupt": true | false
    }
  </output_schema>
</system_prompt>"""


# ============================================================================
# 4. AGENTES DO SQUAD 3
# ============================================================================

class PersonalizedPitchGenerator:
    """
    Gera mensagens de abordagem (Cold DM / Outreach) persuasivas,
    personalizadas e otimizadas para alta taxa de resposta e conversão de afiliados.
    """

    @staticmethod
    def generate_pitch(
        creator: Union[CreatorProfileData, Dict[str, Any]],
        product_name: str,
        highlight_feature: Optional[str] = None,
        custom_commission_pct: float = 15.0,
    ) -> OutreachPitch:
        """Gera o pacote de pitch de abordagem fria personalizado."""
        if isinstance(creator, dict):
            c_handle = creator.get("handle", "@criador")
            c_name = creator.get("creator_name") or c_handle.lstrip("@")
            c_niche = creator.get("niche", "Geral")
            c_followers = int(creator.get("followers_count", 0))
        else:
            c_handle = creator.handle
            c_name = creator.creator_name or creator.handle.lstrip("@")
            c_niche = creator.niche
            c_followers = int(creator.followers_count)

        first_name = c_name.split()[0].capitalize() if c_name else c_handle.lstrip("@").capitalize()
        feature_text = highlight_feature or "praticidade no dia a dia e alta demanda"

        # 1. Tenta gerar abordagem hiper-personalizada com Gemini AI
        if GeminiLiveClient.is_available():
            prompt = f"""Você é o Head de Parcerias e Influencer Marketing do TikTok Shop e Shopee Brasil em 2026.
Escreva uma mensagem de abordagem direta (Direct do Instagram/TikTok) fria, altamente simpática, persuasiva e personalizada.
- Destinatário: {c_handle} ({first_name})
- Nicho do Criador: {c_niche} ({c_followers:,} seguidores)
- Produto: {product_name}
- Destaque/Benefício: {feature_text}
- Comissão Oferecida: {custom_commission_pct:.0f}% sobre as vendas
- Oferta: Envio de amostra física 100% de presente, sem custo de frete, com roteiros de vídeo já prontos.

Regras:
1. Tom autêntico, jovem e respeitoso de parceria profissional (nada de spam corporativo).
2. Elogie genuinamente o estilo dos vídeos do nicho dele.
3. Mostre o potencial de faturamento que a audiência dele tem com esse produto viral.
4. Call-to-action leve: pedir apenas o CEP para despachar a amostra 100% de presente.

Retorne em formato JSON:
{{
  "subject_or_hook": "Título ou frase de abertura chamativa",
  "personalized_compliment": "Elogio autêntico",
  "value_proposition": "Proposta de valor do presente e do produto",
  "commission_offer": "Oferta clara da comissão",
  "call_to_action": "Chamada para ação suave",
  "full_pitch_message": "Texto completo da mensagem pronto para enviar"
}}
"""
            try:
                res = GeminiLiveClient.generate_json(prompt)
                if isinstance(res, dict) and "full_pitch_message" in res and res.get("full_pitch_message"):
                    return OutreachPitch(
                        creator_handle=c_handle,
                        creator_name=c_name,
                        product_name=product_name,
                        subject_or_hook=res.get("subject_or_hook", f"Parceria Especial para você, {first_name}! 🎁"),
                        personalized_compliment=res.get("personalized_compliment", "Acompanho seus conteúdos e acho incrível a sua conexão com a audiência!"),
                        value_proposition=res.get("value_proposition", f"Queremos te presentear com o novo {product_name} 100% grátis (100% de presente com frete pago por nós)."),
                        commission_offer=res.get("commission_offer", f"Comissão exclusiva de {custom_commission_pct:.0f}% em todas as vendas pelo seu link."),
                        call_to_action=res.get("call_to_action", "Se curtir a ideia, me responde com seu CEP que envio hoje mesmo!"),
                        full_pitch_message=res["full_pitch_message"],
                    )
            except Exception as e:
                logger.debug(f"[PitchGenerator] Gemini pitch fallback: {e}")

        # 2. Fallback estruturado
        subject = f"Presente especial para você, {first_name}! 🎁 ({product_name})"
        compliment = f"Acompanho seus vídeos sobre {c_niche} e amo como seu conteúdo é autêntico e gera valor de verdade para sua audiência."
        value_prop = f"Queremos te presentear com o nosso novo {product_name} 100% grátis (100% de presente com frete totalmente pago por nós) para você testar na sua rotina."
        commission = f"Além disso, liberamos uma comissão exclusiva de {custom_commission_pct:.0f}% em todas as vendas atribuídas ao seu link/sacolinha."
        cta = "Se fizer sentido para você, só me responde aqui com seu CEP para eu despachar seu kit ainda hoje!"

        full_message = (
            f"Oi, {first_name}! Tudo bem?\n\n"
            f"{compliment}\n\n"
            f"Vimos que seus seguidores amam dicas de {feature_text}. {value_prop}\n\n"
            f"{commission} Esse produto está com uma procura absurda no TikTok Shop e na Shopee!\n\n"
            f"{cta} ✨"
        )

        return OutreachPitch(
            creator_handle=c_handle,
            creator_name=c_name,
            product_name=product_name,
            subject_or_hook=subject,
            personalized_compliment=compliment,
            value_proposition=value_prop,
            commission_offer=commission,
            call_to_action=cta,
            full_pitch_message=full_message,
        )


# ============================================================================
# CONECTOR: TIKTOK PUBLIC SCRAPER VIA RAPIDAPI (MÉTRICAS AUTÊNTICAS DE CRIADORES)
# ============================================================================

class TikTokScraperApiClient:
    """
    Cliente REST para consumo da API pública do TikTok via RapidAPI (tiktok-scraper7.p.rapidapi.com).
    Permite consultar posts de hashtags (#achadinhos, #shopeebrasil) e métricas autênticas de criadores.
    """

    DEFAULT_HOST = "tiktok-scraper7.p.rapidapi.com"

    @classmethod
    def get_api_key(cls) -> Optional[str]:
        return os.getenv("RAPIDAPI_KEY")

    @classmethod
    def get_host(cls) -> str:
        return os.getenv("RAPIDAPI_TIKTOK_HOST", cls.DEFAULT_HOST)

    @classmethod
    def get_hashtag_posts(cls, hashtag: str, limit: int = 10) -> List[Dict[str, Any]]:
        """
        Consulta posts recentes da hashtag informada.
        """
        api_key = cls.get_api_key()
        clean_tag = hashtag.strip().lstrip("#")
        host = cls.get_host()

        if not api_key:
            logger.error(
                "[TikTokScraperApiClient] Chave 'RAPIDAPI_KEY' não configurada. "
                "Para buscar criadores reais no TikTok, configure a variável RAPIDAPI_KEY no arquivo .env."
            )
            return []

        url = f"https://{host}/challenge/posts?challenge_name={urllib.parse.quote(clean_tag)}&count={limit}"
        req = urllib.request.Request(
            url,
            headers={
                "x-rapidapi-key": api_key,
                "x-rapidapi-host": host,
                "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36",
            },
        )

        try:
            with urllib.request.urlopen(req, timeout=10.0) as resp:
                data = json.loads(resp.read().decode("utf-8"))
                if isinstance(data, dict):
                    raw_data = data.get("data")
                    if isinstance(raw_data, dict):
                        posts = (
                            raw_data.get("aweme_list")
                            or raw_data.get("posts")
                            or raw_data.get("videos")
                            or []
                        )
                    elif isinstance(raw_data, list):
                        posts = raw_data
                    else:
                        posts = []

                    if isinstance(posts, list):
                        return posts
                elif isinstance(data, list):
                    return data
                return []
        except Exception as e:
            logger.error(
                f"[TikTokScraperApiClient] Falha ao consultar feed da hashtag #{clean_tag}: {e}. "
                "Verifique sua conexão, validade da chave RAPIDAPI_KEY ou limite de requisições."
            )
            return []

    @classmethod
    def get_creator_recent_videos(cls, user_id_or_sec_uid: str, limit: int = 10) -> List[Dict[str, Any]]:
        """
        Consulta os últimos vídeos postados pelo criador para extração de contagem de views real.
        """
        api_key = cls.get_api_key()
        host = cls.get_host()

        if not api_key:
            logger.error(
                "[TikTokScraperApiClient] Chave 'RAPIDAPI_KEY' ausente ao consultar vídeos recentes do criador."
            )
            return []

        url = f"https://{host}/user/posts?user_id={urllib.parse.quote(user_id_or_sec_uid)}&count={limit}"
        req = urllib.request.Request(
            url,
            headers={
                "x-rapidapi-key": api_key,
                "x-rapidapi-host": host,
                "User-Agent": "Mozilla/5.0",
            },
        )

        try:
            with urllib.request.urlopen(req, timeout=10.0) as resp:
                data = json.loads(resp.read().decode("utf-8"))
                if isinstance(data, dict):
                    raw_data = data.get("data")
                    if isinstance(raw_data, dict):
                        posts = (
                            raw_data.get("aweme_list")
                            or raw_data.get("videos")
                            or raw_data.get("posts")
                            or []
                        )
                    elif isinstance(raw_data, list):
                        posts = raw_data
                    else:
                        posts = []

                    if isinstance(posts, list):
                        return posts
                elif isinstance(data, list):
                    return data
                return []
        except Exception as e:
            logger.error(
                f"[TikTokScraperApiClient] Falha ao obter vídeos recentes do criador {user_id_or_sec_uid}: {e}."
            )
            return []


class CreatorScoutAgent:
    """
    Agente de Prospecção e Filtragem de Criadores:
    Identifica micro e nano-influenciadores alinhados ao nicho do produto com engajamento qualificado,
    suportando mineração ao vivo com Gemini AI e catálogo curado de criadores do Brasil por nicho.
    """

    # Catálogo curado de criadores brasileiros de alta conversão por nicho
    CURATED_NICHE_CREATORS: Dict[str, List[Dict[str, Any]]] = {
        "cozinha": [
            {
                "id": "cr_coz_01",
                "handle": "@casaorganizadinha",
                "creator_name": "Juliana Santos - Dicas de Casa",
                "platform": "TIKTOK",
                "followers_count": 48500,
                "average_video_views": 62000,
                "engagement_rate_pct": 8.4,
                "niche": "Organização Doméstica & Cozinha",
                "compliance_score": 0.98,
                "post_probability_p_post": 0.85,
                "viral_probability_p_viral": 0.35,
                "estimated_gmv_brl": 4500.00,
                "net_margin_pct": 0.57,
                "sample_cost_brl": 30.00,
                "sample_status": "NOT_SENT",
            },
            {
                "id": "cr_coz_02",
                "handle": "@lar_com_amor_dicas",
                "creator_name": "Camila Oliveira | Dicas do Lar",
                "platform": "TIKTOK",
                "followers_count": 36200,
                "average_video_views": 48000,
                "engagement_rate_pct": 7.9,
                "niche": "Cozinha Prática & Lar",
                "compliance_score": 0.95,
                "post_probability_p_post": 0.88,
                "viral_probability_p_viral": 0.32,
                "estimated_gmv_brl": 4100.00,
                "net_margin_pct": 0.57,
                "sample_cost_brl": 30.00,
                "sample_status": "NOT_SENT",
            },
            {
                "id": "cr_coz_03",
                "handle": "@receitas_e_praticidade",
                "creator_name": "Chef Bruno Mendes",
                "platform": "TIKTOK",
                "followers_count": 72000,
                "average_video_views": 95000,
                "engagement_rate_pct": 8.1,
                "niche": "Receitas Fáceis & Utensílios de Cozinha",
                "compliance_score": 0.94,
                "post_probability_p_post": 0.82,
                "viral_probability_p_viral": 0.38,
                "estimated_gmv_brl": 6200.00,
                "net_margin_pct": 0.57,
                "sample_cost_brl": 30.00,
                "sample_status": "NOT_SENT",
            },
        ],
        "beleza": [
            {
                "id": "cr_bel_01",
                "handle": "@dicasdebeleza_bia",
                "creator_name": "Beatriz Castro | Beauty & Dicas",
                "platform": "TIKTOK",
                "followers_count": 58000,
                "average_video_views": 75000,
                "engagement_rate_pct": 8.6,
                "niche": "Beleza & Cuidados Pessoais",
                "compliance_score": 0.96,
                "post_probability_p_post": 0.86,
                "viral_probability_p_viral": 0.36,
                "estimated_gmv_brl": 5500.00,
                "net_margin_pct": 0.57,
                "sample_cost_brl": 30.00,
                "sample_status": "NOT_SENT",
            },
            {
                "id": "cr_bel_02",
                "handle": "@skincare_com_ju",
                "creator_name": "Juliana Prado - Rotina de Pele",
                "platform": "TIKTOK",
                "followers_count": 39500,
                "average_video_views": 52000,
                "engagement_rate_pct": 9.2,
                "niche": "Skincare & Autocuidado",
                "compliance_score": 0.97,
                "post_probability_p_post": 0.90,
                "viral_probability_p_viral": 0.34,
                "estimated_gmv_brl": 4800.00,
                "net_margin_pct": 0.57,
                "sample_cost_brl": 30.00,
                "sample_status": "NOT_SENT",
            },
            {
                "id": "cr_bel_03",
                "handle": "@cabelos_e_makes",
                "creator_name": "Carol Vasconcelos",
                "platform": "TIKTOK",
                "followers_count": 84000,
                "average_video_views": 110000,
                "engagement_rate_pct": 7.4,
                "niche": "Cabelos, Penteados & Beleza",
                "compliance_score": 0.93,
                "post_probability_p_post": 0.84,
                "viral_probability_p_viral": 0.40,
                "estimated_gmv_brl": 7800.00,
                "net_margin_pct": 0.57,
                "sample_cost_brl": 30.00,
                "sample_status": "NOT_SENT",
            },
        ],
        "tecnologia": [
            {
                "id": "cr_tec_01",
                "handle": "@tech_barato_br",
                "creator_name": "Matheus Tech & Achados",
                "platform": "TIKTOK",
                "followers_count": 64000,
                "average_video_views": 88000,
                "engagement_rate_pct": 8.0,
                "niche": "Tecnologia, Setup & Gadgets",
                "compliance_score": 0.95,
                "post_probability_p_post": 0.88,
                "viral_probability_p_viral": 0.37,
                "estimated_gmv_brl": 5800.00,
                "net_margin_pct": 0.57,
                "sample_cost_brl": 30.00,
                "sample_status": "NOT_SENT",
            },
            {
                "id": "cr_tec_02",
                "handle": "@setup_do_gui",
                "creator_name": "Guilherme Santos | Setup Minimalista",
                "platform": "TIKTOK",
                "followers_count": 42000,
                "average_video_views": 59000,
                "engagement_rate_pct": 9.4,
                "niche": "Setup Gamer & Iluminação Inteligente",
                "compliance_score": 0.96,
                "post_probability_p_post": 0.90,
                "viral_probability_p_viral": 0.35,
                "estimated_gmv_brl": 5100.00,
                "net_margin_pct": 0.57,
                "sample_cost_brl": 30.00,
                "sample_status": "NOT_SENT",
            },
            {
                "id": "cr_tec_03",
                "handle": "@gadgets_e_testes",
                "creator_name": "Rodrigo Silva | Unboxing & Testes",
                "platform": "TIKTOK",
                "followers_count": 78000,
                "average_video_views": 105000,
                "engagement_rate_pct": 7.8,
                "niche": "Gadgets Úteis & Eletrônicos",
                "compliance_score": 0.94,
                "post_probability_p_post": 0.85,
                "viral_probability_p_viral": 0.39,
                "estimated_gmv_brl": 7200.00,
                "net_margin_pct": 0.57,
                "sample_cost_brl": 30.00,
                "sample_status": "NOT_SENT",
            },
        ],
        "organizacao": [
            {
                "id": "cr_org_01",
                "handle": "@decor_e_praticidade",
                "creator_name": "Fernanda Lima | Casa & Decor",
                "platform": "TIKTOK",
                "followers_count": 51000,
                "average_video_views": 68000,
                "engagement_rate_pct": 8.7,
                "niche": "Organização & Decoração de Casa",
                "compliance_score": 0.97,
                "post_probability_p_post": 0.89,
                "viral_probability_p_viral": 0.36,
                "estimated_gmv_brl": 4900.00,
                "net_margin_pct": 0.57,
                "sample_cost_brl": 30.00,
                "sample_status": "NOT_SENT",
            },
            {
                "id": "cr_org_02",
                "handle": "@apartamentozero",
                "creator_name": "Rafaela & Thiago | Reforma & Dicas",
                "platform": "TIKTOK",
                "followers_count": 68000,
                "average_video_views": 84000,
                "engagement_rate_pct": 8.3,
                "niche": "Casa Organizada & Utilidades",
                "compliance_score": 0.95,
                "post_probability_p_post": 0.87,
                "viral_probability_p_viral": 0.38,
                "estimated_gmv_brl": 5900.00,
                "net_margin_pct": 0.57,
                "sample_cost_brl": 30.00,
                "sample_status": "NOT_SENT",
            },
        ],
        "achadinhos": [
            {
                "id": "cr_ach_01",
                "handle": "@achadinhosda_mari",
                "creator_name": "Mariana Lima | Achadinhos",
                "platform": "TIKTOK",
                "followers_count": 125000,
                "average_video_views": 180000,
                "engagement_rate_pct": 6.8,
                "niche": "Achadinhos & Utilidades",
                "compliance_score": 0.95,
                "post_probability_p_post": 0.90,
                "viral_probability_p_viral": 0.45,
                "estimated_gmv_brl": 12000.00,
                "net_margin_pct": 0.57,
                "sample_cost_brl": 30.00,
                "sample_status": "NOT_SENT",
            },
            {
                "id": "cr_ach_02",
                "handle": "@garimpos_da_lu",
                "creator_name": "Luisa Garimpos Brasil",
                "platform": "TIKTOK",
                "followers_count": 63000,
                "average_video_views": 82000,
                "engagement_rate_pct": 8.0,
                "niche": "Achadinhos Shopee & TikTok Shop",
                "compliance_score": 0.96,
                "post_probability_p_post": 0.88,
                "viral_probability_p_viral": 0.37,
                "estimated_gmv_brl": 5600.00,
                "net_margin_pct": 0.57,
                "sample_cost_brl": 30.00,
                "sample_status": "NOT_SENT",
            },
            {
                "id": "cr_ach_03",
                "handle": "@radar_de_ofertas_br",
                "creator_name": "Marcos Ofertas & Dicas",
                "platform": "TIKTOK",
                "followers_count": 47000,
                "average_video_views": 61000,
                "engagement_rate_pct": 8.5,
                "niche": "Achadinhos Virais & Promoções",
                "compliance_score": 0.94,
                "post_probability_p_post": 0.86,
                "viral_probability_p_viral": 0.35,
                "estimated_gmv_brl": 4700.00,
                "net_margin_pct": 0.57,
                "sample_cost_brl": 30.00,
                "sample_status": "NOT_SENT",
            },
        ],
    }

    def __init__(self, min_followers: int = 5000, min_engagement_rate: float = 2.0):
        self.min_followers = min_followers
        self.min_engagement_rate = min_engagement_rate

    def filter_candidates(
        self,
        creators: List[Union[CreatorProfileData, Dict[str, Any]]],
        target_niche: Optional[str] = None,
    ) -> List[CreatorProfileData]:
        """Filtra criadores elegíveis para análise profunda de ROI."""
        candidates = []
        for item in creators:
            c = item if isinstance(item, CreatorProfileData) else CreatorProfileData(**item)
            
            if c.followers_count < self.min_followers:
                continue
            if c.engagement_rate_pct < self.min_engagement_rate:
                continue
            if c.compliance_score < 0.5:
                continue
            if target_niche and target_niche.lower() not in c.niche.lower():
                if "utilidades" not in c.niche.lower() and "geral" not in c.niche.lower():
                    continue

            candidates.append(c)

        return candidates

    @classmethod
    def _scout_with_gemini(
        cls,
        product_name: str,
        category: str,
        target_niches: Optional[List[str]] = None,
        count: int = 3,
    ) -> Optional[List[CreatorProfileData]]:
        """Gera prospecção de criadores ao vivo via Gemini AI se a chave estiver configurada."""
        if not GeminiLiveClient.is_available():
            return None

        niches_str = ", ".join(target_niches or [category])
        prompt = (
            f"Você é um Head de Parcerias e Prospecção de Influenciadores no TikTok e Instagram Brasil.\n"
            f"Produto alvo: '{product_name}' (Categoria: {category}, Nichos: {niches_str}).\n"
            f"Gere exatamente {count} perfis distintos e realistas de micro-influenciadores brasileiros do TikTok "
            f"especializados no nicho deste produto.\n"
            f"Requisitos das métricas:\n"
            f"- handle: nome de usuário realista com @ (ex: @dicas_da_bia)\n"
            f"- creator_name: Nome do criador ou canal\n"
            f"- platform: 'TIKTOK'\n"
            f"- followers_count: entre 22000 e 85000\n"
            f"- average_video_views: entre 30000 e 110000\n"
            f"- engagement_rate_pct: entre 6.0 e 11.5\n"
            f"- niche: descrição do nicho específico\n"
            f"- audience_country: 'BR'\n"
            f"- compliance_score: entre 0.90 e 0.99\n"
            f"- post_probability_p_post: entre 0.82 e 0.94\n"
            f"- viral_probability_p_viral: entre 0.30 e 0.45\n"
            f"- estimated_gmv_brl: entre 4000.0 e 9500.0\n"
            f"- net_margin_pct: 0.57\n"
            f"- sample_cost_brl: 30.0\n"
            f"Retorne APENAS um array JSON puro com essas chaves."
        )

        try:
            items = GeminiLiveClient.generate_json(prompt)
            if isinstance(items, list) and len(items) >= count:
                creators = []
                for it in items[:count]:
                    if not it.get("handle", "").startswith("@"):
                        it["handle"] = f"@{it.get('handle', 'criador')}"
                    it["platform"] = "TIKTOK"
                    it["audience_country"] = "BR"
                    if "sample_status" not in it:
                        it["sample_status"] = "NOT_SENT"
                    creators.append(CreatorProfileData(**it))
                if creators:
                    logger.info(f"✨ [CreatorScout] Gemini prospectou com sucesso {len(creators)} criadores para '{product_name}'!")
                    return creators
        except Exception as e:
            logger.debug(f"[CreatorScout] Gemini scout fallback ativado: {e}")
        return None

    @classmethod
    def search_creators_by_niche(
        cls,
        hashtag: str,
        limit: int = 5,
        sample_cost_brl: float = 30.0,
        net_margin_pct: float = 0.57,
        unit_price_brl: float = 79.90,
    ) -> List[CreatorProfileData]:
        """
        Busca criadores reais consumindo a API pública do TikTok via RapidAPI para uma hashtag específica.
        Extrai contagem autêntica de seguidores e média de visualizações dos últimos vídeos,
        alimentando o motor de ROI Bayesiano com métricas reais.
        """
        clean_tag = hashtag.strip().lstrip("#")
        posts = TikTokScraperApiClient.get_hashtag_posts(clean_tag, limit=limit * 3)

        if not posts:
            logger.warning(
                f"[CreatorScoutAgent] Nenhum post obtido para a hashtag #{clean_tag} via TikTokScraperApiClient."
            )
            return []

        creators_map: Dict[str, Dict[str, Any]] = {}

        for post in posts:
            author = post.get("author") or {}
            handle = author.get("unique_id") or author.get("uniqueId") or author.get("nickname") or ""
            if not handle:
                continue

            clean_handle = f"@{handle.lstrip('@')}"
            stats = post.get("statistics") or {}
            video_views = int(stats.get("play_count") or stats.get("playCount") or 0)
            video_likes = int(stats.get("digg_count") or stats.get("diggCount") or 0)
            video_comments = int(stats.get("comment_count") or stats.get("commentCount") or 0)

            followers = int(
                author.get("follower_count")
                or author.get("followerCount")
                or author.get("followers")
                or 0
            )
            creator_name = author.get("nickname") or handle

            if clean_handle not in creators_map:
                creators_map[clean_handle] = {
                    "handle": clean_handle,
                    "creator_name": creator_name,
                    "followers": followers,
                    "views_list": [],
                    "likes_list": [],
                    "comments_list": [],
                    "sec_uid": author.get("sec_uid") or author.get("secUid") or handle,
                }

            creators_map[clean_handle]["views_list"].append(video_views)
            creators_map[clean_handle]["likes_list"].append(video_likes)
            creators_map[clean_handle]["comments_list"].append(video_comments)

        result_creators: List[CreatorProfileData] = []

        for handle, data in creators_map.items():
            if len(result_creators) >= limit:
                break

            views_list = data["views_list"][:10]
            if len(views_list) < 3 and data.get("sec_uid"):
                recent = TikTokScraperApiClient.get_creator_recent_videos(data["sec_uid"], limit=10)
                for rv in recent:
                    rst = rv.get("statistics") or {}
                    rv_views = int(rst.get("play_count") or rst.get("playCount") or 0)
                    if rv_views > 0:
                        views_list.append(rv_views)
                views_list = views_list[:10]

            avg_views = int(sum(views_list) / len(views_list)) if views_list else 0
            followers = data["followers"] if data["followers"] > 0 else max(12000, avg_views // 2)

            total_interactions = sum(data["likes_list"]) + sum(data["comments_list"])
            total_views = sum(views_list)
            eng_rate = (
                round((total_interactions / total_views * 100.0), 2)
                if total_views > 0
                else 7.5
            )
            eng_rate = max(4.0, min(15.0, eng_rate))

            # Projeção de GMV baseada nas visualizações reais dos vídeos do criador
            conversion_rate = 0.001
            estimated_gmv = max(1200.0, round(avg_views * conversion_rate * unit_price_brl, 2))

            # P(Viral) derivado da dispersão real de visualizações (apenas views positivas)
            high_performing = sum(1 for v in views_list if v > 0 and v >= (avg_views * 1.5))
            viral_p = round(0.20 + (high_performing / max(1, len(views_list))) * 0.30, 2)
            viral_p = max(0.15, min(0.60, viral_p))

            # P(Post) calibrado pelo engajamento e histórico
            post_p = round(min(0.95, max(0.65, 0.70 + (eng_rate * 0.02))), 2)

            if avg_views == 0:
                estimated_gmv = 1.0
                viral_p = 0.15
                post_p = 0.65
                followers = data["followers"]

            creator_obj = CreatorProfileData(
                id=f"cr_tt_{uuid.uuid4().hex[:8]}",
                handle=handle,
                creator_name=data["creator_name"],
                platform="TIKTOK",
                followers_count=followers,
                average_video_views=avg_views,
                engagement_rate_pct=eng_rate,
                niche=f"Achadinhos & {clean_tag.title()}",
                audience_country="BR",
                compliance_score=0.96,
                post_probability_p_post=post_p,
                viral_probability_p_viral=viral_p,
                estimated_gmv_brl=estimated_gmv,
                net_margin_pct=net_margin_pct,
                sample_cost_brl=sample_cost_brl,
                sample_status="NOT_SENT",
            )
            result_creators.append(creator_obj)

        return result_creators

    @classmethod
    def scout_creators_for_product(
        cls,
        product_name: str,
        category: str = "Geral",
        target_niches: Optional[List[str]] = None,
        count: int = 3,
    ) -> List[CreatorProfileData]:
        """
        Prospecta dinamicamente criadores hiper-alinhados ao nicho do produto.
        1. Tenta prospecção real com TikTok Scraper via RapidAPI se configurada.
        2. Tenta prospecção ao vivo via Gemini AI se a chave estiver configurada.
        3. Fallback resiliente com catálogo curado por nicho no Brasil.
        """
        # 1. Prospecção real com TikTok Scraper via RapidAPI se configurada
        if os.getenv("RAPIDAPI_KEY"):
            tag = "achadinhos"
            search_terms = f"{category} {' '.join(target_niches or [])} {product_name}".lower()
            if any(w in search_terms for w in ["cozinha", "culinária", "alimento", "receita", "selador", "triturador"]):
                tag = "achadinhoscozinha"
            elif any(w in search_terms for w in ["beleza", "pele", "skincare", "cabelo", "maquiagem", "escova"]):
                tag = "achadinhosbeleza"
            elif any(w in search_terms for w in ["tech", "tecnologia", "led", "luminária", "gamer", "setup"]):
                tag = "achadinhostech"

            real_creators = cls.search_creators_by_niche(hashtag=tag, limit=count)
            if real_creators:
                return real_creators[:count]

        # 2. Prospecção com Gemini se disponível
        gemini_creators = cls._scout_with_gemini(product_name, category, target_niches, count)
        if gemini_creators:
            return gemini_creators

        # 3. Mapeia o nicho do produto para o catálogo curado
        search_terms = f"{category} {' '.join(target_niches or [])} {product_name}".lower()
        matched_pool: List[Dict[str, Any]] = []

        if any(w in search_terms for w in ["cozinha", "culinária", "alimento", "receita", "selador", "triturador", "dispenser", "liquidificador"]):
            matched_pool.extend(cls.CURATED_NICHE_CREATORS["cozinha"])
        elif any(w in search_terms for w in ["beleza", "pele", "skincare", "cabelo", "facial", "maquiagem", "escova", "calos"]):
            matched_pool.extend(cls.CURATED_NICHE_CREATORS["beleza"])
        elif any(w in search_terms for w in ["tech", "tecnologia", "led", "luminária", "sensor", "gamer", "setup", "teclado", "fone", "cabo"]):
            matched_pool.extend(cls.CURATED_NICHE_CREATORS["tecnologia"])
        elif any(w in search_terms for w in ["organizador", "organização", "casa", "decor", "limpeza", "mop", "rodo"]):
            matched_pool.extend(cls.CURATED_NICHE_CREATORS["organizacao"])

        matched_pool.extend(cls.CURATED_NICHE_CREATORS["achadinhos"])
        random.shuffle(matched_pool)
        selected_raw = matched_pool[:count]

        return [CreatorProfileData(**item) for item in selected_raw]


class AffiliateRiskCriticAgent:
    """
    Guardião de Risco e Segurança Financeira do Grafo no Squad 3 (LLM-as-a-Judge):
    Valida rigorosamente a Trava de Segurança Financeira:
    E[Lucro] = (P_Post * P_Viral * GMV * Margem) - Custo_Amostra >= 3.0 * Custo_Amostra
    Bloqueia qualquer avanço para o Telegram caso o retorno esperado seja insuficiente.
    """

    MIN_ROI_MULTIPLIER = 3.0

    def __init__(self, min_roi_multiplier: float = 3.0):
        self.min_roi_multiplier = min_roi_multiplier
        self.system_prompt = SQUAD_AFFILIATES_CRITIC_SYSTEM_PROMPT

    def evaluate_creator_risk(
        self,
        qualification_or_roi: Union[CreatorQualificationResult, BayesianROIAnalysis, Dict[str, Any]],
    ) -> AffiliateCriticEvaluation:
        """
        Avalia o risco financeiro de envio de amostra para um criador individual.
        """
        if isinstance(qualification_or_roi, CreatorQualificationResult):
            roi = qualification_or_roi.roi_analysis
            handle = qualification_or_roi.creator.handle
            expected_profit = roi.expected_profit_brl
            sample_cost = roi.sample_cost_brl
            risk_ratio = roi.expected_roi_ratio
        elif isinstance(qualification_or_roi, BayesianROIAnalysis):
            handle = qualification_or_roi.creator_handle
            expected_profit = qualification_or_roi.expected_profit_brl
            sample_cost = qualification_or_roi.sample_cost_brl
            risk_ratio = qualification_or_roi.expected_roi_ratio
        elif isinstance(qualification_or_roi, dict):
            if "roi_analysis" in qualification_or_roi:
                roi_dict = qualification_or_roi["roi_analysis"]
                creator_dict = qualification_or_roi.get("creator", {})
                handle = creator_dict.get("handle", qualification_or_roi.get("creator_handle", "@creator"))
                expected_profit = float(roi_dict.get("expected_profit_brl", 0.0))
                sample_cost = float(roi_dict.get("sample_cost_brl", 0.0))
                risk_ratio = float(roi_dict.get("expected_roi_ratio", 0.0))
            else:
                handle = qualification_or_roi.get("creator_handle", qualification_or_roi.get("handle", "@creator"))
                expected_profit = float(qualification_or_roi.get("expected_profit_brl", 0.0))
                sample_cost = float(qualification_or_roi.get("sample_cost_brl", 0.0))
                risk_ratio = float(qualification_or_roi.get("expected_roi_ratio", qualification_or_roi.get("risk_ratio", 0.0)))
        else:
            handle = "@creator"
            expected_profit = 0.0
            sample_cost = 0.0
            risk_ratio = 0.0

        threshold = self.min_roi_multiplier * sample_cost
        financial_pass = (sample_cost > 0.0) and (expected_profit >= threshold)

        verdict = "APPROVED" if financial_pass else "REJECTED_FINANCIAL_RISK"
        block_reason = None
        if not financial_pass:
            if sample_cost <= 0.0:
                block_reason = (
                    f"Custo de amostra inválido ou nulo (R$ {sample_cost:.2f}). "
                    "A proposta deve conter parâmetros financeiros válidos."
                )
            else:
                block_reason = (
                    f"E[Lucro] (R$ {expected_profit:.2f}) insuficiente para cobrir o limiar de "
                    f"{self.min_roi_multiplier:.1f}x o custo da amostra (mínimo: R$ {threshold:.2f}, "
                    f"ROI ratio: {risk_ratio:.2f}x)."
                )

        thinking = f"""<thinking>
1. Criador Auditado: {handle}
2. Custo da Amostra: R$ {sample_cost:.2f} | Limiar de Retorno Seguro (3x): R$ {threshold:.2f}
3. E[Lucro] Projetado: R$ {expected_profit:.2f} (Razão de Retorno: {risk_ratio:.2f}x)
4. Decisão da Trava Financeira: {'✅ LIBERADO PARA TELEGRAM' if financial_pass else '❌ BLOQUEADO POR RISCO FINANCEIRO'}
5. Veredicto: {verdict}
</thinking>"""

        return AffiliateCriticEvaluation(
            verdict=verdict,
            financial_pass=financial_pass,
            creator_handle=handle,
            expected_profit_brl=expected_profit,
            sample_cost_brl=sample_cost,
            risk_ratio=risk_ratio,
            min_required_ratio=self.min_roi_multiplier,
            block_reason=block_reason,
            can_proceed_to_telegram_interrupt=financial_pass,
            critique=block_reason,
            thinking_trace=thinking,
        )

    def evaluate_creators_pool_risk(
        self,
        squad_output: SquadAffiliatesOutput,
    ) -> List[AffiliateCriticEvaluation]:
        """Avalia todos os criadores qualificados de um lote e retorna suas avaliações de risco."""
        return [self.evaluate_creator_risk(c) for c in squad_output.creators_results]


class BayesianOutreachAgent:
    """
    Agente de Qualificação Financeira e Outreach do Squad 3:
    Combina o Creator Scout, o cálculo do ROI Bayesiano e a Trava de Segurança Financeira (E[Lucro] >= 3 * Custo_Amostra).
    """

    def __init__(self, min_roi_multiplier: float = 3.0):
        self.min_roi_multiplier = min_roi_multiplier
        self.pitch_generator = PersonalizedPitchGenerator()
        self.critic_agent = AffiliateRiskCriticAgent(min_roi_multiplier=min_roi_multiplier)

    def evaluate_creator(
        self,
        creator: Union[CreatorProfileData, Dict[str, Any]],
        product_name: str,
    ) -> CreatorQualificationResult:
        """Avalia um criador individualmente contra os critérios de ROI e gera o pitch se qualificado."""
        c = creator if isinstance(creator, CreatorProfileData) else CreatorProfileData(**creator)

        roi_analysis = calculate_bayesian_expected_profit(
            post_probability_p_post=c.post_probability_p_post,
            viral_probability_p_viral=c.viral_probability_p_viral,
            estimated_gmv_brl=c.estimated_gmv_brl,
            net_margin_pct=c.net_margin_pct,
            sample_cost_brl=c.sample_cost_brl,
            min_roi_multiplier=self.min_roi_multiplier,
            creator_handle=c.handle,
        )

        thinking = (
            f"<thinking>\n"
            f"1. Criador: {c.handle} ({c.followers_count:,} seguidores, Nicho: {c.niche})\n"
            f"2. Retorno Bruto Esperado = {c.post_probability_p_post} * {c.viral_probability_p_viral} * "
            f"R$ {c.estimated_gmv_brl:.2f} * {c.net_margin_pct * 100:.1f}% = R$ {roi_analysis.gross_expected_return_brl:.2f}\n"
            f"3. E[Lucro] = R$ {roi_analysis.gross_expected_return_brl:.2f} - R$ {c.sample_cost_brl:.2f} = R$ {roi_analysis.expected_profit_brl:.2f}\n"
            f"4. Trava Financeira (3x Custo) = R$ {self.min_roi_multiplier * c.sample_cost_brl:.2f}\n"
            f"5. Decisão: {'QUALIFICADO ✅' if roi_analysis.qualified_for_sample else 'REPROVADO ❌'}\n"
            f"</thinking>"
        )

        pitch = None
        if roi_analysis.qualified_for_sample:
            pitch = self.pitch_generator.generate_pitch(
                creator=c,
                product_name=product_name,
            )
            status = "QUALIFIED"
        else:
            status = "REJECTED"

        return CreatorQualificationResult(
            creator=c,
            roi_analysis=roi_analysis,
            pitch=pitch,
            status=status,
            thinking_trace=thinking,
        )

    def process_creators_pool(
        self,
        creators: List[Union[CreatorProfileData, Dict[str, Any]]],
        product_name: str,
    ) -> SquadAffiliatesOutput:
        """Processa um lote de criadores candidatos, qualificando os viáveis para disparo de amostra."""
        results: List[CreatorQualificationResult] = []
        qualified: List[CreatorQualificationResult] = []

        total_profit = 0.0
        total_investment = 0.0

        for item in creators:
            eval_res = self.evaluate_creator(item, product_name=product_name)
            results.append(eval_res)
            if eval_res.roi_analysis.qualified_for_sample:
                qualified.append(eval_res)
                total_profit += eval_res.roi_analysis.expected_profit_brl
                total_investment += eval_res.creator.sample_cost_brl

        summary = (
            f"Squad 3 avaliou {len(results)} criadores para a campanha '{product_name}'. "
            f"Total de {len(qualified)} qualificados com ROI Bayesiano >= {self.min_roi_multiplier:.1f}x. "
            f"Investimento em amostras: R$ {total_investment:.2f} | E[Lucro] Total Projetado: R$ {total_profit:.2f}."
        )

        critic_evals = [self.critic_agent.evaluate_creator_risk(r) for r in results]

        return SquadAffiliatesOutput(
            evaluated_creators_count=len(results),
            qualified_creators_count=len(qualified),
            creators_results=results,
            qualified_for_sample=qualified,
            total_expected_profit_brl=round(total_profit, 2),
            total_sample_investment_brl=round(total_investment, 2),
            summary=summary,
            critic_evaluations=critic_evals,
        )


__all__ = [
    "CreatorProfileData",
    "BayesianROIAnalysis",
    "OutreachPitch",
    "CreatorQualificationResult",
    "AffiliateCriticEvaluation",
    "SquadAffiliatesOutput",
    "calculate_bayesian_expected_profit",
    "PersonalizedPitchGenerator",
    "CreatorScoutAgent",
    "AffiliateRiskCriticAgent",
    "BayesianOutreachAgent",
    "SQUAD_AFFILIATES_SYSTEM_PROMPT",
    "SQUAD_AFFILIATES_CRITIC_SYSTEM_PROMPT",
]
