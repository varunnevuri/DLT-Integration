`deal_results` — PostgreSQL schema for HubSpot deals

Overview
- Table: `deal_results`
- Purpose: store normalized HubSpot deal records for analytics/ETL while keeping the original payload for replay/debugging.

Schema highlights
- `id` (BIGSERIAL): local surrogate primary key.
- `hubspot_id` (BIGINT): HubSpot's numeric object id. Marked UNIQUE to allow safe upserts.
- `dealname` (TEXT): human-readable name.
- `amount` (NUMERIC): monetary value; use `NUMERIC(18,2)` to preserve scale.
- `currency` (VARCHAR): currency code (ISO 4217, e.g., `USD`).
- `close_date` (TIMESTAMPTZ): canonical close date from HubSpot (if provided).
- `pipeline`, `dealstage` (VARCHAR): pipeline and stage identifiers for filtering/grouping.
- `owner_id` (BIGINT): HubSpot owner id (if available) for joins to an owners table.
- `is_archived` (BOOLEAN): HubSpot `archived` flag — useful for incremental logic.
- `properties` (JSONB): selected normalized properties (optional subset) stored as JSONB for fast access.
- `associations` (JSONB): captures associated object ids (contacts, companies, line_items) when you fetch them.
- `raw` (JSONB): full raw HubSpot object stored for replay/debugging or future mapping changes.
- `created_at`, `updated_at` (TIMESTAMPTZ): the timestamps HubSpot reports for the deal (if available).
- `retrieved_at` (TIMESTAMPTZ): when our ETL fetched the record (default `now()`), useful for incremental audits.
- `source` (VARCHAR): optional tag for origin, e.g., `hubspot` or `replay`.

Indexing and performance
- Index `idx_deal_results_hubspot_id` supports fast lookups and joins by external id.
- Indexes on `owner_id`, `dealstage`, `pipeline`, and `created_at` enable typical reporting queries.
- Partial index `idx_deal_results_active` (where `is_archived = false`) speeds queries that ignore archived deals.

Tenant, date, and stage indexes (recommended)
- Multi-tenant workloads: create composite indexes that begin with `_tenant_id` so lookups are efficient and index-only for tenant-scoped queries. Examples added in `db/migrations/0002_add_indexes.sql`:
  - `(_tenant_id, hubspot_id)` — fast per-tenant dedupe/lookup.
  - `(_tenant_id, retrieved_at)` — range scans for recent data per-tenant (dashboards, incremental reads).
  - `(_tenant_id, _extracted_at)` — auditing and job-scoped queries.
  - `(_tenant_id, dealstage)` — fast funnel/stage queries per tenant.

Date-range and aggregation indexes
- `idx_deal_results_dealstage_amount (dealstage, amount)` speeds GROUP BY/aggregation queries that roll up totals by stage.
- Partial index `idx_deal_results_tenant_recent_active (_tenant_id, retrieved_at) WHERE (is_archived = false)` accelerates queries that fetch recent active deals for a tenant.

JSONB and text lookups
- Keep a GIN index on `properties` when you query inside JSONB frequently:

```sql
CREATE INDEX idx_deal_results_properties_gin ON deal_results USING GIN (properties jsonb_path_ops);
```

Practical query examples that benefit from these indexes
- Recent active deals for a tenant (uses `_tenant_id, retrieved_at`):
```sql
SELECT hubspot_id, dealname, amount, pipeline, dealstage
FROM deal_results
WHERE _tenant_id = '00000000-0000-0000-0000-000000000000'::uuid
  AND is_archived = false
  AND retrieved_at >= now() - interval '7 days'
ORDER BY retrieved_at DESC
LIMIT 100;
```

- Funnel totals per tenant (uses `_tenant_id, dealstage`, and `dealstage, amount`):
```sql
SELECT dealstage, COUNT(*) AS deals, SUM(amount) AS total_amount
FROM deal_results
WHERE _tenant_id = '00000000-0000-0000-0000-000000000000'::uuid
  AND is_archived = false
GROUP BY dealstage
ORDER BY total_amount DESC;
```

Index maintenance and sizing tips
- Only create indexes that support your highest-value queries; each index increases write cost and storage.
- For very large tenants or tables, consider partitioning by `_tenant_id` or by range on `retrieved_at` and then apply local indexes per partition.
- Monitor with `pg_stat_user_indexes` and `pg_stat_all_indexes` to see usage and remove unused indexes.

