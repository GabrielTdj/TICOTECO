"""
🧪 EVALUATION HARNESS - SQUAD 2 (MÍDIA, ROTEIROS & SEO OMNICHANNEL)
Validação da Matriz dos 5 Ganchos, Flesch Reading Score > 75 e SEO Multicanal.
"""

import pytest
from squads.squad_media import (
    calculate_flesch_score_pt,
    count_syllables_pt,
    HookAndScriptwriterAgent,
    MultiPlatformSEOAgent,
    process_squad_media_generation,
    ScriptItem,
)
from tests.harness.mock_data import MOCK_TRENDING_PRODUCT


def test_flesch_score_pt_calculation():
    """
    Testa o algoritmo de legibilidade Flesch adaptado para Português.
    Textos simples e diretos devem pontuar alto (> 75), enquanto textos acadêmicos pontuam baixo.
    """
    # 1. Frase simples, direta e de fácil leitura (Sistema 1)
    simple_text = "Olha esse mini selador de embalagens. É super fácil de usar. Fecha tudo na hora."
    score_simple = calculate_flesch_score_pt(simple_text)
    assert score_simple >= 75.0

    # 2. Texto complexo e formal (Sistema 2)
    complex_text = "A contextualização contemporânea dos mecanismos hermeneuticamente estabelecidos preconiza a indispensabilidade de diretrizes socioeconômicas estruturantes."
    score_complex = calculate_flesch_score_pt(complex_text)
    assert score_complex < 40.0


def test_5_hooks_matrix_presence_and_types():
    """
    Garante a presença obrigatória dos 5 ângulos neurolinguísticos da Matriz dos 5 Ganchos.
    """
    agent = HookAndScriptwriterAgent()
    matrix = agent.generate_5_hooks_matrix(
        product_name="Mini Selador Térmico Portátil",
        category="Cozinha",
    )

    assert len(matrix.scripts) == 5

    expected_hook_types = {
        "PATTERN_INTERRUPT",
        "NEGATIVITY_BIAS",
        "VISUAL_DEMONSTRATION",
        "OPEN_CURIOSITY",
        "FACTORY_SECRET",
    }

    generated_types = {s.hook_type for s in matrix.scripts}
    assert generated_types == expected_hook_types


def test_all_scripts_meet_flesch_score_guardrail():
    """
    Critério rígido de qualidade: 100% dos roteiros gerados DEVEM pontuar Flesch > 75.
    """
    agent = HookAndScriptwriterAgent()
    matrix = agent.generate_5_hooks_matrix(
        product_name="Mini Selador Térmico Portátil",
        category="Cozinha",
    )

    for script in matrix.scripts:
        assert script.flesch_score >= 75.0
        assert script.estimated_duration_seconds >= 15
        assert script.estimated_duration_seconds <= 45
        assert len(script.hook_text) > 0
        assert len(script.body_text) > 0
        assert len(script.cta_text) > 0


def test_omnichannel_seo_generation():
    """
    Valida a geração de metadados para os 4 canais simultâneos (3 estratégias):
    - Mercado Livre: Busca Ativa (Título <= 60 chars)
    - TikTok Shop / Shopee: Emoção e Impulso (Hashtags e Gatilhos de Escassez)
    - YouTube Shopping: Evergreen (Timestamps e Links de Afiliados)
    """
    seo_agent = MultiPlatformSEOAgent()
    seo = seo_agent.generate_omnichannel_seo(
        product_name="Mini Selador Térmico",
        category="Cozinha & Utilidades",
        suggested_price=79.90,
    )

    # 1. Mercado Livre
    assert len(seo.mercado_livre.title) <= 60
    assert len(seo.mercado_livre.bullet_points) >= 3
    assert "Mini Selador Térmico" in seo.mercado_livre.title
    assert len(seo.mercado_livre.search_keywords) >= 3

    # 2. TikTok Shop & Shopee
    assert "#achadinhos" in seo.tiktok_shopee.viral_hashtags
    assert len(seo.tiktok_shopee.viral_title) > 0
    assert "sacolinha" in seo.tiktok_shopee.pinned_comment_cta.lower()

    # 3. YouTube Shopping
    assert "00:00" in seo.youtube_shopping.description_with_timestamps
    assert len(seo.youtube_shopping.youtube_tags) >= 3


def test_squad2_end_to_end_pipeline():
    """
    Executa o pipeline completo do Squad 2 com o produto mockado.
    """
    output = process_squad_media_generation(
        product_name=MOCK_TRENDING_PRODUCT["name"],
        category=MOCK_TRENDING_PRODUCT["category"],
        suggested_price=MOCK_TRENDING_PRODUCT["suggested_price"],
    )

    assert len(output.script_matrix.scripts) == 5
    assert output.seo_package.mercado_livre.channel == "MERCADO_LIVRE"
    assert output.seo_package.tiktok_shopee.channel == "TIKTOK_SHOP_SHOPEE"
    assert output.seo_package.youtube_shopping.channel == "YOUTUBE_SHOPPING"
