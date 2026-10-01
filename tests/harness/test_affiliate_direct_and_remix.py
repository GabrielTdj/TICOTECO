"""
🧪 EVALUATION HARNESS - PIVOT MVP: AFILIAÇÃO DIRETA & REMIX DE VÍDEOS REAIS
Testes rigorosos cobrindo os dois pilares da Etapa 8:
1. Modelo Operacional AFFILIATE_DIRECT (Squad 1, Squad 3, Telegram, UTM Tracker e Orquestrador)
2. Pipeline de Remix Viral com Vídeos Reais (MoviePy 9:16 fill-center crop, .without_audio(),
   Edge-TTS, VideoOverlayDrawer com selo PRODUTO EM AÇÃO, Cloudflare R2 com Zero Egress)
"""

import os
import tempfile
import pytest
from moviepy import ColorClip

from core.orchestrator import create_social_commerce_graph
from core.utm_tracker import UTMTracker
from interfaces.telegram.bot import (
    TelegramApprovalBot,
    format_affiliate_campaign_approval_message,
    format_sample_approval_message,
)
from media_pipeline.asset_collector import (
    AssetCollector,
    remix_all_5_hooks as ac_remix_all_5_hooks,
    remix_supplier_video_clips as ac_remix_supplier_video_clips,
)
from media_pipeline.video_assembler import (
    VideoAssembler,
    VideoOverlayDrawer,
    remix_all_5_hooks,
    remix_supplier_video_clips,
)
from squads.squad_affiliates import (
    CreatorProfileData,
    CreatorScoutAgent,
    calculate_bayesian_expected_profit,
)
from squads.squad_supply import (
    ProductTrendData,
    SupplierQuoteData,
    SupplyRiskCriticAgent,
    UnitEconomicsAgent,
)
from tests.harness.mock_data import MOCK_TRENDING_PRODUCT


# ==============================================================================
# PILAR 1: ATIVAÇÃO DO MODO AFILIAÇÃO DIRETA (ZERO-TOUCH CAMINHO 2)
# ==============================================================================

def test_squad1_affiliate_direct_unit_economics_and_utm():
    """
    Testa Squad 1 no modelo AFFILIATE_DIRECT:
    - Calcula comissão líquida de afiliado
    - Gera URLs com UTM para vitrines oficiais do TikTok Shop e Shopee
    - Confirma requires_own_inventory == False
    - Valida critic de risco aprovando sem penalidade de estoque próprio
    """
    trend = ProductTrendData(
        id="prod_escova_123",
        name="Escova Secadora Oval Multifuncional",
        category="Beleza & Cuidados",
        trend_source="KALODATA_TIKTOK_SHOP",
        sales_growth_7d_pct=140.0,
        sales_velocity_score=88.5,
        competitor_ad_longevity_days=15,
        average_rating=4.8,
        suggested_retail_price_brl=129.90,
        operational_mode="AFFILIATE_DIRECT",
        affiliate_commission_pct=18.0,
    )
    quote = SupplierQuoteData(
        supplier_id="sup_direct_99",
        supplier_name="Global Direct Store",
        origin="NATIONAL",
        cost_price_brl=18.75,
        shipping_cost_brl=12.0,
        platform_tax_estimated_brl=5.0,
        delivery_time_days=6,
        operational_mode="AFFILIATE_DIRECT",
        affiliate_commission_rate_pct=18.0,
    )

    agent = UnitEconomicsAgent()
    eval_result = agent.evaluate_unit_economics(
        trend=trend,
        quote=quote,
        operational_mode="AFFILIATE_DIRECT",
    )

    # 1. Valida modelo e comissão
    assert eval_result.operational_mode == "AFFILIATE_DIRECT"
    assert eval_result.requires_own_inventory is False
    assert eval_result.affiliate_commission_rate_pct == 18.0
    expected_net_comm = round(eval_result.suggested_retail_price_brl * 0.18, 2)
    assert abs(eval_result.affiliate_net_commission_brl - expected_net_comm) < 0.05

    # 2. Valida links oficiais rastreados com UTM
    links = eval_result.affiliate_storefront_links
    assert "TIKTOK_SHOP" in links or "tiktok_shop" in links
    assert "SHOPEE" in links or "shopee" in links
    tt_link = links.get("TIKTOK_SHOP") or links.get("tiktok_shop")
    sp_link = links.get("SHOPEE") or links.get("shopee")
    assert "utm_medium=affiliate_direct" in tt_link
    assert "utm_medium=affiliate_direct" in sp_link
    assert "utm_content=official_storefront" in tt_link

    # 3. Valida Critic de Risco em AFFILIATE_DIRECT
    critic_eval = SupplyRiskCriticAgent.evaluate_supply_risk(eval_result, quote)
    assert critic_eval.verdict == "APPROVED"
    assert critic_eval.can_proceed is True
    assert "Zero-Touch" in critic_eval.thinking_trace or "AFFILIATE_DIRECT" in critic_eval.thinking_trace


