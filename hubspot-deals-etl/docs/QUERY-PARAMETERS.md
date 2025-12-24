# 🔧 Query Parameters Guide - `/crm/v3/objects/deals`

Complete reference for all query parameters available on the HubSpot deals endpoint.

---

## 📋 Overview

Query parameters modify the behavior of the deals API request. They control pagination, data selection, filtering, and response behavior.

| Parameter | Type | Required | Max Length | Default | Description |
|-----------|------|----------|-----------|---------|-------------|
| `limit` | Integer | No | 100 | 10 | Number of deals per response |
| `after` | String | No | - | None | Pagination cursor for next batch |
| `properties` | Array/CSV | No | - | Default set | Specific properties to include |
| `archived` | Boolean | No | - | false | Include archived deals |

---

## 🎯 Parameter: `limit`

### Overview
Controls the maximum number of deals returned in a single response.

### Specifications

| Attribute | Value |
|-----------|-------|
| **Type** | Integer |
| **Required** | No |
| **Default** | 10 |
| **Minimum** | 1 |
| **Maximum** | 100 |
| **Recommended** | 100 |

### Description

The `limit` parameter determines how many deal objects are returned per API request. Using larger limits reduces the number of API calls needed to fetch all deals.

### Usage Examples

#### Basic Usage - Fetch 100 Deals Per Request

```bash
curl -X GET \
  "https://api.hubapi.com/crm/v3/objects/deals?limit=100" \
  -H "Authorization: Bearer YOUR_TOKEN" \
  -H "Content-Type: application/json"
```

#### Small Limit - Fetch 10 Deals

```bash
curl -X GET \
  "https://api.hubapi.com/crm/v3/objects/deals?limit=10" \
  -H "Authorization: Bearer YOUR_TOKEN"
```

#### Python Example

```python
import requests
import os

def fetch_deals_with_limit(limit=100):
    """Fetch deals with specified limit"""
    
    token = os.environ.get('HUBSPOT_PRIVATE_APP_TOKEN')
    headers = {
        'Authorization': f'Bearer {token}',
        'Content-Type': 'application/json'
    }
    
    # Limit between 1-100
    limit = max(1, min(limit, 100))
    
    params = {
        'limit': limit,
        'properties': ['dealname', 'dealstage', 'amount']
    }
    
    response = requests.get(
        'https://api.hubapi.com/crm/v3/objects/deals',
        headers=headers,
        params=params,
        timeout=30
    )
    
    if response.status_code != 200:
        raise Exception(f"Error: {response.status_code}")
    
    return response.json()

# Fetch 100 deals at a time
deals = fetch_deals_with_limit(limit=100)
print(f"Fetched {len(deals['results'])} deals")
```

### Response Example

```json
{
  "results": [
    {
      "id": "3759394992",
      "properties": {
        "dealname": "Enterprise Software License",
        "dealstage": "closedwon",
        "amount": "250000"
      },
      "createdAt": "2024-01-01T12:30:00.000Z",
      "updatedAt": "2024-01-15T14:22:00.000Z",
      "archived": false
    },
    {
      "id": "3759394993",
      "properties": {
        "dealname": "SaaS Subscription",
        "dealstage": "negotiation",
        "amount": "50000"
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

### Best Practices

✅ **Do**:
- Use `limit=100` for most cases (reduces API calls)
- Validate limit is between 1-100 in your code
- Combine with pagination for efficient data retrieval

❌ **Don't**:
- Set limit to 0 or negative numbers
- Exceed the maximum of 100
- Use very small limits (1-10) unless you need minimal data

### Performance Impact

| Limit | Requests Needed (10,000 deals) | Time (est.) | API Cost |
|-------|-------------------------------|------------|----------|
| 10 | 1,000 | 100+ seconds | High |
| 50 | 200 | 20 seconds | Medium |
| 100 | 100 | 10 seconds | Low |

**Recommendation**: Use `limit=100` for fastest retrieval.

---

## 🔄 Parameter: `after`

### Overview
Cursor-based pagination token for retrieving subsequent batches of deals.

### Specifications

| Attribute | Value |
|-----------|-------|
| **Type** | String (base64 encoded cursor) |
| **Required** | No |
| **Source** | From `paging.next.after` in previous response |
| **Format** | Base64 encoded identifier |
| **Example** | `DAFRQU9TUklQVElPTkwvMzA=` |

### Description

The `after` parameter enables cursor-based pagination. After fetching the initial batch of deals, the API response includes an `after` cursor that points to the next batch.

### How Pagination Works

```
Request 1: Get first 100 deals
├── No 'after' parameter
└── Response includes paging.next.after

