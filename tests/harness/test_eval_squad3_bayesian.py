"""
🧪 EVALUATION HARNESS - SQUAD 3: AFILIADOS & ROI BAYESIANO
Validação determinística do cálculo do Valor Esperado E[Lucro], Trava de Segurança Financeira (3x Custo),
geração de pitches personalizados e avaliação do pool de criadores mockados.
"""

import json
import pytest
from unittest.mock import patch, MagicMock
from squads.squad_affiliates import (
    CreatorProfileData,
    BayesianROIAnalysis,
    PersonalizedPitchGenerator,
    CreatorScoutAgent,
    BayesianOutreachAgent,
    TikTokScraperApiClient,
    calculate_bayesian_expected_profit,
    AffiliateRiskCriticAgent,
)
from tests.harness.mock_data import get_mock_creators, MOCK_CREATOR_PROFILE


def test_bayesian_expected_profit_calculation_exact():
    """
    Testa a acurácia matemática da fórmula do E[Lucro] com precisão decimal:
    Retorno_Bruto = P_Post * P_Viral * GMV * Margem
    E[Lucro] = Retorno_Bruto - Custo_Amostra
    """
    # Dados de teste: Casa Organizadinha
    p_post = 0.85
    p_viral = 0.35
    gmv = 4500.00
    margin = 0.57
    sample_cost = 30.00

    result = calculate_bayesian_expected_profit(
        post_probability_p_post=p_post,
        viral_probability_p_viral=p_viral,
        estimated_gmv_brl=gmv,
        net_margin_pct=margin,
        sample_cost_brl=sample_cost,
        min_roi_multiplier=3.0,
        creator_handle="@casaorganizadinha",
    )

    # Retorno Bruto esperado: 0.85 * 0.35 * 4500 * 0.57 = 763.0875 -> 763.09
    assert result.gross_expected_return_brl == pytest.approx(763.09, abs=0.05)
    # E[Lucro]: 763.09 - 30.00 = 733.09
    assert result.expected_profit_brl == pytest.approx(733.09, abs=0.05)
    # ROI Ratio: 733.09 / 30.00 = 24.44x
    assert result.expected_roi_ratio == pytest.approx(24.44, abs=0.1)
    # Trava de segurança (733.09 >= 3 * 30 = 90) -> Aprovado
    assert result.qualified_for_sample is True
    assert result.rejection_reason is None


def test_financial_safety_guardrail_rejection():
    """
    Testa a trava de segurança financeira obrigatória:
    Criador com E[Lucro] < 3 * Custo_Amostra DEVE ser rejeitado.
    """
    # Criador inativo/baixo engajamento: Lucca
    p_post = 0.20
    p_viral = 0.02
    gmv = 150.00
    margin = 0.57
    sample_cost = 30.00

    result = calculate_bayesian_expected_profit(
        post_probability_p_post=p_post,
        viral_probability_p_viral=p_viral,
        estimated_gmv_brl=gmv,
        net_margin_pct=margin,
        sample_cost_brl=sample_cost,
        min_roi_multiplier=3.0,
        creator_handle="@vlogdolucca_inativo",
    )

    # Retorno Bruto: 0.20 * 0.02 * 150 * 0.57 = 0.34
    assert result.gross_expected_return_brl < 1.0
    # E[Lucro]: ~ 0.34 - 30.00 = -29.66
    assert result.expected_profit_brl < 0.0
    # Trava de segurança DEVE rejeitar
    assert result.qualified_for_sample is False
    assert result.rejection_reason is not None
    assert "abaixo da trava de segurança financeira" in result.rejection_reason


