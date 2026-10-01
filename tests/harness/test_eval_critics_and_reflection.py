"""
🧪 EVALUATION HARNESS - AUTO-CORREÇÃO & NÓS CRÍTICOS (LLM-AS-A-JUDGE & SELF-REFLEXION LOOPS)
Validação determinística dos nós críticos:
1. MediaCriticAgent (Squad 2): Flesch Score >= 75, Matriz dos 5 Ganchos, CTAs e Auto-Reflexão.
2. SupplyRiskCriticAgent (Squad 1): PVS >= 75.0, Margem >= 50% e Curva de Bass d²V/dt² > 0.
3. AffiliateRiskCriticAgent (Squad 3): Trava de Segurança Financeira E[Lucro] >= 3 * Custo_Amostra.
4. LangGraph E2E: Execução dos nós críticos e loops condicionais de retroalimentação.
"""

import pytest
from squads.squad_supply import (
    SupplyRiskCriticAgent,
    SupplyCriticEvaluation,
    UnitEconomicsAgent,
    TrendHunterAgent,
    SupplierQuoteData,
    PVSScoreComponents,
    UnitEconomicsEvaluation,
)
from squads.squad_media import (
    MediaCriticAgent,
    MediaCriticEvaluation,
    HookAndScriptwriterAgent,
    ScriptItem,
    ScriptMatrix,
    calculate_flesch_score_pt,
)
from squads.squad_affiliates import (
    AffiliateRiskCriticAgent,
    AffiliateCriticEvaluation,
    calculate_bayesian_expected_profit,
    CreatorProfileData,
    CreatorQualificationResult,
    BayesianROIAnalysis,
)
from core.orchestrator import create_social_commerce_graph
from tests.harness.mock_data import MOCK_TRENDING_PRODUCT, MOCK_CREATOR_PROFILE


# ============================================================================
# 1. TESTES DO SQUAD 2: MEDIACRITICAGENT & SELF-REFLEXION LOOPS
# ============================================================================

def test_media_critic_evaluates_good_scripts():
    """
    Garante que roteiros válidos (5 ganchos, Flesch >= 75, CTA presente)
    recebem veredicto 'APPROVED' do MediaCriticAgent.
    """
    script_agent = HookAndScriptwriterAgent()
    matrix = script_agent.generate_5_hooks_matrix(
        product_name="Mini Selador Térmico Portátil",
        category="Cozinha",
    )

    critic = MediaCriticAgent(min_flesch_threshold=75.0)
    evaluation = critic.evaluate_scripts(matrix, product_name="Mini Selador Térmico Portátil")

    assert evaluation.verdict == "APPROVED"
    assert evaluation.flesch_score_estimated >= 75.0
    assert evaluation.all_5_hooks_present is True
    assert evaluation.has_valid_ctas is True
    assert evaluation.improvement_critique is None


