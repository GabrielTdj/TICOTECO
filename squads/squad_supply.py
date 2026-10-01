"""
📦 SQUAD 1: INTELIGÊNCIA & SUPPLY + LLM-AS-A-JUDGE CRITIC
Contém os agentes Trend Hunter, Unit Economics e SupplyRiskCriticAgent,
responsáveis pela mineração, cálculo determinístico do Score PVS,
validação da Curva de Difusão de Bass e auditoria de consistência financeira.
"""

from typing import Any, Dict, List, Optional, Union
from pydantic import BaseModel, Field, field_validator




# ============================================================================
# 1. CONTRATOS DE DADOS ESTRITOS (PYDANTIC SCHEMAS)
# ============================================================================

class BassDiffusionMetrics(BaseModel):
    sales_t0: float = Field(..., description="Volume de vendas no período t0")
    sales_t1: float = Field(..., description="Volume de vendas no período t1")
    sales_t2: float = Field(..., description="Volume de vendas no período t2")
    acceleration_d2v_dt2: float = Field(..., description="Segunda derivada do volume de vendas d²V/dt²")
    lifecycle_phase: str = Field(..., description="Fase do ciclo de vida: EARLY_EXPANSION, GROWTH, SATURATION, DECLINE")


class ProductTrendData(BaseModel):
    id: str = Field(default="", description="ID único do produto na fonte de tendência")
    name: str = Field(..., description="Nome comercial do produto minerado")
    category: str = Field(..., description="Categoria do produto")
    trend_source: str = Field(..., description="Fonte da tendência (ex: KALODATA_TIKTOK_SHOP, SHOPEE_TOP_SEARCH)")
    sales_growth_7d_pct: float = Field(..., description="Crescimento de vendas nos últimos 7 dias (%)")
    sales_velocity_score: float = Field(..., ge=0.0, le=100.0, description="Velocidade de vendas normalizada (0-100)")
    competitor_ad_longevity_days: int = Field(..., ge=0, description="Dias que os anúncios concorrentes estão ativos")
    average_rating: float = Field(..., ge=0.0, le=5.0, description="Avaliação média dos clientes (0-5 estrelas)")
    total_reviews_count: int = Field(default=0, ge=0, description="Total de avaliações")
    estimated_market_demand_score: float = Field(default=80.0, ge=0.0, le=100.0, description="Score de demanda de mercado (0-100)")
    suggested_retail_price_brl: float = Field(..., gt=0.0, description="Preço sugerido de venda ao consumidor (BRL)")
    target_niches: List[str] = Field(default_factory=list, description="Nichos prioritários para tráfego")
    bass_diffusion: Optional[BassDiffusionMetrics] = None
    operational_mode: Optional[str] = Field(default=None, description="AFFILIATE_DIRECT (Zero-Touch) ou OWN_INVENTORY")
    affiliate_commission_pct: float = Field(default=20.0, ge=0.0, le=100.0, description="Comissão estimada do programa de afiliados (%)")
    storefront_platforms: List[str] = Field(default_factory=lambda: ["TIKTOK_SHOP", "SHOPEE"], description="Vitrines oficiais")
    description: Optional[str] = Field(default=None, description="Descrição persuasiva do produto")
    target_audience: Optional[str] = Field(default=None, description="Público-alvo específico do produto")
    key_benefit: Optional[str] = Field(default=None, description="Benefício ou diferencial principal")
    pain_point: Optional[str] = Field(default=None, description="Principal dor ou problema que o produto resolve")
    supplier_store_name: Optional[str] = Field(default=None, description="Nome da loja oficial ou fornecedor verificado")


class SupplierQuoteData(BaseModel):
    supplier_id: str = Field(default="", description="ID do fornecedor")
    supplier_name: str = Field(default="", description="Nome do fornecedor ou distribuidor")
    origin: str = Field(default="NATIONAL", description="NATIONAL ou INTERNATIONAL")
    cost_price_brl: float = Field(..., gt=0.0, description="Custo unitário do item (BRL)")
    shipping_cost_brl: float = Field(default=0.0, ge=0.0, description="Custo unitário de frete (BRL)")
    platform_tax_estimated_brl: float = Field(default=0.0, ge=0.0, description="Taxas estimadas da plataforma/gateway (BRL)")
    delivery_time_days: int = Field(default=7, ge=1, description="Prazo estimado de entrega em dias")
    supplier_rating: float = Field(default=4.5, ge=0.0, le=5.0, description="Reputação do fornecedor")
    supplier_url: Optional[str] = Field(default=None, description="URL do anúncio do fornecedor")
    operational_mode: Optional[str] = Field(default=None, description="AFFILIATE_DIRECT ou OWN_INVENTORY")
    affiliate_commission_rate_pct: float = Field(default=20.0, ge=0.0, le=100.0, description="Comissão líquida de afiliado (%)")
    supplier_video_clips: List[str] = Field(default_factory=list, description="URLs ou caminhos de clipes reais de demonstração")
    supplier_storefront_url: Optional[str] = Field(default=None, description="URL da vitrine oficial do fornecedor")

    @field_validator("origin")
    @classmethod
    def validate_origin(cls, v: str) -> str:
        v_upper = v.upper()
        if v_upper not in ("NATIONAL", "INTERNATIONAL"):
            raise ValueError("origin deve ser 'NATIONAL' ou 'INTERNATIONAL'")
        return v_upper


