# 📊 HubSpot Deals Endpoint Documentation

## `/crm/v3/objects/deals` - Complete Reference

This document provides a comprehensive guide to the HubSpot CRM API v3 deals endpoint, including request/response structures, available properties, filtering, pagination, and practical examples.

---

## 📋 Endpoint Overview

| Attribute | Value |
|-----------|-------|
| **Base URL** | `https://api.hubapi.com` |
| **Endpoint** | `/crm/v3/objects/deals` |
| **Full URL** | `https://api.hubapi.com/crm/v3/objects/deals` |
| **HTTP Method** | GET |
| **Authentication** | Bearer token (Private App Access Token) |
| **Rate Limit** | 100 requests per 10 seconds |
| **Response Format** | JSON |
| **Content-Type** | `application/json` |

---

## 🔍 Query Parameters

### Pagination Parameters

#### `limit` (Optional)
- **Type**: Integer
- **Default**: 10
- **Maximum**: 100
- **Description**: Number of deals to return per request
- **Example**: `limit=100`

```bash
curl -X GET \
  "https://api.hubapi.com/crm/v3/objects/deals?limit=100" \
  -H "Authorization: Bearer YOUR_TOKEN"
```

#### `after` (Optional)
- **Type**: String
- **Default**: None
- **Description**: Pagination cursor for retrieving next batch of results
- **Example**: `after=DAFRQU9TUklQVElPTkwvMzA=`

```bash
curl -X GET \
  "https://api.hubapi.com/crm/v3/objects/deals?limit=100&after=DAFRQU9TUklQVElPTkwvMzA=" \
  -H "Authorization: Bearer YOUR_TOKEN"
```

### Properties Parameter

#### `properties` (Optional)
- **Type**: Array of strings
- **Default**: Limited set of default properties
- **Description**: Specific deal properties to include in response
- **Example**: `properties=dealname,dealstage,closedate,amount`

```bash
curl -X GET \
  "https://api.hubapi.com/crm/v3/objects/deals?properties=dealname,dealstage,closedate,amount,createdate" \
  -H "Authorization: Bearer YOUR_TOKEN"
```

### Filtering & Sorting Parameters

#### `filterGroups` (Optional)
- **Type**: Array of filter objects
- **Description**: Filter deals by property values
- **Note**: Use POST request with body for complex filtering

```bash
# Simple GET with limited filtering
# For complex filters, use POST instead
```

#### `sorts` (Optional)
- **Type**: Array of sort objects
- **Description**: Sort results by property
- **Example**: Sort by close date descending

```bash
# Note: Sorting typically requires POST request
# GET requests may have limited sort support
```

---

## 📤 Request Examples

### Basic Request - All Default Properties

```bash
curl -X GET \
  "https://api.hubapi.com/crm/v3/objects/deals?limit=10" \
  -H "Authorization: Bearer pat-na1-xxxxxxxx-xxxx-xxxx-xxxx-xxxxxxxxxxxx" \
  -H "Content-Type: application/json"
```

### Request with Specific Properties

```bash
curl -X GET \
  "https://api.hubapi.com/crm/v3/objects/deals?limit=100&properties=dealname,dealstage,closedate,amount,createdate,hs_lastmodifieddate,dealtype,hubspotownerid" \
  -H "Authorization: Bearer pat-na1-xxxxxxxx-xxxx-xxxx-xxxx-xxxxxxxxxxxx" \
  -H "Content-Type: application/json"
```

### Request with Pagination

```bash
curl -X GET \
  "https://api.hubapi.com/crm/v3/objects/deals?limit=100&after=DAFRQU9TUklQVElPTkwvMzA=" \
  -H "Authorization: Bearer pat-na1-xxxxxxxx-xxxx-xxxx-xxxx-xxxxxxxxxxxx" \
  -H "Content-Type: application/json"
```

### Python Implementation

