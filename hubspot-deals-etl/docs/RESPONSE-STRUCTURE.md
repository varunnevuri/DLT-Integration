# 📦 Response Structure — `/crm/v3/objects/deals`

This document defines the JSON response structure returned by the HubSpot Deals endpoint and provides a full sample JSON response you can copy for tests or mock servers.

---

## 🔹 Top-level Structure

The GET response for `/crm/v3/objects/deals` returns a JSON object with these top-level keys:

- `results` (Array): Array of deal objects returned for the request.
- `paging` (Object, optional): Pagination information. Present when there are more pages.

Example:
```json
{
  "results": [ ... ],
  "paging": {
    "next": {
      "after": "DAFRQU9TUklQVElPTkwvMzA=",
      "link": "https://api.hubapi.com/crm/v3/objects/deals?after=DAFRQU9TUklQVElPTkwvMzA=&limit=100"
    }
  }
}
```

When there are no additional pages, the `paging` key may be omitted or present without `next`.

---

## 🔹 Deal Object Schema (per item in `results`)

Each item in `results` follows this structure:

- `id` (string): HubSpot object ID for the deal
- `properties` (object): Map of property name → value (strings by default)
  - Common properties: `dealname`, `dealstage`, `closedate`, `amount`, `createdate`, `hs_lastmodifieddate`, `dealtype`, `hubspotownerid`, `description`
- `createdAt` (string, ISO 8601): Timestamp when object was created
- `updatedAt` (string, ISO 8601): Timestamp when object was last updated
- `archived` (boolean): True if deal is archived (deleted)

Minimal JSON schema (informal):
```json
{
  "id": "string",
  "properties": { "<property_name>": "string" },
  "createdAt": "string",
  "updatedAt": "string",
  "archived": false
}
```

Notes:
- HubSpot property values are typically strings. Convert to numbers/dates in your ETL where appropriate.
- Custom properties appear in `properties` by their internal names.

---

## 🔹 Full Sample JSON Response

Below is a full realistic sample response you can use in tests or mocks. It includes two deal objects and a `paging.next` cursor.

```json
{
  "results": [
    {
      "id": "3759394992",
      "properties": {
        "dealname": "Enterprise Software License",
        "dealstage": "closedwon",
        "dealtype": "newbusiness",
        "amount": "250000",
        "closedate": "2024-01-15T00:00:00.000Z",
        "createdate": "2024-01-01T12:30:00.000Z",
        "hs_lastmodifieddate": "2024-01-15T14:22:00.000Z",
        "hubspotownerid": "12345",
        "description": "Enterprise deal for ACME Corp"
      },
      "createdAt": "2024-01-01T12:30:00.000Z",
      "updatedAt": "2024-01-15T14:22:00.000Z",
      "archived": false
    },
    {
      "id": "3759394993",
      "properties": {
        "dealname": "SaaS Subscription Renewal",
        "dealstage": "negotiation",
        "dealtype": "renewal",
        "amount": "50000",
        "closedate": "2024-02-28T00:00:00.000Z",
        "createdate": "2024-01-10T09:15:00.000Z",
        "hs_lastmodifieddate": "2024-01-20T16:45:00.000Z",
        "hubspotownerid": "12346",
        "description": "Renewal for existing client"
      },
      "createdAt": "2024-01-10T09:15:00.000Z",
      "updatedAt": "2024-01-20T16:45:00.000Z",
      "archived": false
    }
  ],
  "paging": {
    "next": {
      "after": "DAFRQU9TUklQVElPTkwvMzA=",
      "link": "https://api.hubapi.com/crm/v3/objects/deals?after=DAFRQU9TUklQVElPTkwvMzA=&limit=100"
    }
  }
}
```

If the response returns archived items only (when `archived=true`), the `archived` field will be `true` for those items.

---

## 🔹 Parsing & ETL Notes (quick snippets)

Python — extract results and handle pagination:

```python
import requests

def parse_deals_response(resp_json):
    deals = resp_json.get('results', [])
    for d in deals:
        deal_id = d.get('id')
        props = d.get('properties', {})
        name = props.get('dealname')
        amount = float(props.get('amount') or 0)
        archived = d.get('archived', False)
        # convert dates, normalize numeric fields, etc.
        yield {
            'id': deal_id,
            'name': name,
            'amount': amount,
            'archived': archived,
            'raw': d
        }

# pagination cursor
next_cursor = resp_json.get('paging', {}).get('next', {}).get('after')
```

JavaScript — get results and next cursor:

```javascript
const data = await response.json();
const results = data.results || [];
const nextCursor = data.paging?.next?.after;
```

---

## 🔹 Common Pitfalls

- Properties may be missing: always use `.get()` / optional accessors.
- Numeric property values are strings — cast before aggregating.
- Timezones: HubSpot timestamps are ISO 8601 UTC; convert if needed.
- Cursor expires only within the same logical session — long-running pagination may produce inconsistent results if records change mid-iteration.

---

## 🔗 Related docs

- `DEALS-ENDPOINT.md` — full endpoint guide
- `QUERY-PARAMETERS.md` — parameters reference (limit, after, properties, archived)
- `AUTHENTICATION.md` — private app token setup and usage

- `RATE-LIMITS-ERRORS.md` — Rate limits and error handling recommendations (`./RATE-LIMITS-ERRORS.md`)
- `DEAL-PROPERTIES.md` — Canonical deal properties and how to fetch them (`./DEAL-PROPERTIES.md`)
