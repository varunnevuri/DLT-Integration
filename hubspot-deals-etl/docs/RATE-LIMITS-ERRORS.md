# ⚠️ Rate Limits & Error Handling — HubSpot CRM API v3

This document explains HubSpot rate limits, the important response headers, recommended retry/backoff behavior, and how to handle common HTTP error responses when interacting with `/crm/v3/objects/deals`.

---

## 🔢 HubSpot Rate Limits (summary)

- Default: **100 requests per 10 seconds** per API token (may vary by account and endpoints).
- Burst behaviour and account-level limits may apply.
- HubSpot returns rate-limit information in response headers — always inspect them.

Important headers you may see:

- `X-RateLimit-Interval-Milliseconds`: e.g. `10000` (interval in ms)
- `X-RateLimit-Limit`: e.g. `100` (quota for the interval)
- `X-RateLimit-Remaining`: remaining requests in the interval
- `X-RateLimit-Reset`: epoch ms when the quota will be reset
- `Retry-After`: seconds to wait before retry (may appear on 429 responses)

Note: HubSpot may also include other `X-RateLimit-*` headers depending on the endpoint and account.

---

## ✅ Best Practices for Rate Limit Handling

1. **Always read `X-RateLimit-Remaining` and `X-RateLimit-Reset`.**
2. **Respect `Retry-After` header on 429 responses** — use its value when present.
3. **Limit concurrency**: keep parallel requests modest (e.g., 3–5) for heavy endpoints.
4. **Batch where possible**: use `limit` to fetch up to 100 objects per call.
5. **Exponential backoff with jitter** for retries.
6. **Back off earlier** if `X-RateLimit-Remaining` is low — avoid hard 429s.
7. **Cache results** when appropriate and avoid polling frequently.

---

## 🔁 Retry Strategy (recommended)

Use an exponential backoff with jitter. Example parameters:

- initial_delay = 1 second
- max_retries = 5
- backoff_factor = 2 (doubles each retry)
- jitter = random between 0 and 1 second

Prefer honoring `Retry-After` header when present; only fall back to exponential backoff when header is absent.

### Python example (requests) with Retry and Jitter

```python
import time
import random
import requests

def request_with_retries(url, headers, params=None, max_retries=5):
    delay = 1.0
    for attempt in range(max_retries + 1):
        resp = requests.get(url, headers=headers, params=params, timeout=30)
        if resp.status_code == 200:
            return resp
        
        # Handle rate limiting explicitly
        if resp.status_code == 429:
            retry_after = None
            try:
                retry_after = int(resp.headers.get('Retry-After'))
            except Exception:
                pass

            if retry_after:
                wait = retry_after + random.uniform(0, 1)
            else:
                wait = delay + random.uniform(0, 1)
                delay = min(delay * 2, 60)

            time.sleep(wait)
            continue

        # Retry on 5xx server errors
        if 500 <= resp.status_code < 600:
            wait = delay + random.uniform(0, 1)
            delay = min(delay * 2, 60)
            time.sleep(wait)
            continue

        # For other errors (4xx except 429), do not retry by default
        break

    # If we reach here, return the last response for inspection
    return resp
```

---

## 📛 Common HTTP Errors and How to Handle Them

- **400 Bad Request**
  - Cause: Invalid parameters, malformed JSON, invalid property name.
  - Action: Log request + API response body, fix the payload validation.

- **401 Unauthorized**
  - Cause: Invalid, missing, or revoked private app token.
  - Action: Verify `Authorization: Bearer <token>` header, check token validity and scope.

- **403 Forbidden**
  - Cause: Token lacks required scopes (e.g., `crm.objects.deals.read`).
  - Action: Confirm token scopes in HubSpot Private App settings and regenerate token after adding scopes.

- **404 Not Found**
  - Cause: Object ID not found or incorrect endpoint.
  - Action: Verify object IDs and endpoints.

- **429 Too Many Requests**
  - Cause: Rate limit exceeded.
  - Action: Read `Retry-After` header, back off, and retry with exponential backoff and jitter. Reduce concurrency.

- **500/502/503/504 Server Errors**
  - Cause: HubSpot temporary server issue.
  - Action: Retry with exponential backoff. If persistent, contact HubSpot support.

---

## 🧰 Observability & Instrumentation

- Log request id, endpoint, params, status code, response time, and rate-limit headers.
- Emit metrics: requests/sec, 429 count, 5xx count, average response time.
- Use `X-Request-ID` or generate trace id and pass via headers for correlating logs.

Example debug headers to log:
- `X-RateLimit-Limit`, `X-RateLimit-Remaining`, `X-RateLimit-Reset`, `Retry-After`

---

## 🧪 Quick Tests

Check rate limit headers for a sample call:

```bash
curl -i -X GET "https://api.hubapi.com/crm/v3/objects/deals?limit=1" \
  -H "Authorization: Bearer YOUR_TOKEN"
```

Inspect the response headers for `X-RateLimit-*` values and `Retry-After` on 429.

---

## ✅ Summary Recommendations

- Use `limit=100` and cursor pagination to minimize request count.
- Limit concurrency (3–5 workers) and monitor `X-RateLimit-Remaining`.
- Implement exponential backoff with jitter, honor `Retry-After` when present.
- Log and alert on repeated 429s or increasing 5xx rates.