Request 2: Get next 100 deals
├── Use paging.next.after from Request 1
└── Response includes new paging.next.after

Request 3: Continue pagination
├── Use paging.next.after from Request 2
└── Continue until no paging.next
```

### Usage Examples

#### Initial Request (No 'after')

```bash
curl -X GET \
  "https://api.hubapi.com/crm/v3/objects/deals?limit=100" \
  -H "Authorization: Bearer YOUR_TOKEN"
```

Response includes:
```json
{
  "results": [...],
  "paging": {
    "next": {
      "after": "DAFRQU9TUklQVElPTkwvMzA="
    }
  }
}
```

#### Second Request (With 'after')

```bash
curl -X GET \
  "https://api.hubapi.com/crm/v3/objects/deals?limit=100&after=DAFRQU9TUklQVElPTkwvMzA=" \
  -H "Authorization: Bearer YOUR_TOKEN"
```

#### Complete Pagination Example - Python

```python
import requests
import os

def fetch_all_deals_paginated():
    """Fetch all deals using pagination"""
    
    token = os.environ.get('HUBSPOT_PRIVATE_APP_TOKEN')
    headers = {
        'Authorization': f'Bearer {token}',
        'Content-Type': 'application/json'
    }
    
    base_url = 'https://api.hubapi.com/crm/v3/objects/deals'
    
    all_deals = []
    after = None
    page_num = 0
    
    while True:
        page_num += 1
        
        params = {
            'limit': 100,
            'properties': ['dealname', 'dealstage', 'amount', 'closedate']
        }
        
        # Add 'after' cursor if available
        if after:
            params['after'] = after
        
        print(f"Fetching page {page_num}...")
        
        response = requests.get(
            base_url,
            headers=headers,
            params=params,
            timeout=30
        )
        
        if response.status_code != 200:
            print(f"Error: {response.status_code}")
            break
        
        data = response.json()
        deals = data.get('results', [])
        
        print(f"  - Got {len(deals)} deals")
        all_deals.extend(deals)
        
        # Check if there's a next page
        paging = data.get('paging', {})
        next_page = paging.get('next')
        
        if not next_page:
            print(f"Pagination complete! Total deals: {len(all_deals)}")
            break
        
        # Get the 'after' cursor for next request
        after = next_page.get('after')
    
    return all_deals

# Usage
all_deals = fetch_all_deals_paginated()
```

#### Complete Pagination Example - JavaScript

```javascript
async function fetchAllDeals() {
    const token = process.env.HUBSPOT_PRIVATE_APP_TOKEN;
    const baseUrl = 'https://api.hubapi.com/crm/v3/objects/deals';
    
    const allDeals = [];
    let after = null;
    let pageNum = 0;
    
    while (true) {
        pageNum++;
        
        const params = new URLSearchParams({
            limit: 100,
            properties: 'dealname,dealstage,amount,closedate'
        });
        
        if (after) {
            params.append('after', after);
        }
        
        console.log(`Fetching page ${pageNum}...`);
        
        const response = await fetch(`${baseUrl}?${params}`, {
            headers: {
                'Authorization': `Bearer ${token}`,
                'Content-Type': 'application/json'
            }
        });
        
        if (!response.ok) {
            console.error(`Error: ${response.status}`);
            break;
        }
        
        const data = await response.json();
        const deals = data.results || [];
        
        console.log(`  - Got ${deals.length} deals`);
        allDeals.push(...deals);
        
        // Check for next page
        const nextPage = data.paging?.next;
        if (!nextPage) {
            console.log(`Pagination complete! Total deals: ${allDeals.length}`);
            break;
        }
        
        after = nextPage.after;
    }
    
    return allDeals;
}

