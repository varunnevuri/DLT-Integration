# 🔐 HubSpot Private App Access Tokens - Authentication Guide

This document provides comprehensive guidance on setting up and using HubSpot Private App Access Tokens for the hotspot_deals ETL service.

---

## 📋 Overview

Private App Access Tokens are the recommended authentication method for server-to-server integrations with HubSpot's CRM API. They provide secure, scoped access to HubSpot data without requiring user credentials.

### Key Benefits
- ✅ No user credential exposure
- ✅ Granular permission control via scopes
- ✅ Easy to rotate and revoke
- ✅ Built-in rate limiting per token
- ✅ Audit trail for all API requests
- ✅ No OAuth complexity for server applications

---

## 🔧 Step 1: Create a Private App in HubSpot

### Prerequisites
- HubSpot account (any tier: Free, Starter, Professional, or Enterprise)
- Admin or Super Admin access to your HubSpot portal

### Creating the Private App

1. **Log in to HubSpot** at https://app.hubspot.com

2. **Navigate to Settings**
   - Click the gear icon (⚙️) in the top right corner
   - Select "Settings" from the dropdown menu

3. **Go to Apps and Integrations**
   - In the left sidebar, look for "Apps and Integrations"
   - Click on "Private apps"

4. **Create a New Private App**
   - Click the "Create app" button (top right)
   - Enter an app name: `hotspot-deals-etl` or similar
   - Optionally add a description: `ETL service for extracting HubSpot deals data`

5. **Click the "Create app" button**

---

## 🔑 Step 2: Set Scopes (Permissions)

Scopes control what data your private app can access. The hotspot_deals ETL service requires specific scopes.

### Required Scopes (Minimum Permissions)

For basic deal extraction, your app needs:

```
crm.objects.deals.read
```

This scope allows reading deal objects from your HubSpot CRM.

### Optional Scopes (Advanced Features)

To access associated data with deals, add these scopes:

```
crm.objects.contacts.read      # For associated contacts
crm.objects.companies.read     # For associated companies
crm.objects.line_items.read    # For associated line items
```

### Setting Scopes in HubSpot

1. **Navigate to the Scopes tab** in your private app creation page

2. **Enable Required Scopes**
   - Search for "deals" in the search box
   - Check the box for **crm.objects.deals.read**

3. **Enable Optional Scopes** (if needed)
   - Search for "contacts" and check **crm.objects.contacts.read**
   - Search for "companies" and check **crm.objects.companies.read**
   - Search for "line_items" and check **crm.objects.line_items.read**

4. **Click "Create app"** to proceed

---

## 🎫 Step 3: Generate and Copy Access Token

### Accessing Your Token

1. **After app creation**, you'll see the "Auth" tab
2. **Find your Access Token** section
3. **Copy the token** - it will look something like:
   ```
   pat-na1-xxxxxxxx-xxxx-xxxx-xxxx-xxxxxxxxxxxx
   ```

### ⚠️ Important Security Notes

- **Keep your token secret** - treat it like a password
- **Never commit to version control** - use environment variables instead
- **Don't share publicly** - it has full access to your configured scopes
- **Rotate regularly** - generate new tokens and revoke old ones every 90 days
- **Use separate tokens** for different environments (dev, staging, prod)

---

## 🛡️ Security Best Practices

### 1. Environment Variables

**Store your token in environment variables, not in code:**

```bash
# On Windows (PowerShell)
$env:HUBSPOT_PRIVATE_APP_TOKEN = "pat-na1-xxxxxxxx-xxxx-xxxx-xxxx-xxxxxxxxxxxx"

# On Linux/macOS
export HUBSPOT_PRIVATE_APP_TOKEN="pat-na1-xxxxxxxx-xxxx-xxxx-xxxx-xxxxxxxxxxxx"
```

### 2. .env File (Development Only)

**Create a `.env` file in your project root:**

```env
# .env (DO NOT commit this file)
HUBSPOT_PRIVATE_APP_TOKEN=pat-na1-xxxxxxxx-xxxx-xxxx-xxxx-xxxxxxxxxxxx
HUBSPOT_DEALS_ETL_TOKEN=pat-na1-xxxxxxxx-xxxx-xxxx-xxxx-xxxxxxxxxxxx
```

