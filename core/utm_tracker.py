"""
🔗 GERENCIADOR DE RASTREAMENTO DE LINKS, UTMS E ATRIBUIÇÃO DE VENDAS
Gera URLs parametrizadas para cada Criador, Campanha e Gancho de Vídeo,
permitindo atribuição exata de receita e conversão por canal e influenciador.
"""

import re
import urllib.parse
from typing import Any, Dict, List, Optional
from pydantic import BaseModel, Field, field_validator


# ==============================================================================
# 1. MODELOS DE DADOS DE RASTREAMENTO (PYDANTIC SCHEMAS)
# ==============================================================================

class UTMParameters(BaseModel):
    utm_source: str = Field(..., description="Origem do tráfego (ex: tiktok, instagram, shopee)")
    utm_medium: str = Field(default="social_affiliate", description="Meio de divulgação (ex: social_affiliate, video_ad, bio_link)")
    utm_campaign: str = Field(..., description="Nome da campanha ou ID do produto")
    utm_content: Optional[str] = Field(default=None, description="Variação de gancho (ex: hook_pattern_interrupt, hook_negativity_bias)")
    utm_term: Optional[str] = Field(default=None, description="Termo de busca ou nicho")
    creator_handle: Optional[str] = Field(default=None, description="Identificador do criador parceiro (ex: casaorganizadinha)")
    product_id: Optional[str] = Field(default=None, description="ID único do produto")

    @field_validator("utm_source", "utm_medium", "utm_campaign")
    @classmethod
    def sanitize_field(cls, v: str) -> str:
        # Remove caracteres especiais e padroniza em minúsculas
        clean_v = re.sub(r'[^a-zA-Z0-9_\-\.]', '_', v.strip().lower())
        return clean_v


class TrackedLinkResult(BaseModel):
    product_name: str
    destination_platform: str
    original_url: str
    tracked_url: str
    short_slug: str
    short_url: str
    creator_handle: Optional[str] = None
    hook_type: Optional[str] = None
    utm_parameters: UTMParameters
    click_count: int = 0
    attributed_sales_count: int = 0
    attributed_revenue_brl: float = 0.0


# ==============================================================================
# 2. MOTOR DE RASTREAMENTO & GERAÇÃO DE LINKS (UTM TRACKER)
# ==============================================================================