// Usage
const deals = await fetchAllDeals();
```

### Response Structure with Pagination

```json
{
  "results": [
    { "id": "1", "properties": {...} },
    { "id": "2", "properties": {...} },
    ...
  ],
  "paging": {
    "next": {
      "after": "DAFRQU9TUklQVElPTkwvMzA=",
      "link": "https://api.hubapi.com/crm/v3/objects/deals?after=DAFRQU9TUklQVElPTkwvMzA=&limit=100"
    }
  }
}
```

### Important Notes

- **No `paging.next`**: You've reached the end of results
- **Cursor Validity**: Cursors remain valid during the same API session
- **Time Sensitivity**: Long pagination sessions may experience issues
- **Order Consistency**: Results maintain consistent order within a pagination session

### Common Pagination Patterns

#### Pattern 1: Fetch All in Loop

```python
after = None
all_deals = []

while True:
    params = {'limit': 100, 'after': after} if after else {'limit': 100}
    response = get_deals(params)
    all_deals.extend(response['results'])
    
    if 'next' not in response.get('paging', {}):
        break
    
    after = response['paging']['next']['after']
```

#### Pattern 2: Generator (Memory Efficient)

```python
def deals_generator():
    """Yield deals one at a time to save memory"""
    after = None
    
    while True:
        params = {'limit': 100, 'after': after} if after else {'limit': 100}
        response = get_deals(params)
        
        for deal in response.get('results', []):
            yield deal
        
        if 'next' not in response.get('paging', {}):
            break
        
        after = response['paging']['next']['after']

# Usage - processes one deal at a time
for deal in deals_generator():
    process_deal(deal)
```

#### Pattern 3: Batch Processing

```python
def process_deals_in_batches(batch_size=1000):
    """Process deals in batches for efficiency"""
    
    batch = []
    for deal in deals_generator():
        batch.append(deal)
        
        if len(batch) >= batch_size:
            process_batch(batch)
            batch = []
    
    if batch:
        process_batch(batch)
```

---

## 📋 Parameter: `properties`

### Overview
Specifies which deal properties to include in the response.

### Specifications

| Attribute | Value |
|-----------|-------|
| **Type** | Array or CSV string |
| **Required** | No |
| **Default** | Limited default set |
| **Separator** | Comma (`,`) or array |
| **Max Properties** | All available properties |

### Description

The `properties` parameter controls which data fields are returned for each deal. Requesting only needed properties reduces response size and improves performance.

### Default Properties (if not specified)

When `properties` is omitted, HubSpot returns a limited default set:
- `dealname`
- `dealstage`
- `createdate`
- `hs_lastmodifieddate`

### Available Deal Properties

#### Core Information
- `dealname` - Deal name/title
- `dealstage` - Current deal stage
- `dealtype` - Type of deal (newbusiness, renewal, expansion)
- `description` - Deal description/notes

#### Financial
- `amount` - Deal amount in currency
- `hs_forecast_amount` - Forecasted amount
- `hs_forecast_probability` - Win probability percentage
- `hs_deal_stage_probability` - Probability based on stage

#### Timeline
- `closedate` - Expected close date
- `createdate` - Deal creation date
- `hs_lastmodifieddate` - Last modification date

#### Ownership
- `hubspotownerid` - Owner's HubSpot user ID
- `hs_deal_stage` - Deal pipeline/stage
- `pipeline` - Pipeline ID

#### Analytics
- `hs_analytics_num_page_views` - Page views count
- `hs_analytics_num_visits` - Number of visits

### Usage Examples

#### CSV Format (Recommended)

```bash
curl -X GET \
  "https://api.hubapi.com/crm/v3/objects/deals?limit=100&properties=dealname,dealstage,amount,closedate" \
  -H "Authorization: Bearer YOUR_TOKEN"
```

#### Array Format (Python)

```python
import requests
import os

def fetch_deals_with_properties(properties):
    """Fetch deals with specific properties"""
    
    token = os.environ.get('HUBSPOT_PRIVATE_APP_TOKEN')
    headers = {
        'Authorization': f'Bearer {token}',
        'Content-Type': 'application/json'
    }
    
    params = {
        'limit': 100,
        'properties': properties  # List of property names
    }
    
    response = requests.get(
        'https://api.hubapi.com/crm/v3/objects/deals',
        headers=headers,
        params=params
    )
    
    return response.json()

