# 🗄️ ESQUEMAS DE BANCO DE DADOS & ESTADO DO LANGGRAPH

Este documento define os schemas SQL relacionais (PostgreSQL/Supabase) e a tipagem do Grafo de Estados (`LangGraph State`).

---

## 1. 🐘 Esquema Relacional PostgreSQL / Supabase

```sql
-- Habilitar extensão para UUIDs
CREATE EXTENSION IF NOT EXISTS "uuid-ossp";

-- 1. Tabela de Produtos Minerados & Validados
CREATE TABLE products (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    name VARCHAR(255) NOT NULL,
    category VARCHAR(100) NOT NULL,
    trend_source VARCHAR(50) NOT NULL,
    pvs_score NUMERIC(5,2) NOT NULL,
    cost_price NUMERIC(10,2) NOT NULL,
    suggested_price NUMERIC(10,2) NOT NULL,
    net_margin_pct NUMERIC(5,2) NOT NULL,
    supplier_origin VARCHAR(20) CHECK (supplier_origin IN ('NATIONAL', 'INTERNATIONAL')),
    supplier_url TEXT,
    status VARCHAR(30) DEFAULT 'PENDING' CHECK (status IN ('PENDING', 'APPROVED', 'REJECTED', 'ACTIVE', 'PAUSED')),
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);

-- 2. Tabela de Roteiros & Mídias Geradas
CREATE TABLE video_scripts (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    product_id UUID REFERENCES products(id) ON DELETE CASCADE,
    hook_type VARCHAR(50) NOT NULL,
    hook_text TEXT NOT NULL,
    body_text TEXT NOT NULL,
    cta_text TEXT NOT NULL,
    video_rendered_url TEXT,
    views_count INT DEFAULT 0,
    retention_3s_pct NUMERIC(5,2) DEFAULT 0.00,
    sales_attributed_count INT DEFAULT 0,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);

-- 3. Tabela de Criadores & Parcerias de Afiliados
CREATE TABLE affiliate_creators (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    handle VARCHAR(100) NOT NULL UNIQUE,
    platform VARCHAR(30) NOT NULL,
    followers_count INT NOT NULL,
    niche VARCHAR(100) NOT NULL,
    compliance_score NUMERIC(4,2) DEFAULT 1.00,
    expected_roi_ratio NUMERIC(5,2),
    sample_status VARCHAR(30) DEFAULT 'NOT_SENT' CHECK (sample_status IN ('NOT_SENT', 'PENDING_APPROVAL', 'APPROVED', 'SHIPPED', 'DELIVERED', 'VIDEO_POSTED', 'OVERDUE')),
    sample_cost NUMERIC(10,2),
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);

-- 4. Fila de Aprovações Humanas (Human-in-the-loop)
CREATE TABLE pending_approvals (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    approval_type VARCHAR(50) NOT NULL CHECK (approval_type IN ('SAMPLE_SHIPMENT', 'PRICE_OVERRIDE', 'NEW_CAMPAIGN')),
    payload JSONB NOT NULL,
    status VARCHAR(20) DEFAULT 'PENDING' CHECK (status IN ('PENDING', 'APPROVED', 'REJECTED')),
    telegram_message_id BIGINT,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    resolved_at TIMESTAMP WITH TIME ZONE
);
```

---

## 2. 🐍 Tipagem do Grafo de Estado (LangGraph State)

```python
from typing import TypedDict, List, Dict, Optional, Any

class AgentState(TypedDict):
    # Identificação do Ciclo
    session_id: str
    current_step: str
    
    # Squad 1: Inteligência & Viabilidade
    mined_product: Optional[Dict[str, Any]]
    pvs_score: float
    is_product_viable: bool
    
    # Squad 2: Mídia & Catálogo
    generated_scripts: List[Dict[str, Any]]
    rendered_video_paths: List[str]
    seo_catalog_data: Optional[Dict[str, Any]]
    
    # Squad 3: Afiliados & Criadores
    prospected_creators: List[Dict[str, Any]]
    creators_approved_for_sample: List[Dict[str, Any]]
    
    # Human-in-the-loop State
    pending_approval_id: Optional[str]
    human_feedback: Optional[str]
    is_human_approved: bool
    
    # Feedback & Autoaprendizagem
    metrics_feedback: Optional[Dict[str, Any]]
    errors: List[str]
```
