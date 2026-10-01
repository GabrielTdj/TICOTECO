"""
🧪 EVALUATION HARNESS - SQUAD 1 (SUPPLY, PVS & BASS DIFFUSION)
Validação determinística da fórmula PVS, curva de aceleração de Bass e travas de margem.
"""

import pytest
from pydantic import ValidationError
from squads.squad_supply import (
    calculate_bass_acceleration,
    calculate_pvs_score,
    derive_pvs_components,
    process_product_supply_analysis,
    ProductTrendData,
    SupplierQuoteData,
    UnitEconomicsAgent,
    TrendHunterAgent,
)
from tests.harness.mock_data import get_mock_trends, get_mock_suppliers


def test_deterministic_pvs_score_formula():
    """
    Testa a precisão matemática da fórmula PVS:
    PVS = base_offset + (0.25 * V_norm) + (0.30 * M_norm) + (0.20 * A_norm) - (0.15 * C_norm) - (0.10 * R_norm)
    Garante erro absoluto < 0.01 em relação ao valor analítico do prompt mestre.
    """
    # Caso 1: Teste com valores canônicos do Few-Shot
    # 20.0 + (0.25 * 90) + (0.30 * 85) + (0.20 * 95) - (0.15 * 30) - (0.10 * 10)
    # = 20.0 + 22.5 + 25.5 + 19.0 - 4.5 - 1.0 = 81.50
    pvs_1 = calculate_pvs_score(v_norm=90.0, m_norm=85.0, a_norm=95.0, c_norm=30.0, r_norm=10.0, base_offset=20.0)
    assert abs(pvs_1 - 81.50) < 0.01

    # Caso 2: Produto de altíssimo potencial
    # 20.0 + (0.25 * 100) + (0.30 * 100) + (0.20 * 100) - (0.15 * 10) - (0.10 * 10)
    # = 20.0 + 25 + 30 + 20 - 1.5 - 1.0 = 92.50
    pvs_2 = calculate_pvs_score(v_norm=100.0, m_norm=100.0, a_norm=100.0, c_norm=10.0, r_norm=10.0, base_offset=20.0)
    assert abs(pvs_2 - 92.50) < 0.01

    # Caso 3: Valores limítrofes (Clamping [0, 100])
    pvs_min = calculate_pvs_score(v_norm=0.0, m_norm=0.0, a_norm=0.0, c_norm=100.0, r_norm=100.0, base_offset=0.0)
    assert pvs_min == 0.0

    pvs_max = calculate_pvs_score(v_norm=100.0, m_norm=100.0, a_norm=100.0, c_norm=0.0, r_norm=0.0, base_offset=25.0)
    assert pvs_max == 100.0


def test_bass_diffusion_acceleration_filter():
    """
    Valida a 2ª derivada da Curva de Bass:
    d²V/dt² > 0 -> EXPANSION / GROWTH (Viável)
    d²V/dt² <= 0 -> SATURATION / DECLINE (Rejeitado)
    """
    # 1. Caso de Expansão Forte (t0=120, t1=450, t2=1580)
    # v1 = 330, v2 = 1130 -> accel = 800.0
    res_expansion = calculate_bass_acceleration(120.0, 450.0, 1580.0)
    assert res_expansion["acceleration_d2v_dt2"] == 800.0
    assert res_expansion["lifecycle_phase"] == "EARLY_EXPANSION"

    # 2. Caso de Crescimento Moderado (t0=200, t1=500, t2=1100)
    # v1 = 300, v2 = 600 -> accel = 300.0
    res_growth = calculate_bass_acceleration(200.0, 500.0, 1100.0)
    assert res_growth["acceleration_d2v_dt2"] == 300.0
    assert res_growth["lifecycle_phase"] in ("EARLY_EXPANSION", "GROWTH")

    # 3. Caso de Saturação Linear (t0=100, t1=200, t2=300)
    # v1 = 100, v2 = 100 -> accel = 0.0
    res_saturation = calculate_bass_acceleration(100.0, 200.0, 300.0)
    assert res_saturation["acceleration_d2v_dt2"] == 0.0
    assert res_saturation["lifecycle_phase"] == "SATURATION"

    # 4. Caso de Declínio (t0=1000, t1=800, t2=450)
    # v1 = -200, v2 = -350 -> accel = -150.0
    res_decline = calculate_bass_acceleration(1000.0, 800.0, 450.0)
    assert res_decline["acceleration_d2v_dt2"] == -150.0
    assert res_decline["lifecycle_phase"] == "DECLINE"