def test_media_critic_flags_low_flesch_score():
    """
    Garante que textos complexos ou acadêmicos (Flesch < 75) são reprovados
    com status 'REVISE' e geram sugestões de correção.
    """
    complex_script_text = (
        "A contextualização contemporânea dos mecanismos hermeneuticamente estabelecidos "
        "preconiza a indispensabilidade de diretrizes socioeconômicas estruturantes para a vedação térmica."
    )
    score = calculate_flesch_score_pt(complex_script_text)
    assert score < 50.0

    flawed_scripts = [
        {
            "hook_type": "PATTERN_INTERRUPT",
            "hook_angle_name": "Quebra de Padrão",
            "hook_text": "Atenção a todos os consumidores presentes.",
            "body_text": complex_script_text,
            "cta_text": "Adquira na sacolinha amarela agora mesmo.",
            "full_script": f"Atenção a todos os consumidores presentes. {complex_script_text} Adquira na sacolinha amarela agora mesmo.",
            "flesch_score": score,
        },
        {
            "hook_type": "NEGATIVITY_BIAS",
            "hook_angle_name": "Viés de Negatividade",
            "hook_text": "Não cometa esse erro.",
            "body_text": "Veda tudo na hora.",
            "cta_text": "Clica na sacolinha!",
            "full_script": "Não cometa esse erro. Veda tudo na hora. Clica na sacolinha!",
            "flesch_score": 85.0,
        },
        {
            "hook_type": "VISUAL_DEMONSTRATION",
            "hook_angle_name": "Demonstração Visual",
            "hook_text": "Olha isso aqui.",
            "body_text": "Passou lacrou sem ar.",
            "cta_text": "Link na sacolinha amarela!",
            "full_script": "Olha isso aqui. Passou lacrou sem ar. Link na sacolinha amarela!",
            "flesch_score": 88.0,
        },
        {
            "hook_type": "OPEN_CURIOSITY",
            "hook_angle_name": "Curiosidade Aberta",
            "hook_text": "Achadinho secreto incrível.",
            "body_text": "Super leve e barato.",
            "cta_text": "Garanta no carrinho amarelo!",
            "full_script": "Achadinho secreto incrível. Super leve e barato. Garanta no carrinho amarelo!",
            "flesch_score": 86.0,
        },
        {
            "hook_type": "FACTORY_SECRET",
            "hook_angle_name": "Segredo de Fábrica",
            "hook_text": "Preço de fábrica real.",
            "body_text": "Menos de uma pizza.",
            "cta_text": "Aproveita na sacolinha!",
            "full_script": "Preço de fábrica real. Menos de uma pizza. Aproveita na sacolinha!",
            "flesch_score": 87.0,
        },
    ]

    critic = MediaCriticAgent(min_flesch_threshold=75.0)
    evaluation = critic.evaluate_scripts(flawed_scripts, product_name="Mini Selador")

    assert evaluation.verdict == "REVISE"
    assert evaluation.improvement_critique is not None
    assert "Flesch Score baixo" in evaluation.improvement_critique
    assert evaluation.corrected_scripts is not None


def test_media_critic_flags_missing_or_duplicate_hooks():
    """
    Garante que se a matriz não cobrir exatamente os 5 ângulos neurolinguísticos,
    o crítico emite 'REVISE' apontando os ganchos ausentes.
    """
    incomplete_scripts = [
        {
            "hook_type": "PATTERN_INTERRUPT",
            "hook_angle_name": "Quebra de Padrão",
            "hook_text": "Para tudo e olha isso!",
            "body_text": "Veda qualquer pacote na hora.",
            "cta_text": "Clica na sacolinha amarela!",
            "full_script": "Para tudo e olha isso! Veda qualquer pacote na hora. Clica na sacolinha amarela!",
            "flesch_score": 85.0,
        }
    ] * 5  # 5 cópias do mesmo gancho (faltam os outros 4)

    critic = MediaCriticAgent(min_flesch_threshold=75.0)
    evaluation = critic.evaluate_scripts(incomplete_scripts, product_name="Mini Selador")

    assert evaluation.verdict == "REVISE"
    assert evaluation.all_5_hooks_present is False
    assert "Ganchos ausentes" in evaluation.improvement_critique


def test_media_critic_flags_missing_cta():
    """
    Garante que roteiros sem direcionamento explícito para compra (sacolinha/carrinho/link)
    são reprovados pelo crítico.
    """
    no_cta_scripts = [
        {
            "hook_type": "PATTERN_INTERRUPT",
            "hook_angle_name": "Quebra de Padrão",
            "hook_text": "Para tudo e olha isso aqui!",
            "body_text": "Esse aparelhinho veda qualquer pacote aberto na hora sem sujeira.",
            "cta_text": "Muito obrigado por assistir o vídeo de hoje.",  # CTA passivo sem conversão
            "full_script": "Para tudo e olha isso aqui! Esse aparelhinho veda qualquer pacote aberto na hora sem sujeira. Muito obrigado por assistir o vídeo de hoje.",
            "flesch_score": 82.0,
        },
        {
            "hook_type": "NEGATIVITY_BIAS",
            "hook_angle_name": "Viés de Negatividade",
            "hook_text": "Não cometa esse erro ao guardar comida.",
            "body_text": "Use esse selador prático e rápido.",
            "cta_text": "Até a próxima pessoal!",
            "full_script": "Não cometa esse erro ao guardar comida. Use esse selador prático e rápido. Até a próxima pessoal!",
            "flesch_score": 85.0,
        },
        {
            "hook_type": "VISUAL_DEMONSTRATION",
            "hook_angle_name": "Demonstração Visual",
            "hook_text": "Olha o teste da água sem vazar.",
            "body_text": "Vedação hermética perfeita em um segundo.",
            "cta_text": "Deixe seu like no vídeo.",
            "full_script": "Olha o teste da água sem vazar. Vedação hermética perfeita em um segundo. Deixe seu like no vídeo.",
            "flesch_score": 84.0,
        },
        {
            "hook_type": "OPEN_CURIOSITY",
            "hook_angle_name": "Curiosidade Aberta",
            "hook_text": "Achadinho secreto na internet.",
            "body_text": "Cabe no bolso e usa pilha comum.",
            "cta_text": "Compartilhe com seus amigos.",
            "full_script": "Achadinho secreto na internet. Cabe no bolso e usa pilha comum. Compartilhe com seus amigos.",
            "flesch_score": 85.0,
        },
        {
            "hook_type": "FACTORY_SECRET",
            "hook_angle_name": "Segredo de Fábrica",
            "hook_text": "Custa menos que um café.",
            "body_text": "Mesma tecnologia industrial na sua casa.",
            "cta_text": "Valeu pelo apoio.",
            "full_script": "Custa menos que um café. Mesma tecnologia industrial na sua casa. Valeu pelo apoio.",
            "flesch_score": 86.0,
        },
    ]

    critic = MediaCriticAgent(min_flesch_threshold=75.0)
    evaluation = critic.evaluate_scripts(no_cta_scripts, product_name="Mini Selador")

    assert evaluation.verdict == "REVISE"
    assert evaluation.has_valid_ctas is False
    assert "CTA ausente" in evaluation.improvement_critique


