"""
Módulo de Gerenciamento de Banco de Dados e Persistência de Estado (PostgreSQL / Supabase).
Fornece suporte a conexões reais e fallback seguro para SQLite em ambientes de teste offline.
"""

import os
import json
import uuid
import sqlite3
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional, Union
from pydantic import BaseModel, Field, field_validator
from dotenv import load_dotenv

load_dotenv()


def utc_now() -> datetime:
    return datetime.now(timezone.utc)


# =====================================================================
# 1. MODELOS PYDANTIC (CONTRATOS DE DADOS ESTRITOS)
# =====================================================================

class ProductModel(BaseModel):
    id: Optional[str] = Field(default_factory=lambda: str(uuid.uuid4()))
    name: str = Field(..., min_length=2, max_length=255)
    category: str = Field(..., max_length=100)
    trend_source: str = Field(..., max_length=50)
    pvs_score: float = Field(..., ge=0.0, le=100.0)
    cost_price: float = Field(..., ge=0.0)
    suggested_price: float = Field(..., ge=0.0)
    net_margin_pct: float = Field(..., ge=-100.0, le=1000.0)
    supplier_origin: str = Field(default="NATIONAL")
    supplier_url: Optional[str] = None
    status: str = Field(default="PENDING")
    created_at: Optional[datetime] = Field(default_factory=utc_now)
    updated_at: Optional[datetime] = Field(default_factory=utc_now)

    @field_validator("supplier_origin")
    def validate_origin(cls, v: str) -> str:
        if v not in ("NATIONAL", "INTERNATIONAL"):
            raise ValueError("supplier_origin deve ser 'NATIONAL' ou 'INTERNATIONAL'")
        return v

    @field_validator("status")
    def validate_status(cls, v: str) -> str:
        valid_statuses = ("PENDING", "APPROVED", "REJECTED", "ACTIVE", "PAUSED")
        if v not in valid_statuses:
            raise ValueError(f"status inválido. Deve ser um de: {valid_statuses}")
        return v


class VideoScriptModel(BaseModel):
    id: Optional[str] = Field(default_factory=lambda: str(uuid.uuid4()))
    product_id: str
    hook_type: str = Field(..., max_length=50)
    hook_text: str = Field(..., min_length=3)
    body_text: str = Field(..., min_length=5)
    cta_text: str = Field(..., min_length=3)
    video_rendered_url: Optional[str] = None
    views_count: int = Field(default=0, ge=0)
    retention_3s_pct: float = Field(default=0.0, ge=0.0, le=100.0)
    sales_attributed_count: int = Field(default=0, ge=0)
    created_at: Optional[datetime] = Field(default_factory=utc_now)


class AffiliateCreatorModel(BaseModel):
    id: Optional[str] = Field(default_factory=lambda: str(uuid.uuid4()))
    handle: str = Field(..., max_length=100)
    platform: str = Field(default="TIKTOK", max_length=30)
    followers_count: int = Field(..., ge=0)
    niche: str = Field(..., max_length=100)
    compliance_score: float = Field(default=1.0, ge=0.0, le=1.0)
    expected_roi_ratio: Optional[float] = Field(default=None, ge=-1000.0)
    sample_status: str = Field(default="NOT_SENT")
    sample_cost: Optional[float] = Field(default=None, ge=0.0)
    created_at: Optional[datetime] = Field(default_factory=utc_now)

    @field_validator("sample_status")
    def validate_sample_status(cls, v: str) -> str:
        valid_statuses = (
            "NOT_SENT",
            "PENDING_APPROVAL",
            "APPROVED",
            "SHIPPED",
            "DELIVERED",
            "VIDEO_POSTED",
            "OVERDUE",
        )
        if v not in valid_statuses:
            raise ValueError(f"sample_status inválido. Deve ser um de: {valid_statuses}")
        return v


class PendingApprovalModel(BaseModel):
    id: Optional[str] = Field(default_factory=lambda: str(uuid.uuid4()))
    approval_type: str = Field(...)
    payload: Dict[str, Any] = Field(default_factory=dict)
    status: str = Field(default="PENDING")
    telegram_message_id: Optional[int] = None
    created_at: Optional[datetime] = Field(default_factory=utc_now)
    resolved_at: Optional[datetime] = None

    @field_validator("approval_type")
    def validate_approval_type(cls, v: str) -> str:
        valid_types = ("SAMPLE_SHIPMENT", "PRICE_OVERRIDE", "NEW_CAMPAIGN")
        if v not in valid_types:
            raise ValueError(f"approval_type inválido. Deve ser um de: {valid_types}")
        return v

    @field_validator("status")
    def validate_status(cls, v: str) -> str:
        valid = ("PENDING", "APPROVED", "REJECTED")
        if v not in valid:
            raise ValueError(f"status inválido. Deve ser um de: {valid}")
        return v


