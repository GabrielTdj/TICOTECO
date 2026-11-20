"""
🧪 EVALUATION HARNESS - TREND SCRAPERS & SQUAD 1 CONVERTER
Validação da mineração de tendências e conversão para o schema ProductTrendData.
Mocks determinísticos para garantir execução offline e validação estrita sem hardcoding.
"""

import io
import json
import urllib.error
from unittest.mock import patch, MagicMock
import pytest

from squads.trend_scrapers import (
    ShopeeTrendingScraper,
    MercadoLivreTrendsScraper,
    GoogleTrendsScraper,
    AggregatedTrendMiner,
    ROTATING_USER_AGENTS,
    DEFAULT_HTTP_TIMEOUT,
)
from squads.squad_supply import ProductTrendData


def _create_mock_response(data: any):
    """Helper para simular urllib.request.urlopen() context manager com JSON."""
    raw_bytes = json.dumps(data).encode("utf-8")
    mock_resp = MagicMock()
    mock_resp.read.return_value = raw_bytes
    mock_resp.__enter__.return_value = mock_resp
    mock_resp.__exit__.return_value = False
    return mock_resp


def test_shopee_trending_scraper():
    """Testa a extração de palavras-chave em alta na Shopee com resposta mockada."""
    mock_payload = {
        "data": {
            "keywords": [
                {"keyword": "organizador acrilico giratorio"},
                {"keyword": "dispenser detergente pia"},
            ]
        }
    }
    with patch("urllib.request.urlopen", return_value=_create_mock_response(mock_payload)):
        keywords = ShopeeTrendingScraper.fetch_trending_keywords(query="organizador")
        assert isinstance(keywords, list)
        assert len(keywords) == 2
        assert keywords[0]["keyword"] == "organizador acrilico giratorio"
        assert keywords[0]["score"] == 85.0


def test_mercado_livre_trends_scraper():
    """Testa a extração de tendências do Mercado Livre com resposta mockada."""
    mock_payload = [
        {"keyword": "luminaria led sensor presenca", "url": "https://lista.mercadolivre.com.br/luminaria"},
        {"keyword": "triturador eletrico alimentos usb", "url": "https://lista.mercadolivre.com.br/triturador"},
    ]
    with patch("urllib.request.urlopen", return_value=_create_mock_response(mock_payload)):
        trends = MercadoLivreTrendsScraper.fetch_top_trends()
        assert isinstance(trends, list)
        assert len(trends) == 2
        assert trends[0]["keyword"] == "luminaria led sensor presenca"
        assert "mercadolivre" in trends[0]["url"]


def test_mercado_livre_trends_bearer_and_user_agent():
    """Valida envio de Bearer token e rotação de User-Agent no conector Mercado Livre."""
    captured_requests = []

    def fake_urlopen(req, timeout=DEFAULT_HTTP_TIMEOUT):
        captured_requests.append(req)
        return _create_mock_response([{"keyword": "teste produto", "url": "https://..."}])

    with patch("urllib.request.urlopen", side_effect=fake_urlopen):
        MercadoLivreTrendsScraper.fetch_top_trends(
            category_id="MLB1574",
            access_token="APP_USR_TEST_TOKEN",
        )

    assert len(captured_requests) == 1
    req = captured_requests[0]
    assert req.headers["Authorization"] == "Bearer APP_USR_TEST_TOKEN"
    assert req.headers["User-agent"] in ROTATING_USER_AGENTS
    assert "MLB1574" in req.full_url


def test_google_trends_scraper_graceful_handling():
    """Valida o conector Google Trends funcionando graciosamente (mesmo sem pytrends instalado)."""
    results = GoogleTrendsScraper.fetch_breakout_searches(geo="BR")
    assert isinstance(results, list)


def test_aggregated_trend_miner_generates_valid_schema():
    """Testa se o agregador unifica dados reais dos scrapers e gera schemas válidos ProductTrendData."""
    ml_payload = [
        {"keyword": "luminaria inteligente sensor", "url": "https://..."},
        {"keyword": "triturador sem fio usb", "url": "https://..."},
    ]
    shopee_payload = {
        "data": {
            "keywords": [
                {"keyword": "organizador acrilico 360"},
                {"keyword": "dispenser automatico sabonete"},
            ]
        }
    }

    def fake_urlopen(req, timeout=DEFAULT_HTTP_TIMEOUT):
        url = req.full_url if hasattr(req, "full_url") else str(req)
        if "mercadolibre" in url:
            return _create_mock_response(ml_payload)
        return _create_mock_response(shopee_payload)

    with patch("urllib.request.urlopen", side_effect=fake_urlopen):
        products = AggregatedTrendMiner.mine_trending_products(limit=3)

    assert len(products) == 3

    for p in products:
        assert isinstance(p, ProductTrendData)
        assert p.name
        assert p.suggested_retail_price_brl > 0.0
        assert p.sales_growth_7d_pct > 0.0
        assert p.bass_diffusion is not None
        assert p.bass_diffusion.acceleration_d2v_dt2 > 0.0
        assert p.trend_source in ("MERCADOLIVRE_TRENDS", "SHOPEE_TRENDING", "GOOGLE_TRENDS")


def test_scrapers_error_handling_logs_and_returns_empty():
    """
    Garante que em caso de falha de rede ou HTTP 403, os conectores NÃO injetam
    produtos hardcoded ('selador termico portatil' ou 'mini selador de embalagens'),
    mas sim registram log de erro e retornam lista vazia.
    """
    http_error = urllib.error.HTTPError(
        url="https://api.mercadolibre.com/trends/MLB",
        code=403,
        msg="Forbidden",
        hdrs={},
        fp=io.BytesIO(b"Forbidden"),
    )

    with patch("urllib.request.urlopen", side_effect=http_error):
        ml_results = MercadoLivreTrendsScraper.fetch_top_trends()
        assert ml_results == []

        shopee_results = ShopeeTrendingScraper.fetch_trending_keywords()
        assert shopee_results == []