def test_squad2_self_reflection_loop_auto_recovery():
    """
    Testa o loop completo de auto-reflexão (Self-Reflexion Loop):
    Inicia com roteiros falhos e verifica que o loop auto-corrige e aprova em até 3 tentativas.
    """
    critic = MediaCriticAgent(min_flesch_threshold=75.0)

    # Roteiros iniciais com problemas de legibilidade
    flawed_initial = [
        {
            "hook_type": "PATTERN_INTERRUPT",
            "hook_angle_name": "Quebra de Padrão",
            "hook_text": "Interrompa imediatamente os procedimentos convencionais de acondicionamento.",
            "body_text": "A eficácia operacional da termosselagem proporciona preservação hermética substancial.",
            "cta_text": "Clica na sacolinha amarela!",
            "full_script": "Interrompa imediatamente os procedimentos convencionais de acondicionamento. A eficácia operacional da termosselagem proporciona preservação hermética substancial. Clica na sacolinha amarela!",
            "flesch_score": 35.0,
        },
        {
            "hook_type": "NEGATIVITY_BIAS",
            "hook_angle_name": "Viés de Negatividade",
            "hook_text": "Nunca mais cometa esse erro na cozinha!",
            "body_text": "Esse selador fecha tudo na hora com calor.",
            "cta_text": "Link na sacolinha aqui do vídeo!",
            "full_script": "Nunca mais cometa esse erro na cozinha! Esse selador fecha tudo na hora com calor. Link na sacolinha aqui do vídeo!",
            "flesch_score": 85.0,
        },
        {
            "hook_type": "VISUAL_DEMONSTRATION",
            "hook_angle_name": "Demonstração Visual",
            "hook_text": "Duvido você adivinhar o que acontece agora.",
            "body_text": "Lacrou hermético em um segundo sem ar.",
            "cta_text": "Clica no botão de compra!",
            "full_script": "Duvido você adivinhar o que acontece agora. Lacrou hermético em um segundo sem ar. Clica no botão de compra!",
            "flesch_score": 84.0,
        },
        {
            "hook_type": "OPEN_CURIOSITY",
            "hook_angle_name": "Curiosidade Aberta",
            "hook_text": "Tem um achadinho secreto na internet.",
            "body_text": "Super leve e funciona com pilha comum.",
            "cta_text": "Clica no carrinho amarelo!",
            "full_script": "Tem um achadinho secreto na internet. Super leve e funciona com pilha comum. Clica no carrinho amarelo!",
            "flesch_score": 86.0,
        },
        {
            "hook_type": "FACTORY_SECRET",
            "hook_angle_name": "Segredo de Fábrica",
            "hook_text": "O fornecedor não quer que você saiba disso.",
            "body_text": "Custa menos de uma pizza e dura muito.",
            "cta_text": "Preço promocional na sacolinha!",
            "full_script": "O fornecedor não quer que você saiba disso. Custa menos de uma pizza e dura muito. Preço promocional na sacolinha!",
            "flesch_score": 85.0,
        },
    ]

    final_matrix, final_eval, attempts = critic.refine_scripts_loop(
        product_name="Mini Selador Térmico",
        category="Cozinha",
        target_audience="Público Geral",
        initial_scripts=flawed_initial,
        max_attempts=3,
    )

    assert attempts <= 3
    assert final_eval.verdict == "APPROVED"
    assert len(final_matrix.scripts) == 5
    for s in final_matrix.scripts:
        assert s.flesch_score >= 75.0