```python
import requests
import os

HUBSPOT_TOKEN = os.environ.get('HUBSPOT_PRIVATE_APP_TOKEN')
BASE_URL = 'https://api.hubapi.com'

def get_deals(limit=100, after=None, properties=None):
    """
    Fetch deals from HubSpot
    
    Args:
        limit: Number of deals per request (1-100)
        after: Pagination cursor for next batch
        properties: List of properties to include
    
    Returns:
        dict: API response with deals data
    """
    
    headers = {
        'Authorization': f'Bearer {HUBSPOT_TOKEN}',
        'Content-Type': 'application/json'
    }
    
    # Default properties if not specified
    if properties is None:
        properties = [
            'dealname',
            'dealstage',
            'closedate',
            'amount',
            'createdate',
            'hs_lastmodifieddate'
        ]
    
    params = {
        'limit': min(limit, 100),  # Max 100
        'properties': properties
    }
    
    if after:
        params['after'] = after
    
    response = requests.get(
        f'{BASE_URL}/crm/v3/objects/deals',
        headers=headers,
        params=params,
        timeout=30
    )
    
    if response.status_code != 200:
        raise Exception(f"API Error {response.status_code}: {response.text}")
    
    return response.json()

# Usage
try:
    deals_response = get_deals(limit=100)
    print(f"Fetched {len(deals_response['results'])} deals")
except Exception as e:
    print(f"Error: {e}")
```

---

## 📥 Response Structure

### Top-Level Response Object

```json
{
  "results": [...],
  "paging": {...}
}
```

| Field | Type | Description |
|-------|------|-------------|
| `results` | Array | Array of deal objects |
| `paging` | Object | Pagination information for next page |

### Complete Response Example

