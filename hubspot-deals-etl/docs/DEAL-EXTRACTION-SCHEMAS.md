DEAL EXTRACTION — Request / Response Schemas, Authentication, Errors

Purpose
- Provide machine-friendly request and response schemas for the `hotspot_deals` service extraction APIs and the HubSpot upstream responses we consume.

1) Authentication Requirements

- Service-level (internal/external API):
  - Header: `Authorization: Bearer <token>`
  - Header: `X-Tenant-ID: <uuid>` (required for multi-tenant requests unless token contains tenant claim)
  - Admin endpoints require token with admin scope or an admin API key passed via `Authorization` or `X-Admin-Key`.
  - Token validation: check signature/expiry and required claims (scopes: `deals:read`, `deals:write`, `admin` as appropriate).

- HubSpot upstream (private app token):
  - Header: `Authorization: Bearer <hubspot_private_app_token>`
  - Required HubSpot scopes for extraction workflows:
    - `crm.objects.deals.read` (required)
    - `crm.objects.contacts.read`, `crm.objects.companies.read`, `crm.objects.line_items.read` (optional for associations)

2) Standard Error Response (service)

All error responses from the service follow a consistent structure:

```json
{
  "error": {
    "code": "INVALID_REQUEST",
    "message": "Human readable message",
    "details": { "field": "limit", "reason": "must be <= 100" }
  }
}
```

Common HTTP status codes and mapping
- 200 OK — successful GET request, returns resource(s)
- 201 Created — resource created (e.g., POST that creates a resource)
- 202 Accepted — job accepted (e.g., `/api/v1/scan`), body contains `scan_id`
- 204 No Content — successful request with no body (e.g., successful cancel)
- 400 Bad Request — malformed request or validation failure
- 401 Unauthorized — missing/invalid credentials or token
- 403 Forbidden — token lacks required scope/role
- 404 Not Found — resource not found
- 409 Conflict — duplicate resource or unique constraint violation
- 422 Unprocessable Entity — semantic validation error (e.g., date parsing failed)
- 429 Too Many Requests — rate limit hit; include `Retry-After` header when available
- 500 Internal Server Error — unexpected errors
- 503 Service Unavailable — upstream dependency failure or maintenance

3) Service Request / Response Schemas (JSON Schema-style examples)

- POST /api/v1/scan  — Trigger a HubSpot extraction (scan)

Request (application/json):

```json
{
  "tenant_id": "00000000-0000-0000-0000-000000000000",
  "start_from": "2025-01-01T00:00:00Z",
  "properties": ["dealname","amount","dealstage"],
  "full_refresh": false
}
```

Response (202 Accepted):

```json
{
  "scan_id": "e7b7b7f0-1234-4c19-8f3a-abcdef012345",
  "status": "queued"
}
```

- GET /api/v1/deals — List normalized deals

Query parameters (URL): `?limit=100&offset=0&stage=closedwon&owner_id=123&from=2025-01-01T00:00:00Z&to=2025-12-31T23:59:59Z&archived=false`

Response (200 OK):

```json
{
  "count": 2,
  "limit": 100,
  "offset": 0,
  "results": [
    {
      "id": 1,
      "hubspot_id": 3759394992,
      "tenant_id": "00000000-0000-0000-0000-000000000000",
      "dealname": "ACME Deal",
      "amount": 10000.00,
      "currency": "USD",
      "dealstage": "closedwon",
      "pipeline": "default",
      "owner_id": 98765,
      "is_archived": false,
      "properties": {"custom_prop": "value"},
      "associations": {"contacts": [111,222]},
      "raw": {},
      "created_at": "2025-01-01T12:30:00Z",
      "updated_at": "2025-01-15T14:22:00Z",
      "_extracted_at": "2025-12-15T10:00:00Z",
      "_scan_id": "e7b7b7f0-1234-4c19-8f3a-abcdef012345",
      "retrieved_at": "2025-12-15T10:00:00Z",
      "source": "hubspot"
    }
  ]
}
```

- GET /api/v1/deals/{id} — Single deal

Response (200 OK): returns a single item with the same shape as entries in `results` above.

- POST /api/v1/deals/upsert — Manual upsert

Request (application/json):

```json
{
  "tenant_id": "00000000-0000-0000-0000-000000000000",
  "payload": {
    "id": "3759394992",
    "properties": {"dealname":"ACME Deal","amount":"10000","dealstage":"closedwon"},
    "archived": false
  }
}
```