class UTMTracker:
    """
    Construtor e Validador de Links Parametrizados de Venda.
    Compatível com TikTok Shop, Shopee Afiliados, Mercado Livre e Lojas Próprias.
    """

    DEFAULT_BASE_DOMAIN = "https://buy.socialcommerce.ai"

    @classmethod
    def build_tracked_url(
        cls,
        base_url: str,
        utm_params: UTMParameters,
        additional_params: Optional[Dict[str, str]] = None,
    ) -> str:
        """
        Injeta parâmetros UTM em uma URL base preservando caminhos e queries existentes.
        """
        parsed = urllib.parse.urlparse(base_url)
        query_dict = urllib.parse.parse_qs(parsed.query)

        # Adiciona parâmetros UTM padrão
        query_dict["utm_source"] = [utm_params.utm_source]
        query_dict["utm_medium"] = [utm_params.utm_medium]
        query_dict["utm_campaign"] = [utm_params.utm_campaign]

        if utm_params.utm_content:
            query_dict["utm_content"] = [utm_params.utm_content]
        if utm_params.utm_term:
            query_dict["utm_term"] = [utm_params.utm_term]
        if utm_params.creator_handle:
            query_dict["ref_creator"] = [utm_params.creator_handle.replace("@", "")]
        if utm_params.product_id:
            query_dict["ref_product"] = [utm_params.product_id]

        if additional_params:
            for k, v in additional_params.items():
                query_dict[k] = [v]

        # Reconstrói a query string
        flattened_query = {k: v[0] if len(v) == 1 else v for k, v in query_dict.items()}
        new_query = urllib.parse.urlencode(flattened_query, doseq=True)

        new_url = urllib.parse.urlunparse((
            parsed.scheme or "https",
            parsed.netloc or parsed.path,
            parsed.path if parsed.netloc else "",
            parsed.params,
            new_query,
            parsed.fragment,
        ))

        return new_url

    @classmethod
    def generate_creator_hook_links(
        cls,
        product_url: str,
        product_name: str,
        product_id: str,
        creator_handle: str,
        platform: str = "TIKTOK",
        short_domain: str = DEFAULT_BASE_DOMAIN,
    ) -> Dict[str, TrackedLinkResult]:
        """
        Gera um pacote completo de links rastreados para um criador específico,
        com uma URL dedicada para cada um dos 5 tipos de ganchos de vídeo.
        """
        hook_types = [
            "PATTERN_INTERRUPT",
            "NEGATIVITY_BIAS",
            "VISUAL_DEMONSTRATION",
            "OPEN_CURIOSITY",
            "FACTORY_SECRET",
        ]

        clean_handle = creator_handle.replace("@", "").lower()
        results: Dict[str, TrackedLinkResult] = {}

        # 1. Link Principal Geral da Bio do Criador
        main_utm = UTMParameters(
            utm_source=platform.lower(),
            utm_medium="creator_bio",
            utm_campaign=f"prod_{product_id[:8]}",
            utm_content="bio_link",
            creator_handle=clean_handle,
            product_id=product_id,
        )
        main_tracked = cls.build_tracked_url(product_url, main_utm)
        main_slug = f"{clean_handle}-{product_id[:6]}"
        
        results["MAIN_BIO_LINK"] = TrackedLinkResult(
            product_name=product_name,
            destination_platform=platform.upper(),
            original_url=product_url,
            tracked_url=main_tracked,
            short_slug=main_slug,
            short_url=f"{short_domain.rstrip('/')}/r/{main_slug}",
            creator_handle=clean_handle,
            hook_type="MAIN_BIO",
            utm_parameters=main_utm,
        )

        # 2. Links específicos para cada Gancho de Vídeo
        for hook in hook_types:
            hook_utm = UTMParameters(
                utm_source=platform.lower(),
                utm_medium="short_video_cart",
                utm_campaign=f"prod_{product_id[:8]}",
                utm_content=f"hook_{hook.lower()}",
                creator_handle=clean_handle,
                product_id=product_id,
            )
            tracked_url = cls.build_tracked_url(product_url, hook_utm)
            slug = f"{clean_handle}-{hook.lower()[:8]}-{product_id[:4]}"
            
            results[hook] = TrackedLinkResult(
                product_name=product_name,
                destination_platform=platform.upper(),
                original_url=product_url,
                tracked_url=tracked_url,
                short_slug=slug,
                short_url=f"{short_domain.rstrip('/')}/r/{slug}",
                creator_handle=clean_handle,
                hook_type=hook,
                utm_parameters=hook_utm,
            )

        return results

    @classmethod
    def generate_official_storefront_links(
        cls,
        product_id: str,
        product_name: str,
        platforms: Optional[List[str]] = None,
        affiliate_id: str = "tictok_mvp",
        campaign_name: Optional[str] = None,
    ) -> Dict[str, TrackedLinkResult]:
        """
        Gera URLs rastreadas oficiais com UTM para as vitrines oficiais do TikTok Shop e Shopee
        no modelo de Afiliação Direta (Zero-Touch Caminho 2).
        """
        if not platforms:
            platforms = ["TIKTOK_SHOP", "SHOPEE"]

        results: Dict[str, TrackedLinkResult] = {}
        campaign = campaign_name or f"mvp_affiliate_{product_id[:8]}"

        for plat in platforms:
            plat_upper = plat.upper()
            if plat_upper in ("TIKTOK_SHOP", "TIKTOK"):
                base_storefront_url = f"https://shop.tiktok.com/view/product/{product_id}"
                source_name = "tiktok_shop"
            elif plat_upper in ("SHOPEE", "SHOPEE_AFILIADOS"):
                base_storefront_url = f"https://shopee.com.br/product/{affiliate_id}/{product_id}"
                source_name = "shopee"
            else:
                base_storefront_url = f"https://buy.socialcommerce.ai/store/{plat_upper.lower()}/{product_id}"
                source_name = plat_upper.lower()

            utm = UTMParameters(
                utm_source=source_name,
                utm_medium="affiliate_direct",
                utm_campaign=campaign,
                utm_content="official_storefront",
                utm_term="mvp_zero_touch",
                product_id=product_id,
            )

            tracked_url = cls.build_tracked_url(base_storefront_url, utm)
            slug = f"{source_name[:6]}-{product_id[:8]}"
            short_url = f"{cls.DEFAULT_BASE_DOMAIN.rstrip('/')}/s/{slug}"

            results[plat_upper] = TrackedLinkResult(
                product_name=product_name,
                destination_platform=plat_upper,
                original_url=base_storefront_url,
                tracked_url=tracked_url,
                short_slug=slug,
                short_url=short_url,
                hook_type="STOREFRONT_DIRECT",
                utm_parameters=utm,
            )

        return results

    @classmethod
    def parse_tracking_from_url(cls, full_url: str) -> Dict[str, Any]:
        """
        Extrai parâmetros de rastreamento de um clique para registrar conversão no banco.
        """
        parsed = urllib.parse.urlparse(full_url)
        query = urllib.parse.parse_qs(parsed.query)

        return {
            "utm_source": query.get("utm_source", [None])[0],
            "utm_medium": query.get("utm_medium", [None])[0],
            "utm_campaign": query.get("utm_campaign", [None])[0],
            "utm_content": query.get("utm_content", [None])[0],
            "creator_handle": query.get("ref_creator", [None])[0],
            "product_id": query.get("ref_product", [None])[0],
        }


# Instância global singleton
utm_tracker = UTMTracker()