```json
{
  "results": [
    {
      "id": "3759394992",
      "properties": {
        "dealname": "Enterprise Software Licensing",
        "dealstage": "closedwon",
        "closedate": "2024-01-15T00:00:00.000Z",
        "amount": "250000",
        "createdate": "2024-01-01T12:30:00.000Z",
        "hs_lastmodifieddate": "2024-01-15T14:22:00.000Z",
        "dealtype": "newbusiness",
        "hubspotownerid": "12345"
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
        "closedate": "2024-02-28T00:00:00.000Z",
        "amount": "50000",
        "createdate": "2024-01-10T09:15:00.000Z",
        "hs_lastmodifieddate": "2024-01-20T16:45:00.000Z",
        "dealtype": "renewal",
        "hubspotownerid": "12346"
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

### Deal Object Structure

Each deal object in the `results` array has the following structure:

```json
{
  "id": "3759394992",
  "properties": {
    "dealname": "string",
    "dealstage": "string",
    "closedate": "ISO 8601 date string",
    "amount": "string (numeric)",
    "createdate": "ISO 8601 date string",
    "hs_lastmodifieddate": "ISO 8601 date string"
  },
  "createdAt": "ISO 8601 timestamp",
  "updatedAt": "ISO 8601 timestamp",
  "archived": boolean
}
```

| Field | Type | Description |
|-------|------|-------------|
| `id` | String | Unique deal identifier in HubSpot |
| `properties` | Object | Deal properties/fields |
| `createdAt` | String | ISO 8601 timestamp of deal creation |
| `updatedAt` | String | ISO 8601 timestamp of last update |
| `archived` | Boolean | Whether deal is archived (deleted) |

---

## 💾 Available Deal Properties

### Standard Properties

#### Core Deal Information

| Property | Type | Description | Example |
|----------|------|-------------|---------|
| `dealname` | String | Name/title of the deal | "Enterprise Software License" |
| `dealstage` | String | Current stage of deal | "closedwon", "closedlost", "negotiation" |
| `dealtype` | String | Type of deal | "newbusiness", "renewal", "expansion" |
| `description` | String | Deal description/notes | "Customer notes here" |

#### Financial Information

| Property | Type | Description | Example |
|----------|------|-------------|---------|
| `amount` | String | Deal amount in currency | "250000" |
| `hs_forecast_amount` | String | Forecasted revenue | "250000" |
| `hs_forecast_probability` | String | Win probability percentage | "85" |

#### Timeline

| Property | Type | Description | Example |
|----------|------|-------------|---------|
| `closedate` | String | Expected close date (ISO 8601) | "2024-02-28T00:00:00.000Z" |
| `createdate` | String | Deal creation date (ISO 8601) | "2024-01-01T12:30:00.000Z" |
| `hs_lastmodifieddate` | String | Last modification date (ISO 8601) | "2024-01-15T14:22:00.000Z" |

#### Assignment & Ownership

| Property | Type | Description | Example |
|----------|------|-------------|---------|
| `hubspotownerid` | String | HubSpot user ID of deal owner | "12345" |
| `hs_deal_stage_probability` | String | Probability based on stage | "90" |

#### Source Information

| Property | Type | Description | Example |
|----------|------|-------------|---------|
| `dealstage` | String | Source of deal | "API", "Manual", "Integration" |
| `hs_deal_stage` | String | Deal pipeline stage | "negotiation", "closedwon" |

### Full Property List (Commonly Used)

```python
COMMON_DEAL_PROPERTIES = [
    'dealname',                      # Deal name
    'dealstage',                     # Current stage
    'dealtype',                      # Type of deal
    'amount',                        # Deal amount
    'closedate',                     # Expected close date
    'description',                   # Deal description
    'createdate',                    # Creation date
    'hs_lastmodifieddate',          # Last modified date
    'hubspotownerid',               # Owner user ID
    'hs_forecast_amount',           # Forecasted amount
    'hs_forecast_probability',      # Win probability
    'hs_deal_stage_probability',    # Stage probability
    'dealstage_probability',        # Stage based probability
    'hs_analytics_num_page_views',  # Page views
    'hs_analytics_num_visits',      # Number of visits
]
```

---

## 🔄 Pagination Guide

### Understanding Pagination

HubSpot uses **cursor-based pagination** for the deals endpoint:

1. **Initial Request**: Fetch first batch with `limit` parameter
2. **Check Response**: Look for `paging.next` in response
3. **Fetch Next**: Use `paging.next.after` cursor for next request
4. **Repeat**: Continue until `paging.next` is missing

### Complete Pagination Example

```python
def fetch_all_deals(max_deals=None):
    """
    Fetch all deals from HubSpot with pagination
    
    Args:
        max_deals: Maximum number of deals to fetch (None for all)
    
    Yields:
        dict: Individual deal objects
    """
    
    import requests
    import os
    
    token = os.environ.get('HUBSPOT_PRIVATE_APP_TOKEN')
    headers = {
        'Authorization': f'Bearer {token}',
        'Content-Type': 'application/json'
    }
    
    properties = [
        'dealname',
        'dealstage',
        'closedate',
        'amount',
        'createdate',
        'hs_lastmodifieddate'
    ]
    
    after = None
    deals_fetched = 0
    batch_count = 0
    
    while True:
        batch_count += 1
        params = {
            'limit': 100,
            'properties': properties
        }
        
        if after:
            params['after'] = after
        
        print(f"Fetching batch {batch_count}...")
        
        response = requests.get(
            'https://api.hubapi.com/crm/v3/objects/deals',
            headers=headers,
            params=params,
            timeout=30
        )
        
        if response.status_code != 200:
            raise Exception(f"API Error: {response.status_code}")
        
        data = response.json()
        
        for deal in data.get('results', []):
            if max_deals and deals_fetched >= max_deals:
                return
            
            yield deal
            deals_fetched += 1
        
        # Check if there's a next page
        paging = data.get('paging', {})
        if 'next' not in paging:
            print(f"Finished! Fetched {batch_count} batches, {deals_fetched} total deals")
            break
        
        after = paging['next']['after']

# Usage
for deal in fetch_all_deals(max_deals=1000):
    print(f"Deal: {deal['properties']['dealname']} - ${deal['properties']['amount']}")
