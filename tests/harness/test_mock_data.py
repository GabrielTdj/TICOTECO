"""
Test Harness: Validação Determinística dos Mocks de Dados.
Garante que todas as fixtures de produtos, fornecedores e criadores estejam íntegras.
"""

import pytest
from tests.harness.mock_data import (
    get_mock_trends,
    get_mock_suppliers,
    get_mock_creators,
    MOCK_TRENDING_PRODUCT,
    MOCK_SUPPLIER_DATA,
    MOCK_CREATOR_PROFILE,
)
from database.db import ProductModel, AffiliateCreatorModel


def test_mock_trends_integrity():
    """Valida que a fixture de tendências possui itens válidos e consistentes."""
    trends = get_mock_trends()
    assert isinstance(trends, list)
    assert len(trends) >= 3

    for item in trends:
        assert "id" in item
        assert "name" in item
        assert "category" in item
        assert "sales_growth_7d_pct" in item
        assert "bass_diffusion" in item
        assert "acceleration_d2v_dt2" in item["bass_diffusion"]


def test_mock_suppliers_integrity():
    """Valida que a fixture de fornecedores contém custos e URLs válidos."""
    suppliers = get_mock_suppliers()
    assert isinstance(suppliers, list)
    assert len(suppliers) >= 3

    for supp in suppliers:
        assert "product_id" in supp
        assert "origin" in supp
        assert supp["origin"] in ("NATIONAL", "INTERNATIONAL")
        assert supp["cost_price_brl"] > 0
        assert supp["shipping_cost_brl"] >= 0
        assert supp["total_unit_cost_brl"] > 0
        assert supp["supplier_url"].startswith("http")


def test_mock_creators_integrity():
    """Valida que a fixture de criadores contém métricas de engajamento e conformidade."""
    creators = get_mock_creators()
    assert isinstance(creators, list)
    assert len(creators) >= 3

    for creator in creators:
        assert "handle" in creator
        assert creator["handle"].startswith("@")
        assert creator["followers_count"] > 0
        assert 0.0 <= creator["compliance_score"] <= 1.0
        assert 0.0 <= creator["post_probability_p_post"] <= 1.0
        assert 0.0 <= creator["viral_probability_p_viral"] <= 1.0


def test_preloaded_mock_constants_match_pydantic():
    """Valida que as constantes pré-carregadas satisfazem os modelos Pydantic."""
    prod = ProductModel(**MOCK_TRENDING_PRODUCT)
    assert prod.name == "Mini Selador Térmico Portátil para Embalagens"
    assert prod.pvs_score >= 75.0
    assert prod.net_margin_pct >= 50.0

    creator = AffiliateCreatorModel(**MOCK_CREATOR_PROFILE)
    assert creator.handle == "@casaorganizadinha"
    assert creator.compliance_score >= 0.9