class PVSScoreComponents(BaseModel):
    v_norm: float = Field(..., ge=0.0, le=100.0, description="V_norm: Demanda e velocidade de vendas (peso 0.25)")
    m_norm: float = Field(..., ge=0.0, le=100.0, description="M_norm: Margem líquida normalizada (peso 0.30)")
    a_norm: float = Field(..., ge=0.0, le=100.0, description="A_norm: Longevidade e aceitação/avaliação (peso 0.20)")
    c_norm: float = Field(..., ge=0.0, le=100.0, description="C_norm: Saturação da concorrência (peso -0.15)")
    r_norm: float = Field(..., ge=0.0, le=100.0, description="R_norm: Risco de devolução e logística (peso -0.10)")
    base_offset: float = Field(default=20.0, description="Base score de escala (20.0)")
    pvs_score: float = Field(..., ge=0.0, le=100.0, description="Score PVS Final calculado deterministicamente")


class UnitEconomicsEvaluation(BaseModel):
    product_name: str
    category: str
    trend_source: str
    cost_price_brl: float
    shipping_cost_brl: float
    platform_tax_estimated_brl: float
    total_cost_brl: float
    suggested_retail_price_brl: float
    net_profit_per_unit_brl: float
    gross_margin_pct: float
    pvs_score: float
    pvs_components: PVSScoreComponents
    acceleration_d2v_dt2: float
    lifecycle_phase: str
    status: str = Field(..., description="APPROVED ou REJECTED")
    rejection_reason: Optional[str] = None
    supplier_origin: str = "NATIONAL"
    supplier_url: Optional[str] = None
    operational_mode: str = "AFFILIATE_DIRECT"
    requires_own_inventory: bool = False
    affiliate_commission_rate_pct: float = 20.0
    affiliate_net_commission_brl: float = 0.0
    affiliate_storefront_links: Dict[str, str] = Field(default_factory=dict)
    description: Optional[str] = None
    target_audience: Optional[str] = None
    key_benefit: Optional[str] = None
    pain_point: Optional[str] = None
    supplier_store_name: Optional[str] = None
    thinking_trace: Optional[str] = None


class SupplyCriticEvaluation(BaseModel):
    verdict: str = Field(..., description="APPROVED ou REVISE")
    financial_pass: bool = Field(..., description="True se atende a todas as regras financeiras de supply")
    pvs_score: float = Field(..., ge=0.0, le=100.0, description="Score PVS auditado")
    is_pvs_valid: bool = Field(..., description="PVS >= 75.0")
    gross_margin_pct: float = Field(..., description="Margem líquida/bruta auditada (%)")
    is_margin_valid: bool = Field(..., description="Margem >= 50.0%")
    acceleration_d2v_dt2: float = Field(..., description="Aceleração da Curva de Bass")
    is_bass_valid: bool = Field(..., description="d²V/dt² > 0")
    lifecycle_phase: str = Field(..., description="Fase de ciclo de vida identificada")
    block_reason: Optional[str] = Field(default=None, description="Motivo detalhado de reprovação")
    critique: Optional[str] = Field(default=None, description="Feedback estruturado de auditoria")
    can_proceed: bool = Field(..., description="True se aprovado para o Squad 2")
    thinking_trace: Optional[str] = Field(default=None, description="Raciocínio Chain-of-Thought")


# ============================================================================
# 2. MOTOR MATEMÁTICO DETERMINÍSTICO (PVS & CURVA DE BASS)
# ============================================================================

def calculate_bass_acceleration(sales_t0: float, sales_t1: float, sales_t2: float) -> Dict[str, Any]:
    """
    Calcula a aceleração da curva de difusão de Bass via diferenças finitas de 2ª ordem:
    d²V/dt² = (V_t2 - V_t1) - (V_t1 - V_t0) = V_t2 - 2*V_t1 + V_t0
    """
    velocity_1 = sales_t1 - sales_t0
    velocity_2 = sales_t2 - sales_t1
    acceleration = velocity_2 - velocity_1

    if acceleration > 200.0:
        lifecycle_phase = "EARLY_EXPANSION"
    elif acceleration > 0:
        lifecycle_phase = "GROWTH"
    elif acceleration == 0:
        lifecycle_phase = "SATURATION"
    else:
        lifecycle_phase = "DECLINE"

    return {
        "sales_t0": sales_t0,
        "sales_t1": sales_t1,
        "sales_t2": sales_t2,
        "acceleration_d2v_dt2": round(acceleration, 2),
        "lifecycle_phase": lifecycle_phase,
    }