ETL patterns and best practices
- Ingest using cursor-based pagination (`limit=100`, `after`) from `/crm/v3/objects/deals`.
- For each batch, upsert into `deal_results` using `hubspot_id` as the conflict target.
- Keep `raw` to allow reprocessing if HubSpot property mappings change later.
- Store a compact `properties` JSONB with only the properties you actually query (reduces indexing noise).

Upsert example
```
INSERT INTO deal_results (hubspot_id, dealname, amount, currency, close_date, pipeline, dealstage, owner_id, is_archived, properties, associations, raw, created_at, updated_at, retrieved_at, source)
VALUES
  (123456789, 'ACME Deal', 10000.00, 'USD', '2025-12-31T00:00:00Z', 'default', 'closedwon', 98765, false, '{"amount": 10000}', '{"contacts": [111,222]}', '{"full": true}', '2025-01-01T00:00:00Z', '2025-01-02T00:00:00Z', now(), 'hubspot')
ON CONFLICT (hubspot_id) DO UPDATE
SET
  dealname = EXCLUDED.dealname,
  amount = EXCLUDED.amount,
  currency = EXCLUDED.currency,
  close_date = EXCLUDED.close_date,
  pipeline = EXCLUDED.pipeline,
  dealstage = EXCLUDED.dealstage,
  owner_id = EXCLUDED.owner_id,
  is_archived = EXCLUDED.is_archived,
  properties = EXCLUDED.properties,
  associations = EXCLUDED.associations,
  raw = EXCLUDED.raw,
  created_at = COALESCE(EXCLUDED.created_at, deal_results.created_at),
  updated_at = EXCLUDED.updated_at,
  retrieved_at = EXCLUDED.retrieved_at,
  source = EXCLUDED.source;
```

Example queries
- Recent active deals:
```
SELECT hubspot_id, dealname, amount, pipeline, dealstage, owner_id
FROM deal_results
WHERE is_archived = false
ORDER BY retrieved_at DESC
LIMIT 100;
```

- Aggregate by stage:
```
SELECT dealstage, COUNT(*) AS deals, SUM(amount) AS total_amount
FROM deal_results
WHERE is_archived = false AND amount IS NOT NULL
GROUP BY dealstage
ORDER BY total_amount DESC;
```

Migration / apply
- Apply the migration with `psql` (replace placeholders with your DB connection):

```
# Windows Powershell example
$env:PGPASSWORD = 'your_password'
psql -h your_host -p your_port -U your_user -d your_db -f "./hubspot_user/hotspot-deals-etl/db/migrations/0001_create_deal_results.sql"
```

Notes and extensions
- If you prefer UUIDs for `hubspot_id`, cast on import but keep a numeric column for joins and performance.
- Consider a separate `deal_properties` wide table if you frequently query many individual properties as columns.
- If you need temporal history, create a `deal_results_history` table or keep change events and apply slowly-changing-dim logic.

Property mapping and type guidance
- We maintain a separate mapping document with recommended HubSpot property type -> Postgres column mappings and ETL casting rules: `PROPERTY-TYPE-MAPPING.md`.
- Follow that mapping when promoting properties out of `properties` JSONB into typed columns. Common typed columns are: `amount` (NUMERIC), `close_date` (TIMESTAMPTZ), `dealstage` (VARCHAR), and `owner_id` (BIGINT).

Final schema (recommended)
The migration `db/migrations/0001_create_deal_results.sql` in this repo implements the schema below. It includes ETL metadata columns used for auditing and multi-tenant safety.

```
CREATE TABLE IF NOT EXISTS deal_results (
  id BIGSERIAL PRIMARY KEY,
  hubspot_id BIGINT NOT NULL UNIQUE,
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
  -- ETL metadata
  _extracted_at TIMESTAMPTZ NOT NULL DEFAULT now(),
  _scan_id UUID,
  _tenant_id UUID,
  retrieved_at TIMESTAMPTZ NOT NULL DEFAULT now(),
  source VARCHAR(100)
);
```

Notes
- See `PROPERTY-TYPE-MAPPING.md` for casting rules and when to create typed columns versus keeping values in `properties` JSONB.
- Use the provided upsert example (above) to keep `deal_results` idempotent across runs. When running in multi-tenant mode, always set `_tenant_id` and consider a partial index on `(_tenant_id, hubspot_id)`.