**Add `.env` to `.gitignore`:**

```gitignore
.env
.env.local
.env.*.local
*.pem
secrets/
```

### 3. Docker/Container Environment

**Pass token via environment variables:**

```dockerfile
# Dockerfile
FROM python:3.11

# DO NOT embed token in image
ENV HUBSPOT_PRIVATE_APP_TOKEN=""

WORKDIR /app
COPY . .

RUN pip install -r requirements.txt

CMD ["python", "app.py"]
```

**Run container with token:**

```bash
docker run -e HUBSPOT_PRIVATE_APP_TOKEN="your_token_here" hotspot-deals-etl
```

### 4. Kubernetes Secrets (Production)

**Create a secret:**

```bash
kubectl create secret generic hubspot-token \
  --from-literal=private-app-token=pat-na1-xxxxxxxx-xxxx-xxxx-xxxx-xxxxxxxxxxxx
```

**Reference in deployment:**

```yaml
apiVersion: v1
kind: Pod
metadata:
  name: hotspot-deals-etl
spec:
  containers:
  - name: etl-service
    env:
    - name: HUBSPOT_PRIVATE_APP_TOKEN
      valueFrom:
        secretKeyRef:
          name: hubspot-token
          key: private-app-token
```

### 5. Vault or Secrets Manager

**Use cloud-native secrets management:**

```python
# Using AWS Secrets Manager
import boto3
import json

def get_hubspot_token():
    client = boto3.client('secretsmanager')
    response = client.get_secret_value(SecretId='hubspot/private-app-token')
    secret = json.loads(response['SecretString'])
    return secret['token']

hubspot_token = get_hubspot_token()
```

---

## 💻 Using the Token in Code

### Python Example

```python
import os
import requests

# Load token from environment variable
HUBSPOT_TOKEN = os.environ.get('HUBSPOT_PRIVATE_APP_TOKEN')

if not HUBSPOT_TOKEN:
    raise ValueError("HUBSPOT_PRIVATE_APP_TOKEN environment variable not set")

def fetch_deals():
    """Fetch all deals from HubSpot using private app token"""
    
    headers = {
        'Authorization': f'Bearer {HUBSPOT_TOKEN}',
        'Content-Type': 'application/json'
    }
    
    url = 'https://api.hubapi.com/crm/v3/objects/deals'
    
    params = {
        'limit': 100,
        'properties': [
            'dealname',
            'dealstage',
            'closedate',
            'amount',
            'createdate',
            'hs_lastmodifieddate'
        ]
    }
    
    response = requests.get(url, headers=headers, params=params)
    
    if response.status_code == 401:
        raise Exception("Unauthorized: Check your private app token")
    elif response.status_code == 403:
        raise Exception("Forbidden: Your token doesn't have required scopes")
    elif response.status_code != 200:
        raise Exception(f"API Error: {response.status_code} - {response.text}")
    
    return response.json()

# Usage
try:
    deals = fetch_deals()
    print(f"Fetched {len(deals['results'])} deals")
except Exception as e:
    print(f"Error: {e}")
```

### Node.js/JavaScript Example

```javascript
const axios = require('axios');

// Load token from environment variable
const HUBSPOT_TOKEN = process.env.HUBSPOT_PRIVATE_APP_TOKEN;

if (!HUBSPOT_TOKEN) {
    throw new Error('HUBSPOT_PRIVATE_APP_TOKEN environment variable not set');
}

async function fetchDeals() {
    const config = {
        method: 'get',
        url: 'https://api.hubapi.com/crm/v3/objects/deals',
        headers: {
            'Authorization': `Bearer ${HUBSPOT_TOKEN}`,
            'Content-Type': 'application/json'
        },
        params: {
            limit: 100,
            properties: [
                'dealname',
                'dealstage',
                'closedate',
                'amount',
                'createdate',
                'hs_lastmodifieddate'
            ]
        }
    };

    try {
        const response = await axios(config);
        return response.data;
    } catch (error) {
        if (error.response?.status === 401) {
            throw new Error('Unauthorized: Check your private app token');
        } else if (error.response?.status === 403) {
            throw new Error("Forbidden: Your token doesn't have required scopes");
        } else {
            throw new Error(`API Error: ${error.response?.status} - ${error.message}`);
        }
    }
}

// Usage
fetchDeals()
    .then(deals => console.log(`Fetched ${deals.results.length} deals`))
    .catch(error => console.error(`Error: ${error.message}`));
```

