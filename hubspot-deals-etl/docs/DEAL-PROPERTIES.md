# 🔎 HubSpot Deal Properties

This document explains how to retrieve the canonical, up-to-date list of deal properties from HubSpot and provides a curated list of commonly-used standard deal properties.

> Note: HubSpot allows custom properties per account. The authoritative source for all properties is the HubSpot Properties API: `GET /crm/v3/properties/deals`.

---

## 🛠️ How to fetch the authoritative list programmatically

### cURL

```bash
curl -X GET "https://api.hubapi.com/crm/v3/properties/deals" \
  -H "Authorization: Bearer YOUR_TOKEN" \
  -H "Content-Type: application/json"
```

### Python example

```python
import requests
import os

TOKEN = os.environ.get('HUBSPOT_PRIVATE_APP_TOKEN')
headers = {'Authorization': f'Bearer {TOKEN}', 'Content-Type': 'application/json'}
resp = requests.get('https://api.hubapi.com/crm/v3/properties/deals', headers=headers)
print(resp.status_code)
print(resp.json())
```

This call returns an array of property objects describing name, label, type, options (for enumerations), and other metadata.

---

## ✅ Common Standard Deal Properties (curated)

These are the commonly used standard (built-in) HubSpot deal properties you will typically find across portals.

- `dealname` — Deal name / title
- `amount` — Deal amount (string numeric)
- `closedate` — Expected close date (ISO 8601)
- `createdate` — Date deal was created (ISO 8601)
- `dealstage` — Current stage in the pipeline
- `pipeline` — Pipeline ID the deal belongs to
- `dealtype` — Type of deal (e.g., `newbusiness`, `renewal`)
- `description` — Free-form description
- `hubspot_owner_id` or `hubspotownerid` — Owner user id (internal name can vary)
- `hs_lastmodifieddate` — Last modified timestamp
- `hs_object_id` — HubSpot internal object id (sometimes used)
- `num_associated_contacts` — Number of associated contacts
- `num_associated_companies` — Number of associated companies
- `deal_currency_code` — Currency code for the deal (if applicable)
- `hs_forecast_amount` — Forecasted amount
- `hs_forecast_probability` — Forecast probability
- `hs_deal_stage_probability` — Stage-based probability metric
- `closed_lost_reason` — Reason for lost deals (if available/custom)
- `created_by` — User who created the deal (metadata)

> Many installations also have pipeline-specific stage properties and custom fields. The canonical field names and labels are returned by the Properties API above.

---

## 📄 Sample property object (what the Properties API returns)

Example element from `GET /crm/v3/properties/deals`:

```json
{
  "name": "dealname",
  "label": "Deal name",
  "type": "string",
  "fieldType": "text",
  "description": "The name of the deal",
  "groupName": "dealinformation",
  "options": [],
  "createdAt": "2016-03-01T12:00:00.000Z",
  "updatedAt": "2020-01-01T12:00:00.000Z",
  "archived": false
}
```

---

## 🧾 Bulk export of properties (save to file)

### Python script to save properties to JSON file

```python
import requests
import os
import json

TOKEN = os.environ.get('HUBSPOT_PRIVATE_APP_TOKEN')
headers = {'Authorization': f'Bearer {TOKEN}', 'Content-Type': 'application/json'}
resp = requests.get('https://api.hubapi.com/crm/v3/properties/deals', headers=headers)
if resp.status_code == 200:
    props = resp.json().get('results', resp.json())
    with open('hubspot_deal_properties.json', 'w', encoding='utf-8') as f:
        json.dump(props, f, ensure_ascii=False, indent=2)
    print('Saved properties to hubspot_deal_properties.json')
else:
    print('Error', resp.status_code, resp.text)
```

---

## ⚙️ Notes & Recommendations

- **Always fetch the properties API** when onboarding a new HubSpot account — properties and labels may differ.
- **Store property metadata** (name, label, type, options) alongside your ETL to map internal names to human-friendly labels.
- **Watch for custom properties**: many portals have account-specific properties added by sales/ops teams.
- **Use property `name`** (internal name) in API `properties` parameter — not the label.

---

## 🔗 References

- HubSpot Properties API: `GET /crm/v3/properties/deals` — https://developers.hubspot.com/docs/api/crm/properties
- HubSpot Deals docs: https://developers.hubspot.com/docs/api/crm/deals
