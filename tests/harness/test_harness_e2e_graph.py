"""
🧪 EVALUATION HARNESS - TESTE DE INTEGRAÇÃO DE PONTA A PONTA (E2E GRAPH)
Validação de ponta a ponta do ecossistema: Mineração (Squad 1) -> Mídia & 5 Ganchos (Squad 2)
-> ROI Bayesiano & Afiliados (Squad 3) -> Trava de Segurança e Pausa interrupt() -> Aprovação no Telegram -> Conclusão.
"""

import pytest
from core.orchestrator import create_social_commerce_graph
from database.db import db_manager
from tests.harness.mock_data import (
    MOCK_TRENDING_PRODUCT,
    MOCK_CREATOR_PROFILE,
    get_mock_creators,
)


def test_full_harness_pipeline_with_interrupt():
    """
    Testa o fluxo completo no Harness garantindo que o grafo:
    1. Minera o produto mockado com PVS >= 75
    2. Gera os 5 roteiros e o SEO
    3. Qualifica afiliados com E[Lucro] >= 3x Custo
    4. Trava no interrupt() para aprovação do Telegram
    5. Conclui com sucesso após o mock de aprovação humana
    """
    graph = create_social_commerce_graph(is_test_mode=True)

    # 1. Executa até o ponto de interrupção (Human-in-the-loop)
    state = graph.invoke({"mined_product": MOCK_TRENDING_PRODUCT})

    assert state["pvs_score"] >= 75.0
    assert state["is_product_viable"] is True
    assert len(state["generated_scripts"]) == 5
    assert len(state["rendered_video_paths"]) == 5
    assert len(state["creators_approved_for_sample"]) >= 1
    assert state["current_step"] == "WAITING_TELEGRAM_APPROVAL"

    # 2. Simula o clique do usuário no Telegram: [ ✅ APROVAR ]
    state_after_approval = graph.resume(state, {"human_decision": "APPROVED"})
    assert state_after_approval["is_human_approved"] is True
    assert state_after_approval["current_step"] == "COMPLETED"


def test_harness_pipeline_human_rejection():
    """
    Testa o fluxo quando o administrador rejeita o envio da amostra no Telegram: [ ❌ REJEITAR ]
    Garante que o status final reflete a recusa humana e os itens não são despachados.
    """
    graph = create_social_commerce_graph(is_test_mode=True)

    # Executa até o interrupt
    state = graph.invoke({"mined_product": MOCK_TRENDING_PRODUCT})
    assert state["current_step"] == "WAITING_TELEGRAM_APPROVAL"

    # Simula rejeição no Telegram
    state_after_rejection = graph.resume(state, {"human_decision": "REJECTED"})
    assert state_after_rejection["is_human_approved"] is False
    assert state_after_rejection["current_step"] == "REJECTED_BY_HUMAN"


def test_harness_pipeline_unviable_product_early_exit():
    """
    Testa a interrupção prematura quando o produto possui PVS < 75 ou margem baixa.
    Garante que Squad 2 e Squad 3 não são executados para economizar recursos e evitar desperdício.
    """
    graph = create_social_commerce_graph(is_test_mode=True)

    unviable_product = {
        "name": "Produto Ruim Sem Demanda",
        "category": "Geral",
        "trend_source": "MANUAL",
        "cost_price": 50.00,
        "shipping_cost": 25.00,
        "platform_tax_estimated": 10.00,
        "suggested_price": 60.00,  # Preço menor que custo (prejuízo)
        "sales_growth_7d_pct": -50.0,
        "competitor_ad_longevity_days": 180,
        "average_rating": 2.1,
    }

    state = graph.invoke({"mined_product": unviable_product})

    assert state["is_product_viable"] is False
    assert state["pvs_score"] < 75.0
    assert len(state["generated_scripts"]) == 0
    assert len(state["creators_approved_for_sample"]) == 0
    assert state["current_step"] == "REJECTED_BY_SQUAD1"


def test_database_persistence_during_graph_execution():
    """
    Valida a persistência real dos estados intermediários no banco de dados
    (produtos, roteiros, criadores e fila de aprovação pending_approvals).
    """
    graph = create_social_commerce_graph(is_test_mode=True)
    session_id = "test_persistence_session_99"

    state = graph.invoke({
        "session_id": session_id,
        "mined_product": MOCK_TRENDING_PRODUCT,
    })

    prod_id = state["mined_product"]["id"]

    # 1. Verifica se produto foi salvo no banco
    db_product = db_manager.get_product(prod_id)
    assert db_product is not None
    assert db_product["name"] == MOCK_TRENDING_PRODUCT["name"]

    # 2. Verifica se roteiros foram salvos no banco
    db_scripts = db_manager.get_video_scripts(prod_id)
    assert len(db_scripts) == 5

    # 3. Verifica se registro de aprovação pendente foi criado
    approval_id = state.get("pending_approval_id")
    assert approval_id is not None
    pending_record = db_manager.get_pending_approval(approval_id)
    assert pending_record is not None
    assert pending_record["status"] == "PENDING"

    # 4. Ao aprovar, verifica se status no banco é resolvido
    state_resumed = graph.resume(state, "APPROVED")
    assert state_resumed["current_step"] == "COMPLETED"

    resolved_record = db_manager.get_pending_approval(approval_id)
    assert resolved_record["status"] == "APPROVED"


def test_flesch_score_and_hooks_in_e2e_scripts():
    """
    Verifica que todos os 5 roteiros gerados no fluxo E2E respeitam:
    - Flesch Score >= 75.0
    - Cobrem os 5 tipos da Matriz de Ganchos
    """
    graph = create_social_commerce_graph(is_test_mode=True)
    state = graph.invoke({"mined_product": MOCK_TRENDING_PRODUCT})

    scripts = state["generated_scripts"]
    assert len(scripts) == 5

    hook_types = [s["hook_type"] for s in scripts]
    expected_hooks = [
        "PATTERN_INTERRUPT",
        "NEGATIVITY_BIAS",
        "VISUAL_DEMONSTRATION",
        "OPEN_CURIOSITY",
        "FACTORY_SECRET",
    ]
    for exp in expected_hooks:
        assert exp in hook_types

    for s in scripts:
        assert s["flesch_score"] >= 75.0
        assert len(s["hook_text"]) > 0
        assert len(s["body_text"]) > 0
        assert len(s["cta_text"]) > 0


def test_creator_bayesian_qualification_in_e2e():
    """
    Verifica que os criadores aprovados no fluxo E2E possuem E[Lucro] >= 3x Custo_Amostra
    e pitch de abordagem personalizado.
    """
    graph = create_social_commerce_graph(is_test_mode=True)
    state = graph.invoke({"mined_product": MOCK_TRENDING_PRODUCT})

    approved = state["creators_approved_for_sample"]
    assert len(approved) >= 1

    for creator_res in approved:
        roi = creator_res["roi_analysis"]
        assert roi["qualified_for_sample"] is True
        assert roi["expected_roi_ratio"] >= 3.0
        assert creator_res["pitch"] is not None
        assert len(creator_res["pitch"]["full_pitch_message"]) > 50
