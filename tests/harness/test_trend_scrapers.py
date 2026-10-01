"""
🧪 EVALUATION HARNESS - TREND SCRAPERS & SQUAD 1 CONVERTER
Validação da mineração de tendências e conversão para o schema ProductTrendData.
"""

from squads.trend_scrapers import (
    ShopeeTrendingScraper,
    MercadoLivreTrendsScraper,
    AggregatedTrendMiner,
)
from squads.squad_supply import ProductTrendData


def test_shopee_trending_scraper():
    """Testa a extração de palavras-chave em alta na Shopee."""
    keywords = ShopeeTrendingScraper.fetch_trending_keywords(query="organizador")
    assert isinstance(keywords, list)
    assert len(keywords) > 0
    assert "keyword" in keywords[0]


def test_mercado_livre_trends_scraper():
    """Testa a extração de tendências do Mercado Livre."""
    trends = MercadoLivreTrendsScraper.fetch_top_trends()
    assert isinstance(trends, list)
    assert len(trends) > 0
    assert "keyword" in trends[0]


def test_aggregated_trend_miner_generates_valid_schema():
    """Testa se o agregador gera schemas válidos ProductTrendData para o Squad 1."""
    products = AggregatedTrendMiner.mine_trending_products(limit=3)
    assert len(products) == 3

    for p in products:
        assert isinstance(p, ProductTrendData)
        assert p.name
        assert p.suggested_retail_price_brl > 0.0
        assert p.sales_growth_7d_pct > 0.0
        assert p.bass_diffusion is not None
        assert p.bass_diffusion.acceleration_d2v_dt2 > 0.0