# ============================================================================
# 2. TESTES DO SQUAD 1: SUPPLYRISKCRITICAGENT
# ============================================================================

def test_supply_risk_critic_approves_viable_product():
    """
    Testa aprovação de produto com métricas dentro de todas as regras SOTA:
    PVS >= 75.0, Margem >= 50.0% e d²V/dt² > 0.
    """
    critic = SupplyRiskCriticAgent()

    components = PVSScoreComponents(
        v_norm=92.0,
        m_norm=85.94,
        a_norm=96.0,
        c_norm=20.0,
        r_norm=10.0,
        base_offset=20.0,
        pvs_score=83.98,
    )

    eval_data = UnitEconomicsEvaluation(
        product_name="Mini Selador Térmico Portátil",
        category="Utilidades",
        trend_source="KALODATA_TIKTOK_SHOP",
        cost_price_brl=18.00,
        shipping_cost_brl=12.00,
        platform_tax_estimated_brl=4.00,
        total_cost_brl=34.00,
        suggested_retail_price_brl=79.90,
        net_profit_per_unit_brl=45.90,
        gross_margin_pct=57.44,
        pvs_score=83.98,
        pvs_components=components,
        acceleration_d2v_dt2=800.0,
        lifecycle_phase="EARLY_EXPANSION",
        status="APPROVED",
    )

    critic_eval = critic.evaluate_supply_risk(eval_data)

    assert critic_eval.verdict == "APPROVED"
    assert critic_eval.financial_pass is True
    assert critic_eval.is_pvs_valid is True
    assert critic_eval.is_margin_valid is True
    assert critic_eval.is_bass_valid is True
    assert critic_eval.can_proceed is True
    assert critic_eval.block_reason is None


def test_supply_risk_critic_blocks_low_margin():
    """
    Testa bloqueio de produto com margem < 50.0%.
    """
    critic = SupplyRiskCriticAgent()

    eval_dict = {
        "product_name": "Item Baixa Margem",
        "gross_margin_pct": 38.5,
        "pvs_score": 78.0,
        "acceleration_d2v_dt2": 150.0,
        "lifecycle_phase": "GROWTH",
    }

    critic_eval = critic.evaluate_supply_risk(eval_dict)

    assert critic_eval.verdict == "REVISE"
    assert critic_eval.financial_pass is False
    assert critic_eval.is_margin_valid is False
    assert critic_eval.can_proceed is False
    assert "Margem" in critic_eval.block_reason


def test_supply_risk_critic_blocks_bass_saturation():
    """
    Testa bloqueio de produto com aceleração de Bass d²V/dt² <= 0 (saturação/declínio).
    """
    critic = SupplyRiskCriticAgent()

    eval_dict = {
        "product_name": "Item Saturado",
        "gross_margin_pct": 60.0,
        "pvs_score": 80.0,
        "acceleration_d2v_dt2": -120.0,
        "lifecycle_phase": "DECLINE",
    }

    critic_eval = critic.evaluate_supply_risk(eval_dict)

    assert critic_eval.verdict == "REVISE"
    assert critic_eval.financial_pass is False
    assert critic_eval.is_bass_valid is False
    assert critic_eval.can_proceed is False
    assert "Curva de Bass" in critic_eval.block_reason


# ============================================================================
# 3. TESTES DO SQUAD 3: AFFILIATERISKCRITICAGENT
# ============================================================================

