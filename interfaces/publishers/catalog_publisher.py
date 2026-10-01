"""
📢 PUBLICADOR DE CATÁLOGO OMNICHANNEL (MERCADO LIVRE, SHOPEE & TIKTOK SHOP)
Converte os dados gerados pelo MultiPlatformSEOAgent nos contratos oficiais de payload
de cada marketplace, permitindo exportação de rascunhos em JSON e publicação automatizada via API.
"""

import os
import json
import logging
from typing import Any, Dict, List, Optional
from pydantic import BaseModel, Field

logger = logging.getLogger(__name__)


class MarketplaceProductPayload(BaseModel):
    platform: str = Field(..., description="MERCADO_LIVRE, SHOPEE, TIKTOK_SHOP")
    product_name: str
    suggested_price: float
    payload: Dict[str, Any]
    status: str = "DRAFT"
    endpoint_url: str


class CatalogPublisher:
    """
    Gerenciador de Formatação e Publicação de Catálogo nas Plataformas de E-Commerce.
    Suporta exportação de arquivos JSON locais e disparo direto via API REST.
    """

    @classmethod
    def format_mercado_livre_payload(
        cls,
        product_name: str,
        price: float,
        description: str,
        technical_specs: Dict[str, str],
        image_urls: Optional[List[str]] = None,
        category_id: str = "MLB1574",
        available_quantity: int = 50,
    ) -> MarketplaceProductPayload:
        """Formata o contrato de anúncio da Mercado Livre Developers API (POST /items)."""
        clean_title = product_name[:60].strip()
        pictures = [{"source": url} for url in (image_urls or ["https://cdn.socialcommerce.ai/images/default.jpg"])]
        
        attributes = []
        for k, v in technical_specs.items():
            attributes.append({"id": f"ATTR_{k.upper().replace(' ', '_')}", "value_name": str(v)})

        payload = {
            "title": clean_title,
            "category_id": category_id,
            "price": round(price, 2),
            "currency_id": "BRL",
            "available_quantity": available_quantity,
            "buying_mode": "buy_it_now",
            "condition": "new",
            "listing_type_id": "gold_special",
            "description": {"plain_text": description},
            "pictures": pictures,
            "attributes": attributes,
            "shipping": {
                "mode": "me2",
                "local_pick_up": False,
                "free_shipping": price >= 79.0,
            },
        }

        return MarketplaceProductPayload(
            platform="MERCADO_LIVRE",
            product_name=clean_title,
            suggested_price=price,
            payload=payload,
            status="READY_TO_PUBLISH",
            endpoint_url="https://api.mercadolibre.com/items",
        )

    @classmethod
    def format_shopee_payload(
        cls,
        product_name: str,
        price: float,
        description: str,
        image_urls: Optional[List[str]] = None,
        category_id: int = 100019,
        stock: int = 100,
        weight_kg: float = 0.3,
    ) -> MarketplaceProductPayload:
        """Formata o contrato da Shopee Open Platform API (POST /api/v2/product/add_item)."""
        payload = {
            "original_price": round(price, 2),
            "description": description,
            "item_name": product_name[:120],
            "normal_stock": stock,
            "category_id": category_id,
            "weight": weight_kg,
            "item_status": "NORMAL",
            "image": {
                "image_url_list": image_urls or ["https://cdn.socialcommerce.ai/images/shopee_default.jpg"],
            },
            "logistic_info": [
                {"logistic_id": 10001, "enabled": True},  # Padrão Shopee Xpress
            ],
        }

        return MarketplaceProductPayload(
            platform="SHOPEE",
            product_name=product_name,
            suggested_price=price,
            payload=payload,
            status="READY_TO_PUBLISH",
            endpoint_url="https://partner.shopeemobile.com/api/v2/product/add_item",
        )

    @classmethod
    def format_tiktok_shop_payload(
        cls,
        product_name: str,
        price: float,
        description: str,
        image_urls: Optional[List[str]] = None,
        category_id: str = "600001",
        stock: int = 100,
    ) -> MarketplaceProductPayload:
        """Formata o contrato da TikTok Shop Open API (POST /product/202309/products)."""
        payload = {
            "product_name": product_name[:255],
            "description": description,
            "category_id": category_id,
            "main_images": [{"uri": url} for url in (image_urls or ["https://cdn.socialcommerce.ai/images/tt_default.jpg"])],
            "skus": [
                {
                    "seller_sku": f"SKU_{product_name.lower().replace(' ', '_')[:15]}",
                    "price": {"amount": f"{price:.2f}", "currency": "BRL"},
                    "stock_infos": [{"available_stock": stock}],
                }
            ],
        }

        return MarketplaceProductPayload(
            platform="TIKTOK_SHOP",
            product_name=product_name,
            suggested_price=price,
            payload=payload,
            status="READY_TO_PUBLISH",
            endpoint_url="https://open-api.tiktokglobalshop.com/product/202309/products",
        )

    @classmethod
    def export_all_payloads(
        cls,
        product_data: Dict[str, Any],
        seo_data: Dict[str, Any],
        output_dir: str = "exports/marketplace_payloads",
    ) -> Dict[str, str]:
        """Gera e salva os arquivos JSON prontos para importação em cada plataforma."""
        os.makedirs(output_dir, exist_ok=True)
        name = product_data.get("name", "Produto")
        price = float(product_data.get("suggested_price", 79.90))

        ml_seo = seo_data.get("mercado_livre", {})
        ml_pkg = cls.format_mercado_livre_payload(
            product_name=ml_seo.get("title", name),
            price=price,
            description=ml_seo.get("description", ""),
            technical_specs=ml_seo.get("technical_specs", {}),
        )

        tt_seo = seo_data.get("tiktok_shopee", {})
        shopee_pkg = cls.format_shopee_payload(
            product_name=tt_seo.get("viral_title", name),
            price=price,
            description=tt_seo.get("short_caption", ""),
        )
        tiktok_pkg = cls.format_tiktok_shop_payload(
            product_name=tt_seo.get("viral_title", name),
            price=price,
            description=tt_seo.get("short_caption", ""),
        )

        slug = name.lower().replace(" ", "_")[:20]
        saved_files = {}

        for pkg in [ml_pkg, shopee_pkg, tiktok_pkg]:
            file_path = os.path.join(output_dir, f"{slug}_{pkg.platform.lower()}.json")
            with open(file_path, "w", encoding="utf-8") as f:
                json.dump(pkg.model_dump(), f, indent=2, ensure_ascii=False)
            saved_files[pkg.platform] = file_path

        logger.info(f"💾 [CatalogPublisher] 3 payloads exportados para: {output_dir}")
        return saved_files


# Instância global singleton
catalog_publisher = CatalogPublisher()