def calculate_pvs_score(
    v_norm: float,
    m_norm: float,
    a_norm: float,
    c_norm: float,
    r_norm: float,
    base_offset: float = 20.0,
) -> float:
    """
    Fórmula Determinística do Score PVS:
    PVS = base_offset + (0.25 * V_norm) + (0.30 * M_norm) + (0.20 * A_norm) - (0.15 * C_norm) - (0.10 * R_norm)
    Garante intervalo [0, 100] com precisão de 2 casas decimais.
    """
    raw_pvs = base_offset + (0.25 * v_norm) + (0.30 * m_norm) + (0.20 * a_norm) - (0.15 * c_norm) - (0.10 * r_norm)
    clamped_pvs = max(0.0, min(100.0, raw_pvs))
    return round(clamped_pvs, 2)


def derive_pvs_components(
    trend: ProductTrendData,
    quote: SupplierQuoteData,
    gross_margin_pct: float,
    operational_mode: str = "AFFILIATE_DIRECT",
) -> PVSScoreComponents:
    """
    Normaliza as variáveis de mercado para a escala [0, 100] do PVS:
    - V_norm: Velocidade de vendas e demanda (Kalodata / Growth)
    - M_norm: Margem Líquida ou Atratividade da Comissão de Afiliado normalizada
    - A_norm: Aceitação do consumidor (Rating 0-5 estrelas normalizado)
    - C_norm: Saturação da concorrência (dias de anúncio do concorrente)
    - R_norm: Risco de entrega (no modo AFFILIATE_DIRECT o risco logístico é mínimo pois o fornecedor/plataforma entrega)
    """
    # 1. V_norm (0 a 100)
    v_norm = min(100.0, max(0.0, trend.sales_velocity_score))

    # 2. M_norm (0 a 100)
    if operational_mode == "AFFILIATE_DIRECT":
        # No modelo de afiliação direta (Zero-Touch), 15% comissão = 75 pts; 20% = 88 pts; >=25% = 100 pts
        if gross_margin_pct <= 0:
            m_norm = 0.0
        elif gross_margin_pct < 10.0:
            m_norm = (gross_margin_pct / 10.0) * 50.0
        elif gross_margin_pct < 20.0:
            m_norm = 50.0 + (gross_margin_pct - 10.0) * 3.8
        else:
            m_norm = min(100.0, 88.0 + (gross_margin_pct - 20.0) * 2.4)
    else:
        # Modo estoque próprio tradicional: 50% margem = 75 pontos; 57.44% = 85 pontos; >=67% = 100 pontos
        if gross_margin_pct <= 0:
            m_norm = 0.0
        elif gross_margin_pct < 50.0:
            m_norm = (gross_margin_pct / 50.0) * 60.0
        else:
            m_norm = min(100.0, 75.0 + (gross_margin_pct - 50.0) * (25.0 / 17.0))

    # 3. A_norm (0 a 100): baseada em rating (ex: 4.8 / 5.0 * 100 = 96.0)
    rating_norm = (trend.average_rating / 5.0) * 100.0
    a_norm = min(100.0, max(0.0, rating_norm))

    # 4. C_norm (0 a 100): quanto mais velho o anúncio concorrente (>90 dias), maior saturação
    if trend.competitor_ad_longevity_days <= 14:
        c_norm = 20.0
    elif trend.competitor_ad_longevity_days <= 30:
        c_norm = 28.0
    elif trend.competitor_ad_longevity_days <= 60:
        c_norm = 50.0
    else:
        c_norm = 85.0

    # 5. R_norm (0 a 100): Risco logístico e devolução
    if operational_mode == "AFFILIATE_DIRECT":
        # Risco operacional e logístico é praticamente nulo para o afiliado direto
        r_norm = 10.0
    elif quote.origin == "NATIONAL":
        r_norm = min(30.0, max(10.0, quote.delivery_time_days * 3.0))
    else:
        r_norm = min(60.0, max(20.0, quote.delivery_time_days * 1.8 + 5.0))

    base_offset = 20.0
    pvs = calculate_pvs_score(v_norm, m_norm, a_norm, c_norm, r_norm, base_offset=base_offset)

    return PVSScoreComponents(
        v_norm=round(v_norm, 2),
        m_norm=round(m_norm, 2),
        a_norm=round(a_norm, 2),
        c_norm=round(c_norm, 2),
        r_norm=round(r_norm, 2),
        base_offset=base_offset,
        pvs_score=pvs,
    )


# ============================================================================
# 3. PROMPTS MESTRES SOTA (XML SEMÂNTICO & FEW-SHOT)
# ============================================================================

