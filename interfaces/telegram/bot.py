"""
Interface do Telegram para Governança Human-in-the-Loop.
Dispara cartões interativos de aprovação com botões inline e gerencia os callbacks de decisão humana.
"""

import os
import json
import logging
from typing import Any, Dict, Optional, Tuple
from database.db import db_manager

logger = logging.getLogger(__name__)


class TelegramApprovalBot:
    """
    Gerencia a comunicação com o bot do Telegram para aprovações financeiras e operacionais.
    """

    def __init__(
        self,
        bot_token: Optional[str] = None,
        admin_chat_id: Optional[str] = None,
        is_test_mode: bool = False,
    ):
        self.bot_token = bot_token or os.getenv("TELEGRAM_BOT_TOKEN", "mock_bot_token")
        self.admin_chat_id = admin_chat_id or os.getenv("TELEGRAM_ADMIN_CHAT_ID", "123456789")
        self.is_test_mode = is_test_mode or (self.bot_token == "mock_bot_token")

    # -----------------------------------------------------------------
    # FORMATAÇÃO DE MENSAGENS E TECLADOS INLINE
    # -----------------------------------------------------------------

    @staticmethod
    def format_sample_approval_message(
        creator: Dict[str, Any],
        product: Dict[str, Any],
        expected_profit: float,
        expected_roi_ratio: float,
    ) -> str:
        """Formata mensagem rica com os dados financeiros para validação de amostra."""
        handle = creator.get("handle", "@criador")
        followers = creator.get("followers_count", 0)
        niche = creator.get("niche", "Geral")
        prod_name = product.get("name", "Produto Viral")
        sample_cost = creator.get("sample_cost", creator.get("sample_cost_brl", 30.00))

        message = (
            f"📦 *SOLICITAÇÃO DE ENVIO DE AMOSTRA FÍSICA*\n"
            f"━━━━━━━━━━━━━━━━━━━━━━━━━━━━\n"
            f"🏷️ *Modo:* AFILIAÇÃO DIRETA (ZERO-TOUCH MVP)\n"
            f"📦 *Estoque Próprio:* DISPENSADO (Fulfillment direto da plataforma/fornecedor)\n"
            f"👤 *Criador:* `{handle}`\n"
            f"👥 *Seguidores:* {followers:,}\n"
            f"🎯 *Nicho:* {niche}\n"
            f"━━━━━━━━━━━━━━━━━━━━━━━━━━━━\n"
            f"🎁 *Produto:* {prod_name}\n"
            f"💰 *Custo da Amostra:* R$ {sample_cost:.2f}\n"
            f"📊 *E[Lucro] Estimado:* R$ {expected_profit:.2f}\n"
            f"📈 *Razão de Retorno (ROI):* {expected_roi_ratio:.2f}x\n"
            f"━━━━━━━━━━━━━━━━━━━━━━━━━━━━\n"
            f"🛡️ *Trava de Segurança:* {'APROVADA (ROI >= 3.0x) ✅' if expected_roi_ratio >= 3.0 else 'ALERTA DE RISCO ⚠️'}\n\n"
            f"Deseja autorizar a amostra para este criador no modelo de Afiliação Direta?"
        )
        return message

    @staticmethod
    def format_affiliate_campaign_approval_message(
        creator: Dict[str, Any],
        product: Dict[str, Any],
        commission_rate_pct: float,
        expected_profit: float,
        expected_roi_ratio: float,
    ) -> str:
        """Formata mensagem de aprovação de comissão e campanha direta de criador no MVP."""
        handle = creator.get("handle", "@criador")
        followers = creator.get("followers_count", 0)
        niche = creator.get("niche", "Geral")
        prod_name = product.get("name", "Produto Viral")
        sample_cost = creator.get("sample_cost", creator.get("sample_cost_brl", 30.00))

        message = (
            f"🤝 *VALIDAÇÃO DE CAMPANHA & AFILIAÇÃO DIRETA (MVP)*\n"
            f"━━━━━━━━━━━━━━━━━━━━━━━━━━━━\n"
            f"🏷️ *Modo Operacional:* AFILIAÇÃO DIRETA (ZERO-TOUCH)\n"
            f"📦 *Estoque Próprio:* DISPENSADO (Zero inventário físico)\n"
            f"👤 *Criador:* `{handle}` ({followers:,} seguidores)\n"
            f"🎯 *Nicho:* {niche}\n"
            f"🎁 *Produto:* {prod_name}\n"
            f"━━━━━━━━━━━━━━━━━━━━━━━━━━━━\n"
            f"💰 *Comissão Proposta:* {commission_rate_pct:.1f}%\n"
            f"📦 *Custo Amostra Solicitada:* R$ {sample_cost:.2f}\n"
            f"📊 *E[Lucro Líquido Afiliado]:* R$ {expected_profit:.2f}\n"
            f"📈 *Razão de Retorno (ROI):* {expected_roi_ratio:.2f}x\n"
            f"🛡️ *Trava Financeira:* {'APROVADA (ROI >= 3.0x) ✅' if expected_roi_ratio >= 3.0 else 'ALERTA DE RISCO ⚠️'}\n"
            f"━━━━━━━━━━━━━━━━━━━━━━━━━━━━\n"
            f"Autoriza a ativação da campanha de afiliação e autorização de amostra?"
        )
        return message

    @staticmethod
    def create_sample_approval_keyboard(approval_id: str) -> Dict[str, Any]:
        """Cria o teclado inline do Telegram para aprovação ou rejeição de amostra."""
        return {
            "inline_keyboard": [
                [
                    {
                        "text": "✅ Aprovar Amostra",
                        "callback_data": f"approve_sample:{approval_id}",
                    },
                    {
                        "text": "❌ Rejeitar",
                        "callback_data": f"reject_sample:{approval_id}",
                    },
                ]
            ]
        }

    @staticmethod
    def format_price_approval_message(product: Dict[str, Any]) -> str:
        """Formata mensagem de validação de preço e margem de lançamento."""
        name = product.get("name", "Produto")
        cost = product.get("cost_price", 0.0)
        suggested = product.get("suggested_price", 0.0)
        margin = product.get("net_margin_pct", 0.0)
        pvs = product.get("pvs_score", 0.0)

        message = (
            f"🏷️ *VALIDAÇÃO DE PREÇO & MARGEM DE LANÇAMENTO*\n"
            f"━━━━━━━━━━━━━━━━━━━━━━━━━━━━\n"
            f"📦 *Produto:* {name}\n"
            f"🔬 *Score PVS:* {pvs:.1f} / 100\n"
            f"📉 *Custo Unitário Total:* R$ {cost:.2f}\n"
            f"🏷️ *Preço de Venda Sugerido:* R$ {suggested:.2f}\n"
            f"💎 *Margem Líquida Estimada:* {margin:.2f}%\n"
            f"━━━━━━━━━━━━━━━━━━━━━━━━━━━━\n"
            f"Confirma o preço de venda para ativação dos anúncios e catálogo?"
        )
        return message

    @staticmethod
    def create_price_approval_keyboard(approval_id: str) -> Dict[str, Any]:
        """Cria o teclado inline do Telegram para aprovação de preço."""
        return {
            "inline_keyboard": [
                [
                    {
                        "text": "✅ Aprovar Preço",
                        "callback_data": f"approve_price:{approval_id}",
                    },
                    {
                        "text": "❌ Rejeitar Preço",
                        "callback_data": f"reject_price:{approval_id}",
                    },
                ]
            ]
        }

    # -----------------------------------------------------------------
    # DISPARO DE APROVAÇÕES
    # -----------------------------------------------------------------

    def request_sample_approval(
        self,
        creator: Dict[str, Any],
        product: Dict[str, Any],
        expected_profit: float,
        expected_roi_ratio: float,
        scripts: Optional[List[Dict[str, Any]]] = None,
    ) -> Tuple[str, Dict[str, Any]]:
        """
        Registra a solicitação na tabela `pending_approvals` e envia o alerta interativo.
        Retorna o ID da aprovação e a carga do evento.
        """
        payload = {
            "creator": creator,
            "product": product,
            "expected_profit": expected_profit,
            "expected_roi_ratio": expected_roi_ratio,
            "scripts": [s if isinstance(s, dict) else s.model_dump() for s in (scripts or [])],
        }

        # Deduplicação preventiva: verifica se já existe uma aprovação PENDING para este mesmo produto
        prod_name = (product.get("name") or "").strip().lower()
        existing = db_manager.list_pending_approvals(status="PENDING")
        approval_id = None
        for item in existing:
            p = item.get("payload", {})
            if isinstance(p, str):
                try:
                    p = json.loads(p)
                except Exception:
                    p = {}
            if (p.get("product", {}).get("name") or "").strip().lower() == prod_name:
                approval_id = item["id"]
                break

        if not approval_id:
            approval_id = db_manager.create_pending_approval(
                approval_type="SAMPLE_SHIPMENT",
                payload=payload,
            )

        message_text = self.format_sample_approval_message(
            creator=creator,
            product=product,
            expected_profit=expected_profit,
            expected_roi_ratio=expected_roi_ratio,
        )
        keyboard = self.create_sample_approval_keyboard(approval_id)

        # Em modo de teste, simula o envio
        if self.is_test_mode:
            logger.info(f"[Mock Telegram] Alerta enviado com sucesso. Approval ID: {approval_id}")
            return approval_id, {
                "ok": True,
                "message_id": 99999,
                "text": message_text,
                "reply_markup": keyboard,
            }

        # Em ambiente de produção com token real
        import urllib.request
        url = f"https://api.telegram.org/bot{self.bot_token}/sendMessage"
        req_data = json.dumps({
            "chat_id": self.admin_chat_id,
            "text": message_text,
            "parse_mode": "Markdown",
            "reply_markup": keyboard,
        }).encode("utf-8")

        req = urllib.request.Request(url, data=req_data, headers={"Content-Type": "application/json"})
        with urllib.request.urlopen(req) as resp:
            res_json = json.loads(resp.read().decode("utf-8"))
            return approval_id, res_json

    # -----------------------------------------------------------------
    # PROCESSAMENTO DE RESPOSTA DO USUÁRIO (CALLBACK QUERY)
    # -----------------------------------------------------------------

    def handle_callback_query(self, callback_data: str) -> Dict[str, Any]:
        """
        Processa o clique no botão inline do Telegram e atualiza o banco de dados.
        Formato de callback_data: 'approve_sample:<approval_id>' ou 'reject_sample:<approval_id>'
        """
        if ":" not in callback_data:
            return {"success": False, "error": "Formato de callback_data inválido"}

        action, approval_id = callback_data.split(":", 1)

        if action in ("approve_sample", "approve_price"):
            status = "APPROVED"
        elif action in ("reject_sample", "reject_price"):
            status = "REJECTED"
        else:
            return {"success": False, "error": f"Ação desconhecida: {action}"}

        success = db_manager.resolve_pending_approval(approval_id, status)
        if not success:
            return {"success": False, "error": "Registro de aprovação não encontrado ou já resolvido"}

        approval = db_manager.get_pending_approval(approval_id)
        if approval and approval.get("approval_type") == "SAMPLE_SHIPMENT":
            payload = approval.get("payload", {})
            creator_handle = payload.get("creator", {}).get("handle")
            if creator_handle:
                new_creator_status = "APPROVED" if status == "APPROVED" else "NOT_SENT"
                db_manager.update_creator_sample_status(creator_handle, new_creator_status)

        return {
            "success": True,
            "approval_id": approval_id,
            "action": action,
            "status": status,
            "approval_data": approval,
        }