def test_financial_safety_boundary_conditions():
    """
    Testa condições de contorno da trava de 3.0x:
    - 2.99x Custo -> REJEITADO
    - 3.00x Custo -> APROVADO
    """
    sample_cost = 50.00
    # 1. Caso 2.9x: Gross = 50 + (2.9 * 50) = 195.00 -> E[Lucro] = 145.00 (< 150.00)
    # P_Post * P_Viral * GMV * Margem = 195.00
    res_below = calculate_bayesian_expected_profit(
        post_probability_p_post=1.0,
        viral_probability_p_viral=1.0,
        estimated_gmv_brl=390.00,
        net_margin_pct=0.50,  # 390 * 0.5 = 195.00 Gross -> E[Lucro] = 145.00
        sample_cost_brl=sample_cost,
        min_roi_multiplier=3.0,
    )
    assert res_below.expected_profit_brl == 145.00
    assert res_below.expected_roi_ratio == 2.90
    assert res_below.qualified_for_sample is False

    # 2. Caso 3.0x exato: Gross = 50 + (3.0 * 50) = 200.00 -> E[Lucro] = 150.00
    res_exact = calculate_bayesian_expected_profit(
        post_probability_p_post=1.0,
        viral_probability_p_viral=1.0,
        estimated_gmv_brl=400.00,
        net_margin_pct=0.50,  # 400 * 0.5 = 200.00 Gross -> E[Lucro] = 150.00
        sample_cost_brl=sample_cost,
        min_roi_multiplier=3.0,
    )
    assert res_exact.expected_profit_brl == 150.00
    assert res_exact.expected_roi_ratio == 3.00
    assert res_exact.qualified_for_sample is True


def test_personalized_pitch_generation_structure():
    """
    Testa a geração de mensagens de abordagem fria personalizadas.
    Garante presença de elementos de copywriting de alta conversão.
    """
    creator = CreatorProfileData(
        handle="@casaorganizadinha",
        creator_name="Juliana Santos",
        platform="TIKTOK",
        followers_count=48500,
        average_video_views=62000,
        engagement_rate_pct=8.4,
        niche="Organização Doméstica & Cozinha",
        compliance_score=0.98,
        post_probability_p_post=0.85,
        viral_probability_p_viral=0.35,
        estimated_gmv_brl=4500.00,
        net_margin_pct=0.57,
        sample_cost_brl=30.00,
    )

    pitch = PersonalizedPitchGenerator.generate_pitch(
        creator=creator,
        product_name="Mini Selador Térmico Portátil",
        highlight_feature="vedação rápida de sacos de comida",
        custom_commission_pct=15.0,
    )

    assert pitch.creator_handle == "@casaorganizadinha"
    assert "Juliana" in pitch.subject_or_hook or "Juliana" in pitch.full_pitch_message
    assert "Mini Selador Térmico Portátil" in pitch.product_name
    assert "organização" in pitch.personalized_compliment.lower() or "organização" in pitch.full_pitch_message.lower()
    assert "100% grátis" in pitch.value_proposition or "100% grátis" in pitch.full_pitch_message
    assert "15%" in pitch.commission_offer
    assert "CEP" in pitch.call_to_action
    assert len(pitch.full_pitch_message) > 100


def test_creator_scout_filtering():
    """
    Testa o agente Creator Scout na filtragem prévia de candidatos por tamanho e engajamento.
    """
    scout = CreatorScoutAgent(min_followers=10000, min_engagement_rate=3.0)
    mock_list = get_mock_creators()

    candidates = scout.filter_candidates(mock_list, target_niche="cozinha")
    assert len(candidates) >= 1
    for c in candidates:
        assert c.followers_count >= 10000
        assert c.engagement_rate_pct >= 3.0
        assert c.compliance_score >= 0.5


def test_squad3_full_pool_evaluation_with_mock_creators():
    """
    Testa a execução completa do Squad 3 com a lista de criadores mockados.
    Garante que criadores de alto ROI são qualificados com pitch e os de baixo ROI são rejeitados.
    """
    agent = BayesianOutreachAgent(min_roi_multiplier=3.0)
    mock_creators = get_mock_creators()

    output = agent.process_creators_pool(
        creators=mock_creators,
        product_name="Mini Selador Térmico Portátil",
    )

    assert output.evaluated_creators_count == 3
    # 2 criadores qualificados (@casaorganizadinha, @achadinhosda_mari), 1 rejeitado (@vlogdolucca_inativo)
    assert output.qualified_creators_count == 2
    assert len(output.qualified_for_sample) == 2

    # Verifica os qualificados
    handles_qualified = [res.creator.handle for res in output.qualified_for_sample]
    assert "@casaorganizadinha" in handles_qualified
    assert "@achadinhosda_mari" in handles_qualified
    assert "@vlogdolucca_inativo" not in handles_qualified

    # Verifica se os qualificados possuem pitch gerado
    for q in output.qualified_for_sample:
        assert q.pitch is not None
        assert q.pitch.full_pitch_message != ""
        assert q.roi_analysis.expected_roi_ratio >= 3.0

    # Verifica métricas consolidadas
    assert output.total_sample_investment_brl == 60.00  # 2 * 30.00
    assert output.total_expected_profit_brl > 1000.00
    assert "Squad 3 avaliou 3 criadores" in output.summary