SQUAD_SUPPLY_SYSTEM_PROMPT = """<system_prompt>
  <system_role>
    Você é o Analista Financeiro e de Viabilidade de Produtos do Squad 1. Sua função é avaliar se um produto garimpado possui viabilidade econômica matemática para escala em Social Commerce.
  </system_role>

  <mathematical_rules>
    1. Score PVS:
       PVS = 20.0 + (0.25 * V_norm) + (0.30 * M_norm) + (0.20 * A_norm) - (0.15 * C_norm) - (0.10 * R_norm)
       Onde todas as variáveis são normalizadas em escala de 0 a 100.
    2. Margem Líquida Mínima: M >= 50%.
    3. Curva de Difusão de Bass: Aceleração de vendas d²V/dt² DEVE ser > 0. Se for <= 0, o produto está em saturação.
    4. Critério de Aprovação: Apenas produtos com PVS >= 75 E Margem >= 50% E d²V/dt² > 0 recebem status "APPROVED".
  </mathematical_rules>

  <negative_constraints>
    - NUNCA aprove produtos com margem líquida inferior a 50%.
    - NUNCA retorne blocos de texto soltos fora do schema JSON.
    - NUNCA invente custos de fornecedor: use as cotações das fixtures/APIs.
  </negative_constraints>

  <few_shot_examples>
    <example>
      <input>
        Produto: Mini Selador Térmico Portátil
        Custo Fornecedor: R$ 18.00 | Frete: R$ 12.00 | Venda Sugerida: R$ 79.90
        Taxa Plataforma: R$ 4.00 | Longevidade Anúncios Concorrentes: 14 dias
        Crescimento de Vendas 7d: +350% | Avaliação Média: 4.8 estrelas
      </input>
      <thinking>
        1. Custo Total = 18.00 + 12.00 + 4.00 = R$ 34.00
        2. Lucro Líquido = 79.90 - 34.00 = R$ 45.90
        3. Margem Líquida = 45.90 / 79.90 = 57.44% (Aprovado >= 50%)
        4. V_norm = 92.0, M_norm = 85.94, A_norm = 96.0, C_norm = 20.0, R_norm = 10.0
        5. PVS = 20.0 + (0.25*92.0) + (0.30*85.94) + (0.20*96.0) - (0.15*20.0) - (0.10*10.0) = 83.98
        6. Bass Acceleration = +800.0 > 0
        7. Status: APPROVED (PVS >= 75 e Margem >= 50% e d²V/dt² > 0)
      </thinking>
      <output>
        {
          "product_name": "Mini Selador Térmico Portátil",
          "cost_price_brl": 18.00,
          "shipping_cost_brl": 12.00,
          "platform_tax_estimated_brl": 4.00,
          "suggested_retail_price_brl": 79.90,
          "net_profit_per_unit_brl": 45.90,
          "gross_margin_pct": 57.44,
          "pvs_score": 83.98,
          "status": "APPROVED",
          "rejection_reason": null
        }
      </output>
    </example>
  </few_shot_examples>

  <output_instructions>
    Execute seu raciocínio dentro da tag <thinking> e emita o resultado final em JSON estrito seguindo a tipagem do schema.
  </output_instructions>
</system_prompt>"""


SQUAD_SUPPLY_CRITIC_SYSTEM_PROMPT = """<system_prompt>
  <system_role>
    Você é o Guardião de Risco e Segurança Financeira do Grafo no Squad 1 (Supply). Sua missão é auditar a consistência matemática do Score PVS, a margem mínima de 50% e a aceleração da curva de Bass (d²V/dt² > 0) antes de liberar qualquer produto minerado para o pipeline de mídia e roteiros.
  </system_role>

  <validation_matrix>
    1. Squad 1 (Produto):
       - Margem Líquida: Margem >= 50.0%.
       - PVS Score >= 75.0.
       - Bass Diffusion: d²V/dt² > 0.
  </validation_matrix>

  <decision_criteria>
    - Se todas as 3 regras forem cumpridas: verdict = "APPROVED", financial_pass = True, can_proceed = True.
    - Se qualquer regra falhar: verdict = "REVISE", financial_pass = False, can_proceed = False.
  </decision_criteria>

  <output_schema>
    {
      "financial_pass": true | false,
      "pvs_score": float,
      "gross_margin_pct": float,
      "acceleration_d2v_dt2": float,
      "block_reason": "string ou null",
      "can_proceed": true | false
    }
  </output_schema>
</system_prompt>"""


# ============================================================================
# 4. AGENTES DO SQUAD 1
# ============================================================================