```

### Pagination Response Structure

```json
{
  "results": [...],
  "paging": {
    "next": {
      "after": "DAFRQU9TUklQVElPTkwvMzA=",
      "link": "https://api.hubapi.com/crm/v3/objects/deals?after=DAFRQU9TUklQVElPTkwvMzA=&limit=100"
    }
  }
}
```

| Field | Description |
|-------|-------------|
| `paging.next.after` | Cursor to use for next page request |
| `paging.next.link` | Full URL for next page (optional) |

**Note**: When there are no more results, `paging.next` will be missing from the response.

---

## 🎯 Deal Stages

HubSpot deals can be in various stages throughout their lifecycle:

### Default Deal Pipeline Stages

| Stage | Value | Description |
|-------|-------|-------------|
| **Negotiation** | `negotiation` | Deal is being actively negotiated |
| **Qualified to Buy** | `qualifiedtobuy` | Lead has been qualified as a buyer |
| **Presentation Scheduled** | `presentationscheduled` | Demo/presentation is scheduled |
| **Decision Pending** | `decisionpendingbyleads` | Customer reviewing proposal |
| **Closed Won** | `closedwon` | Deal successfully closed |
| **Closed Lost** | `closedlost` | Deal was lost |

### Accessing Deal Stage

```python
def analyze_deals_by_stage(deals):
    """Group deals by current stage"""
    
    from collections import defaultdict
    
    deals_by_stage = defaultdict(list)
    
    for deal in deals:
        stage = deal['properties'].get('dealstage', 'unknown')
        deals_by_stage[stage].append(deal)
    
    # Print summary
    for stage, stage_deals in sorted(deals_by_stage.items()):
        total_amount = sum(
            float(d['properties'].get('amount', 0) or 0) 
            for d in stage_deals
        )
        print(f"{stage}: {len(stage_deals)} deals, ${total_amount:,.2f}")
    
    return deals_by_stage

# Usage
stages = analyze_deals_by_stage(all_deals)
```

---

## 🔍 Filtering & Searching

### GET Request Limitations

The GET `/crm/v3/objects/deals` endpoint has limited filtering. For complex queries, use POST request instead.

### Simple Filtering (Limited via GET)

```bash
# Note: Direct filtering on GET is limited
# Use POST for complex filtering needs
curl -X GET \
  "https://api.hubapi.com/crm/v3/objects/deals?limit=100" \
  -H "Authorization: Bearer YOUR_TOKEN"
```

### Complex Filtering (Use POST)

```python
import requests
import os

def search_deals_by_stage(dealstage):
    """
    Search for deals by stage using POST request
    """
    
    token = os.environ.get('HUBSPOT_PRIVATE_APP_TOKEN')
    headers = {
        'Authorization': f'Bearer {token}',
        'Content-Type': 'application/json'
    }
    
    payload = {
        "filterGroups": [
            {
                "filters": [
                    {
                        "propertyName": "dealstage",
                        "operator": "EQ",
                        "value": dealstage
                    }
                ]
            }
        ],
        "properties": [
            "dealname",
            "dealstage",
            "amount",
            "closedate"
        ],
        "limit": 100
    }
    
    response = requests.post(
        'https://api.hubapi.com/crm/v3/objects/deals/search',
        headers=headers,
        json=payload,
        timeout=30
    )
    
    if response.status_code != 200:
        raise Exception(f"API Error: {response.status_code}")
    
    return response.json()