# Example 1: Basic properties
basic_props = ['dealname', 'dealstage', 'amount']
deals = fetch_deals_with_properties(basic_props)

# Example 2: Financial analysis
financial_props = ['dealname', 'amount', 'hs_forecast_amount', 'hs_forecast_probability']
deals = fetch_deals_with_properties(financial_props)

# Example 3: Timeline analysis
timeline_props = ['dealname', 'closedate', 'createdate', 'hs_lastmodifieddate']
deals = fetch_deals_with_properties(timeline_props)
```

#### Array Format (JavaScript)

```javascript
const properties = [
    'dealname',
    'dealstage',
    'amount',
    'closedate',
    'createdate',
    'hubspotownerid'
];

const params = new URLSearchParams({
    limit: 100,
    properties: properties.join(',')  // Convert array to CSV
});

const response = await fetch(
    `https://api.hubapi.com/crm/v3/objects/deals?${params}`,
    {
        headers: {
            'Authorization': `Bearer ${token}`,
            'Content-Type': 'application/json'
        }
    }
);

const data = await response.json();
```

### Response Example

```json
{
  "results": [
    {
      "id": "3759394992",
      "properties": {
        "dealname": "Enterprise Software License",
        "dealstage": "closedwon",
        "amount": "250000",
        "closedate": "2024-01-15T00:00:00.000Z"
      },
      "createdAt": "2024-01-01T12:30:00.000Z",
      "updatedAt": "2024-01-15T14:22:00.000Z",
      "archived": false
    }
  ],
  "paging": {}
}
```

### Best Practices

✅ **Do**:
- Request only properties you need
- Use CSV format for readability
- Group related properties together
- Document which properties your code requires

❌ **Don't**:
- Request all properties if not needed
- Use undefined or non-existent property names
- Request properties you won't use (increases response size)

### Performance Impact

| Properties | Response Size | Network Time | Processing Time |
|-----------|---------------|--------------|-----------------|
| Default (4) | ~500 bytes | Fast | Fast |
| Common (6) | ~700 bytes | Fast | Fast |
| Extended (10) | ~1.2 KB | Normal | Normal |
| All (15+) | ~2+ KB | Slow | Slow |

**Recommendation**: Request 6-8 properties for balanced performance.

### Common Property Groups

#### Sales Analysis
```python
SALES_PROPS = [
    'dealname',
    'dealstage',
    'amount',
    'closedate',
    'hubspotownerid'
]
```

#### Financial Reporting
```python
FINANCIAL_PROPS = [
    'dealname',
    'amount',
    'hs_forecast_amount',
    'hs_forecast_probability',
    'createdate',
    'closedate'
]
```

#### Timeline Analysis
```python
TIMELINE_PROPS = [
    'dealname',
    'dealstage',
    'createdate',
    'closedate',
    'hs_lastmodifieddate'
]
```

#### Full Deal Profile
```python
FULL_PROPS = [
    'dealname',
    'dealstage',
    'dealtype',
    'amount',
    'description',
    'closedate',
    'createdate',
    'hs_lastmodifieddate',
    'hubspotownerid',
    'hs_forecast_probability'
]
```

---

## 🗑️ Parameter: `archived`

### Overview
Controls whether archived (deleted) deals are included in results.

### Specifications

| Attribute | Value |
|-----------|-------|
| **Type** | Boolean |
| **Required** | No |
| **Default** | false |
| **Values** | true, false |
| **Effect** | Includes/excludes deleted deals |

### Description

The `archived` parameter determines whether to include archived deals in the response. By default, only active deals are returned.

### Archived vs Active Deals

**Active Deals** (archived=false):
- Currently open or closed
- Can be modified
- Typically what you want for analysis

**Archived Deals** (archived=true):
- Marked as deleted/removed
- Cannot be modified
- Historical record only

### Usage Examples

#### Get Only Active Deals (Default)

```bash
curl -X GET \
  "https://api.hubapi.com/crm/v3/objects/deals?limit=100&archived=false" \
  -H "Authorization: Bearer YOUR_TOKEN"
```

#### Get Only Archived Deals

```bash
curl -X GET \
  "https://api.hubapi.com/crm/v3/objects/deals?limit=100&archived=true" \
  -H "Authorization: Bearer YOUR_TOKEN"