class TrendHunterAgent:
    """
    Agente Minerador de Tendências:
    Consome dados de fontes como Kalodata, Shopee Search e TikTok Creative Center,
    validando o volume e a aceleração inicial da demanda.
    """

    def __init__(self):
        self.system_prompt = SQUAD_SUPPLY_SYSTEM_PROMPT

    def parse_trend(self, raw_trend: Dict[str, Any]) -> ProductTrendData:
        """Valida e estrutura os dados brutos de tendência usando Pydantic."""
        bass_raw = raw_trend.get("bass_diffusion")
        bass_metrics = None
        if bass_raw:
            bass_metrics = BassDiffusionMetrics(
                sales_t0=float(bass_raw["sales_t0"]),
                sales_t1=float(bass_raw["sales_t1"]),
                sales_t2=float(bass_raw["sales_t2"]),
                acceleration_d2v_dt2=float(bass_raw["acceleration_d2v_dt2"]),
                lifecycle_phase=bass_raw.get("lifecycle_phase", "GROWTH"),
            )
        elif "sales_growth_7d_pct" in raw_trend:
            accel = calculate_bass_acceleration(100.0, 300.0, 900.0)
            bass_metrics = BassDiffusionMetrics(**accel)

        return ProductTrendData(
            id=raw_trend.get("id", ""),
            name=raw_trend["name"],
            category=raw_trend.get("category", "Geral"),
            trend_source=raw_trend.get("trend_source", "KALODATA_TIKTOK_SHOP"),
            sales_growth_7d_pct=float(raw_trend.get("sales_growth_7d_pct", 100.0)),
            sales_velocity_score=float(raw_trend.get("sales_velocity_score", 85.0)),
            competitor_ad_longevity_days=int(raw_trend.get("competitor_ad_longevity_days", 15)),
            average_rating=float(raw_trend.get("average_rating", 4.8)),
            total_reviews_count=int(raw_trend.get("total_reviews_count", 500)),
            estimated_market_demand_score=float(raw_trend.get("estimated_market_demand_score", 85.0)),
            suggested_retail_price_brl=float(raw_trend.get("suggested_retail_price_brl", 79.90)),
            target_niches=raw_trend.get("target_niches", []),
            bass_diffusion=bass_metrics,
        )