# Instância global singleton
telegram_bot = TelegramApprovalBot()


def format_sample_approval_message(
    creator_or_handle: Any,
    product_or_name: Any = None,
    expected_profit: float = 0.0,
    expected_roi_ratio: float = 0.0,
    **kwargs,
) -> str:
    """Wrapper de conveniência para formatação de aprovação de amostra."""
    if isinstance(creator_or_handle, dict):
        creator = creator_or_handle
    else:
        creator = {"handle": creator_or_handle, "sample_cost": kwargs.get("sample_cost", 30.0)}
    if isinstance(product_or_name, dict):
        product = product_or_name
    else:
        product = {"name": product_or_name or "Produto Viral"}
    roi = expected_roi_ratio or kwargs.get("expected_roi", 3.0)
    prof = expected_profit or kwargs.get("expected_profit", 0.0)
    return TelegramApprovalBot.format_sample_approval_message(creator, product, prof, roi)


def format_affiliate_campaign_approval_message(
    creator_or_handle: Any,
    product_or_name: Any = None,
    commission_rate_pct: Optional[float] = None,
    expected_profit: float = 0.0,
    expected_roi_ratio: float = 3.0,
    **kwargs,
) -> str:
    """Wrapper de conveniência para formatação de campanha de afiliação direta."""
    if isinstance(creator_or_handle, dict):
        creator = creator_or_handle
    else:
        creator = {"handle": creator_or_handle}
    if isinstance(product_or_name, dict):
        product = product_or_name
    else:
        product = {"name": product_or_name or "Produto Viral"}
    comm = commission_rate_pct if commission_rate_pct is not None else kwargs.get("affiliate_commission_pct", 15.0)
    roi = expected_roi_ratio or kwargs.get("expected_roi", 3.0)
    prof = expected_profit or kwargs.get("expected_profit", 0.0)
    return TelegramApprovalBot.format_affiliate_campaign_approval_message(creator, product, comm, prof, roi)