### cURL Example

```bash
# Store token in variable
TOKEN="pat-na1-xxxxxxxx-xxxx-xxxx-xxxx-xxxxxxxxxxxx"

# Make request with token
curl -X GET \
  "https://api.hubapi.com/crm/v3/objects/deals?limit=10" \
  -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json"

# Test if token is valid
curl -X GET \
  "https://api.hubapi.com/crm/v3/objects/deals?limit=1" \
  -H "Authorization: Bearer $TOKEN"
```

---

## 🧪 Testing Your Authentication

### Test 1: Verify Token is Valid

```bash
curl -X GET \
  "https://api.hubapi.com/crm/v3/objects/deals?limit=1" \
  -H "Authorization: Bearer YOUR_TOKEN_HERE" \
  -H "Content-Type: application/json"
```

**Expected Response (Success):**
```json
{
  "results": [
    {
      "id": "3759394992",
      "properties": {
        "dealname": "Sample Deal",
        "dealstage": "closedwon"
      },
      "createdAt": "2024-01-01T12:30:00.000Z",
      "updatedAt": "2024-01-15T14:22:00.000Z",
      "archived": false
    }
  ],
  "paging": {}
}
```

**Error Response (Invalid Token):**
```json
{
  "status": "error",
  "message": "Invalid authentication credentials",
  "correlationId": "xxx-xxx-xxx-xxx"
}
```

### Test 2: Check Token Scopes

```python
import os
import requests

token = os.environ.get('HUBSPOT_PRIVATE_APP_TOKEN')

headers = {
    'Authorization': f'Bearer {token}',
    'Content-Type': 'application/json'
}

# Try accessing different object types to verify scopes
test_endpoints = {
    'deals': 'https://api.hubapi.com/crm/v3/objects/deals?limit=1',
    'contacts': 'https://api.hubapi.com/crm/v3/objects/contacts?limit=1',
    'companies': 'https://api.hubapi.com/crm/v3/objects/companies?limit=1'
}

for obj_type, url in test_endpoints.items():
    response = requests.get(url, headers=headers)
    if response.status_code == 200:
        print(f"✓ {obj_type}: ALLOWED (scope configured)")
    elif response.status_code == 403:
        print(f"✗ {obj_type}: FORBIDDEN (scope not configured)")
    elif response.status_code == 401:
        print(f"✗ {obj_type}: UNAUTHORIZED (invalid token)")
```

### Test 3: Rate Limit Verification

```bash
# Check rate limit headers
curl -i -X GET \
  "https://api.hubapi.com/crm/v3/objects/deals?limit=1" \
  -H "Authorization: Bearer YOUR_TOKEN_HERE" \
  -H "Content-Type: application/json" | grep -i "x-ratelimit"
```

**Expected Headers:**
```
X-RateLimit-Interval-Milliseconds: 10000
X-RateLimit-Limit: 100
X-RateLimit-Remaining: 99
X-RateLimit-Reset: 1234567890
```

---

## 🚨 Troubleshooting

### 401 Unauthorized

**Cause**: Invalid or expired token

**Solutions**:
1. Verify token is correctly set in environment variable
2. Copy the full token including the `pat-na1-` prefix
3. Check token hasn't been revoked in HubSpot admin
4. Generate a new token if old one was compromised

```bash
# Verify token is in environment
echo $HUBSPOT_PRIVATE_APP_TOKEN  # Linux/macOS
echo $env:HUBSPOT_PRIVATE_APP_TOKEN  # PowerShell
```

### 403 Forbidden

**Cause**: Token lacks required scopes

**Solutions**:
1. Go to HubSpot Settings > Apps and Integrations > Private apps
2. Find your app and click on it
3. Check the "Scopes" tab
4. Verify `crm.objects.deals.read` is enabled
5. Regenerate token after adding scopes