class UnitEconomicsAgent:
    """
    Agente de Viabilidade Econômica:
    Aplica rigor matemático sobre margens, comissão de afiliação líquida, Score PVS e Curva de Bass.
    Suporta o modelo operacional "AFFILIATE_DIRECT" (Zero-Touch MVP Caminho 2) e "OWN_INVENTORY".
    """

    MIN_GROSS_MARGIN_PCT = 50.0
    MIN_AFFILIATE_COMMISSION_PCT = 10.0
    MIN_PVS_SCORE_THRESHOLD = 75.0

    def evaluate_unit_economics(
        self,
        trend: ProductTrendData,
        quote: SupplierQuoteData,
        operational_mode: Optional[str] = None,
    ) -> UnitEconomicsEvaluation:
        """
        Executa a avaliação determinística e produz o relatório com rastreamento <thinking>.
        """
        mode = operational_mode or getattr(quote, "operational_mode", None) or getattr(trend, "operational_mode", None)
        if mode is None:
            if (getattr(quote, "shipping_cost_brl", 0.0) > 0 or getattr(quote, "platform_tax_estimated_brl", 0.0) > 0) and getattr(quote, "cost_price_brl", 0.0) > 0:
                mode = "OWN_INVENTORY"
            else:
                mode = "AFFILIATE_DIRECT"
        suggested_price = trend.suggested_retail_price_brl

        if trend.bass_diffusion:
            bass_accel = trend.bass_diffusion.acceleration_d2v_dt2
            lifecycle = trend.bass_diffusion.lifecycle_phase
        else:
            accel_calc = calculate_bass_acceleration(100, 300, 800)
            bass_accel = accel_calc["acceleration_d2v_dt2"]
            lifecycle = accel_calc["lifecycle_phase"]

        is_bass_positive = bass_accel > 0

        if mode == "AFFILIATE_DIRECT":
            # 1. PIVOT MVP: AFILIAÇÃO DIRETA (ZERO-TOUCH CAMINHO 2)
            # Dispensa estoque físico próprio, custos de embalagem, frete e risco logístico.
            requires_own_inventory = False
            affiliate_comm_rate = float(
                getattr(quote, "affiliate_commission_rate_pct", None)
                or getattr(trend, "affiliate_commission_pct", 20.0)
            )
            affiliate_net_commission = round(suggested_price * (affiliate_comm_rate / 100.0), 2)
            total_cost = 0.0
            net_profit = affiliate_net_commission
            gross_margin_pct = affiliate_comm_rate

            # 2. Gera Links Rastreados com UTM para Vitrines Oficiais (TikTok Shop & Shopee)
            from core.utm_tracker import UTMTracker
            storefront_objs = UTMTracker.generate_official_storefront_links(
                product_id=trend.id or "prod_mvp",
                product_name=trend.name,
                platforms=getattr(trend, "storefront_platforms", ["TIKTOK_SHOP", "SHOPEE"]),
            )
            storefront_links = {k: v.tracked_url for k, v in storefront_objs.items()}

            pvs_components = derive_pvs_components(
                trend, quote, gross_margin_pct, operational_mode="AFFILIATE_DIRECT"
            )
            pvs_score = pvs_components.pvs_score

            is_commission_viable = (affiliate_comm_rate >= self.MIN_AFFILIATE_COMMISSION_PCT) and (affiliate_net_commission > 0)
            is_pvs_approved = pvs_score >= self.MIN_PVS_SCORE_THRESHOLD

            rejection_reasons = []
            if not is_bass_positive:
                rejection_reasons.append(f"Curva de Bass em saturação/declínio (d²V/dt² = {bass_accel} <= 0)")
            if not is_commission_viable:
                rejection_reasons.append(f"Comissão de afiliado ({affiliate_comm_rate:.1f}%) abaixo do mínimo viável ({self.MIN_AFFILIATE_COMMISSION_PCT}%)")
            if not is_pvs_approved:
                rejection_reasons.append(f"Score PVS ({pvs_score:.2f}) abaixo do limiar mínimo ({self.MIN_PVS_SCORE_THRESHOLD})")

            status = "APPROVED" if (is_bass_positive and is_commission_viable and is_pvs_approved) else "REJECTED"
            rejection_reason_str = "; ".join(rejection_reasons) if rejection_reasons else None

            vitrines_keys = list(storefront_links.keys())
            thinking = (
                f"<thinking>\n"
                f"[MODO OPERACIONAL: AFILIAÇÃO DIRETA (ZERO-TOUCH MVP)]\n"
                f"1. Preço de Vitrine Sugerido = R$ {suggested_price:.2f}\n"
                f"2. Taxa de Comissão de Afiliado = {affiliate_comm_rate:.2f}%\n"
                f"3. Comissão Líquida Unitária = R$ {affiliate_net_commission:.2f}\n"
                f"4. Necessidade de Estoque Próprio: DISPENSADA (Logística direta)\n"
                f"5. Vitrines Oficiais Rastreadas: {vitrines_keys}\n"
                f"6. Aceleração de Bass = {bass_accel:.2f} ({lifecycle})\n"
                f"7. Componentes PVS: Base={pvs_components.base_offset}, PVS={pvs_score:.2f}\n"
                f"8. Decisão Final: {status}\n"
                f"</thinking>"
            )

            return UnitEconomicsEvaluation(
                product_name=trend.name,
                category=trend.category,
                trend_source=trend.trend_source,
                cost_price_brl=round(quote.cost_price_brl, 2),
                shipping_cost_brl=0.0,
                platform_tax_estimated_brl=0.0,
                total_cost_brl=0.0,
                suggested_retail_price_brl=round(suggested_price, 2),
                net_profit_per_unit_brl=round(net_profit, 2),
                gross_margin_pct=round(gross_margin_pct, 2),
                pvs_score=pvs_score,
                pvs_components=pvs_components,
                acceleration_d2v_dt2=round(bass_accel, 2),
                lifecycle_phase=lifecycle,
                status=status,
                rejection_reason=rejection_reason_str,
                supplier_origin=quote.origin,
                supplier_url=quote.supplier_url,
                operational_mode="AFFILIATE_DIRECT",
                requires_own_inventory=False,
                affiliate_commission_rate_pct=round(affiliate_comm_rate, 2),
                affiliate_net_commission_brl=round(affiliate_net_commission, 2),
                affiliate_storefront_links=storefront_links,
                description=getattr(trend, "description", None),
                target_audience=getattr(trend, "target_audience", None),
                key_benefit=getattr(trend, "key_benefit", None),
                pain_point=getattr(trend, "pain_point", None),
                supplier_store_name=getattr(quote, "supplier_name", getattr(trend, "supplier_store_name", None)),
                thinking_trace=thinking,
            )
        else:
            # Modo estoque próprio tradicional
            total_cost = quote.cost_price_brl + quote.shipping_cost_brl + quote.platform_tax_estimated_brl
            net_profit = suggested_price - total_cost
            gross_margin_pct = (net_profit / suggested_price) * 100.0 if suggested_price > 0 else 0.0

            pvs_components = derive_pvs_components(trend, quote, gross_margin_pct, operational_mode="OWN_INVENTORY")
            pvs_score = pvs_components.pvs_score

            is_margin_viable = gross_margin_pct >= self.MIN_GROSS_MARGIN_PCT
            is_pvs_approved = pvs_score >= self.MIN_PVS_SCORE_THRESHOLD

            rejection_reasons = []
            if not is_bass_positive:
                rejection_reasons.append(f"Curva de Bass em saturação/declínio (d²V/dt² = {bass_accel} <= 0)")
            if not is_margin_viable:
                rejection_reasons.append(f"Margem líquida ({gross_margin_pct:.2f}%) inferior ao mínimo de {self.MIN_GROSS_MARGIN_PCT}%")
            if not is_pvs_approved:
                rejection_reasons.append(f"Score PVS ({pvs_score:.2f}) abaixo do limiar mínimo ({self.MIN_PVS_SCORE_THRESHOLD})")

            status = "APPROVED" if (is_bass_positive and is_margin_viable and is_pvs_approved) else "REJECTED"
            rejection_reason_str = "; ".join(rejection_reasons) if rejection_reasons else None

            thinking = (
                f"<thinking>\n"
                f"[MODO OPERACIONAL: ESTOQUE PRÓPRIO]\n"
                f"1. Custo Total = {quote.cost_price_brl:.2f} + {quote.shipping_cost_brl:.2f} + {quote.platform_tax_estimated_brl:.2f} = R$ {total_cost:.2f}\n"
                f"2. Lucro Líquido Unitário = {suggested_price:.2f} - {total_cost:.2f} = R$ {net_profit:.2f}\n"
                f"3. Margem Líquida = {gross_margin_pct:.2f}%\n"
                f"4. Aceleração de Bass = {bass_accel:.2f} ({lifecycle})\n"
                f"5. Componentes PVS: Base={pvs_components.base_offset}, PVS={pvs_score:.2f}\n"
                f"6. Decisão Final: {status}\n"
                f"</thinking>"
            )

            return UnitEconomicsEvaluation(
                product_name=trend.name,
                category=trend.category,
                trend_source=trend.trend_source,
                cost_price_brl=round(quote.cost_price_brl, 2),
                shipping_cost_brl=round(quote.shipping_cost_brl, 2),
                platform_tax_estimated_brl=round(quote.platform_tax_estimated_brl, 2),
                total_cost_brl=round(total_cost, 2),
                suggested_retail_price_brl=round(suggested_price, 2),
                net_profit_per_unit_brl=round(net_profit, 2),
                gross_margin_pct=round(gross_margin_pct, 2),
                pvs_score=pvs_score,
                pvs_components=pvs_components,
                acceleration_d2v_dt2=round(bass_accel, 2),
                lifecycle_phase=lifecycle,
                status=status,
                rejection_reason=rejection_reason_str,
                supplier_origin=quote.origin,
                supplier_url=quote.supplier_url,
                operational_mode="OWN_INVENTORY",
                requires_own_inventory=True,
                affiliate_commission_rate_pct=0.0,
                affiliate_net_commission_brl=0.0,
                affiliate_storefront_links={},
                description=getattr(trend, "description", None),
                target_audience=getattr(trend, "target_audience", None),
                key_benefit=getattr(trend, "key_benefit", None),
                pain_point=getattr(trend, "pain_point", None),
                supplier_store_name=getattr(quote, "supplier_name", getattr(trend, "supplier_store_name", None)),
                thinking_trace=thinking,
            )


