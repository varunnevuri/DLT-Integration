# HubSpot property types -> PostgreSQL mapping

This document maps common HubSpot property types to recommended PostgreSQL column types and gives ETL guidance. It also documents three ETL metadata fields we add to every ingested record:

- `_extracted_at` (TIMESTAMPTZ): when the ETL fetched the record (useful for incremental audits)
- `_scan_id` (UUID): id of the extraction run / job (useful to group rows from the same job)
- `_tenant_id` (UUID): logical tenant identifier for multi-tenant setups

HubSpot property type -> recommended Postgres type

- string, string-lin: TEXT
  - Use TEXT for freeform text fields (`dealname`, `description`).

- number, float: NUMERIC(18,2) or DOUBLE PRECISION
  - Use `NUMERIC(18,2)` for monetary values to avoid floating errors (e.g., `amount`). Use `DOUBLE PRECISION` only for high-performance approximate analytics where exact cents aren't required.

- currency: NUMERIC(18,2) plus a `currency` VARCHAR(3)
  - Store the numeric value in `NUMERIC(18,2)` and the ISO currency code in a `currency` column.

- enumeration (single select): TEXT or use a Postgres ENUM
  - Use TEXT for flexibility. If the set is stable and small, use a Postgres ENUM for storage and query performance.

- multipleEnum (multi-select): TEXT[] or JSONB
  - Recommend JSONB or TEXT[] depending on query patterns. JSONB is flexible; TEXT[] is faster for simple membership tests.

- boolean: BOOLEAN

- date (YYYY-MM-DD): DATE

- datetime / timestamp: TIMESTAMPTZ

- phone, email: TEXT (or dedicated domain-specific columns if you validate)

- url: TEXT

- file, pipeline, options: TEXT or JSONB (as appropriate)

- attachment / object / complex: JSONB
  - For HubSpot complex types (associations, objects, nested fields) store them in `JSONB` for schema flexibility.

When to create typed columns vs. JSONB
- Create typed columns for properties you query/aggregate frequently (e.g., `amount`, `close_date`, `dealstage`, `owner_id`).
- Keep rarely used or rapidly changing properties in `properties` JSONB. Also keep `raw` JSONB for the full payload.

ETL metadata fields (usage)
- `_extracted_at` (TIMESTAMPTZ): set this to the time the ETL read the record from HubSpot. Use as a partition key for time-based retention or rollups.
- `_scan_id` (UUID): generated at the start of each extraction job. Helps trace which job produced the rows and to perform idempotent deletes/rollbacks for a single run.
- `_tenant_id` (UUID): if your service handles multiple tenants, set this to the tenant id so all queries are scoped safely. Consider adding a combined partial index on `(_tenant_id, hubspot_id)` if you frequently dedupe per-tenant.

Recommended schema snippet (excerpt)
```
hubspot_id BIGINT NOT NULL,
dealname TEXT,
amount NUMERIC(18,2),
currency VARCHAR(10),
close_date TIMESTAMPTZ,
dealstage VARCHAR(255),
is_archived BOOLEAN DEFAULT FALSE,
properties JSONB,
raw JSONB,
_extracted_at TIMESTAMPTZ NOT NULL DEFAULT now(),
_scan_id UUID,
_tenant_id UUID,
retrieved_at TIMESTAMPTZ NOT NULL DEFAULT now(),
```

Indexing recommendations
- Index frequently-filtered typed columns (e.g., `amount`, `created_at`, `dealstage`).
- Add `GIN` index on `properties` or `raw` if you query specific keys inside JSONB:

```sql
CREATE INDEX idx_deal_results_properties_gin ON deal_results USING GIN (properties jsonb_path_ops);
```

- Add a composite index for multi-tenant workloads:

```sql
CREATE INDEX idx_deal_results_tenant_hs ON deal_results(_tenant_id, hubspot_id);
```

ETL casting rules (practical tips)
- Numbers: attempt to parse with decimal library; fallback to NULL on parse error and store raw value in `properties`.
- Dates: prefer ISO 8601 -> TIMESTAMPTZ; if HubSpot returns only date, map to DATE and optionally store normalized TIMESTAMPTZ in another column.
- Booleans: accept `true`, `false`, `1`, `0`, `yes`, `no` case-insensitively.

Example ingestion pseudocode (Python)

```py
# parse property and cast according to mapping
def cast_property(name, value, prop_type):
    if value is None:
        return None
    if prop_type == 'number' or prop_type == 'currency':
        return Decimal(value)
    if prop_type == 'datetime':
        return parse_iso_datetime(value)
    if prop_type == 'date':
        return parse_iso_date(value)
    if prop_type == 'boolean':
        return value.lower() in ('true','1','yes')
    if prop_type in ('string','phone','email','url'):
        return str(value)
    return value  # default: keep as-is, store in JSONB
```

Notes
- The mapping choices above favor correctness and auditability. If you need higher performance or lower storage, prefer typed columns for hot paths and keep cold fields in JSONB.
- If you have strict schema requirements, maintain a column registry and generate migrations when a commonly-queried property becomes stable.