def test_creator_scout_dynamic_discovery_by_niche():
    """
    Testa a prospecção dinâmica de criadores contextualizada ao nicho do produto:
    - Garante que produtos de Beleza prospectam criadores de beleza/skincare
    - Garante que produtos de Tecnologia prospectam criadores de tech/setup
    - Garante que todos os criadores atendem às métricas de ROI e conformidade
    """
    # 1. Prospecção para produto de Beleza
    creators_beauty = CreatorScoutAgent.scout_creators_for_product(
        product_name="Escova Secadora Oval Multifuncional",
        category="Beleza e Cuidados Pessoais",
        target_niches=["Skincare", "Dicas de Beleza"],
        count=2,
    )
    assert len(creators_beauty) == 2
    for c in creators_beauty:
        assert isinstance(c, CreatorProfileData)
        assert c.handle.startswith("@")
        assert c.followers_count >= 10000
        assert c.engagement_rate_pct >= 5.0

    # 2. Prospecção para produto de Tecnologia
    creators_tech = CreatorScoutAgent.scout_creators_for_product(
        product_name="Luminária Inteligente LED Sensor de Presença",
        category="Iluminação e Tecnologia",
        target_niches=["Setup Gamer", "Quarto Gamer"],
        count=2,
    )
    assert len(creators_tech) == 2
    for c in creators_tech:
        assert isinstance(c, CreatorProfileData)
        assert c.handle.startswith("@")
        assert c.followers_count >= 10000


def test_search_creators_by_niche_with_mock_rapidapi():
    """Valida a busca real por nicho consumindo posts da API do TikTok via RapidAPI e extraindo métricas reais."""
    mock_posts = [
        {
            "author": {
                "unique_id": "achadinhos_da_carol",
                "nickname": "Carol Achados",
                "follower_count": 65000,
                "sec_uid": "sec_uid_carol_123",
            },
            "statistics": {
                "play_count": 82000,
                "digg_count": 6400,
                "comment_count": 310,
            },
        },
        {
            "author": {
                "unique_id": "achadinhos_da_carol",
                "nickname": "Carol Achados",
                "follower_count": 65000,
                "sec_uid": "sec_uid_carol_123",
            },
            "statistics": {
                "play_count": 94000,
                "digg_count": 7100,
                "comment_count": 420,
            },
        },
        {
            "author": {
                "unique_id": "dicas_de_casa_br",
                "nickname": "Lucas Dicas de Casa",
                "follower_count": 42000,
                "sec_uid": "sec_uid_lucas_456",
            },
            "statistics": {
                "play_count": 45000,
                "digg_count": 3200,
                "comment_count": 180,
            },
        },
    ]

    with patch.object(TikTokScraperApiClient, "get_hashtag_posts", return_value=mock_posts):
        creators = CreatorScoutAgent.search_creators_by_niche(
            hashtag="#achadinhos",
            limit=2,
            sample_cost_brl=30.0,
            net_margin_pct=0.57,
            unit_price_brl=79.90,
        )

    assert len(creators) == 2

    # Verifica Carol Achados
    carol = next((c for c in creators if "carol" in c.handle), None)
    assert carol is not None
    assert carol.followers_count == 65000
    assert carol.average_video_views == 88000  # Média de (82000 + 94000) / 2
    assert carol.estimated_gmv_brl > 1000.0
    assert carol.viral_probability_p_viral >= 0.15
    assert carol.post_probability_p_post >= 0.65

    # Valida se as métricas reais alimentam o ROI Bayesiano respeitando a trava E[Lucro] >= 3x Custo
    roi = calculate_bayesian_expected_profit(
        post_probability_p_post=carol.post_probability_p_post,
        viral_probability_p_viral=carol.viral_probability_p_viral,
        estimated_gmv_brl=carol.estimated_gmv_brl,
        net_margin_pct=carol.net_margin_pct,
        sample_cost_brl=carol.sample_cost_brl,
        min_roi_multiplier=3.0,
        creator_handle=carol.handle,
    )
    assert roi.qualified_for_sample is True
    assert roi.expected_profit_brl >= 3.0 * carol.sample_cost_brl


def test_tiktok_scraper_missing_api_key_logs_error():
    """Valida que sem RAPIDAPI_KEY configurada, o cliente emite log claro de erro e retorna lista vazia."""
    with patch.object(TikTokScraperApiClient, "get_api_key", return_value=None):
        posts = TikTokScraperApiClient.get_hashtag_posts("achadinhos")
        assert posts == []