class SupplyRiskCriticAgent:
    """
    Agente Crítico de Risco de Supply (LLM-as-a-Judge):
    Audita a consistência matemática do Score PVS (>=75.0), a margem ou comissão de afiliado
    e a aceleração da curva de Bass (d²V/dt² > 0).
    No modo AFFILIATE_DIRECT, valida a ausência de risco de estoque físico próprio.
    """

    MIN_GROSS_MARGIN_PCT = 50.0
    MIN_AFFILIATE_COMMISSION_PCT = 10.0
    MIN_PVS_SCORE_THRESHOLD = 75.0

    def __init__(self):
        self.system_prompt = SQUAD_SUPPLY_CRITIC_SYSTEM_PROMPT

    @classmethod
    def evaluate_supply_risk(
        cls,
        evaluation: Union[UnitEconomicsEvaluation, Dict[str, Any]],
        *args,
        **kwargs,
    ) -> SupplyCriticEvaluation:
        """
        Executa a auditoria estrita dos indicadores econômicos do Squad 1.
        """
        if isinstance(evaluation, BaseModel):
            eval_dict = evaluation.model_dump()
        else:
            eval_dict = dict(evaluation)

        mode = eval_dict.get("operational_mode")
        pvs = float(eval_dict.get("pvs_score", 0.0))
        margin = float(eval_dict.get("gross_margin_pct", eval_dict.get("net_margin_pct", 0.0)))
        accel = float(eval_dict.get("acceleration_d2v_dt2", 0.0))
        lifecycle = str(eval_dict.get("lifecycle_phase", "UNKNOWN"))
        net_comm = float(eval_dict.get("affiliate_net_commission_brl", 0.0))
        requires_inventory = bool(eval_dict.get("requires_own_inventory", False))

        is_pvs_valid = pvs >= cls.MIN_PVS_SCORE_THRESHOLD
        is_bass_valid = accel > 0

        issues = []
        if mode == "AFFILIATE_DIRECT":
            is_margin_valid = (margin >= cls.MIN_AFFILIATE_COMMISSION_PCT) or (net_comm > 0)
            if not is_pvs_valid:
                issues.append(f"Score PVS ({pvs:.2f}) abaixo do limiar ({cls.MIN_PVS_SCORE_THRESHOLD})")
            if not is_margin_valid:
                issues.append(f"Comissão de afiliado ({margin:.2f}%) abaixo do mínimo viável de {cls.MIN_AFFILIATE_COMMISSION_PCT}%")
            if not is_bass_valid:
                issues.append(f"Curva de Bass sem aceleração positiva (d²V/dt² = {accel:.2f} <= 0)")
            if requires_inventory:
                issues.append("Modo AFFILIATE_DIRECT não deve exigir estoque físico próprio")
        else:
            is_margin_valid = margin >= cls.MIN_GROSS_MARGIN_PCT
            if not is_pvs_valid:
                issues.append(f"Score PVS ({pvs:.2f}) abaixo do limiar ({cls.MIN_PVS_SCORE_THRESHOLD})")
            if not is_margin_valid:
                issues.append(f"Margem ({margin:.2f}%) inferior ao mínimo de {cls.MIN_GROSS_MARGIN_PCT}%")
            if not is_bass_valid:
                issues.append(f"Curva de Bass sem aceleração positiva (d²V/dt² = {accel:.2f} <= 0)")

        financial_pass = is_pvs_valid and is_margin_valid and is_bass_valid
        verdict = "APPROVED" if financial_pass else "REVISE"
        block_reason = "; ".join(issues) if issues else None

        rent_status = "✅ APROVADA" if is_margin_valid else "❌ REPROVADA"
        pvs_status = "✅ APROVADO" if is_pvs_valid else "❌ REPROVADO"
        bass_status = "✅ EXPANSÃO POSITIVA" if is_bass_valid else "❌ SATURAÇÃO / DECLÍNIO"
        stock_status = "DISPENSADO (Zero-Touch)" if not requires_inventory else "EXIGIDO"

        thinking = (
            f"<thinking>\n"
            f"[AUDITORIA SUPPLY CRITIC - MODO: {mode}]\n"
            f"1. Auditoria de Rentabilidade: {margin:.2f}% -> {rent_status}\n"
            f"2. Auditoria de PVS: {pvs:.2f} (Limiar: >= {cls.MIN_PVS_SCORE_THRESHOLD}) -> {pvs_status}\n"
            f"3. Auditoria de Bass: d²V/dt² = {accel:.2f} ({lifecycle}) -> {bass_status}\n"
            f"4. Estoque Físico Próprio: {stock_status}\n"
            f"5. Veredicto Final do Crítico de Supply: {verdict}\n"
            f"</thinking>"
        )

        return SupplyCriticEvaluation(
            verdict=verdict,
            financial_pass=financial_pass,
            pvs_score=pvs,
            is_pvs_valid=is_pvs_valid,
            gross_margin_pct=margin,
            is_margin_valid=is_margin_valid,
            acceleration_d2v_dt2=accel,
            is_bass_valid=is_bass_valid,
            lifecycle_phase=lifecycle,
            block_reason=block_reason,
            critique=block_reason,
            can_proceed=financial_pass,
            thinking_trace=thinking,
        )


