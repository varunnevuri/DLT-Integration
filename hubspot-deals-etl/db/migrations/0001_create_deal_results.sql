-- Migration: create deal_results table for HubSpot deals
-- Path: hubspot_user/hotspot-deals-etl/db/migrations/0001_create_deal_results.sql

CREATE TABLE IF NOT EXISTS deal_results (
    id BIGSERIAL PRIMARY KEY,
    hubspot_id BIGINT NOT NULL,
    dealname TEXT,
    amount NUMERIC(18,2),
    currency VARCHAR(10),
    close_date TIMESTAMPTZ,
    pipeline VARCHAR(255),
    dealstage VARCHAR(255),
    owner_id BIGINT,
    is_archived BOOLEAN DEFAULT FALSE,
    properties JSONB,
    associations JSONB,
    raw JSONB,
    created_at TIMESTAMPTZ,
    updated_at TIMESTAMPTZ,
    -- ETL metadata fields
    _extracted_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    _scan_id UUID,
    _tenant_id UUID,
    retrieved_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    source VARCHAR(100),
    UNIQUE (hubspot_id)
);

-- Recommended indexes
CREATE INDEX IF NOT EXISTS idx_deal_results_hubspot_id ON deal_results(hubspot_id);
CREATE INDEX IF NOT EXISTS idx_deal_results_owner_id ON deal_results(owner_id);
CREATE INDEX IF NOT EXISTS idx_deal_results_dealstage ON deal_results(dealstage);
CREATE INDEX IF NOT EXISTS idx_deal_results_pipeline ON deal_results(pipeline);
CREATE INDEX IF NOT EXISTS idx_deal_results_created_at ON deal_results(created_at);
CREATE INDEX IF NOT EXISTS idx_deal_results_retrieved_at ON deal_results(retrieved_at);
CREATE INDEX IF NOT EXISTS idx_deal_results_extracted_at ON deal_results(_extracted_at);
CREATE INDEX IF NOT EXISTS idx_deal_results_scan_id ON deal_results(_scan_id);
CREATE INDEX IF NOT EXISTS idx_deal_results_tenant_id ON deal_results(_tenant_id);

-- Partial index to speed queries for active (not archived) deals
CREATE INDEX IF NOT EXISTS idx_deal_results_active ON deal_results(hubspot_id) WHERE (is_archived = false);

-- Upsert example (use when ingesting/updating individual deal records)
-- Replace the column list with the columns you extract from HubSpot
-- Note: this example updates raw, properties, and common columns
--
-- INSERT INTO deal_results (hubspot_id, dealname, amount, currency, close_date, pipeline, dealstage, owner_id, is_archived, properties, associations, raw, created_at, updated_at, retrieved_at, source)
-- VALUES (123456789, 'ACME Deal', 10000.00, 'USD', '2025-12-31T00:00:00Z', 'default', 'closedwon', 98765, false, '{"prop": "value"}', '{"assocs": []}', '{"raw": true}', '2025-01-01T00:00:00Z', '2025-01-02T00:00:00Z', now(), 'hubspot')
-- ON CONFLICT (hubspot_id) DO UPDATE
-- SET
--     dealname = EXCLUDED.dealname,
--     amount = EXCLUDED.amount,
--     currency = EXCLUDED.currency,
--     close_date = EXCLUDED.close_date,
--     pipeline = EXCLUDED.pipeline,
--     dealstage = EXCLUDED.dealstage,
--     owner_id = EXCLUDED.owner_id,
--     is_archived = EXCLUDED.is_archived,
--     properties = EXCLUDED.properties,
--     associations = EXCLUDED.associations,
--     raw = EXCLUDED.raw,
--     created_at = COALESCE(EXCLUDED.created_at, deal_results.created_at),
--     updated_at = EXCLUDED.updated_at,
--     retrieved_at = EXCLUDED.retrieved_at,
--     source = EXCLUDED.source;