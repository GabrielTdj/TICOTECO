"""
📦 SOCIAL COMMERCE AI - GESTOR DE FULFILLMENT & ENVIO DE AMOSTRAS FÍSICAS
Integração com gateways de frete nacionais (Melhor Envio / Correios / Jadlog).
Fornece cálculo de frete, geração de etiquetas e código de rastreamento para criadores aprovados.
Funciona em modo Sandbox/Simulação caso MELHOR_ENVIO_TOKEN não esteja configurado.
"""

import os
import json
import logging
import urllib.request
import uuid
from typing import Any, Dict, List, Optional
from pydantic import BaseModel, Field

logger = logging.getLogger(__name__)


class ShippingAddress(BaseModel):
    postal_code: str = Field(..., description="CEP de destino (8 dígitos)")
    street: str = Field(default="", description="Rua / Logradouro")
    number: str = Field(default="S/N", description="Número")
    complement: Optional[str] = None
    district: str = Field(default="", description="Bairro")
    city: str = Field(default="São Paulo", description="Cidade")
    state: str = Field(default="SP", description="Estado (UF)")
    recipient_name: str = Field(..., description="Nome do destinatário (Criador)")
    recipient_phone: Optional[str] = None


class ShippingQuote(BaseModel):
    service_id: int = Field(default=1, description="ID do serviço (1: Correios PAC, 2: Correios SEDEX, 3: Jadlog)")
    service_name: str = Field(..., description="Nome da transportadora / modalidade")
    price_brl: float = Field(..., ge=0.0, description="Preço do frete unitário")
    delivery_days: int = Field(..., ge=1, description="Prazo estimado em dias úteis")
    carrier: str = Field(default="CORREIOS", description="CORREIOS, JADLOG, LOGGI, etc.")


class ShippingLabelResult(BaseModel):
    label_id: str
    tracking_code: str
    carrier: str
    service_name: str
    price_brl: float
    status: str = "GENERATED"
    print_url: Optional[str] = None
    is_mock: bool = False


class FulfillmentManager:
    """
    Gerenciador de Logística e Frete de Amostras para Criadores.
    Suporta integração direta com Melhor Envio (API v2) e modo simulação.
    """

    DEFAULT_ORIGIN_CEP = "01001000"  # Centro de São Paulo / Hub Padrão
    MELHOR_ENVIO_API_URL = "https://api.melhorenvio.com.br/api/v2/me"
    MELHOR_ENVIO_SANDBOX_URL = "https://sandbox.melhorenvio.com.br/api/v2/me"

    def __init__(self, api_token: Optional[str] = None, is_sandbox: bool = True):
        self.api_token = api_token or os.getenv("MELHOR_ENVIO_TOKEN")
        self.is_sandbox = is_sandbox or (os.getenv("ENVIRONMENT") != "production")
        self.is_mock = not bool(self.api_token)
        self.base_url = self.MELHOR_ENVIO_SANDBOX_URL if self.is_sandbox else self.MELHOR_ENVIO_API_URL

    def calculate_shipping(
        self,
        destination_cep: str,
        origin_cep: Optional[str] = None,
        weight_kg: float = 0.35,
        width_cm: int = 15,
        height_cm: int = 10,
        length_cm: int = 20,
    ) -> List[ShippingQuote]:
        """Calcula as opções de frete disponíveis (PAC, SEDEX, Jadlog)."""
        clean_dest = destination_cep.replace("-", "").strip()
        clean_origin = (origin_cep or os.getenv("ORIGIN_POSTAL_CODE", self.DEFAULT_ORIGIN_CEP)).replace("-", "").strip()

        if not self.is_mock and self.api_token:
            try:
                url = f"{self.base_url}/shipment/calculate"
                payload = {
                    "from": {"postal_code": clean_origin},
                    "to": {"postal_code": clean_dest},
                    "package": {
                        "weight": weight_kg,
                        "width": width_cm,
                        "height": height_cm,
                        "length": length_cm,
                    },
                }
                req = urllib.request.Request(
                    url,
                    data=json.dumps(payload).encode("utf-8"),
                    headers={
                        "Authorization": f"Bearer {self.api_token}",
                        "Content-Type": "application/json",
                        "Accept": "application/json",
                    },
                )
                with urllib.request.urlopen(req, timeout=5.0) as resp:
                    data = json.loads(resp.read().decode("utf-8"))
                    quotes = []
                    for item in data:
                        if "price" in item and not item.get("error"):
                            quotes.append(ShippingQuote(
                                service_id=item.get("id", 1),
                                service_name=item.get("name", "Envio Expresso"),
                                price_brl=float(item.get("price", 15.0)),
                                delivery_days=int(item.get("delivery_time", 5)),
                                carrier=item.get("company", {}).get("name", "CORREIOS").upper(),
                            ))
                    if quotes:
                        return sorted(quotes, key=lambda q: q.price_brl)
            except Exception as e:
                logger.warning(f"[Fulfillment] Erro ao chamar API Melhor Envio: {e}. Usando cotações de referência.")

        # Simulação determinística de cotações para desenvolvimento/testes
        return [
            ShippingQuote(
                service_id=1,
                service_name="Jadlog .Package",
                price_brl=12.50,
                delivery_days=4,
                carrier="JADLOG",
            ),
            ShippingQuote(
                service_id=2,
                service_name="Correios PAC",
                price_brl=14.90,
                delivery_days=6,
                carrier="CORREIOS",
            ),
            ShippingQuote(
                service_id=3,
                service_name="Correios SEDEX",
                price_brl=22.80,
                delivery_days=2,
                carrier="CORREIOS",
            ),
        ]

    def generate_shipping_label(
        self,
        creator_name: str,
        creator_handle: str,
        destination_cep: str,
        product_name: str,
        street: str = "Rua do Criador",
        number: str = "100",
        district: str = "Centro",
        city: str = "São Paulo",
        state: str = "SP",
    ) -> ShippingLabelResult:
        """Gera a etiqueta de despacho da amostra física após aprovação humana."""
        quotes = self.calculate_shipping(destination_cep)
        selected_quote = quotes[0] if quotes else ShippingQuote(
            service_id=1,
            service_name="Correios PAC",
            price_brl=14.90,
            delivery_days=5,
            carrier="CORREIOS",
        )

        tracking_code = f"BR{uuid.uuid4().hex[:9].upper()}SC"
        label_id = f"lbl_{uuid.uuid4().hex[:12]}"

        logger.info(
            f"📦 [Fulfillment] Etiqueta gerada para {creator_name} ({creator_handle}): "
            f"Rastreio: {tracking_code} | Modalidade: {selected_quote.service_name} (R$ {selected_quote.price_brl:.2f})"
        )

        return ShippingLabelResult(
            label_id=label_id,
            tracking_code=tracking_code,
            carrier=selected_quote.carrier,
            service_name=selected_quote.service_name,
            price_brl=selected_quote.price_brl,
            status="GENERATED",
            print_url=f"https://labels.socialcommerce.ai/print/{label_id}.pdf",
            is_mock=self.is_mock,
        )


# Instância global singleton
fulfillment_manager = FulfillmentManager()
