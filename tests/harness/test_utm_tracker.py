"""
🧪 EVALUATION HARNESS - RASTREAMENTO DE LINKS & UTMS
Validação da geração determinística de links com UTMs e atribuição de criador e gancho.
"""

from core.utm_tracker import UTMTracker, UTMParameters


def test_build_tracked_url():
    """Testa a injeção de parâmetros UTM em uma URL de produto."""
    base_url = "https://shopee.com.br/product/123456/7891011"
    params = UTMParameters(
        utm_source="tiktok",
        utm_medium="short_video_cart",
        utm_campaign="prod_mini_selador",
        utm_content="hook_pattern_interrupt",
        creator_handle="@casaorganizadinha",
        product_id="prod_01",
    )

    tracked_url = UTMTracker.build_tracked_url(base_url, params)
    
    assert "utm_source=tiktok" in tracked_url
    assert "utm_medium=short_video_cart" in tracked_url
    assert "utm_campaign=prod_mini_selador" in tracked_url
    assert "utm_content=hook_pattern_interrupt" in tracked_url
    assert "ref_creator=casaorganizadinha" in tracked_url
    assert "ref_product=prod_01" in tracked_url


def test_generate_creator_hook_links_all_5_hooks():
    """Testa a geração dos 5 links individuais por gancho mais o link da bio."""
    links = UTMTracker.generate_creator_hook_links(
        product_url="https://loja.com/produto/mini-selador",
        product_name="Mini Selador Térmico",
        product_id="prod_selador_99",
        creator_handle="@achadinhosda_mari",
        platform="TIKTOK",
    )

    assert "MAIN_BIO_LINK" in links
    assert "PATTERN_INTERRUPT" in links
    assert "NEGATIVITY_BIAS" in links
    assert "VISUAL_DEMONSTRATION" in links
    assert "OPEN_CURIOSITY" in links
    assert "FACTORY_SECRET" in links

    # Verifica o link de um gancho específico
    hook_link = links["PATTERN_INTERRUPT"]
    assert hook_link.creator_handle == "achadinhosda_mari"
    assert "hook_pattern_interrupt" in hook_link.tracked_url
    assert hook_link.short_url.startswith("https://buy.socialcommerce.ai/r/")


def test_parse_tracking_from_url():
    """Testa o parsing de uma URL rastreada para atribuição de receita."""
    url = "https://loja.com/checkout?utm_source=tiktok&utm_medium=short_video_cart&utm_campaign=prod_123&ref_creator=mari_achadinhos&ref_product=prod_123"
    parsed = UTMTracker.parse_tracking_from_url(url)

    assert parsed["utm_source"] == "tiktok"
    assert parsed["creator_handle"] == "mari_achadinhos"
    assert parsed["product_id"] == "prod_123"
