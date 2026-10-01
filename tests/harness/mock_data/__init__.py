"""
Bancada de dados simulados (Fixtures / Mocks) para o Test Harness do ecossistema Social Commerce.
Permite execuções e avaliações determinísticas sem dependência de APIs externas ou risco financeiro.
"""

import json
from pathlib import Path
from typing import Any, Dict, List

_MOCK_DIR = Path(__file__).parent


def load_json_fixture(filename: str) -> Any:
    file_path = _MOCK_DIR / filename
    with open(file_path, "r", encoding="utf-8") as f:
        return json.load(f)


def get_mock_trends() -> List[Dict[str, Any]]:
    return load_json_fixture("mock_trends_kalodata.json")


def get_mock_suppliers() -> List[Dict[str, Any]]:
    return load_json_fixture("mock_suppliers_aliexpress.json")


def get_mock_creators() -> List[Dict[str, Any]]:
    return load_json_fixture("mock_creators_tiktok.json")


# Modelos padrão pré-carregados para testes rápidos e pipelines E2E
MOCK_TRENDING_PRODUCT: Dict[str, Any] = {
    "name": "Mini Selador Térmico Portátil para Embalagens",
    "category": "Cozinha & Utilidades Domésticas",
    "trend_source": "KALODATA_TIKTOK_SHOP",
    "cost_price": 18.00,
    "shipping_cost": 12.00,
    "platform_tax_estimated": 4.00,
    "suggested_price": 79.90,
    "net_margin_pct": 57.44,
    "pvs_score": 81.50,
    "supplier_origin": "NATIONAL",
    "supplier_url": "https://supplier.com/item/mini-selador-termico-br",
    "sales_growth_7d_pct": 350.0,
    "competitor_ad_longevity_days": 14,
    "average_rating": 4.8,
    "acceleration_d2v_dt2": 800.0,
    "status": "APPROVED",
}

MOCK_SUPPLIER_DATA: Dict[str, Any] = {
    "supplier_id": "supp_br_881",
    "supplier_name": "Distribuidora Nacional Eletro Express SP",
    "origin": "NATIONAL",
    "cost_price_brl": 18.00,
    "shipping_cost_brl": 12.00,
    "delivery_time_days": 3,
    "stock_available": 2500,
    "supplier_rating": 4.9,
    "supplier_url": "https://supplier.com/item/mini-selador-termico-br",
}

MOCK_CREATOR_PROFILE: Dict[str, Any] = {
    "handle": "@casaorganizadinha",
    "creator_name": "Juliana Santos - Dicas de Casa",
    "platform": "TIKTOK",
    "followers_count": 48500,
    "average_video_views": 62000,
    "engagement_rate_pct": 8.4,
    "niche": "Organização Doméstica & Cozinha",
    "compliance_score": 0.98,
    "post_probability_p_post": 0.85,
    "viral_probability_p_viral": 0.35,
    "estimated_gmv_brl": 4500.00,
    "net_margin_pct": 0.57,
    "sample_cost_brl": 30.00,
    "sample_status": "NOT_SENT",
}

__all__ = [
    "load_json_fixture",
    "get_mock_trends",
    "get_mock_suppliers",
    "get_mock_creators",
    "MOCK_TRENDING_PRODUCT",
    "MOCK_SUPPLIER_DATA",
    "MOCK_CREATOR_PROFILE",
]