# Search for all closed won deals
won_deals = search_deals_by_stage('closedwon')
print(f"Won deals: {len(won_deals['results'])}")
```

---

## 📊 Working with Deal Data

### Extracting Common Metrics

```python
def calculate_deal_metrics(deals):
    """Calculate key metrics from deals"""
    
    metrics = {
        'total_deals': len(deals),
        'total_revenue': 0,
        'average_deal_size': 0,
        'deals_by_stage': {},
        'revenue_by_stage': {},
        'deals_closed_this_month': 0
    }
    
    from datetime import datetime, timedelta
    
    current_month_start = datetime.now().replace(day=1)
    
    for deal in deals:
        props = deal['properties']
        
        # Calculate revenue metrics
        amount = float(props.get('amount', 0) or 0)
        metrics['total_revenue'] += amount
        
        # Count by stage
        stage = props.get('dealstage', 'unknown')
        if stage not in metrics['deals_by_stage']:
            metrics['deals_by_stage'][stage] = 0
            metrics['revenue_by_stage'][stage] = 0
        
        metrics['deals_by_stage'][stage] += 1
        metrics['revenue_by_stage'][stage] += amount
        
        # Count recently closed deals
        closedate_str = props.get('closedate')
        if closedate_str:
            closedate = datetime.fromisoformat(closedate_str.replace('Z', '+00:00'))
            if closedate >= current_month_start:
                metrics['deals_closed_this_month'] += 1
    
    if metrics['total_deals'] > 0:
        metrics['average_deal_size'] = metrics['total_revenue'] / metrics['total_deals']
    
    return metrics

# Usage
metrics = calculate_deal_metrics(all_deals)
print(f"Total Revenue: ${metrics['total_revenue']:,.2f}")
print(f"Average Deal Size: ${metrics['average_deal_size']:,.2f}")
print(f"Total Deals: {metrics['total_deals']}")
```

### Filtering Deals by Amount

```python
def filter_deals_by_amount(deals, min_amount=0, max_amount=None):
    """Filter deals by amount range"""
    
    filtered = []
    
    for deal in deals:
        amount = float(deal['properties'].get('amount', 0) or 0)
        
        if amount < min_amount:
            continue
        
        if max_amount and amount > max_amount:
            continue
        
        filtered.append(deal)
    
    return filtered

# Get high-value deals (> $100,000)
high_value_deals = filter_deals_by_amount(all_deals, min_amount=100000)
print(f"High-value deals: {len(high_value_deals)}")

# Get deals between $50k and $200k
mid_range_deals = filter_deals_by_amount(all_deals, min_amount=50000, max_amount=200000)
print(f"Mid-range deals: {len(mid_range_deals)}")
```

### Sorting Deals

```python
def sort_deals(deals, property_name, reverse=False):
    """Sort deals by a property"""
    
    def get_sort_key(deal):
        value = deal['properties'].get(property_name)
        
        # Handle numeric fields
        if property_name in ['amount', 'hs_forecast_probability']:
            return float(value or 0)
        
        # Handle date fields
        if 'date' in property_name:
            return value or ''
        
        # Default string comparison
        return value or ''
    
    return sorted(deals, key=get_sort_key, reverse=reverse)

# Sort by amount (highest first)
deals_by_value = sort_deals(all_deals, 'amount', reverse=True)

# Sort by close date (nearest first)
deals_by_close = sort_deals(all_deals, 'closedate', reverse=False)

# Display top 10 deals by value
print("Top 10 Deals by Value:")
for i, deal in enumerate(deals_by_value[:10], 1):
    props = deal['properties']
    print(f"{i}. {props['dealname']} - ${props['amount']:,} ({props['dealstage']})")
```

---

## ⚠️ Error Handling

### Common API Errors

```python
import requests

def handle_deals_api_error(response):
    """Handle various API errors"""
    
    if response.status_code == 200:
        return response.json()
    
    elif response.status_code == 400:
        error = response.json()
        print(f"Bad Request: {error.get('message')}")
        raise ValueError(f"Invalid parameters: {error}")
    
    elif response.status_code == 401:
        print("Unauthorized: Check your access token")
        raise ValueError("Invalid or expired token")
    
    elif response.status_code == 403:
        print("Forbidden: Token lacks required scopes")
        raise ValueError("Token missing crm.objects.deals.read scope")
    
    elif response.status_code == 429:
        print("Rate limited: Too many requests")
        retry_after = response.headers.get('Retry-After', 10)
        raise Exception(f"Rate limited. Retry after {retry_after}s")
    
    elif response.status_code == 500:
        print("Server error: HubSpot API is experiencing issues")
        raise Exception("HubSpot API server error")
    
    else:
        print(f"Unknown error: {response.status_code}")
        raise Exception(f"API Error {response.status_code}: {response.text}")