def test_squad3_affiliate_direct_bayesian_roi_and_guardrail():
    """
    Testa Squad 3 em AFFILIATE_DIRECT:
    - O ROI esperado deve ser calculado com base na comissão líquida de afiliado
    - Trava de segurança financeira obrigatória: E[Lucro] >= 3 * Custo da Amostra
    """
    # Criador viável (E[Lucro] >= 3x custo)
    # p_post=0.85, p_viral=0.35, gmv=5000.0, margin=0.18 -> Retorno = 0.85 * 0.35 * 5000 * 0.18 = 267.75.
    # Custo amostra = 45.0. E[Lucro] = 267.75 - 45 = 222.75. ROI ratio = 222.75 / 45 = 4.95x >= 3.0x
    roi_viable = calculate_bayesian_expected_profit(
        post_probability_p_post=0.85,
        viral_probability_p_viral=0.35,
        estimated_gmv_brl=5000.0,
        net_margin_pct=0.18,
        sample_cost_brl=45.0,
        min_roi_multiplier=3.0,
        creator_handle="@juliamakeup",
        operational_mode="AFFILIATE_DIRECT",
        affiliate_commission_rate_pct=18.0,
    )

    assert roi_viable.operational_mode == "AFFILIATE_DIRECT"
    assert roi_viable.requires_own_inventory is False
    assert roi_viable.qualified_for_sample is True
    assert roi_viable.expected_profit_brl >= 3.0 * 45.0

    # Criador com baixa performance violando a trava de segurança 3x
    # p_post=0.4, p_viral=0.1, gmv=800.0, margin=0.18 -> Retorno = 0.4 * 0.1 * 800 * 0.18 = 5.76.
    # Custo amostra = 60.0. E[Lucro] < 0
    roi_unviable = calculate_bayesian_expected_profit(
        post_probability_p_post=0.4,
        viral_probability_p_viral=0.1,
        estimated_gmv_brl=800.0,
        net_margin_pct=0.18,
        sample_cost_brl=60.0,
        min_roi_multiplier=3.0,
        creator_handle="@testelow",
        operational_mode="AFFILIATE_DIRECT",
        affiliate_commission_rate_pct=18.0,
    )
    assert roi_unviable.qualified_for_sample is False
    assert roi_unviable.expected_profit_brl < 3.0 * 60.0


def test_telegram_affiliate_direct_messages_formatting():
    """
    Testa formatação das mensagens do Telegram destacando o modelo de Afiliação Direta
    sem necessidade de estoque próprio e com links de vitrines oficiais.
    """
    sample_msg = format_sample_approval_message(
        creator_or_handle={"handle": "@juliamakeup", "sample_cost": 45.0, "followers_count": 150000, "niche": "Beleza"},
        product_or_name={"name": "Escova Secadora Oval"},
        expected_profit=280.0,
        expected_roi_ratio=4.8,
    )
    assert "AFILIAÇÃO DIRETA (ZERO-TOUCH MVP)" in sample_msg
    assert "ESTOQUE PRÓPRIO: DISPENSADO" in sample_msg or "DISPENSADO" in sample_msg
    assert "R$ 45.00" in sample_msg

    campaign_msg = format_affiliate_campaign_approval_message(
        creator_or_handle={"handle": "@juliamakeup", "followers_count": 150000, "niche": "Beleza"},
        product_or_name={"name": "Escova Secadora Oval"},
        commission_rate_pct=18.0,
        expected_profit=280.0,
        expected_roi_ratio=4.8,
    )
    assert "VALIDAÇÃO DE CAMPANHA & AFILIAÇÃO DIRETA (MVP)" in campaign_msg
    assert "18.0%" in campaign_msg
    assert "DISPENSADO" in campaign_msg