def test_affiliate_risk_critic_approves_safe_roi():
    """
    Valida aprovação de criador quando E[Lucro] >= 3.0 * Custo_Amostra.
    """
    critic = AffiliateRiskCriticAgent(min_roi_multiplier=3.0)

    # E[Lucro] = R$ 733.09, Custo = R$ 30.00 -> ROI = 24.44x >= 3.0x
    roi = calculate_bayesian_expected_profit(
        post_probability_p_post=0.85,
        viral_probability_p_viral=0.35,
        estimated_gmv_brl=4500.0,
        net_margin_pct=0.57,
        sample_cost_brl=30.0,
        min_roi_multiplier=3.0,
        creator_handle="@casaorganizadinha",
    )

    eval_res = critic.evaluate_creator_risk(roi)

    assert eval_res.verdict == "APPROVED"
    assert eval_res.financial_pass is True
    assert eval_res.can_proceed_to_telegram_interrupt is True
    assert eval_res.risk_ratio >= 3.0
    assert eval_res.block_reason is None


def test_affiliate_risk_critic_blocks_risky_roi():
    """
    Valida bloqueio imediato caso E[Lucro] < 3.0 * Custo_Amostra (Trava de Segurança Financeira).
    """
    critic = AffiliateRiskCriticAgent(min_roi_multiplier=3.0)

    # Custo = R$ 50.00, E[Lucro] = R$ 60.00 -> ROI = 1.20x (< 3.0x exigido)
    roi = calculate_bayesian_expected_profit(
        post_probability_p_post=0.30,
        viral_probability_p_viral=0.10,
        estimated_gmv_brl=2000.0,
        net_margin_pct=0.50,
        sample_cost_brl=50.0,
        min_roi_multiplier=3.0,
        creator_handle="@perfil_fraco",
    )

    eval_res = critic.evaluate_creator_risk(roi)

    assert eval_res.verdict == "REJECTED_FINANCIAL_RISK"
    assert eval_res.financial_pass is False
    assert eval_res.can_proceed_to_telegram_interrupt is False
    assert "insuficiente" in eval_res.block_reason.lower()


# ============================================================================
# 4. TESTES DE INTEGRAÇÃO LANGGRAPH: NÓS CRÍTICOS & REFLECTION EXECUTION
# ============================================================================

def test_e2e_graph_reflection_loop_execution():
    """
    Executa o grafo completo e verifica que os nós críticos (Supply, Mídia, Afiliados)
    foram executados com sucesso e registraram suas avaliações no AgentState.
    """
    graph = create_social_commerce_graph(is_test_mode=True)

    state = graph.invoke({"mined_product": MOCK_TRENDING_PRODUCT})

    # Verifica avaliações dos 3 críticos no estado
    assert "supply_critic_evaluation" in state
    assert state["supply_critic_evaluation"]["verdict"] == "APPROVED"

    assert "media_critic_evaluation" in state
    assert state["media_critic_evaluation"]["verdict"] == "APPROVED"
    assert state["media_critic_evaluation"]["flesch_score_estimated"] >= 75.0

    assert "affiliates_critic_evaluation" in state
    assert state["affiliates_critic_evaluation"]["all_safe"] is True

    # Ponto de parada no interrupt do Telegram
    assert state["current_step"] == "WAITING_TELEGRAM_APPROVAL"

    # Retoma e finaliza com aprovação
    resumed = graph.resume(state, "APPROVED")
    assert resumed["is_human_approved"] is True
    assert resumed["current_step"] == "COMPLETED"


def test_e2e_graph_supply_critic_blocks_unviable_product():
    """
    Verifica que produto com margem negativa ou PVS < 75 é barrado pelo Supply Critic,
    encerrando prematuramente o grafo sem gerar mídias nem enviar propostas.
    """
    graph = create_social_commerce_graph(is_test_mode=True)

    unviable_product = {
        "name": "Produto Sem Margem",
        "category": "Geral",
        "cost_price": 60.00,
        "shipping_cost": 25.00,
        "suggested_price": 50.00,  # Prejuízo direto
        "sales_growth_7d_pct": -30.0,
        "competitor_ad_longevity_days": 180,
        "average_rating": 2.0,
    }

    state = graph.invoke({"mined_product": unviable_product})

    assert state["is_product_viable"] is False
    assert state["supply_critic_evaluation"]["verdict"] == "REVISE"
    assert len(state["generated_scripts"]) == 0
    assert len(state["creators_approved_for_sample"]) == 0
    assert state["current_step"] == "REJECTED_BY_SQUAD1"