```

#### Python Example - Handle Both

```python
import requests
import os

def fetch_deals_by_status(archived=False):
    """Fetch active or archived deals"""
    
    token = os.environ.get('HUBSPOT_PRIVATE_APP_TOKEN')
    headers = {
        'Authorization': f'Bearer {token}',
        'Content-Type': 'application/json'
    }
    
    status_text = "archived" if archived else "active"
    
    params = {
        'limit': 100,
        'archived': archived,
        'properties': ['dealname', 'dealstage', 'amount']
    }
    
    all_deals = []
    after = None
    
    while True:
        if after:
            params['after'] = after
        
        response = requests.get(
            'https://api.hubapi.com/crm/v3/objects/deals',
            headers=headers,
            params=params,
            timeout=30
        )
        
        if response.status_code != 200:
            print(f"Error: {response.status_code}")
            break
        
        data = response.json()
        deals = data.get('results', [])
        
        print(f"Got {len(deals)} {status_text} deals")
        all_deals.extend(deals)
        
        # Check for pagination
        if 'next' not in data.get('paging', {}):
            break
        
        after = data['paging']['next']['after']
    
    return all_deals

# Fetch active deals
active_deals = fetch_deals_by_status(archived=False)
print(f"Total active: {len(active_deals)}")

# Fetch archived deals
archived_deals = fetch_deals_by_status(archived=True)
print(f"Total archived: {len(archived_deals)}")
```

#### Compare Active vs Archived

```python
def audit_deal_lifecycle():
    """Compare active and archived deals"""
    
    active = fetch_deals_by_status(archived=False)
    archived = fetch_deals_by_status(archived=True)
    
    active_revenue = sum(
        float(d['properties'].get('amount', 0) or 0) 
        for d in active
    )
    
    archived_revenue = sum(
        float(d['properties'].get('amount', 0) or 0) 
        for d in archived
    )
    
    print(f"Active Deals: {len(active)}, Revenue: ${active_revenue:,.2f}")
    print(f"Archived Deals: {len(archived)}, Revenue: ${archived_revenue:,.2f}")
    print(f"Total: {len(active) + len(archived)} deals")
    
    return {
        'active': {'count': len(active), 'revenue': active_revenue},
        'archived': {'count': len(archived), 'revenue': archived_revenue}
    }

# Run audit
stats = audit_deal_lifecycle()
```

### Response Example - Archived Deal

```json
{
  "results": [
    {
      "id": "3759394994",
      "properties": {
        "dealname": "Deleted Deal",
        "dealstage": "closedlost",
        "amount": "10000"
      },
      "createdAt": "2024-01-01T12:30:00.000Z",
      "updatedAt": "2024-01-20T10:00:00.000Z",
      "archived": true
    }
  ],
  "paging": {}
}
```

### Best Practices

✅ **Do**:
- Specify `archived=false` for active deal analysis
- Include archived deals in historical reports
- Document whether your reports include archived deals
- Check the `archived` field in responses

❌ **Don't**:
- Assume all deals are active
- Mix active and archived without tracking
- Forget to document archived deal handling

### Use Cases

#### Revenue Reporting (Active Only)
```python
# Current revenue pipeline
active_deals = fetch_deals_by_status(archived=False)
# Only includes deals still in progress or recently closed
```

#### Historical Analysis (Include Archived)
```python
# Year-over-year analysis
active_deals = fetch_deals_by_status(archived=False)
archived_deals = fetch_deals_by_status(archived=True)
all_deals = active_deals + archived_deals

# Calculate historical metrics
```

#### Data Cleanup
```python
# Find very old archived deals
archived = fetch_deals_by_status(archived=True)
very_old = [
    d for d in archived 
    if is_very_old(d['updatedAt'])
]
```

---

## 🔀 Combining Parameters

### Basic Combination

```bash
# Get 50 active deals with specific properties
curl -X GET \
  "https://api.hubapi.com/crm/v3/objects/deals?limit=50&archived=false&properties=dealname,dealstage,amount,closedate" \
  -H "Authorization: Bearer YOUR_TOKEN"
```

### Full Example with All Parameters

```python
import requests
import os