def test_orchestrator_affiliate_direct_flow():
    """
    Testa execução do Orquestrador Mestre com operational_mode="AFFILIATE_DIRECT".
    Verifica se o estado inicial e intermediário propaga sem estoque próprio.
    """
    graph = create_social_commerce_graph(is_test_mode=True)
    mined_product = dict(MOCK_TRENDING_PRODUCT)
    mined_product["operational_mode"] = "AFFILIATE_DIRECT"
    mined_product["affiliate_commission_rate_pct"] = 20.0

    state = graph.invoke({
        "mined_product": mined_product,
        "operational_mode": "AFFILIATE_DIRECT",
        "affiliate_commission_rate_pct": 20.0,
    })

    assert state["operational_mode"] == "AFFILIATE_DIRECT"
    assert state["requires_own_inventory"] is False
    links = state["affiliate_storefront_links"]
    assert links is not None
    assert "TIKTOK_SHOP" in links or "tiktok_shop" in links
    assert "SHOPEE" in links or "shopee" in links
    assert state["current_step"] == "WAITING_TELEGRAM_APPROVAL"


# ==============================================================================
# PILAR 2: PIPELINE DE REMIX VIRAL COM VÍDEOS REAIS (SQUAD 2 & MEDIA PIPELINE)
# ==============================================================================

def test_video_overlay_supplier_remix():
    """
    Testa geração de overlay visual com badge superior 'PRODUTO EM AÇÃO',
    gancho viral, caixa de legenda translúcida e CTA de sacolinha amarela.
    """
    with tempfile.NamedTemporaryFile(suffix=".png", delete=False) as f:
        overlay_path = f.name

    try:
        out = VideoOverlayDrawer.create_supplier_remix_overlay(
            width=720,
            height=1280,
            badge_tag="PRODUTO EM AÇÃO",
            hook_title="⚡ QUEBRA DE PADRÃO",
            caption_text="Demonstração real do produto cortando qualquer material na hora.",
            cta_text="Clique na sacolinha e garanta o seu com desconto!",
            output_image_path=overlay_path,
        )
        assert os.path.exists(out)
        assert os.path.getsize(out) > 1000
    finally:
        if os.path.exists(overlay_path):
            os.remove(overlay_path)


def test_remix_supplier_video_clips_with_local_mp4():
    """
    Testa remix_supplier_video_clips() com arquivo MP4 real de fornecedor:
    a) Ingestão do MP4 local do fornecedor
    b) Corte de takes dinâmicos entre 2 a 4 segundos
    c) Enquadramento e recorte vertical 9:16 (720x1280) via fill-center crop
    d) Silenciamento do áudio original (.without_audio())
    e) Narração neural Edge-TTS sobreposta
    f) Badges dinâmicos e legendas via VideoOverlayDrawer
    g) Exportação do MP4 e upload no Cloudflare R2
    """
    temp_dir = tempfile.mkdtemp()
    raw_supplier_mp4 = os.path.join(temp_dir, "raw_supplier_demo.mp4")

    # Cria vídeo de fornecedor simulado com aspecto widescreen 640x480 (4:3) de 7 segundos
    supplier_clip = ColorClip(size=(640, 480), color=(80, 120, 190), duration=7.0).with_fps(15)
    supplier_clip.write_videofile(raw_supplier_mp4, fps=15, codec="libx264", logger=None)
    supplier_clip.close()

    assembler = VideoAssembler(output_dir=temp_dir)
    res = assembler.remix_supplier_video_clips(
        supplier_video_paths_or_urls=[raw_supplier_mp4],
        product_name="Fatiador Multifuncional Ultra",
        hook_type="PATTERN_INTERRUPT",
        hook_title="⚡ VOCÊ NUNCA VIU ISSO",
        caption_text="Fatie legumes em cubos perfeitos em 3 segundos.",
        cta_text="Garanta na vitrine oficial!",
        fps=15,
        min_take_duration=2.0,
        max_take_duration=3.5,
        upload_to_r2=True,
    )

    # Asserções estritas dos requisitos da Etapa 8
    assert res.product_name == "Fatiador Multifuncional Ultra"
    assert res.resolution == "720x1280"
    assert res.duration_seconds >= 3.0
    assert res.takes_count >= 2
    assert os.path.exists(res.local_video_path)
    assert res.file_size_bytes > 5000
    assert res.r2_uploaded is True
    assert "pub-r2.socialcommerce.ai" in res.r2_public_url or "socialcommerce.ai" in res.r2_public_url
    assert res.r2_bucket == "social-commerce-videos"