# Usage
try:
    response = requests.get(
        'https://api.hubapi.com/crm/v3/objects/deals',
        headers={'Authorization': f'Bearer {token}'},
        params={'limit': 100}
    )
    data = handle_deals_api_error(response)
except Exception as e:
    print(f"Error fetching deals: {e}")
```

### Retry Logic for Rate Limiting

```python
import time
import requests
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry

def get_session_with_retries(retries=3, backoff_factor=0.5):
    """Create a requests session with automatic retry logic"""
    
    session = requests.Session()
    
    retry_strategy = Retry(
        total=retries,
        status_forcelist=[429, 500, 502, 503, 504],
        allowed_methods=["GET", "POST"],
        backoff_factor=backoff_factor
    )
    
    adapter = HTTPAdapter(max_retries=retry_strategy)
    session.mount("http://", adapter)
    session.mount("https://", adapter)
    
    return session

# Usage
session = get_session_with_retries()
response = session.get(
    'https://api.hubapi.com/crm/v3/objects/deals?limit=100',
    headers={'Authorization': f'Bearer {token}'}
)
```

---

## 🧪 Testing Examples

### Test 1: Verify Endpoint Access

```bash
# Test if you can access the deals endpoint
curl -i -X GET \
  "https://api.hubapi.com/crm/v3/objects/deals?limit=1" \
  -H "Authorization: Bearer YOUR_TOKEN" \
  -H "Content-Type: application/json"
```

**Expected Success Response:**
- Status: 200 OK
- Body: JSON with deals data

### Test 2: Fetch Specific Properties

```bash
curl -X GET \
  "https://api.hubapi.com/crm/v3/objects/deals?limit=5&properties=dealname,dealstage,amount,closedate" \
  -H "Authorization: Bearer YOUR_TOKEN"
```

### Test 3: Full Pagination Test

```python
def test_pagination():
    """Test pagination through all deals"""
    
    import requests
    import os
    
    token = os.environ.get('HUBSPOT_PRIVATE_APP_TOKEN')
    headers = {
        'Authorization': f'Bearer {token}',
        'Content-Type': 'application/json'
    }
    
    total_deals = 0
    after = None
    page_count = 0
    
    while True:
        page_count += 1
        params = {'limit': 100}
        if after:
            params['after'] = after
        
        response = requests.get(
            'https://api.hubapi.com/crm/v3/objects/deals',
            headers=headers,
            params=params
        )
        
        if response.status_code != 200:
            print(f"Error: {response.status_code}")
            break
        
        data = response.json()
        deals = data.get('results', [])
        total_deals += len(deals)
        
        print(f"Page {page_count}: {len(deals)} deals (total: {total_deals})")
        
        if 'next' not in data.get('paging', {}):
            break
        
        after = data['paging']['next']['after']
    
    print(f"✓ Pagination test passed: {page_count} pages, {total_deals} deals")

# Run test
test_pagination()
```

---

## 📈 Performance Tips

### Optimize Request Size

```python
# Good: Request only needed properties
properties = ['dealname', 'dealstage', 'amount', 'closedate']
params = {
    'limit': 100,
    'properties': properties
}