```python
# Check which scopes you're trying to use
print("Required scope: crm.objects.deals.read")
print("Optional scopes: crm.objects.contacts.read, crm.objects.companies.read")
```

### 429 Too Many Requests

**Cause**: Rate limit exceeded

**Solutions**:
1. Implement exponential backoff retry logic
2. Reduce request frequency
3. Use batch limits (max 100 per request)
4. Add delays between API calls

```python
import time
import requests
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry

def requests_retry_session(
    retries=3,
    backoff_factor=0.3,
    status_forcelist=(429, 500, 502, 504),
):
    session = requests.Session()
    retry = Retry(
        total=retries,
        read=retries,
        connect=retries,
        backoff_factor=backoff_factor,
        status_forcelist=status_forcelist,
    )
    adapter = HTTPAdapter(max_retries=retry)
    session.mount('http://', adapter)
    session.mount('https://', adapter)
    return session

# Usage with automatic retry
response = requests_retry_session().get(
    'https://api.hubapi.com/crm/v3/objects/deals?limit=100',
    headers={'Authorization': f'Bearer {token}'}
)
```

### Connection Errors

**Cause**: Network connectivity issues or incorrect endpoint

**Solutions**:
1. Verify you're using the correct base URL: `https://api.hubapi.com`
2. Check internet connectivity
3. Verify firewall rules allow outbound HTTPS connections
4. Add timeout handling in your code

```python
import requests

try:
    response = requests.get(
        'https://api.hubapi.com/crm/v3/objects/deals',
        headers={'Authorization': f'Bearer {token}'},
        timeout=30  # 30 second timeout
    )
except requests.exceptions.Timeout:
    print("Request timed out - HubSpot API is slow")
except requests.exceptions.ConnectionError:
    print("Connection error - check your internet")
```

---

## 🔄 Token Rotation & Lifecycle

### Why Rotate Tokens?

- 🔒 **Security**: Limits impact of token compromise
- 🛡️ **Compliance**: Many security standards require regular rotation
- 🔑 **Access Control**: Can revoke compromised tokens immediately
- 📋 **Audit**: Track token usage and lifecycle

### Rotation Process

#### Step 1: Generate New Token

1. Go to HubSpot Settings > Apps and Integrations > Private apps
2. Find your `hotspot-deals-etl` app
3. Click on it to open details
4. In the "Auth" tab, click "Generate new token" button
5. Copy the new token

#### Step 2: Update in Your Systems

```bash
# Update environment variable
export HUBSPOT_PRIVATE_APP_TOKEN="pat-na1-NEW-TOKEN-HERE"

# For Docker
docker run -e HUBSPOT_PRIVATE_APP_TOKEN="pat-na1-NEW-TOKEN-HERE" hotspot-deals-etl

# For Kubernetes
kubectl set env deployment/hotspot-deals-etl \
  HUBSPOT_PRIVATE_APP_TOKEN="pat-na1-NEW-TOKEN-HERE"
```

#### Step 3: Verify New Token Works

```bash
curl -X GET \
  "https://api.hubapi.com/crm/v3/objects/deals?limit=1" \
  -H "Authorization: Bearer pat-na1-NEW-TOKEN-HERE" \
  -H "Content-Type: application/json"
```

#### Step 4: Revoke Old Token

1. Go back to HubSpot Settings > Apps and Integrations > Private apps
2. Find your app
3. In the "Auth" tab, click "Revoke" next to the old token
4. Confirm revocation

### Automated Rotation (Recommended for Production)

```python
import os
import json
from datetime import datetime, timedelta
from pathlib import Path

class TokenRotationManager:
    def __init__(self, token_file='~/.hubspot/token.json'):
        self.token_file = Path(token_file).expanduser()
        self.rotation_interval = timedelta(days=90)
    
    def load_token(self):
        """Load token from file with rotation check"""
        if self.token_file.exists():
            with open(self.token_file, 'r') as f:
                data = json.load(f)
                last_rotated = datetime.fromisoformat(data['last_rotated'])
                
                if datetime.now() - last_rotated > self.rotation_interval:
                    print("⚠️ Token rotation required!")
                    print(f"Last rotated: {last_rotated}")
                    print("Please generate a new token in HubSpot admin")
                
                return data['token']
        else:
            raise FileNotFoundError(f"Token file not found: {self.token_file}")
    
    def save_token(self, token):
        """Save token with timestamp"""
        self.token_file.parent.mkdir(parents=True, exist_ok=True)
        data = {
            'token': token,
            'last_rotated': datetime.now().isoformat()
        }
        with open(self.token_file, 'w') as f:
            json.dump(data, f)
    
    def get_token(self):
        """Get current valid token"""
        # Check environment variable first
        if env_token := os.environ.get('HUBSPOT_PRIVATE_APP_TOKEN'):
            return env_token
        
        # Fall back to file
        return self.load_token()

# Usage
manager = TokenRotationManager()
token = manager.get_token()
```