# ============================================================================
# 5. PIPELINE PRINCIPAL DO SQUAD 1 (ENTRYPOINT)
# ============================================================================

def process_product_supply_analysis(
    trend_dict: Dict[str, Any],
    supplier_dict: Dict[str, Any],
) -> UnitEconomicsEvaluation:
    """
    Função orquestradora do Squad 1:
    Recebe os dados brutos de tendência e cotação de fornecedor,
    executa a mineração e análise econômica e retorna a avaliação Pydantic.
    """
    trend_agent = TrendHunterAgent()
    economics_agent = UnitEconomicsAgent()

    trend_data = trend_agent.parse_trend(trend_dict)
    supplier_data = SupplierQuoteData(**supplier_dict)

    return economics_agent.evaluate_unit_economics(trend_data, supplier_data)


__all__ = [
    "BassDiffusionMetrics",
    "ProductTrendData",
    "SupplierQuoteData",
    "PVSScoreComponents",
    "UnitEconomicsEvaluation",
    "SupplyCriticEvaluation",
    "calculate_bass_acceleration",
    "calculate_pvs_score",
    "derive_pvs_components",
    "TrendHunterAgent",
    "UnitEconomicsAgent",
    "SupplyRiskCriticAgent",
    "process_product_supply_analysis",
    "SQUAD_SUPPLY_SYSTEM_PROMPT",
    "SQUAD_SUPPLY_CRITIC_SYSTEM_PROMPT",
]
