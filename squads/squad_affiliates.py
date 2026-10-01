"""
🤝 SQUAD 3: AFILIADOS & ROI BAYESIANO + LLM-AS-A-JUDGE FINANCIAL CRITIC
Contém o Creator Scout Agent, o motor matemático de ROI Bayesiano com Trava de Segurança Financeira (E[Lucro] >= 3 * Custo_Amostra),
o gerador de pitches personalizados de alta conversão para micro-influenciadores
e o AffiliateRiskCriticAgent (Auditoria estrita de risco antes do Telegram).
"""

from typing import Any, Dict, List, Optional, Union
from pydantic import BaseModel, Field, field_validator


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
            c = CreatorProfileData(**creator)
        else:
            c = creator

        first_name = c.creator_name.split()[0] if c.creator_name else c.handle.lstrip("@")
        feature_text = highlight_feature or "praticidade no dia a dia e estética incrível"

        subject = f"Presente especial para você, {first_name}! 🎁 ({product_name})"
        compliment = f"Acompanho seus vídeos sobre {c.niche} e amo como seu conteúdo é autêntico e gera valor de verdade para sua audiência."
        value_prop = f"Queremos te presentear com o nosso novo {product_name} sem custo algum (100% grátis com frete pago por nós) para você testar na sua rotina."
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
            creator_handle=c.handle,
            creator_name=c.creator_name,
            product_name=product_name,
            subject_or_hook=subject,
            personalized_compliment=compliment,
            value_proposition=value_prop,
            commission_offer=commission,
            call_to_action=cta,
            full_pitch_message=full_message,
        )


class CreatorScoutAgent:
    """
    Agente de Prospecção e Filtragem de Criadores:
    Identifica micro e nano-influenciadores alinhados ao nicho do produto com engajamento qualificado.
    """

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
        financial_pass = expected_profit >= threshold

        verdict = "APPROVED" if financial_pass else "REJECTED_FINANCIAL_RISK"
        block_reason = None
        if not financial_pass:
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
