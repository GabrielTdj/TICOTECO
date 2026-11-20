"""
📢 PUBLICADOR DE CATÁLOGO OMNICHANNEL (MERCADO LIVRE, SHOPEE & TIKTOK SHOP)
Converte os dados gerados pelo MultiPlatformSEOAgent nos contratos oficiais de payload
de cada marketplace, permitindo exportação de rascunhos em JSON e publicação automatizada via API.
"""

import os
import json
import logging
import requests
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

    @classmethod
    def publish_item_to_mercado_livre(
        cls,
        payload: Dict[str, Any],
        access_token: str,
        db: Optional[Any] = None,
    ) -> Dict[str, Any]:
        """Dispara a publicação de anúncio via API REST oficial do Mercado Livre."""
        return publish_item_to_mercado_livre(payload=payload, access_token=access_token, db=db)


def publish_item_to_mercado_livre(
    payload: Dict[str, Any],
    access_token: str,
    db: Optional[Any] = None,
) -> Dict[str, Any]:
    """
    Publica um item no Mercado Livre via API oficial (POST https://api.mercadolibre.com/items).
    Em caso de sucesso (HTTP 201), armazena o item_id gerado (ex: MLB123456789) no SQLite (tabela published_items).
    Em caso de erro (ex: falta de dados fiscais ou categoria inválida), registra o erro da API na tabela logs.
    """
    from database.db import db_manager

    active_db = db or db_manager
    url = "https://api.mercadolibre.com/items"
    headers = {
        "Authorization": f"Bearer {access_token}",
        "Content-Type": "application/json",
        "Accept": "application/json",
    }

    try:
        response = requests.post(url, json=payload, headers=headers, timeout=15.0)
        try:
            resp_data = response.json()
        except Exception:
            resp_data = {"raw_text": response.text}

        if response.status_code == 201:
            item_id = resp_data.get("id")
            title = payload.get("title", "")
            product_id = payload.get("product_id") or resp_data.get("id")

            # Armazena o item publicado no banco de dados local
            try:
                active_db.save_published_item({
                    "item_id": item_id,
                    "platform": "MERCADO_LIVRE",
                    "product_id": str(product_id) if product_id else None,
                    "title": title,
                    "payload": payload,
                    "response": resp_data,
                    "status": "ACTIVE",
                })
            except Exception as dbe:
                logger.error(f"[CatalogPublisher] Falha ao persistir item_id {item_id} no banco: {dbe}")

            logger.info(f"✅ [CatalogPublisher] Anúncio publicado com sucesso no Mercado Livre: {item_id}")
            return {
                "success": True,
                "item_id": item_id,
                "status_code": 201,
                "response": resp_data,
            }
        else:
            error_message = resp_data.get("message") or resp_data.get("error") or f"HTTP {response.status_code}"
            error_details = json.dumps(resp_data, ensure_ascii=False)
            logger.error(
                f"❌ [CatalogPublisher] Erro da API do Mercado Livre ({response.status_code}): {error_message}"
            )

            # Registra o erro na tabela de logs para o usuário corrigir no painel
            try:
                active_db.save_log({
                    "level": "ERROR",
                    "source": "MERCADO_LIVRE_PUBLISHER",
                    "message": f"Erro {response.status_code} ao publicar item '{payload.get('title', '')}': {error_message}",
                    "details": error_details,
                })
            except Exception as dbe:
                logger.error(f"[CatalogPublisher] Falha ao registrar log de erro no banco: {dbe}")

            return {
                "success": False,
                "status_code": response.status_code,
                "error": error_message,
                "details": resp_data,
            }

    except Exception as exc:
        err_msg = str(exc)
        logger.error(f"❌ [CatalogPublisher] Falha de conexão com a API do Mercado Livre: {err_msg}")
        try:
            active_db.save_log({
                "level": "ERROR",
                "source": "MERCADO_LIVRE_PUBLISHER",
                "message": f"Falha de conexão de rede ao publicar item: {err_msg}",
                "details": json.dumps({"exception": err_msg, "payload": payload}, ensure_ascii=False),
            })
        except Exception as dbe:
            logger.error(f"[CatalogPublisher] Falha ao registrar log no banco: {dbe}")

        return {
            "success": False,
            "status_code": 0,
            "error": err_msg,
            "details": {"exception": err_msg},
        }


# Instância global singleton
catalog_publisher = CatalogPublisher()
