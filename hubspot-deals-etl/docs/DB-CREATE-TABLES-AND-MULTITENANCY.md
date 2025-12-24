DB: CREATE TABLE statements and multi-tenant isolation plan

This document contains concrete `CREATE TABLE` SQL for the `deal_results` store, an optional history table, a partitioned example, and a recommended multi-tenant isolation plan with Row-Level Security (RLS) and partitioning options.

1) Base table (single table with tenant column)

```sql
-- Base, non-partitioned table (recommended starting point)
CREATE TABLE IF NOT EXISTS deal_results (
  id BIGSERIAL PRIMARY KEY,
  hubspot_id BIGINT NOT NULL,
  _tenant_id UUID NOT NULL,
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
  _extracted_at TIMESTAMPTZ NOT NULL DEFAULT now(),
  _scan_id UUID,
  retrieved_at TIMESTAMPTZ NOT NULL DEFAULT now(),
  source VARCHAR(100),
  UNIQUE (_tenant_id, hubspot_id)
);

-- Useful indexes (create as separate migrations)
CREATE INDEX IF NOT EXISTS idx_dr_tenant_hs ON deal_results(_tenant_id, hubspot_id);
CREATE INDEX IF NOT EXISTS idx_dr_tenant_retrieved_at ON deal_results(_tenant_id, retrieved_at);
CREATE INDEX IF NOT EXISTS idx_dr_tenant_dealstage ON deal_results(_tenant_id, dealstage);
CREATE INDEX IF NOT EXISTS idx_dr_properties_gin ON deal_results USING GIN (properties jsonb_path_ops);
```

2) History table (optional) — store change history for auditing

```sql
CREATE TABLE IF NOT EXISTS deal_results_history (
  hist_id BIGSERIAL PRIMARY KEY,
  id BIGINT NOT NULL, -- references deal_results.id when available
  hubspot_id BIGINT,
  _tenant_id UUID,
  event_time TIMESTAMPTZ NOT NULL DEFAULT now(),
  event_type TEXT, -- e.g., 'insert','update','delete'
  changed_by TEXT,
  payload JSONB
);

CREATE INDEX IF NOT EXISTS idx_dr_history_hubspot_tenant ON deal_results_history(_tenant_id, hubspot_id);
```

3) Partitioned table example (range partitioning by retrieved_at)

Notes: partitioning improves query performance and index maintenance at scale. For many tenants or high write volume, partition by date or by tenant.

```sql
-- Parent partitioned table
CREATE TABLE IF NOT EXISTS deal_results_part (
  id BIGSERIAL PRIMARY KEY,
  hubspot_id BIGINT NOT NULL,
  _tenant_id UUID NOT NULL,
  dealname TEXT,
  amount NUMERIC(18,2),
  retrieved_at TIMESTAMPTZ NOT NULL DEFAULT now(),
  properties JSONB,
  raw JSONB,
  -- other columns as above
  UNIQUE (_tenant_id, hubspot_id)
) PARTITION BY RANGE (retrieved_at);

-- Example monthly partition
CREATE TABLE IF NOT EXISTS deal_results_part_2025_12 PARTITION OF deal_results_part
  FOR VALUES FROM ('2025-12-01') TO ('2026-01-01');

-- Create indexes per-partition as needed
```

4) Row-Level Security (RLS) example for strict tenant isolation

Notes: RLS enforces tenant-scoped visibility at the DB level. Application must set `current_setting('app.current_tenant')` or use `SET LOCAL` on session to establish tenant context.

```sql
-- Enable RLS
ALTER TABLE deal_results ENABLE ROW LEVEL SECURITY;

-- Policy: allow access only to rows matching the current tenant
CREATE POLICY tenant_isolation_policy ON deal_results
  USING (_tenant_id::text = current_setting('app.current_tenant', true));

-- When inserting, allow insert only if the tenant matches the session
CREATE POLICY tenant_insert_policy ON deal_results
  FOR INSERT WITH CHECK (_tenant_id::text = current_setting('app.current_tenant', true));

-- Example: set tenant for the session before running queries
-- SET LOCAL app.current_tenant = '00000000-0000-0000-0000-000000000000';
```

5) Recommended multi-tenant isolation plan (steps)

- Step 1 — Start with a single table + `_tenant_id` column:
  - Simple to implement and compatible with existing migrations and tooling.
  - Add composite indexes that begin with `_tenant_id` to optimize tenant-scoped lookups.

- Step 2 — Enforce tenant awareness in the application layer:
  - Ensure every query includes `_tenant_id` in joins/filters for safety.
  - Provide helpers/ORM-scoped models that always apply tenant filters.

- Step 3 — Add Row-Level Security (RLS) for strong DB-level enforcement (optional but recommended):
  - Require that every session sets `app.current_tenant` (or uses a function that sets the context).
  - Test thoroughly since RLS can block legitimate maintenance queries if not accounted for.

- Step 4 — Scale with partitioning (optional):
  - If individual tenants grow large, consider partitioning by `_tenant_id` (list partition) or by `retrieved_at` (range) and/or a hybrid approach.
  - Partitioning reduces index bloat and speeds large table scans; it increases management complexity.

- Step 5 — Consider per-tenant schemas or DBs for extremely strict isolation or compliance requirements:
  - Schema-per-tenant: easier backups/restores for single tenants, easier per-tenant migrations.
  - DB-per-tenant: strongest isolation; requires connection management and potentially more infra.

- Step 6 — Operational controls:
  - Backups: ensure tenant data can be restored independently if necessary.
  - Monitoring: track per-tenant query performance via `pg_stat_statements` and per-tenant usage metrics.
  - Cost controls: enforce quotas or TTLs and use partition retention policies for old data.

6) Implementation checklist and roll-out suggestions

- Add `_tenant_id` to base table and enforce `NOT NULL`.
- Deploy composite indexes starting with `_tenant_id`.
- Add RLS in a staged manner: create policies in `RESTRICTIVE` mode but keep a superuser bypass for migrations; test with a staging dataset.
- If using partitioning, create partitions ahead of time for expected time windows and add automation to create future partitions.
- Add CI-run checks to ensure no query in the codebase reads `deal_results` without `_tenant_id` filters (static checks or integration tests).

7) Example migration commands

```powershell
# Apply base table migration
$env:PGPASSWORD='your_password'
psql -h your_host -p your_port -U your_user -d your_db -f ".\hubspot_user\hotspot-deals-etl\db\migrations\0001_create_deal_results.sql"

# Apply index migration
psql -h your_host -p your_port -U your_user -d your_db -f ".\hubspot_user\hotspot-deals-etl\db\migrations\0002_add_indexes.sql"
```

References and notes
- See `PROPERTY-TYPE-MAPPING.md` for typed column guidance and casting rules.
- Keep a copy of the `raw` JSON payload for reprocessing and mapping changes.