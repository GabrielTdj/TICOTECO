"""
Test Harness: Validação dos Schemas de Banco de Dados e Modelos de Persistência.
Garante a integridade das 4 tabelas relacionais: products, video_scripts, affiliate_creators e pending_approvals.
"""

import pytest
import uuid
from database.db import (
    DatabaseManager,
    ProductModel,
    VideoScriptModel,
    AffiliateCreatorModel,
    PendingApprovalModel,
)


@pytest.fixture
def test_db():
    """Fixture que fornece um DatabaseManager isolado em memória."""
    db = DatabaseManager(use_sqlite_test_mode=True)
    return db


def test_product_crud_and_validation(test_db):
    """Testa criação, validação e recuperação de produtos."""
    prod_data = {
        "name": "Mini Selador Térmico Portátil",
        "category": "Cozinha",
        "trend_source": "KALODATA",
        "pvs_score": 82.5,
        "cost_price": 18.0,
        "suggested_price": 79.9,
        "net_margin_pct": 57.44,
        "supplier_origin": "NATIONAL",
        "supplier_url": "https://supplier.com/item123",
        "status": "PENDING",
    }

    # Salva no banco
    prod_id = test_db.save_product(prod_data)
    assert prod_id is not None

    # Recupera do banco
    saved_prod = test_db.get_product(prod_id)
    assert saved_prod is not None
    assert saved_prod["name"] == "Mini Selador Térmico Portátil"
    assert saved_prod["pvs_score"] == 82.5
    assert saved_prod["supplier_origin"] == "NATIONAL"

    # Atualiza status
    prod_data["id"] = prod_id
    prod_data["status"] = "APPROVED"
    test_db.save_product(prod_data)

    updated_prod = test_db.get_product(prod_id)
    assert updated_prod["status"] == "APPROVED"


def test_product_invalid_origin_fails_validation():
    """Testa se valores inválidos de supplier_origin disparam erro."""
    with pytest.raises(ValueError):
        ProductModel(
            name="Produto Inválido",
            category="Geral",
            trend_source="TEST",
            pvs_score=50.0,
            cost_price=10.0,
            suggested_price=30.0,
            net_margin_pct=40.0,
            supplier_origin="INVALID_ORIGIN",
        )


def test_video_scripts_crud(test_db):
    """Testa persistência e busca de roteiros associados a um produto."""
    prod_id = test_db.save_product({
        "name": "Produto Script Teste",
        "category": "Beleza",
        "trend_source": "TIKTOK",
        "pvs_score": 80.0,
        "cost_price": 20.0,
        "suggested_price": 89.9,
        "net_margin_pct": 60.0,
        "supplier_origin": "NATIONAL",
    })

    scripts = [
        {
            "hook_type": "PATTERN_INTERRUPT",
            "hook_text": "Pare de jogar comida fora!",
            "body_text": "Esse mini selador fecha qualquer embalagem em 2 segundos.",
            "cta_text": "Clique na sacolinha amarela agora.",
            "retention_3s_pct": 78.5,
        },
        {
            "hook_type": "NEGATIVITY_BIAS",
            "hook_text": "Você com certeza está usando pregadores do jeito errado.",
            "body_text": "Pregadores deixam ar entrar e estragam seus biscoitos.",
            "cta_text": "Garanta o seu com frete grátis no link.",
            "retention_3s_pct": 82.0,
        },
    ]

    script_ids = test_db.save_video_scripts(prod_id, scripts)
    assert len(script_ids) == 2

    saved_scripts = test_db.get_video_scripts(prod_id)
    assert len(saved_scripts) == 2
    assert saved_scripts[0]["hook_type"] in ("PATTERN_INTERRUPT", "NEGATIVITY_BIAS")


def test_affiliate_creators_crud(test_db):
    """Testa criação e atualização de criadores afiliados."""
    creator_data = {
        "handle": "@influencer_teste",
        "platform": "TIKTOK",
        "followers_count": 55000,
        "niche": "Achadinhos",
        "compliance_score": 0.95,
        "expected_roi_ratio": 4.2,
        "sample_status": "NOT_SENT",
        "sample_cost": 32.0,
    }

    c_id = test_db.save_affiliate_creator(creator_data)
    assert c_id is not None

    creator = test_db.get_affiliate_creator("@influencer_teste")
    assert creator is not None
    assert creator["followers_count"] == 55000
    assert creator["sample_status"] == "NOT_SENT"

    # Atualiza status de amostra
    success = test_db.update_creator_sample_status("@influencer_teste", "APPROVED")
    assert success is True

    updated_creator = test_db.get_affiliate_creator("@influencer_teste")
    assert updated_creator["sample_status"] == "APPROVED"


def test_pending_approvals_lifecycle(test_db):
    """Testa o ciclo de vida completo da tabela pending_approvals (Human-in-the-loop)."""
    payload = {
        "creator_handle": "@criador_top",
        "sample_cost": 30.0,
        "expected_roi": 4.5,
    }

    approval_id = test_db.create_pending_approval(
        approval_type="SAMPLE_SHIPMENT",
        payload=payload,
    )
    assert approval_id is not None

    pending_list = test_db.list_pending_approvals(status="PENDING")
    assert any(a["id"] == approval_id for a in pending_list)

    # Resolve aprovando
    res = test_db.resolve_pending_approval(approval_id, status="APPROVED")
    assert res is True

    record = test_db.get_pending_approval(approval_id)
    assert record["status"] == "APPROVED"
    assert record["resolved_at"] is not None

    # Verifica que não está mais na lista de pendentes
    pending_list_after = test_db.list_pending_approvals(status="PENDING")
    assert not any(a["id"] == approval_id for a in pending_list_after)


def test_published_items_crud(test_db):
    """Testa criação, recuperação e listagem de itens publicados na tabela published_items."""
    item_payload = {
        "item_id": "MLB999888777",
        "platform": "MERCADO_LIVRE",
        "product_id": "prod_selador_001",
        "title": "Mini Selador Portátil",
        "payload": {"price": 59.90, "title": "Mini Selador Portátil"},
        "response": {"id": "MLB999888777", "status": "active"},
        "status": "ACTIVE",
    }

    # Salva item
    saved_id = test_db.save_published_item(item_payload)
    assert saved_id == "MLB999888777"

    # Recupera por item_id
    item = test_db.get_published_item("MLB999888777")
    assert item is not None
    assert item["item_id"] == "MLB999888777"
    assert item["platform"] == "MERCADO_LIVRE"
    assert item["status"] == "ACTIVE"
    assert isinstance(item["payload"], dict)
    assert item["payload"]["price"] == 59.90

    # Lista por plataforma
    ml_items = test_db.get_published_items(platform="MERCADO_LIVRE")
    assert any(i["item_id"] == "MLB999888777" for i in ml_items)


def test_logs_crud(test_db):
    """Testa inserção e recuperação de logs estruturados na tabela logs para diagnóstico."""
    log_entry = {
        "level": "ERROR",
        "source": "MERCADO_LIVRE_PUBLISHER",
        "message": "Falha 400: Categoria inválida para o produto",
        "details": {"error_code": "MLB_CAT_400", "attempt": 1},
    }

    log_id = test_db.save_log(log_entry)
    assert log_id is not None

    logs = test_db.get_logs(level="ERROR", source="MERCADO_LIVRE_PUBLISHER")
    assert len(logs) >= 1
    target = next((l for l in logs if l["id"] == log_id), None)
    assert target is not None
    assert target["level"] == "ERROR"
    assert target["source"] == "MERCADO_LIVRE_PUBLISHER"
    assert "Categoria inválida" in target["message"]