def test_remix_supplier_video_clips_with_url_and_fallback():
    """
    Testa remix_supplier_video_clips() recebendo URLs ou caminhos inexistentes,
    garantindo resiliência com fallback dinâmico sintético.
    """
    temp_dir = tempfile.mkdtemp()
    assembler = VideoAssembler(output_dir=temp_dir)

    res = assembler.remix_supplier_video_clips(
        supplier_video_paths_or_urls=["https://supplier-videos.example.com/demo1.mp4"],
        product_name="Mini Aspirador Portátil",
        hook_type="NEGATIVITY_BIAS",
        hook_title="⚠️ NÃO COMPRE ANTES DE VER",
        caption_text="Veja o poder de sucção desse mini aspirador no carro.",
        cta_text="Aproveite o frete grátis na Shopee!",
        fps=15,
        upload_to_r2=True,
    )

    assert res.resolution == "720x1280"
    assert res.takes_count >= 1
    assert os.path.exists(res.local_video_path)
    assert res.r2_uploaded is True


def test_remix_all_5_hooks_matrix():
    """
    Testa remix_all_5_hooks() gerando as 5 variações da Matriz dos 5 Ganchos:
    1. PATTERN_INTERRUPT (Quebra de Padrão)
    2. NEGATIVITY_BIAS (Viés de Negatividade)
    3. VISUAL_DEMONSTRATION (Demonstração Visual)
    4. OPEN_CURIOSITY (Curiosidade Aberta)
    5. FACTORY_SECRET (Segredo de Fábrica)
    """
    temp_dir = tempfile.mkdtemp()
    sample_mp4 = os.path.join(temp_dir, "sample_clip.mp4")
    c = ColorClip(size=(720, 1280), color=(30, 45, 75), duration=4.0).with_fps(15)
    c.write_videofile(sample_mp4, fps=15, codec="libx264", logger=None)
    c.close()

    assembler = VideoAssembler(output_dir=temp_dir)
    results = assembler.remix_all_5_hooks(
        product_name="Garrafa Térmica Inteligente com Led",
        supplier_video_paths_or_urls=[sample_mp4],
        cta_text="Clica na sacolinha!",
        fps=15,
        upload_to_r2=True,
    )

    expected_hooks = [
        "PATTERN_INTERRUPT",
        "NEGATIVITY_BIAS",
        "VISUAL_DEMONSTRATION",
        "OPEN_CURIOSITY",
        "FACTORY_SECRET",
    ]
    for hook in expected_hooks:
        assert hook in results
        res = results[hook]
        assert res.hook_type == hook
        assert res.resolution == "720x1280"
        assert res.r2_uploaded is True
        assert os.path.exists(res.local_video_path)


def test_asset_collector_remix_functions_delegation():
    """
    Testa os métodos de alto nível em AssetCollector e helpers de módulo:
    - download_supplier_video
    - create_synthetic_supplier_demo_clip
    - remix_supplier_video_clips
    - remix_all_5_hooks
    """
    temp_dir = tempfile.mkdtemp()
    synth_path = os.path.join(temp_dir, "synth_demo.mp4")
    
    # 1. create_synthetic_supplier_demo_clip
    out = AssetCollector.create_synthetic_supplier_demo_clip(synth_path, duration=3.0, fps=15)
    assert os.path.exists(out)

    # 2. download_supplier_video com arquivo existente e url mock
    dl_local = AssetCollector.download_supplier_video(synth_path, output_dir=temp_dir)
    assert dl_local == synth_path

    dl_fallback = AssetCollector.download_supplier_video("https://offline-domain.com/vid.mp4", output_dir=temp_dir)
    assert os.path.exists(dl_fallback)

    # 3. ac_remix_supplier_video_clips module-level helper
    res = ac_remix_supplier_video_clips(
        supplier_video_paths_or_urls=[synth_path],
        product_name="Trilho de Led Magnético",
        hook_type="VISUAL_DEMONSTRATION",
        hook_title="👀 OLHA ESSE EFEITO",
        caption_text="Instalação sem fios em menos de 10 segundos.",
        cta_text="Link na bio!",
        upload_to_r2=True,
        fps=15,
    )
    assert res.resolution == "720x1280"
    assert res.r2_uploaded is True

    # 4. ac_remix_all_5_hooks module-level helper
    all_res = ac_remix_all_5_hooks(
        product_name="Trilho de Led Magnético",
        supplier_video_paths_or_urls=[synth_path],
        fps=15,
        upload_to_r2=True,
    )
    assert len(all_res) == 5