def test_ghost_creator_zero_views_fails_qualification():
    """Valida que criadores inativos/sem views (ghost creators) não qualificam para envio de amostras físicas."""
    mock_ghost = [
        {
            "author": {
                "unique_id": "ghost_creator_inactive",
                "nickname": "Ghost Creator",
                "follower_count": 0,
                "sec_uid": "ghost_sec_123",
            },
            "statistics": {
                "play_count": 0,
                "digg_count": 0,
                "comment_count": 0,
            },
        }
    ]

    with patch.object(TikTokScraperApiClient, "get_hashtag_posts", return_value=mock_ghost), \
         patch.object(TikTokScraperApiClient, "get_creator_recent_videos", return_value=[]):
        creators = CreatorScoutAgent.search_creators_by_niche(
            hashtag="#achadinhos",
            limit=1,
            sample_cost_brl=30.0,
            net_margin_pct=0.57,
            unit_price_brl=79.90,
        )

    assert len(creators) == 1
    ghost = creators[0]
    assert ghost.average_video_views == 0
    assert ghost.followers_count == 0
    assert ghost.estimated_gmv_brl == 1.0
    assert ghost.viral_probability_p_viral == 0.15
    assert ghost.post_probability_p_post == 0.65

    # Validação rigorosa do ROI Bayesiano
    roi = calculate_bayesian_expected_profit(
        post_probability_p_post=ghost.post_probability_p_post,
        viral_probability_p_viral=ghost.viral_probability_p_viral,
        estimated_gmv_brl=ghost.estimated_gmv_brl,
        net_margin_pct=ghost.net_margin_pct,
        sample_cost_brl=ghost.sample_cost_brl,
        min_roi_multiplier=3.0,
        creator_handle=ghost.handle,
    )
    assert roi.qualified_for_sample is False
    assert roi.expected_profit_brl < 0.0
    assert "abaixo da trava de segurança financeira" in roi.rejection_reason


def test_tiktok_scraper_direct_list_payload_parsing():
    """Valida que payloads com 'data' como lista direta são extraídos sem AttributeError."""
    mock_payload = {"data": [{"id": "post_item_999", "desc": "achadinho top"}]}
    raw_json = json.dumps(mock_payload).encode("utf-8")

    with patch.dict("os.environ", {"RAPIDAPI_KEY": "test_key"}), patch("urllib.request.urlopen") as mock_urlopen:
        mock_resp = MagicMock()
        mock_resp.read.return_value = raw_json
        mock_urlopen.return_value.__enter__.return_value = mock_resp

        hashtag_posts = TikTokScraperApiClient.get_hashtag_posts("achadinhos")
        assert len(hashtag_posts) == 1
        assert hashtag_posts[0]["id"] == "post_item_999"

        creator_posts = TikTokScraperApiClient.get_creator_recent_videos("some_user_sec_uid")
        assert len(creator_posts) == 1
        assert creator_posts[0]["id"] == "post_item_999"


def test_affiliate_risk_critic_rejects_empty_or_zero_cost_payload():
    """Valida que AffiliateRiskCriticAgent rejeita payloads vazios, nulos ou sem custo de amostra."""
    critic = AffiliateRiskCriticAgent(min_roi_multiplier=3.0)

    # 1. Payload de dicionário vazio {}
    eval_empty = critic.evaluate_creator_risk({})
    assert eval_empty.financial_pass is False
    assert eval_empty.verdict == "REJECTED_FINANCIAL_RISK"
    assert eval_empty.can_proceed_to_telegram_interrupt is False
    assert eval_empty.block_reason is not None

    # 2. Custo da amostra zerado (sample_cost_brl = 0.0)
    eval_zero_cost = critic.evaluate_creator_risk({"sample_cost_brl": 0.0, "expected_profit_brl": 150.0})
    assert eval_zero_cost.financial_pass is False
    assert eval_zero_cost.verdict == "REJECTED_FINANCIAL_RISK"
    assert eval_zero_cost.can_proceed_to_telegram_interrupt is False

    # 3. Payload malformado / None
    eval_none = critic.evaluate_creator_risk(None)
    assert eval_none.financial_pass is False
    assert eval_none.verdict == "REJECTED_FINANCIAL_RISK"
    assert eval_none.can_proceed_to_telegram_interrupt is False


