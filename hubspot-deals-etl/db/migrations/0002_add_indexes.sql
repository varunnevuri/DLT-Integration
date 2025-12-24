-- Migration: add performance indexes for tenant, dates, and stages
-- Path: hubspot_user/hotspot-deals-etl/db/migrations/0002_add_indexes.sql

-- Composite index to dedupe/lookup per-tenant by external id
CREATE INDEX IF NOT EXISTS idx_deal_results_tenant_hs ON deal_results(_tenant_id, hubspot_id);

-- Fast range queries per-tenant (useful for incremental reads / dashboards)
CREATE INDEX IF NOT EXISTS idx_deal_results_tenant_retrieved_at ON deal_results(_tenant_id, retrieved_at);
CREATE INDEX IF NOT EXISTS idx_deal_results_tenant_extracted_at ON deal_results(_tenant_id, _extracted_at);

-- Stage queries per-tenant (common for funnel and stage reports)
CREATE INDEX IF NOT EXISTS idx_deal_results_tenant_dealstage ON deal_results(_tenant_id, dealstage);

-- Combined stage + amount for heavy aggregation queries (sum by stage)
CREATE INDEX IF NOT EXISTS idx_deal_results_dealstage_amount ON deal_results(dealstage, amount);

-- JSONB GIN index for property key/value lookups
CREATE INDEX IF NOT EXISTS idx_deal_results_properties_gin ON deal_results USING GIN (properties jsonb_path_ops);

-- Partial index: recent active tenant rows (example, adjust time window as needed)
CREATE INDEX IF NOT EXISTS idx_deal_results_tenant_recent_active ON deal_results(_tenant_id, retrieved_at) WHERE (is_archived = false);

-- Notes:
-- - Composite indexes that start with `_tenant_id` are recommended for multi-tenant workloads.
-- - Choose the indexes that match your most common query patterns; avoid creating dozens of overlapping indexes.
-- - Consider partitioning by `_tenant_id` or by date for very large datasets instead of relying solely on indexes.