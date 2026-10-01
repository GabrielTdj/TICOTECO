"""
🤝 DISPARADOR DE OUTREACH & GERADOR DO "KIT DO CRIADOR"
Gera abordagens personalizadas para Instagram DM / WhatsApp / TikTok e monta o
Kit do Influenciador contendo gancho de 3s, pirâmide de hashtags e links rastreados com UTM.
"""

from typing import Any, Dict, List, Optional
from pydantic import BaseModel, Field

from core.utm_tracker import UTMTracker, TrackedLinkResult


# ==============================================================================
# 1. MODELOS DE DADOS DO KIT DO CRIADOR (SCHEMAS ESTRITOS)
# ==============================================================================

class HashtagPyramid(BaseModel):
    macro_trends: List[str] = Field(default_factory=list, description="Nível 1: Macro-Tendências e Volume (ex: #achadinhos)")
    niche_community: List[str] = Field(default_factory=list, description="Nível 2: Comunidade e Nicho (ex: #cozinhaorganizada)")
    product_intent: List[str] = Field(default_factory=list, description="Nível 3: Intenção e Solução do Produto (ex: #miniselador)")

    def get_all_flattened(self) -> List[str]:
        return self.macro_trends + self.niche_community + self.product_intent

    def get_formatted_block(self) -> str:
        return " ".join(self.get_all_flattened())


class CreatorOutreachPackage(BaseModel):
    creator_handle: str
    creator_niche: str
    product_name: str
    product_id: str
    sample_cost_brl: float
    expected_profit_brl: float
    expected_roi_ratio: float
    direct_message_pitch: str
    recommended_hook_type: str
    recommended_3s_hook: str
    recommended_body_script: str
    recommended_cta: str
    hashtags: HashtagPyramid
    tracked_bio_link: str
    tracked_cart_link: str
    full_briefing_card: str


# ==============================================================================
# 2. MOTOR GERADOR DE OUTREACH & BRIEFINGS (OUTREACH DISPATCHER)
# ==============================================================================