---

## 📊 Monitoring & Audit

### Enable API Audit Logs

In HubSpot:
1. Go to Settings > Account Defaults > Audit Logs
2. Enable API audit logging
3. Review logs regularly to monitor token usage

### Track Token Usage

```python
import requests
from datetime import datetime, timedelta

def audit_api_usage(token, days=7):
    """Get API usage statistics"""
    headers = {
        'Authorization': f'Bearer {token}',
        'Content-Type': 'application/json'
    }
    
    # Get rate limit info from response headers
    response = requests.get(
        'https://api.hubapi.com/crm/v3/objects/deals?limit=1',
        headers=headers
    )
    
    rate_limit_info = {
        'limit': response.headers.get('X-RateLimit-Limit'),
        'remaining': response.headers.get('X-RateLimit-Remaining'),
        'reset': response.headers.get('X-RateLimit-Reset'),
        'interval_ms': response.headers.get('X-RateLimit-Interval-Milliseconds')
    }
    
    return rate_limit_info

# Usage
usage = audit_api_usage(token)
print(f"API Limit: {usage['limit']}")
print(f"Remaining: {usage['remaining']}")
```

---

## ✅ Checklist for Setup

- [ ] Created private app in HubSpot admin
- [ ] Added `crm.objects.deals.read` scope
- [ ] Generated and copied access token
- [ ] Stored token in environment variable (not in code)
- [ ] Added `.env` to `.gitignore`
- [ ] Tested token with curl or API client
- [ ] Verified required scopes with test script
- [ ] Set up token rotation process (90-day reminder)
- [ ] Configured error handling for 401/403/429
- [ ] Documented token location and access procedures
- [ ] Set up monitoring/audit logging
- [ ] Trained team on token security practices

---

## 📞 Additional Resources

- **HubSpot Private Apps Documentation**: https://developers.hubspot.com/docs/api/private-apps
- **HubSpot API Authentication Guide**: https://developers.hubspot.com/docs/api/authentication
- **HubSpot Rate Limiting**: https://developers.hubspot.com/docs/api/usage/rate-limits
- **HubSpot CRM API v3 Docs**: https://developers.hubspot.com/docs/api/crm/deals
- **OAuth vs Private Apps**: https://developers.hubspot.com/docs/api/private-apps/scopes

### Internal Docs

- `RATE-LIMITS-ERRORS.md` — Best practices for rate limiting and error handling when calling HubSpot (`./RATE-LIMITS-ERRORS.md`)
- `DEAL-PROPERTIES.md` — How to fetch the canonical list of deal properties and export them (`./DEAL-PROPERTIES.md`)
- `RESPONSE-STRUCTURE.md` — Sample response structure and parsing notes for `/crm/v3/objects/deals` (`./RESPONSE-STRUCTURE.md`)
- `DEALS-ENDPOINT.md` — Full deals endpoint guide and examples (`./DEALS-ENDPOINT.md`)

---

## 🔐 Security Summary

| Aspect | Recommendation |
|--------|-----------------|
| **Token Storage** | Environment variables or secrets manager |
| **Version Control** | NEVER commit tokens to git |
| **Sharing** | Only share via secure channels (encrypted email, vault) |
| **Rotation** | Every 90 days or immediately if compromised |
| **Monitoring** | Enable HubSpot audit logs and monitor usage |
| **Access** | Limit who can generate/revoke tokens to admins only |
| **Scopes** | Use least privilege - only enable required scopes |
| **Multiple Tokens** | Use separate tokens for dev/staging/prod environments |
