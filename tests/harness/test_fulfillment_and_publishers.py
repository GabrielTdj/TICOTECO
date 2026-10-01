"""
🧪 TESTES UNITÁRIOS DO GESTOR DE FULFILLMENT & PUBLICADORES DE MARKETPLACE
"""

import os
import json
import pytest
from core.fulfillment import FulfillmentManager, ShippingQuote, ShippingLabelResult
from interfaces.publishers.catalog_publisher import CatalogPublisher, MarketplaceProductPayload


def test_shipping_calculation_quotes():
    """Valida se o cálculo de frete retorna opções válidas com transportadoras nacionais."""
    manager = FulfillmentManager(is_sandbox=True)
    quotes = manager.calculate_shipping(destination_cep="01310-100")

    assert len(quotes) >= 2
    for q in quotes:
        assert isinstance(q, ShippingQuote)
        assert q.price_brl > 0.0
        assert q.delivery_days >= 1
        assert q.carrier in ("CORREIOS", "JADLOG", "LOGGI")


def test_shipping_label_generation():
    """Valida a geração da etiqueta de despacho da amostra e código de rastreamento."""
    manager = FulfillmentManager(is_sandbox=True)
    label = manager.generate_shipping_label(
        creator_name="Ana Paula",
        creator_handle="@anacasaorganizada",
        destination_cep="01310-100",
        product_name="Mini Selador Térmico",
    )

    assert isinstance(label, ShippingLabelResult)
    assert label.tracking_code.startswith("BR")
    assert label.tracking_code.endswith("SC")
    assert label.price_brl > 0.0
    assert label.status == "GENERATED"
    assert "lbl_" in label.label_id


def test_mercado_livre_payload_format():
    """Valida se o payload do Mercado Livre respeita o limite de 60 caracteres no título e especificações técnicas."""
    publisher = CatalogPublisher()
    long_title = "Mini Selador Térmico Portátil para Embalagens Plásticas Cozinha Prática com Pilha"
    pkg = publisher.format_mercado_livre_payload(
        product_name=long_title,
        price=79.90,
        description="Descrição detalhada do produto.",
        technical_specs={"Alimentação": "2 Pilhas AA", "Material": "ABS"},
    )

    assert isinstance(pkg, MarketplaceProductPayload)
    assert pkg.platform == "MERCADO_LIVRE"
    assert len(pkg.payload["title"]) <= 60
    assert pkg.payload["currency_id"] == "BRL"
    assert pkg.payload["price"] == 79.90
    assert len(pkg.payload["attributes"]) >= 2


def test_shopee_payload_format():
    """Valida o schema de produto para a Shopee Open Platform API."""
    publisher = CatalogPublisher()
    pkg = publisher.format_shopee_payload(
        product_name="Mini Selador de Embalagens",
        price=49.90,
        description="Veda tudo na hora!",
        stock=120,
    )

    assert pkg.platform == "SHOPEE"
    assert pkg.payload["original_price"] == 49.90
    assert pkg.payload["normal_stock"] == 120
    assert "image" in pkg.payload


def test_tiktok_shop_payload_format():
    """Valida o schema de produto para a TikTok Shop Open API."""
    publisher = CatalogPublisher()
    pkg = publisher.format_tiktok_shop_payload(
        product_name="Mini Selador Portátil",
        price=69.90,
        description="Achadinho viral do TikTok!",
        stock=80,
    )

    assert pkg.platform == "TIKTOK_SHOP"
    assert len(pkg.payload["skus"]) == 1
    assert pkg.payload["skus"][0]["price"]["amount"] == "69.90"
    assert pkg.payload["skus"][0]["price"]["currency"] == "BRL"


def test_export_all_payloads_to_disk(tmp_path):
    """Valida a exportação dos 3 arquivos de catálogo em disco."""
    publisher = CatalogPublisher()
    prod_data = {"name": "Dispenser Detergente", "suggested_price": 59.90}
    seo_data = {
        "mercado_livre": {"title": "Dispenser 2 em 1 Cozinha", "description": "Lava louça fácil"},
        "tiktok_shopee": {"viral_title": "O Dispenser mais amado!", "short_caption": "Praticidade"},
    }

    export_dir = str(tmp_path / "catalog_exports")
    saved_files = publisher.export_all_payloads(prod_data, seo_data, output_dir=export_dir)

    assert len(saved_files) == 3
    for platform, fpath in saved_files.items():
        assert os.path.exists(fpath)
        with open(fpath, "r", encoding="utf-8") as f:
            data = json.load(f)
            assert data["platform"] == platform
