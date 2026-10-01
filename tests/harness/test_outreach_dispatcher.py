"""
🧪 EVALUATION HARNESS - OUTREACH DISPATCHER & CREATOR KIT
Validação da geração de mensagens de pitch, roteiros e hashtags personalizadas.
"""

from squads.outreach_dispatcher import OutreachDispatcher, CreatorOutreachPackage


def test_generate_hashtag_pyramid():
    """Testa a geração da pirâmide de hashtags de 3 níveis."""
    pyramid = OutreachDispatcher.generate_hashtag_pyramid(
        product_name="Mini Selador Térmico",
        niche="Casa e Cozinha",
    )

    assert len(pyramid.macro_trends) > 0
    assert "#achadinhos" in pyramid.macro_trends
    assert len(pyramid.niche_community) > 0
    assert any("cozinha" in tag or "casa" in tag for tag in pyramid.niche_community)
    assert len(pyramid.product_intent) > 0
    assert len(pyramid.get_all_flattened()) >= 8


def test_create_creator_package_complete():
    """Testa a montagem completa do Kit do Criador e mensagem de abordagem."""
    creator = {
        "handle": "@casaorganizadinha",
        "niche": "Organização de Casa",
        "followers_count": 48500,
        "sample_cost_brl": 30.00,
        "expected_profit_brl": 733.09,
        "expected_roi_ratio": 24.44,
    }

    product = {
        "id": "prod_selador_01",
        "name": "Mini Selador Térmico Portátil",
    }

    pkg = OutreachDispatcher.create_creator_package(
        creator=creator,
        product=product,
        product_base_url="https://loja.com/selador",
    )

    assert isinstance(pkg, CreatorOutreachPackage)
    assert pkg.creator_handle == "@casaorganizadinha"
    assert "Casaorganizadinha" in pkg.direct_message_pitch or "Casa" in pkg.direct_message_pitch
    assert "100% de presente" in pkg.direct_message_pitch
    assert pkg.recommended_3s_hook
    assert pkg.tracked_bio_link.startswith("https://buy.socialcommerce.ai/r/")
    assert pkg.tracked_cart_link.startswith("https://buy.socialcommerce.ai/r/")
    assert "KIT DO CRIADOR" in pkg.full_briefing_card
