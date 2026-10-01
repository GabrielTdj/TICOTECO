"""
Test Harness: Validação da Interface do Telegram com Human-in-the-Loop.
Garante que os botões inline, formatação de alertas e resolução de callbacks funcionem com precisão.
"""

import pytest
from interfaces.telegram.bot import TelegramApprovalBot
from database.db import db_manager


@pytest.fixture
def bot():
    """Instância do bot em modo de teste."""
    return TelegramApprovalBot(is_test_mode=True)


def test_telegram_sample_message_formatting(bot):
    """Valida o conteúdo e dados do alerta de amostra."""
    creator = {
        "handle": "@casaorganizadinha",
        "followers_count": 48500,
        "niche": "Cozinha",
        "sample_cost": 30.0,
    }
    product = {
        "name": "Mini Selador Térmico",
    }
    expected_profit = 135.0
    expected_roi_ratio = 4.5

    msg = bot.format_sample_approval_message(creator, product, expected_profit, expected_roi_ratio)
    assert "@casaorganizadinha" in msg
    assert "Mini Selador Térmico" in msg
    assert "R$ 30.00" in msg
    assert "R$ 135.00" in msg
    assert "4.50x" in msg
    assert "APROVADA (ROI >= 3.0x) ✅" in msg


def test_telegram_sample_keyboard_structure(bot):
    """Valida que o teclado inline possui os 2 botões obrigatórios."""
    approval_id = "test-uuid-12345"
    keyboard = bot.create_sample_approval_keyboard(approval_id)

    assert "inline_keyboard" in keyboard
    buttons = keyboard["inline_keyboard"][0]
    assert len(buttons) == 2

    # Botão de aprovar
    assert "Aprovar Amostra" in buttons[0]["text"]
    assert buttons[0]["callback_data"] == f"approve_sample:{approval_id}"

    # Botão de rejeitar
    assert "Rejeitar" in buttons[1]["text"]
    assert buttons[1]["callback_data"] == f"reject_sample:{approval_id}"


def test_telegram_price_message_and_keyboard(bot):
    """Valida formatação e botões de aprovação de preço."""
    product = {
        "name": "Mini Selador Térmico",
        "pvs_score": 81.5,
        "cost_price": 34.0,
        "suggested_price": 79.9,
        "net_margin_pct": 57.44,
    }
    msg = bot.format_price_approval_message(product)
    assert "81.5 / 100" in msg
    assert "57.44%" in msg

    kb = bot.create_price_approval_keyboard("price-id-123")
    assert kb["inline_keyboard"][0][0]["callback_data"] == "approve_price:price-id-123"


def test_request_and_handle_approval_callback_flow(bot):
    """Testa o fluxo completo: disparo de pedido -> clique de aprovação -> atualização de banco."""
    creator = {
        "handle": "@influencer_bot_test",
        "followers_count": 30000,
        "niche": "Utilidades",
        "sample_cost": 25.0,
    }
    product = {"name": "Produto Teste Bot"}
    
    # Registra o criador no banco
    db_manager.save_affiliate_creator(creator)

    # 1. Dispara solicitação
    approval_id, response = bot.request_sample_approval(
        creator=creator,
        product=product,
        expected_profit=90.0,
        expected_roi_ratio=3.6,
    )
    assert approval_id is not None
    assert response["ok"] is True

    # 2. Simula clique no botão [ ✅ Aprovar Amostra ]
    callback_payload = f"approve_sample:{approval_id}"
    result = bot.handle_callback_query(callback_payload)

    assert result["success"] is True
    assert result["status"] == "APPROVED"

    # 3. Verifica se a aprovação foi persistida como APPROVED no banco
    approval = db_manager.get_pending_approval(approval_id)
    assert approval["status"] == "APPROVED"
    assert approval["resolved_at"] is not None

    # 4. Verifica se o status do criador foi promovido para APPROVED
    updated_creator = db_manager.get_affiliate_creator("@influencer_bot_test")
    assert updated_creator["sample_status"] == "APPROVED"