# Avoid: Requesting unnecessary properties
# This increases response size and processing time
```

### Batch Processing

```python
def process_deals_in_batches(batch_size=100):
    """Process deals efficiently in batches"""
    
    import requests
    import os
    
    token = os.environ.get('HUBSPOT_PRIVATE_APP_TOKEN')
    headers = {
        'Authorization': f'Bearer {token}',
        'Content-Type': 'application/json'
    }
    
    batch = []
    after = None
    
    while True:
        params = {
            'limit': batch_size,
            'properties': ['dealname', 'dealstage', 'amount']
        }
        if after:
            params['after'] = after
        
        response = requests.get(
            'https://api.hubapi.com/crm/v3/objects/deals',
            headers=headers,
            params=params
        )
        
        if response.status_code != 200:
            break
        
        data = response.json()
        
        for deal in data.get('results', []):
            batch.append(deal)
            
            if len(batch) >= batch_size:
                # Process batch
                process_batch(batch)
                batch = []
        
        if 'next' not in data.get('paging', {}):
            break
        
        after = data['paging']['next']['after']
    
    # Process remaining deals
    if batch:
        process_batch(batch)

def process_batch(deals):
    """Process a batch of deals"""
    print(f"Processing batch of {len(deals)} deals...")
    # Add your processing logic here
```

### Implement Caching

```python
import json
from datetime import datetime, timedelta
import os

class DealCache:
    def __init__(self, cache_file='deals_cache.json', ttl_hours=4):
        self.cache_file = cache_file
        self.ttl = timedelta(hours=ttl_hours)
    
    def is_cache_valid(self):
        """Check if cached data is still valid"""
        if not os.path.exists(self.cache_file):
            return False
        
        mod_time = os.path.getmtime(self.cache_file)
        mod_datetime = datetime.fromtimestamp(mod_time)
        
        return datetime.now() - mod_datetime < self.ttl
    
    def load(self):
        """Load deals from cache"""
        if self.is_cache_valid():
            with open(self.cache_file, 'r') as f:
                return json.load(f)
        return None
    
    def save(self, deals):
        """Save deals to cache"""
        with open(self.cache_file, 'w') as f:
            json.dump(deals, f)
    
    def get_deals(self, fetch_function):
        """Get deals from cache or fetch fresh data"""
        cached_deals = self.load()
        if cached_deals:
            print("Using cached deals")
            return cached_deals
        
        print("Fetching fresh deals from API...")
        deals = fetch_function()
        self.save(deals)
        return deals

# Usage
cache = DealCache(ttl_hours=4)
deals = cache.get_deals(fetch_all_deals)
```

---

## 🔗 Related Resources

- **HubSpot CRM API v3 Documentation**: https://developers.hubspot.com/docs/api/crm/deals
- **Deal Properties Reference**: https://developers.hubspot.com/docs/api/crm/properties
- **Search Endpoint (POST)**: https://developers.hubspot.com/docs/api/crm/search
- **Associations Endpoint**: https://developers.hubspot.com/docs/api/crm/associations
- **Rate Limiting Guide**: https://developers.hubspot.com/docs/api/usage/rate-limits

### Internal Docs

- `RESPONSE-STRUCTURE.md` — Response schema and sample JSON (`./RESPONSE-STRUCTURE.md`)
- `QUERY-PARAMETERS.md` — Parameter reference (limit, after, properties, archived) (`./QUERY-PARAMETERS.md`)
- `RATE-LIMITS-ERRORS.md` — Rate limits, headers, retry/backoff strategy, and error handling (`./RATE-LIMITS-ERRORS.md`)
- `DEAL-PROPERTIES.md` — How to fetch and export the canonical deal properties; curated common properties (`./DEAL-PROPERTIES.md`)
- `AUTHENTICATION.md` — Private app token setup and usage (`./AUTHENTICATION.md`)

---

## 📋 Endpoint Checklist

- [ ] Verified authentication token is valid
- [ ] Confirmed `crm.objects.deals.read` scope is enabled
- [ ] Tested basic GET request to `/crm/v3/objects/deals`
- [ ] Retrieved deals with default properties
- [ ] Retrieved deals with custom property selection
- [ ] Implemented pagination for all deals
- [ ] Filtered deals by stage
- [ ] Sorted deals by amount/date
- [ ] Implemented error handling (401, 403, 429)
- [ ] Set up retry logic for rate limiting
- [ ] Calculated deal metrics
- [ ] Tested in development environment
- [ ] Set up monitoring/logging
- [ ] Documented API usage in code
