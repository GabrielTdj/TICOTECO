-- ====================================================================
-- BANCO DE DADOS & SCHEMAS: ECOSSISTEMA MULTI-AGENTE DE SOCIAL COMMERCE
-- PostgreSQL / Supabase Migration
-- ====================================================================

-- 0. Habilitar extensões necessárias
CREATE EXTENSION IF NOT EXISTS "uuid-ossp";

-- 1. Tabela de Produtos Minerados & Validados
CREATE TABLE IF NOT EXISTS products (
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

CREATE INDEX IF NOT EXISTS idx_products_status ON products(status);
CREATE INDEX IF NOT EXISTS idx_products_pvs_score ON products(pvs_score);
CREATE INDEX IF NOT EXISTS idx_products_category ON products(category);

-- 2. Tabela de Roteiros & Mídias Geradas
CREATE TABLE IF NOT EXISTS video_scripts (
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

CREATE INDEX IF NOT EXISTS idx_video_scripts_product_id ON video_scripts(product_id);
CREATE INDEX IF NOT EXISTS idx_video_scripts_hook_type ON video_scripts(hook_type);

-- 3. Tabela de Criadores & Parcerias de Afiliados
CREATE TABLE IF NOT EXISTS affiliate_creators (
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

CREATE INDEX IF NOT EXISTS idx_affiliate_creators_handle ON affiliate_creators(handle);
CREATE INDEX IF NOT EXISTS idx_affiliate_creators_sample_status ON affiliate_creators(sample_status);

-- 4. Fila de Aprovações Humanas (Human-in-the-Loop)
CREATE TABLE IF NOT EXISTS pending_approvals (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    approval_type VARCHAR(50) NOT NULL CHECK (approval_type IN ('SAMPLE_SHIPMENT', 'PRICE_OVERRIDE', 'NEW_CAMPAIGN')),
    payload JSONB NOT NULL,
    status VARCHAR(20) DEFAULT 'PENDING' CHECK (status IN ('PENDING', 'APPROVED', 'REJECTED')),
    telegram_message_id BIGINT,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    resolved_at TIMESTAMP WITH TIME ZONE
);

CREATE INDEX IF NOT EXISTS idx_pending_approvals_status ON pending_approvals(status);
CREATE INDEX IF NOT EXISTS idx_pending_approvals_type ON pending_approvals(approval_type);

-- 5. Tabela de Anúncios e Itens Publicados nos Marketplaces
CREATE TABLE IF NOT EXISTS published_items (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    item_id VARCHAR(100) NOT NULL UNIQUE,
    platform VARCHAR(50) NOT NULL DEFAULT 'MERCADO_LIVRE',
    product_id VARCHAR(100),
    title VARCHAR(255),
    payload JSONB,
    response JSONB,
    status VARCHAR(30) DEFAULT 'ACTIVE',
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS idx_published_items_item_id ON published_items(item_id);
CREATE INDEX IF NOT EXISTS idx_published_items_platform ON published_items(platform);

-- 6. Tabela de Logs e Diagnóstico do Sistema
CREATE TABLE IF NOT EXISTS logs (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    level VARCHAR(20) NOT NULL,
    source VARCHAR(100) NOT NULL,
    message TEXT NOT NULL,
    details TEXT,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS idx_logs_level ON logs(level);
CREATE INDEX IF NOT EXISTS idx_logs_source ON logs(source);
CREATE INDEX IF NOT EXISTS idx_logs_created_at ON logs(created_at);