def test_unit_economics_margin_guardrails():
    """
    Testa a trava de segurança financeira: produtos com margem < 50% DEVEM ser rejeitados.
    """
    agent = UnitEconomicsAgent()
    
    # Produto com boa velocidade mas margem baixa (preço 40, custo 27 -> lucro 13 -> margem 32.5%)
    trend = ProductTrendData(
        name="Produto Margem Baixa",
        category="Teste",
        trend_source="KALODATA",
        sales_growth_7d_pct=200.0,
        sales_velocity_score=90.0,
        competitor_ad_longevity_days=10,
        average_rating=4.9,
        suggested_retail_price_brl=40.00,
    )
    quote = SupplierQuoteData(
        origin="NATIONAL",
        cost_price_brl=20.00,
        shipping_cost_brl=5.00,
        platform_tax_estimated_brl=2.00,
    )
    
    evaluation = agent.evaluate_unit_economics(trend, quote)
    assert evaluation.gross_margin_pct == 32.50
    assert evaluation.status == "REJECTED"
    assert "Margem líquida" in evaluation.rejection_reason


def test_squad1_pipeline_with_fixtures():
    """
    Executa a avaliação do Squad 1 sobre o dataset completo de fixtures/mocks.
    Garante que produtos qualificados são aprovados e produtos saturados são rejeitados.
    """
    trends = get_mock_trends()
    suppliers = get_mock_suppliers()
    
    supplier_map = {s["product_id"]: s for s in suppliers}
    
    # 1. Mini Selador Térmico (Produto 1) -> DEVE SER APPROVED
    p1_trend = trends[0]
    p1_supplier = supplier_map[p1_trend["id"]]
    eval_p1 = process_product_supply_analysis(p1_trend, p1_supplier)
    
    assert eval_p1.status == "APPROVED"
    assert eval_p1.gross_margin_pct >= 50.0
    assert eval_p1.acceleration_d2v_dt2 > 0
    assert eval_p1.pvs_score >= 75.0
    assert eval_p1.thinking_trace is not None
    assert "<thinking>" in eval_p1.thinking_trace
    
    # 2. Escova Massageadora Facial (Produto 2) -> DEVE SER APPROVED
    p2_trend = trends[1]
    p2_supplier = supplier_map[p2_trend["id"]]
    eval_p2 = process_product_supply_analysis(p2_trend, p2_supplier)
    
    assert eval_p2.status == "APPROVED"
    assert eval_p2.gross_margin_pct >= 50.0
    assert eval_p2.acceleration_d2v_dt2 > 0
    assert eval_p2.pvs_score >= 75.0

    # 3. Fidget Spinner Metálico (Produto 3 - Em Declínio) -> DEVE SER REJECTED
    p3_trend = trends[2]
    p3_supplier = supplier_map[p3_trend["id"]]
    eval_p3 = process_product_supply_analysis(p3_trend, p3_supplier)
    
    assert eval_p3.status == "REJECTED"
    assert eval_p3.acceleration_d2v_dt2 < 0
    assert "Curva de Bass" in eval_p3.rejection_reason


def test_pydantic_schema_validation_failures():
    """
    Garante que entradas inválidas disparam ValidationError no Pydantic.
    """
    with pytest.raises(ValidationError):
        SupplierQuoteData(
            origin="NATIONAL",
            cost_price_brl=-10.0,
        )

    with pytest.raises(ValidationError):
        SupplierQuoteData(
            origin="MARTE",
            cost_price_brl=15.0,
        )