class OutreachDispatcher:
    """
    Constrói a mensagem de abordagem sob medida e o Kit do Criador
    para cada influenciador qualificado pela Trava de Segurança Financeira.
    """

    @classmethod
    def generate_hashtag_pyramid(cls, product_name: str, niche: str) -> HashtagPyramid:
        """Gera a cesta balanceada de hashtags em 3 níveis estratégicos."""
        # Nível 1: Macro-Tendências de Social Commerce no Brasil
        macro = ["#achadinhos", "#tiktokmademebuyit", "#shopeebrasil", "#comprinhas"]

        # Nível 2: Nicho e Comunidade
        niche_lower = niche.lower()
        if "casa" in niche_lower or "cozinha" in niche_lower or "organiza" in niche_lower:
            niche_tags = ["#cozinhaorganizada", "#dicasdecasa", "#utilidadesdomesticas", "#donadecasa"]
        elif "beleza" in niche_lower or "skincare" in niche_lower:
            niche_tags = ["#skincarebrasil", "#dicasdebeleza", "#autocuidado", "#maquiagem"]
        elif "tech" in niche_lower or "gadget" in niche_lower:
            niche_tags = ["#setupgamer", "#tecnologia", "#gadgetsuteis", "#achadostech"]
        else:
            niche_tags = ["#dicasuteis", "#coisasboas", "#produtosvirais", "#valeapena"]

        # Nível 3: Micro-Intenção do Produto
        clean_prod = product_name.lower().replace(" ", "")[:15]
        prod_tags = [f"#{clean_prod}", "#comprasonline", "#achadinhosvirais"]

        return HashtagPyramid(
            macro_trends=macro,
            niche_community=niche_tags,
            product_intent=prod_tags,
        )

    @classmethod
    def create_creator_package(
        cls,
        creator: Dict[str, Any],
        product: Dict[str, Any],
        scripts: Optional[List[Dict[str, Any]]] = None,
        product_base_url: str = "https://loja.com/produto/viral",
    ) -> CreatorOutreachPackage:
        """
        Gera o pacote completo de abordagem e o Kit do Criador.
        """
        handle = creator.get("handle", "@criador")
        niche = creator.get("niche", "Utilidades")
        first_name = handle.replace("@", "").split("_")[0].capitalize()
        
        prod_name = product.get("name", "Produto Viral")
        prod_id = product.get("id", "prod_01")
        sample_cost = float(creator.get("sample_cost", creator.get("sample_cost_brl", 30.00)))
        expected_profit = float(creator.get("expected_profit_brl", 733.09))
        roi_ratio = float(creator.get("expected_roi_ratio", 24.44))

        # 1. Seleciona o melhor gancho de vídeo para o nicho do criador
        selected_script = None
        if scripts:
            # Prefere Pattern Interrupt ou Visual Demonstration para criadores de casa/utilidades
            for s in scripts:
                if s.get("hook_type") in ("PATTERN_INTERRUPT", "VISUAL_DEMONSTRATION"):
                    selected_script = s
                    break
            if not selected_script:
                selected_script = scripts[0]
        else:
            selected_script = {
                "hook_type": "PATTERN_INTERRUPT",
                "hook_text": f"Para tudo! O que eu usava antes desse {prod_name}...",
                "body_text": f"Esse produto economiza tempo e resolve o problema na hora.",
                "cta_text": "Clica na sacolinha amarela aqui embaixo!",
            }

        # 2. Gera Links Rastreados com UTM Tracker
        links = UTMTracker.generate_creator_hook_links(
            product_url=product_base_url,
            product_name=prod_name,
            product_id=prod_id,
            creator_handle=handle,
            platform="TIKTOK",
        )
        bio_link = links["MAIN_BIO_LINK"].short_url
        cart_link = links[selected_script["hook_type"]].short_url

        # 3. Gera Pirâmide de Hashtags
        pyramid = cls.generate_hashtag_pyramid(product_name=prod_name, niche=niche)

        # 4. Mensagem de Pitch Personalizada (Abordagem Direta WhatsApp / Direct)
        direct_pitch = (
            f"Olá {first_name}! Tudo bem?\n\n"
            f"Acompanho seu conteúdo de {niche} e adoro seus vídeos!\n\n"
            f"Estamos com uma campanha do {prod_name}, que está super em alta nas redes com altíssima procura e excelente conversão.\n\n"
            f"Gostaríamos de te convidar para uma parceria com envio da amostra 100% de presente e comissão atrativa por venda! Já temos os roteiros e ideias de vídeos prontos para facilitar sua gravação.\n\n"
            f"Posso te mandar os detalhes e o link para você dar uma olhada sem compromisso?"
        )

        # 5. Cartão Completo de Briefing (Kit do Criador)
        briefing_card = (
            f"📦 *KIT DO CRIADOR: {prod_name.upper()}*\n"
            f"━━━━━━━━━━━━━━━━━━━━━━━━━━━━\n"
            f"👤 *Criador:* `{handle}`\n"
            f"🎯 *Nicho:* {niche}\n"
            f"━━━━━━━━━━━━━━━━━━━━━━━━━━━━\n"
            f"🎬 *GANCHO RECOMENDADO (Primeiros 3 segundos):*\n"
            f"\"{selected_script['hook_text']}\"\n\n"
            f"📝 *DESENVOLVIMENTO:*\n"
            f"\"{selected_script['body_text']}\"\n\n"
            f"🛒 *CHAMADA PARA AÇÃO (CTA):*\n"
            f"\"{selected_script['cta_text']}\"\n"
            f"━━━━━━━━━━━━━━━━━━━━━━━━━━━━\n"
            f"🏷️ *HASHTAGS EM ALTA (Copie e Cole):*\n"
            f"{pyramid.get_formatted_block()}\n"
            f"━━━━━━━━━━━━━━━━━━━━━━━━━━━━\n"
            f"🔗 *SEUS LINKS RASTREADOS DE AFILIADO:*\n"
            f"• Link da Bio: `{bio_link}`\n"
            f"• Link da Sacolinha: `{cart_link}`\n"
        )

        return CreatorOutreachPackage(
            creator_handle=handle,
            creator_niche=niche,
            product_name=prod_name,
            product_id=prod_id,
            sample_cost_brl=sample_cost,
            expected_profit_brl=expected_profit,
            expected_roi_ratio=roi_ratio,
            direct_message_pitch=direct_pitch,
            recommended_hook_type=selected_script["hook_type"],
            recommended_3s_hook=selected_script["hook_text"],
            recommended_body_script=selected_script["body_text"],
            recommended_cta=selected_script["cta_text"],
            hashtags=pyramid,
            tracked_bio_link=bio_link,
            tracked_cart_link=cart_link,
            full_briefing_card=briefing_card,
        )


# Instância global singleton
outreach_dispatcher = OutreachDispatcher()