# =====================================================================
# 2. GERENCIADOR DE BANCO DE DADOS (POSTGRESQL / SQLITE FALLBACK)
# =====================================================================

class DatabaseManager:
    """
    Gerencia conexões e operações de persistência.
    Utiliza PostgreSQL (via psycopg2 ou Supabase) quando configurado,
    com fallback transparente para SQLite para testes unitários determinísticos.
    """

    def __init__(self, database_url: Optional[str] = None, use_sqlite_test_mode: bool = False):
        self.database_url = database_url or os.getenv("DATABASE_URL") or os.getenv("SUPABASE_DB_URL")
        self.use_sqlite = use_sqlite_test_mode or (not self.database_url)
        self.sqlite_db_path = os.getenv("SQLITE_TEST_DB_PATH", ":memory:")
        self._sqlite_conn: Optional[sqlite3.Connection] = None

        if self.use_sqlite:
            self._init_sqlite()
        else:
            self._init_postgres()

    def _init_postgres(self) -> None:
        """Garante que as tabelas necessárias existam no PostgreSQL / Supabase."""
        try:
            import psycopg2
            migrations_path = os.path.join(os.path.dirname(__file__), "migrations.sql")
            if os.path.exists(migrations_path):
                with open(migrations_path, "r", encoding="utf-8") as f:
                    sql = f.read()
                with psycopg2.connect(self.database_url) as conn:
                    with conn.cursor() as cur:
                        cur.execute(sql)
                    conn.commit()
        except Exception as e:
            import logging
            logging.getLogger("DatabaseManager").warning(
                f"Aviso ao verificar tabelas no PostgreSQL/Supabase: {e}"
            )

    def _init_sqlite(self) -> None:
        """Inicializa esquema SQLite em memória ou arquivo local."""
        if self.sqlite_db_path == ":memory:" or not self._sqlite_conn:
            self._sqlite_conn = sqlite3.connect(self.sqlite_db_path, check_same_thread=False)
            self._sqlite_conn.row_factory = sqlite3.Row
            self._create_sqlite_tables()

    def _create_sqlite_tables(self) -> None:
        """Cria as tabelas no SQLite compatíveis com as migrações PostgreSQL."""
        cursor = self._sqlite_conn.cursor()
        cursor.executescript("""
        CREATE TABLE IF NOT EXISTS products (
            id TEXT PRIMARY KEY,
            name TEXT NOT NULL,
            category TEXT NOT NULL,
            trend_source TEXT NOT NULL,
            pvs_score REAL NOT NULL,
            cost_price REAL NOT NULL,
            suggested_price REAL NOT NULL,
            net_margin_pct REAL NOT NULL,
            supplier_origin TEXT CHECK (supplier_origin IN ('NATIONAL', 'INTERNATIONAL')),
            supplier_url TEXT,
            status TEXT DEFAULT 'PENDING' CHECK (status IN ('PENDING', 'APPROVED', 'REJECTED', 'ACTIVE', 'PAUSED')),
            created_at TEXT DEFAULT (datetime('now')),
            updated_at TEXT DEFAULT (datetime('now'))
        );

        CREATE TABLE IF NOT EXISTS video_scripts (
            id TEXT PRIMARY KEY,
            product_id TEXT NOT NULL,
            hook_type TEXT NOT NULL,
            hook_text TEXT NOT NULL,
            body_text TEXT NOT NULL,
            cta_text TEXT NOT NULL,
            video_rendered_url TEXT,
            views_count INTEGER DEFAULT 0,
            retention_3s_pct REAL DEFAULT 0.0,
            sales_attributed_count INTEGER DEFAULT 0,
            created_at TEXT DEFAULT (datetime('now')),
            FOREIGN KEY (product_id) REFERENCES products(id) ON DELETE CASCADE
        );

        CREATE TABLE IF NOT EXISTS affiliate_creators (
            id TEXT PRIMARY KEY,
            handle TEXT NOT NULL UNIQUE,
            platform TEXT NOT NULL,
            followers_count INTEGER NOT NULL,
            niche TEXT NOT NULL,
            compliance_score REAL DEFAULT 1.00,
            expected_roi_ratio REAL,
            sample_status TEXT DEFAULT 'NOT_SENT' CHECK (sample_status IN ('NOT_SENT', 'PENDING_APPROVAL', 'APPROVED', 'SHIPPED', 'DELIVERED', 'VIDEO_POSTED', 'OVERDUE')),
            sample_cost REAL,
            created_at TEXT DEFAULT (datetime('now'))
        );

        CREATE TABLE IF NOT EXISTS pending_approvals (
            id TEXT PRIMARY KEY,
            approval_type TEXT NOT NULL CHECK (approval_type IN ('SAMPLE_SHIPMENT', 'PRICE_OVERRIDE', 'NEW_CAMPAIGN')),
            payload TEXT NOT NULL,
            status TEXT DEFAULT 'PENDING' CHECK (status IN ('PENDING', 'APPROVED', 'REJECTED')),
            telegram_message_id INTEGER,
            created_at TEXT DEFAULT (datetime('now')),
            resolved_at TEXT
        );

        CREATE TABLE IF NOT EXISTS published_items (
            id TEXT PRIMARY KEY,
            item_id TEXT NOT NULL UNIQUE,
            platform TEXT NOT NULL DEFAULT 'MERCADO_LIVRE',
            product_id TEXT,
            title TEXT,
            payload TEXT,
            response TEXT,
            status TEXT DEFAULT 'ACTIVE',
            created_at TEXT DEFAULT (datetime('now'))
        );

        CREATE TABLE IF NOT EXISTS logs (
            id TEXT PRIMARY KEY,
            level TEXT NOT NULL,
            source TEXT NOT NULL,
            message TEXT NOT NULL,
            details TEXT,
            created_at TEXT DEFAULT (datetime('now'))
        );
        """)
        self._sqlite_conn.commit()

    # -----------------------------------------------------------------
    # CRUD: PRODUTOS
    # -----------------------------------------------------------------

    def save_product(self, product: Union[ProductModel, Dict[str, Any]]) -> str:
        """Salva ou atualiza um produto no banco."""
        if isinstance(product, dict):
            prod_model = ProductModel(**product)
        else:
            prod_model = product

        if self.use_sqlite:
            cursor = self._sqlite_conn.cursor()
            cursor.execute(
                """
                INSERT OR REPLACE INTO products (
                    id, name, category, trend_source, pvs_score, cost_price,
                    suggested_price, net_margin_pct, supplier_origin, supplier_url,
                    status, created_at, updated_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    prod_model.id,
                    prod_model.name,
                    prod_model.category,
                    prod_model.trend_source,
                    prod_model.pvs_score,
                    prod_model.cost_price,
                    prod_model.suggested_price,
                    prod_model.net_margin_pct,
                    prod_model.supplier_origin,
                    prod_model.supplier_url,
                    prod_model.status,
                    prod_model.created_at.isoformat() if prod_model.created_at else utc_now().isoformat(),
                    utc_now().isoformat(),
                ),
            )
            self._sqlite_conn.commit()
            return prod_model.id
        else:
            import psycopg2
            with psycopg2.connect(self.database_url) as conn:
                with conn.cursor() as cur:
                    cur.execute(
                        """
                        INSERT INTO products (
                            id, name, category, trend_source, pvs_score, cost_price,
                            suggested_price, net_margin_pct, supplier_origin, supplier_url,
                            status, created_at, updated_at
                        ) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
                        ON CONFLICT (id) DO UPDATE SET
                            name = EXCLUDED.name,
                            pvs_score = EXCLUDED.pvs_score,
                            cost_price = EXCLUDED.cost_price,
                            suggested_price = EXCLUDED.suggested_price,
                            net_margin_pct = EXCLUDED.net_margin_pct,
                            status = EXCLUDED.status,
                            updated_at = NOW()
                        RETURNING id;
                        """,
                        (
                            prod_model.id,
                            prod_model.name,
                            prod_model.category,
                            prod_model.trend_source,
                            prod_model.pvs_score,
                            prod_model.cost_price,
                            prod_model.suggested_price,
                            prod_model.net_margin_pct,
                            prod_model.supplier_origin,
                            prod_model.supplier_url,
                            prod_model.status,
                            prod_model.created_at,
                            prod_model.updated_at,
                        ),
                    )
                    return cur.fetchone()[0]

    def get_product(self, product_id: str) -> Optional[Dict[str, Any]]:
        """Recupera um produto pelo ID."""
        if self.use_sqlite:
            cursor = self._sqlite_conn.cursor()
            cursor.execute("SELECT * FROM products WHERE id = ?", (product_id,))
            row = cursor.fetchone()
            return dict(row) if row else None
        else:
            import psycopg2
            from psycopg2.extras import RealDictCursor
            with psycopg2.connect(self.database_url) as conn:
                with conn.cursor(cursor_factory=RealDictCursor) as cur:
                    cur.execute("SELECT * FROM products WHERE id = %s", (product_id,))
                    row = cur.fetchone()
                    return dict(row) if row else None

    def list_products(self, status: Optional[str] = None, limit: int = 50) -> List[Dict[str, Any]]:
        """Lista produtos com filtro opcional de status ordenados pelos mais recentes."""
        if self.use_sqlite:
            cursor = self._sqlite_conn.cursor()
            if status:
                cursor.execute("SELECT * FROM products WHERE status = ? ORDER BY created_at DESC LIMIT ?", (status, limit))
            else:
                cursor.execute("SELECT * FROM products ORDER BY created_at DESC LIMIT ?", (limit,))
            return [dict(row) for row in cursor.fetchall()]
        else:
            import psycopg2
            from psycopg2.extras import RealDictCursor
            with psycopg2.connect(self.database_url) as conn:
                with conn.cursor(cursor_factory=RealDictCursor) as cur:
                    if status:
                        cur.execute("SELECT * FROM products WHERE status = %s ORDER BY created_at DESC LIMIT %s", (status, limit))
                    else:
                        cur.execute("SELECT * FROM products ORDER BY created_at DESC LIMIT %s", (limit,))
                    return [dict(row) for row in cur.fetchall()]

    # -----------------------------------------------------------------
    # CRUD: ROTEIROS DE VÍDEO
    # -----------------------------------------------------------------

    def save_video_script(self, script: Union[VideoScriptModel, Dict[str, Any]]) -> str:
        """Salva um roteiro de vídeo associado a um produto."""
        if isinstance(script, dict):
            s_model = VideoScriptModel(**script)
        else:
            s_model = script

        if self.use_sqlite:
            cursor = self._sqlite_conn.cursor()
            cursor.execute(
                """
                INSERT OR REPLACE INTO video_scripts (
                    id, product_id, hook_type, hook_text, body_text, cta_text,
                    video_rendered_url, views_count, retention_3s_pct, sales_attributed_count, created_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    s_model.id,
                    s_model.product_id,
                    s_model.hook_type,
                    s_model.hook_text,
                    s_model.body_text,
                    s_model.cta_text,
                    s_model.video_rendered_url,
                    s_model.views_count,
                    s_model.retention_3s_pct,
                    s_model.sales_attributed_count,
                    s_model.created_at.isoformat() if s_model.created_at else utc_now().isoformat(),
                ),
            )
            self._sqlite_conn.commit()
            return s_model.id
        else:
            import psycopg2
            with psycopg2.connect(self.database_url) as conn:
                with conn.cursor() as cur:
                    cur.execute(
                        """
                        INSERT INTO video_scripts (
                            id, product_id, hook_type, hook_text, body_text, cta_text,
                            video_rendered_url, views_count, retention_3s_pct, sales_attributed_count, created_at
                        ) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
                        RETURNING id;
                        """,
                        (
                            s_model.id,
                            s_model.product_id,
                            s_model.hook_type,
                            s_model.hook_text,
                            s_model.body_text,
                            s_model.cta_text,
                            s_model.video_rendered_url,
                            s_model.views_count,
                            s_model.retention_3s_pct,
                            s_model.sales_attributed_count,
                            s_model.created_at,
                        ),
                    )
                    return cur.fetchone()[0]

    def save_video_scripts(self, product_id: str, scripts: List[Dict[str, Any]]) -> List[str]:
        """Salva uma lista de roteiros para um produto."""
        ids = []
        for s in scripts:
            s_data = dict(s)
            s_data["product_id"] = product_id
            if not s_data.get("id"):
                s_data["id"] = f"{product_id}_{s_data.get('hook_type', 'hook').lower()}"
            script_id = self.save_video_script(s_data)
            ids.append(script_id)
        return ids

    def get_video_scripts(self, product_id: str) -> List[Dict[str, Any]]:
        """Recupera todos os roteiros de um produto."""
        if self.use_sqlite:
            cursor = self._sqlite_conn.cursor()
            cursor.execute("SELECT * FROM video_scripts WHERE product_id = ?", (product_id,))
            return [dict(row) for row in cursor.fetchall()]
        else:
            import psycopg2
            from psycopg2.extras import RealDictCursor
            with psycopg2.connect(self.database_url) as conn:
                with conn.cursor(cursor_factory=RealDictCursor) as cur:
                    cur.execute("SELECT * FROM video_scripts WHERE product_id = %s", (product_id,))
                    return [dict(row) for row in cur.fetchall()]

    # -----------------------------------------------------------------
    # CRUD: CRIADORES AFILIADOS
    # -----------------------------------------------------------------

    def save_affiliate_creator(self, creator: Union[AffiliateCreatorModel, Dict[str, Any]]) -> str:
        """Salva ou atualiza um criador afiliado."""
        if isinstance(creator, dict):
            c_dict = dict(creator)
            if "sample_cost_brl" in c_dict and "sample_cost" not in c_dict:
                c_dict["sample_cost"] = c_dict["sample_cost_brl"]
            c_model = AffiliateCreatorModel(**c_dict)
        else:
            c_model = creator

        if self.use_sqlite:
            cursor = self._sqlite_conn.cursor()
            cursor.execute(
                """
                INSERT OR REPLACE INTO affiliate_creators (
                    id, handle, platform, followers_count, niche,
                    compliance_score, expected_roi_ratio, sample_status, sample_cost, created_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    c_model.id,
                    c_model.handle,
                    c_model.platform,
                    c_model.followers_count,
                    c_model.niche,
                    c_model.compliance_score,
                    c_model.expected_roi_ratio,
                    c_model.sample_status,
                    c_model.sample_cost,
                    c_model.created_at.isoformat() if c_model.created_at else utc_now().isoformat(),
                ),
            )
            self._sqlite_conn.commit()
            return c_model.id
        else:
            import psycopg2
            with psycopg2.connect(self.database_url) as conn:
                with conn.cursor() as cur:
                    cur.execute(
                        """
                        INSERT INTO affiliate_creators (
                            id, handle, platform, followers_count, niche,
                            compliance_score, expected_roi_ratio, sample_status, sample_cost, created_at
                        ) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
                        ON CONFLICT (handle) DO UPDATE SET
                            followers_count = EXCLUDED.followers_count,
                            compliance_score = EXCLUDED.compliance_score,
                            expected_roi_ratio = EXCLUDED.expected_roi_ratio,
                            sample_status = EXCLUDED.sample_status,
                            sample_cost = EXCLUDED.sample_cost
                        RETURNING id;
                        """,
                        (
                            c_model.id,
                            c_model.handle,
                            c_model.platform,
                            c_model.followers_count,
                            c_model.niche,
                            c_model.compliance_score,
                            c_model.expected_roi_ratio,
                            c_model.sample_status,
                            c_model.sample_cost,
                            c_model.created_at,
                        ),
                    )
                    return cur.fetchone()[0]

    def get_affiliate_creator(self, handle_or_id: str) -> Optional[Dict[str, Any]]:
        """Busca criador por handle ou ID."""
        if self.use_sqlite:
            cursor = self._sqlite_conn.cursor()
            cursor.execute("SELECT * FROM affiliate_creators WHERE handle = ? OR id = ?", (handle_or_id, handle_or_id))
            row = cursor.fetchone()
            return dict(row) if row else None
        else:
            import psycopg2
            from psycopg2.extras import RealDictCursor
            with psycopg2.connect(self.database_url) as conn:
                with conn.cursor(cursor_factory=RealDictCursor) as cur:
                    cur.execute("SELECT * FROM affiliate_creators WHERE handle = %s OR id = %s", (handle_or_id, handle_or_id))
                    row = cur.fetchone()
                    return dict(row) if row else None

    def update_creator_sample_status(self, handle: str, status: str) -> bool:
        """Atualiza o status de envio de amostra do criador."""
        if self.use_sqlite:
            cursor = self._sqlite_conn.cursor()
            cursor.execute("UPDATE affiliate_creators SET sample_status = ? WHERE handle = ?", (status, handle))
            self._sqlite_conn.commit()
            return cursor.rowcount > 0
        else:
            import psycopg2
            with psycopg2.connect(self.database_url) as conn:
                with conn.cursor() as cur:
                    cur.execute("UPDATE affiliate_creators SET sample_status = %s WHERE handle = %s", (status, handle))
                    return cur.rowcount > 0

    # -----------------------------------------------------------------
    # CRUD: APROVAÇÕES HUMANAS (HUMAN-IN-THE-LOOP)
    # -----------------------------------------------------------------

    def create_pending_approval(
        self,
        approval_type: str,
        payload: Dict[str, Any],
        telegram_message_id: Optional[int] = None,
    ) -> str:
        """Enfileira um pedido de aprovação humana."""
        approval_id = str(uuid.uuid4())
        model = PendingApprovalModel(
            id=approval_id,
            approval_type=approval_type,
            payload=payload,
            status="PENDING",
            telegram_message_id=telegram_message_id,
            created_at=utc_now(),
        )

        if self.use_sqlite:
            cursor = self._sqlite_conn.cursor()
            cursor.execute(
                """
                INSERT INTO pending_approvals (
                    id, approval_type, payload, status, telegram_message_id, created_at, resolved_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    model.id,
                    model.approval_type,
                    json.dumps(model.payload),
                    model.status,
                    model.telegram_message_id,
                    model.created_at.isoformat(),
                    None,
                ),
            )
            self._sqlite_conn.commit()
            return model.id
        else:
            import psycopg2
            with psycopg2.connect(self.database_url) as conn:
                with conn.cursor() as cur:
                    cur.execute(
                        """
                        INSERT INTO pending_approvals (
                            id, approval_type, payload, status, telegram_message_id, created_at, resolved_at
                        ) VALUES (%s, %s, %s, %s, %s, %s, %s)
                        RETURNING id;
                        """,
                        (
                            model.id,
                            model.approval_type,
                            json.dumps(model.payload),
                            model.status,
                            model.telegram_message_id,
                            model.created_at,
                            None,
                        ),
                    )
                    return cur.fetchone()[0]

    def resolve_pending_approval(self, approval_id: str, status: str) -> bool:
        """Resolve uma aprovação pendente (APPROVED ou REJECTED)."""
        if status not in ("APPROVED", "REJECTED"):
            raise ValueError("Status deve ser 'APPROVED' ou 'REJECTED'")

        now = utc_now()
        if self.use_sqlite:
            cursor = self._sqlite_conn.cursor()
            cursor.execute(
                "UPDATE pending_approvals SET status = ?, resolved_at = ? WHERE id = ?",
                (status, now.isoformat(), approval_id),
            )
            self._sqlite_conn.commit()
            return cursor.rowcount > 0
        else:
            import psycopg2
            with psycopg2.connect(self.database_url) as conn:
                with conn.cursor() as cur:
                    cur.execute(
                        "UPDATE pending_approvals SET status = %s, resolved_at = %s WHERE id = %s",
                        (status, now, approval_id),
                    )
                    return cur.rowcount > 0

    def resolve_all_pending_approvals(self, status: str = "REJECTED") -> int:
        """Resolve todas as aprovações pendentes com status especificado (APPROVED ou REJECTED)."""
        if status not in ("APPROVED", "REJECTED"):
            raise ValueError("Status deve ser 'APPROVED' ou 'REJECTED'")

        now = utc_now()
        if self.use_sqlite:
            cursor = self._sqlite_conn.cursor()
            cursor.execute(
                "UPDATE pending_approvals SET status = ?, resolved_at = ? WHERE status = 'PENDING'",
                (status, now.isoformat()),
            )
            self._sqlite_conn.commit()
            return cursor.rowcount
        else:
            import psycopg2
            with psycopg2.connect(self.database_url) as conn:
                with conn.cursor() as cur:
                    cur.execute(
                        "UPDATE pending_approvals SET status = %s, resolved_at = %s WHERE status = 'PENDING'",
                        (status, now),
                    )
                    return cur.rowcount

    def get_pending_approval(self, approval_id: str) -> Optional[Dict[str, Any]]:
        """Recupera um registro de aprovação pelo ID."""
        if self.use_sqlite:
            cursor = self._sqlite_conn.cursor()
            cursor.execute("SELECT * FROM pending_approvals WHERE id = ?", (approval_id,))
            row = cursor.fetchone()
            if row:
                res = dict(row)
                if isinstance(res["payload"], str):
                    res["payload"] = json.loads(res["payload"])
                return res
            return None
        else:
            import psycopg2
            from psycopg2.extras import RealDictCursor
            with psycopg2.connect(self.database_url) as conn:
                with conn.cursor(cursor_factory=RealDictCursor) as cur:
                    cur.execute("SELECT * FROM pending_approvals WHERE id = %s", (approval_id,))
                    row = cur.fetchone()
                    if row:
                        res = dict(row)
                        if isinstance(res["payload"], str):
                            res["payload"] = json.loads(res["payload"])
                        return res
                    return None

    def list_pending_approvals(self, status: str = "PENDING") -> List[Dict[str, Any]]:
        """Lista todas as aprovações com o status especificado."""
        if self.use_sqlite:
            cursor = self._sqlite_conn.cursor()
            cursor.execute("SELECT * FROM pending_approvals WHERE status = ?", (status,))
            results = []
            for row in cursor.fetchall():
                r = dict(row)
                if isinstance(r["payload"], str):
                    r["payload"] = json.loads(r["payload"])
                results.append(r)
            return results
        else:
            import psycopg2
            from psycopg2.extras import RealDictCursor
            with psycopg2.connect(self.database_url) as conn:
                with conn.cursor(cursor_factory=RealDictCursor) as cur:
                    cur.execute("SELECT * FROM pending_approvals WHERE status = %s", (status,))
                    results = []
                    for row in cur.fetchall():
                        r = dict(row)
                        if isinstance(r["payload"], str):
                            r["payload"] = json.loads(r["payload"])
                        results.append(r)
                    return results

    # -----------------------------------------------------------------
    # CRUD: ITENS PUBLICADOS NOS MARKETPLACES
    # -----------------------------------------------------------------

    def save_published_item(self, item_data: Dict[str, Any]) -> str:
        """Salva ou atualiza um item publicado nos marketplaces (Mercado Livre, etc)."""
        record_id = item_data.get("id") or str(uuid.uuid4())
        item_id = str(item_data.get("item_id", record_id))
        platform = str(item_data.get("platform", "MERCADO_LIVRE"))
        product_id = item_data.get("product_id")
        title = item_data.get("title")
        payload = item_data.get("payload", {})
        response = item_data.get("response", {})
        status = str(item_data.get("status", "ACTIVE"))
        created_at = item_data.get("created_at") or utc_now().isoformat()

        payload_str = json.dumps(payload, ensure_ascii=False) if isinstance(payload, (dict, list)) else str(payload or "")
        response_str = json.dumps(response, ensure_ascii=False) if isinstance(response, (dict, list)) else str(response or "")

        if self.use_sqlite:
            cursor = self._sqlite_conn.cursor()
            cursor.execute(
                """
                INSERT OR REPLACE INTO published_items (
                    id, item_id, platform, product_id, title, payload, response, status, created_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    record_id,
                    item_id,
                    platform,
                    str(product_id) if product_id else None,
                    title,
                    payload_str,
                    response_str,
                    status,
                    created_at,
                ),
            )
            self._sqlite_conn.commit()
            return item_id
        else:
            import psycopg2
            with psycopg2.connect(self.database_url) as conn:
                with conn.cursor() as cur:
                    cur.execute(
                        """
                        INSERT INTO published_items (
                            id, item_id, platform, product_id, title, payload, response, status, created_at
                        ) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s)
                        ON CONFLICT (item_id) DO UPDATE SET
                            title = EXCLUDED.title,
                            response = EXCLUDED.response,
                            status = EXCLUDED.status
                        RETURNING item_id;
                        """,
                        (
                            record_id,
                            item_id,
                            platform,
                            str(product_id) if product_id else None,
                            title,
                            payload_str,
                            response_str,
                            status,
                            created_at,
                        ),
                    )
                    return cur.fetchone()[0]

    def get_published_item(self, item_id: str) -> Optional[Dict[str, Any]]:
        """Recupera um item publicado pelo item_id ou id primário."""
        if self.use_sqlite:
            cursor = self._sqlite_conn.cursor()
            cursor.execute(
                "SELECT * FROM published_items WHERE item_id = ? OR id = ?",
                (item_id, item_id),
            )
            row = cursor.fetchone()
            if row:
                res = dict(row)
                for field in ("payload", "response"):
                    if isinstance(res.get(field), str):
                        try:
                            res[field] = json.loads(res[field])
                        except Exception:
                            pass
                return res
            return None
        else:
            import psycopg2
            from psycopg2.extras import RealDictCursor
            with psycopg2.connect(self.database_url) as conn:
                with conn.cursor(cursor_factory=RealDictCursor) as cur:
                    cur.execute(
                        "SELECT * FROM published_items WHERE item_id = %s OR id = %s",
                        (item_id, item_id),
                    )
                    row = cur.fetchone()
                    if row:
                        res = dict(row)
                        for field in ("payload", "response"):
                            if isinstance(res.get(field), str):
                                try:
                                    res[field] = json.loads(res[field])
                                except Exception:
                                    pass
                        return res
                    return None

    def get_published_items(self, platform: Optional[str] = None, limit: int = 50) -> List[Dict[str, Any]]:
        """Lista itens publicados com filtro opcional por plataforma."""
        if self.use_sqlite:
            cursor = self._sqlite_conn.cursor()
            if platform:
                cursor.execute(
                    "SELECT * FROM published_items WHERE platform = ? ORDER BY created_at DESC LIMIT ?",
                    (platform, limit),
                )
            else:
                cursor.execute(
                    "SELECT * FROM published_items ORDER BY created_at DESC LIMIT ?",
                    (limit,),
                )
            results = []
            for row in cursor.fetchall():
                r = dict(row)
                for field in ("payload", "response"):
                    if isinstance(r.get(field), str):
                        try:
                            r[field] = json.loads(r[field])
                        except Exception:
                            pass
                results.append(r)
            return results
        else:
            import psycopg2
            from psycopg2.extras import RealDictCursor
            with psycopg2.connect(self.database_url) as conn:
                with conn.cursor(cursor_factory=RealDictCursor) as cur:
                    if platform:
                        cur.execute(
                            "SELECT * FROM published_items WHERE platform = %s ORDER BY created_at DESC LIMIT %s",
                            (platform, limit),
                        )
                    else:
                        cur.execute(
                            "SELECT * FROM published_items ORDER BY created_at DESC LIMIT %s",
                            (limit,),
                        )
                    results = []
                    for row in cur.fetchall():
                        r = dict(row)
                        for field in ("payload", "response"):
                            if isinstance(r.get(field), str):
                                try:
                                    r[field] = json.loads(r[field])
                                except Exception:
                                    pass
                        results.append(r)
                    return results

    # -----------------------------------------------------------------
    # CRUD: LOGS DO SISTEMA E AUDITORIA
    # -----------------------------------------------------------------

    def save_log(self, log_data: Dict[str, Any]) -> str:
        """Registra uma entrada de log para auditoria e feedback no painel."""
        record_id = log_data.get("id") or str(uuid.uuid4())
        level = str(log_data.get("level", "INFO")).upper()
        source = str(log_data.get("source", "SYSTEM"))
        message = str(log_data.get("message", ""))
        details = log_data.get("details")
        details_str = json.dumps(details, ensure_ascii=False) if isinstance(details, (dict, list)) else (str(details) if details is not None else None)
        created_at = log_data.get("created_at") or utc_now().isoformat()

        if self.use_sqlite:
            cursor = self._sqlite_conn.cursor()
            cursor.execute(
                """
                INSERT INTO logs (id, level, source, message, details, created_at)
                VALUES (?, ?, ?, ?, ?, ?)
                """,
                (record_id, level, source, message, details_str, created_at),
            )
            self._sqlite_conn.commit()
            return record_id
        else:
            import psycopg2
            with psycopg2.connect(self.database_url) as conn:
                with conn.cursor() as cur:
                    cur.execute(
                        """
                        INSERT INTO logs (id, level, source, message, details, created_at)
                        VALUES (%s, %s, %s, %s, %s, %s)
                        RETURNING id;
                        """,
                        (record_id, level, source, message, details_str, created_at),
                    )
                    return str(cur.fetchone()[0])

    def get_logs(
        self,
        level: Optional[str] = None,
        source: Optional[str] = None,
        limit: int = 50,
    ) -> List[Dict[str, Any]]:
        """Recupera logs ordenados cronologicamente (mais recentes primeiro)."""
        if self.use_sqlite:
            cursor = self._sqlite_conn.cursor()
            query = "SELECT * FROM logs"
            params: List[Any] = []
            conditions = []
            if level:
                conditions.append("level = ?")
                params.append(level.upper())
            if source:
                conditions.append("source = ?")
                params.append(source)
            if conditions:
                query += " WHERE " + " AND ".join(conditions)
            query += " ORDER BY created_at DESC LIMIT ?"
            params.append(limit)

            cursor.execute(query, tuple(params))
            return [dict(row) for row in cursor.fetchall()]
        else:
            import psycopg2
            from psycopg2.extras import RealDictCursor
            with psycopg2.connect(self.database_url) as conn:
                with conn.cursor(cursor_factory=RealDictCursor) as cur:
                    query = "SELECT * FROM logs"
                    params: List[Any] = []
                    conditions = []
                    if level:
                        conditions.append("level = %s")
                        params.append(level.upper())
                    if source:
                        conditions.append("source = %s")
                        params.append(source)
                    if conditions:
                        query += " WHERE " + " AND ".join(conditions)
                    query += " ORDER BY created_at DESC LIMIT %s"
                    params.append(limit)

                    cur.execute(query, tuple(params))
                    return [dict(row) for row in cur.fetchall()]



# Instância global singleton
db_manager = DatabaseManager()
