"""
🧪 EVALUATION HARNESS - MODO PILOTO AUTOMÁTICO & FORMATADOR EXECUTIVO
Testa a lógica de horários de pico, monitor de cotas do plano gratuito
e formatação limpa do card de aprovação do Telegram.
"""

import pytest
from server import AutoPilotConfig, format_executive_telegram_card


def test_autopilot_config_and_peak_hours():
    """Valida os horários de pico estratégicos e limites do plano grátis."""
    assert "08:30" in AutoPilotConfig.peak_hours
    assert "13:00" in AutoPilotConfig.peak_hours
    assert "18:30" in AutoPilotConfig.peak_hours
    assert AutoPilotConfig.timezone_offset_hours == -3
    assert AutoPilotConfig.daily_quota_limit == 1500
    assert AutoPilotConfig.r2_storage_limit_mb == 10240


def test_format_executive_telegram_card():
    """Valida que o card executivo contém todas as informações de lucro sem jargões."""
    mock_output = {
        "mined_product": {
            "name": "Mini Selador Térmico Portátil",
            "suggested_price": 79.90,
            "net_margin_pct": 20.0,
        },
        "pvs_score": 88.5,
        "generated_scripts": [
            {"hook_type": "PATTERN_INTERRUPT", "hook_text": "Para tudo! Olha esse selador..."},
            {"hook_type": "NEGATIVITY_BIAS", "hook_text": "Não cometa esse erro..."},
            {"hook_type": "VISUAL_DEMONSTRATION", "hook_text": "Olha o que acontece agora..."},
            {"hook_type": "OPEN_CURIOSITY", "hook_text": "Tem um achadinho secreto..."},
            {"hook_type": "FACTORY_SECRET", "hook_text": "Segredo revelado..."},
        ],
        "creators_approved_for_sample": [
            {
                "creator": {"handle": "@casaorganizadinha", "followers_count": 48500},
                "roi_analysis": {"expected_profit_brl": 733.09, "expected_roi_ratio": 24.4},
            }
        ],
        "pending_approval_id": "app_test_12345",
    }

    card_text, reply_markup = format_executive_telegram_card(mock_output, slot_label="13:00")

    # 1. Verifica presença das informações chave
    assert "Mini Selador Térmico Portátil" in card_text
    assert "R$ 79.90" in card_text
    assert "20.0%" in card_text
    assert "Score 88.5/100" in card_text
    assert "@casaorganizadinha" in card_text
    assert "R$ 733.09" in card_text
    assert "13:00" in card_text

    # 2. Verifica ausência de jargões técnicos crus
    assert "Flesch Score" not in card_text
    assert "AffiliateRiskCritic" not in card_text

    # 3. Verifica teclado inline com botões de aprovar e rejeitar
    assert reply_markup is not None
    keyboard = reply_markup.inline_keyboard
    assert len(keyboard) >= 1
    assert "APROVAR DISPARO" in keyboard[0][0].text
    assert keyboard[0][0].callback_data == "approve_sample:app_test_12345"
    assert "REJEITAR" in keyboard[0][1].text