Response (200 OK) on successful upsert:

```json
{ "status": "ok", "hubspot_id": 3759394992, "local_id": 1 }
```

4) Upstream HubSpot Response Shape (what we expect to consume)

HubSpot `/crm/v3/objects/deals` response (abridged):

```json
{
  "results": [
    {
      "id": "3759394992",
      "properties": {
        "dealname": "Sample Deal Name",
        "dealstage": "closedwon",
        "closedate": "2024-01-15T00:00:00.000Z",
        "amount": "50000",
        "createdate": "2024-01-01T12:30:00.000Z",
        "hs_lastmodifieddate": "2024-01-15T14:22:00.000Z"
      },
      "createdAt": "2024-01-01T12:30:00.000Z",
      "updatedAt": "2024-01-15T14:22:00.000Z",
      "archived": false
    }
  ],
  "paging": {
    "next": { "after": "DAFR...", "link": "https://...&after=...&limit=100" }
  }
}
```

Field notes and types:
- `id`: string (HubSpot numeric id represented as string); map to `BIGINT` in DB.
- `properties`: object of property key -> string. Cast types per `PROPERTY-TYPE-MAPPING.md`.
- `createdAt`, `updatedAt`: ISO datetime strings -> `TIMESTAMPTZ`.
- `archived`: boolean.

5) Error handling and mapping (upstream -> service)

- Upstream HubSpot 429 (rate limit):
  - HubSpot returns HTTP 429 with optional `Retry-After` header. Service should surface 429 to clients when the job cannot proceed, and retry internally with exponential backoff + jitter for background jobs.
  - Example: map HubSpot 429 to service 429 with body `{ "error": {"code":"RATE_LIMIT","message":"Upstream rate limit; retry after X seconds" }}`.

- Upstream 401/403:
  - If HubSpot returns 401 or 403 for a tenant's token, mark the scan job as failed with a detailed error and send a 401/403 to admin callers when requesting scan status or tail logs.

- Upstream 5xx:
  - Retry with backoff; if repeated failures persist, surface a 503 to callers for requests that depend on live upstream calls. For background scans, mark job as errored after N retries and record last upstream response.

6) Example error responses

- Validation error (400 Bad Request)

```json
HTTP/1.1 400 Bad Request
{
  "error": {
    "code": "INVALID_REQUEST",
    "message": "start_from must be an ISO 8601 datetime",
    "details": {"field": "start_from"}
  }
}
```

- Unauthorized (401)

```json
HTTP/1.1 401 Unauthorized
{
  "error": {
    "code": "UNAUTHORIZED",
    "message": "Missing or invalid Authorization token"
  }
}
```

- Rate limited (429)

```http
HTTP/1.1 429 Too Many Requests
Retry-After: 10

{
  "error": {
    "code": "RATE_LIMIT",
    "message": "Upstream HubSpot rate limit encountered; try again after Retry-After seconds"
  }
}
```

- Not found (404)

```json
HTTP/1.1 404 Not Found
{
  "error": {
    "code": "NOT_FOUND",
    "message": "Deal not found"
  }
}
```

7) Recommendations for implementers

- Validate request bodies strictly and return `400` with helpful `details`.
- Use consistent `error.code` values so clients can program against them.
- For background scans, record upstream responses in the `scans` table (including rate-limit headers) to aid debugging.
- Surface partial failures (e.g., some deals failed to upsert) with a 207 Multi-Status-like pattern in the job logs; the API may still return 202 for the job.
- Log full upstream responses (sanitizing sensitive tokens) to allow post-mortem.

8) Appendix — JSON Schema (concise)

ListDealsResponse (fragment):

```json
{
  "type": "object",
  "properties": {
    "count": {"type":"integer"},
    "limit": {"type":"integer"},
    "offset": {"type":"integer"},
    "results": {"type":"array","items": {"type":"object"}}
  },
  "required":["count","results"]
}
```

ErrorResponse (fragment):

```json
{
  "type":"object",
  "properties": {
    "error": {
      "type": "object",
      "properties": {
        "code": {"type":"string"},
        "message": {"type":"string"},
        "details": {"type":"object"}
      },
      "required": ["code","message"]
    }
  },
  "required":["error"]
}
```

---

File locations referenced in this doc:
- `db/migrations/0001_create_deal_results.sql`
- `db/migrations/0002_add_indexes.sql`
- `PROPERTY-TYPE-MAPPING.md`