def fetch_deals_comprehensive(limit=100, archived=False, after=None, properties=None):
    """Fetch deals with all parameters"""
    
    token = os.environ.get('HUBSPOT_PRIVATE_APP_TOKEN')
    headers = {
        'Authorization': f'Bearer {token}',
        'Content-Type': 'application/json'
    }
    
    if properties is None:
        properties = [
            'dealname',
            'dealstage',
            'amount',
            'closedate',
            'createdate',
            'hubspotownerid'
        ]
    
    # Validate limit
    limit = max(1, min(limit, 100))
    
    params = {
        'limit': limit,
        'archived': archived,
        'properties': properties
    }
    
    if after:
        params['after'] = after
    
    response = requests.get(
        'https://api.hubapi.com/crm/v3/objects/deals',
        headers=headers,
        params=params,
        timeout=30
    )
    
    if response.status_code != 200:
        raise Exception(f"API Error {response.status_code}: {response.text}")
    
    return response.json()

# Fetch all active deals
def fetch_all_active_deals():
    """Fetch all active deals with pagination"""
    
    all_deals = []
    after = None
    
    while True:
        data = fetch_deals_comprehensive(
            limit=100,
            archived=False,
            after=after,
            properties=['dealname', 'dealstage', 'amount', 'closedate']
        )
        
        all_deals.extend(data.get('results', []))
        
        if 'next' not in data.get('paging', {}):
            break
        
        after = data['paging']['next']['after']
    
    return all_deals

# Usage
active_deals = fetch_all_active_deals()
print(f"Total active deals: {len(active_deals)}")
```

---

## 📊 Parameter Combination Patterns

### Pattern 1: Simple Active Deals Fetch

```python
params = {
    'limit': 100,
    'archived': False,
    'properties': ['dealname', 'dealstage', 'amount']
}
```

### Pattern 2: Full Historical Analysis

```python
# Active deals
active_params = {
    'limit': 100,
    'archived': False,
    'properties': ['dealname', 'dealstage', 'amount', 'closedate', 'createdate']
}

# Archived deals
archived_params = {
    'limit': 100,
    'archived': True,
    'properties': ['dealname', 'dealstage', 'amount', 'closedate', 'createdate']
}
```

### Pattern 3: Pagination with Filters

```python
def paginate_deals(archived=False):
    """Paginate through deals with optional archive filter"""
    
    after = None
    
    while True:
        params = {
            'limit': 100,
            'archived': archived,
            'properties': ['dealname', 'dealstage', 'amount']
        }
        
        if after:
            params['after'] = after
        
        response = get_deals(params)
        
        for deal in response.get('results', []):
            yield deal
        
        if 'next' not in response.get('paging', {}):
            break
        
        after = response['paging']['next']['after']
```

---

## ✅ Quick Reference

### URL Construction Examples

| Use Case | URL |
|----------|-----|
| First batch of 100 | `/deals?limit=100` |
| Next batch | `/deals?limit=100&after=CURSOR_HERE` |
| With properties | `/deals?limit=100&properties=dealname,amount` |
| Archived only | `/deals?limit=100&archived=true` |
| All combined | `/deals?limit=100&after=CURSOR&properties=dealname,amount&archived=false` |

### Parameter Validation Checklist

- [ ] `limit` is between 1-100
- [ ] `after` cursor from previous response
- [ ] `properties` are valid HubSpot property names
- [ ] `archived` is true or false boolean
- [ ] All parameters are URL-encoded if needed
- [ ] Authorization header is present
- [ ] Content-Type is application/json

---

## 🔗 Related Documentation

- **Full Deals Endpoint Guide**: See `DEALS-ENDPOINT.md`
- **Authentication**: See `AUTHENTICATION.md`
- **HubSpot API Docs**: https://developers.hubspot.com/docs/api/crm/deals
- **Property Reference**: https://developers.hubspot.com/docs/api/crm/properties

### Internal Docs

- `DEAL-PROPERTIES.md` — How to fetch the canonical deal properties list (`./DEAL-PROPERTIES.md`)
- `RATE-LIMITS-ERRORS.md` — Rate limits and error handling guidance (`./RATE-LIMITS-ERRORS.md`)
- `RESPONSE-STRUCTURE.md` — Response schema and sample JSON (`./RESPONSE-STRUCTURE.md`)
