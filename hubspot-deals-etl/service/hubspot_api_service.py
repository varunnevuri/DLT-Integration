import os
import time
import logging
from typing import List, Optional, Dict, Any

import requests

logger = logging.getLogger(__name__)


class HubspotAPIError(Exception):
    """Generic HubSpot API error."""
    def __init__(self, message: str, status_code: Optional[int] = None, details: Optional[Any] = None):
        super().__init__(message)
        self.status_code = status_code
        self.details = details


class HubSpotAPIService:
    """
    Minimal HubSpot API service for fetching deals with token authentication,
    pagination and basic error handling / retry logic.
    """

    def __init__(
        self,
        access_token: Optional[str] = None,
        base_url: Optional[str] = None,
        timeout: Optional[int] = None,
        max_retries: Optional[int] = None,
        retry_backoff_seconds: Optional[int] = None,
    ):
        self.access_token = access_token or os.getenv("HUBSPOT_ACCESS_TOKEN") or os.getenv("HUBSPOT_PRIVATE_APP_TOKEN")
        self.base_url = base_url or os.getenv("HUBSPOT_API_BASE_URL", "https://api.hubapi.com")
        self.timeout = timeout or int(os.getenv("HUBSPOT_API_TIMEOUT", "30"))
        self.max_retries = max_retries or int(os.getenv("HUBSPOT_MAX_RETRIES", "5"))
        self.retry_backoff_seconds = retry_backoff_seconds or int(os.getenv("HUBSPOT_RETRY_BACKOFF_SECONDS", "2"))
        self.session = requests.Session()

        logger.debug("Initializing HubSpotAPIService: base_url=%s timeout=%s max_retries=%s", self.base_url, self.timeout, self.max_retries)

        if not self.access_token:
            logger.error("No HubSpot access token found during initialization")
            raise HubspotAPIError("Missing HubSpot access token. Set HUBSPOT_ACCESS_TOKEN or HUBSPOT_PRIVATE_APP_TOKEN in environment.", status_code=401)

        logger.info("HubSpotAPIService initialized successfully")

    def _auth_headers(self) -> Dict[str, str]:
        headers = {"Authorization": f"Bearer {self.access_token}", "Accept": "application/json"}
        logger.debug("Authorization headers prepared")
        return headers

    def _request(self, method: str, path: str, params: Optional[Dict[str, Any]] = None, json: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        url = f"{self.base_url.rstrip('/')}{path}"
        last_exc = None
        logger.debug("Preparing request: %s %s params=%s json=%s", method, url, params, bool(json))

        for attempt in range(1, self.max_retries + 1):
            logger.debug("Attempt %s/%s for %s %s", attempt, self.max_retries, method, url)
            try:
                resp = self.session.request(method, url, headers=self._auth_headers(), params=params, json=json, timeout=self.timeout)
                logger.debug("Received response status=%s for %s %s", resp.status_code, method, url)
            except requests.RequestException as exc:
                last_exc = exc
                sleep_for = self.retry_backoff_seconds * (2 ** (attempt - 1))
                logger.debug("Request exception on attempt %s: %s. Sleeping %s seconds", attempt, exc, sleep_for)
                time.sleep(sleep_for)
                continue

            status = resp.status_code
            # Success
            if 200 <= status < 300:
                try:
                    data = resp.json()
                    logger.debug("Response JSON parsed successfully for %s %s", method, url)
                    return data
                except ValueError:
                    logger.exception("Failed to decode JSON response from HubSpot")
                    raise HubspotAPIError("Invalid JSON in HubSpot response", status_code=status, details=resp.text)

            # Client errors that should not be retried
            if status == 401:
                logger.error("Unauthorized (401) response from HubSpot for %s %s", method, url)
                raise HubspotAPIError("Unauthorized - invalid or missing token", status_code=401, details=resp.text)
            if status == 403:
                logger.error("Forbidden (403) response from HubSpot for %s %s", method, url)
                raise HubspotAPIError("Forbidden - insufficient scopes or access", status_code=403, details=resp.text)
            if status == 404:
                logger.warning("Not found (404) for %s %s", method, url)
                raise HubspotAPIError("Not found", status_code=404, details=resp.text)

            # Rate limiting - honor Retry-After header if present
            if status == 429:
                retry_after = resp.headers.get("Retry-After")
                try:
                    sleep_for = int(retry_after) if retry_after is not None else self.retry_backoff_seconds * (2 ** (attempt - 1))
                except ValueError:
                    sleep_for = self.retry_backoff_seconds * (2 ** (attempt - 1))
                logger.warning("Rate limited by HubSpot (429). Sleeping %s seconds (attempt %s/%s).", sleep_for, attempt, self.max_retries)
                time.sleep(sleep_for)
                continue

            # Server errors - retry with backoff
            if 500 <= status < 600:
                sleep_for = self.retry_backoff_seconds * (2 ** (attempt - 1))
                logger.warning("Server error from HubSpot (%s). Sleeping %s seconds (attempt %s/%s).", status, sleep_for, attempt, self.max_retries)
                time.sleep(sleep_for)
                continue

            # Other client errors - raise immediately with details
            try:
                details = resp.json()
            except ValueError:
                details = resp.text
            logger.error("HubSpot API returned HTTP %s for %s %s: %s", status, method, url, details)
            raise HubspotAPIError(f"HubSpot API returned HTTP {status}", status_code=status, details=details)

        # Exhausted retries
        logger.error("Exhausted retries communicating with HubSpot: last exception=%s", last_exc)
        raise HubspotAPIError("Failed to contact HubSpot API after retries", details=str(last_exc))

    def validate_credentials(self, raise_on_invalid: bool = True) -> bool:
        """
        Validate the configured HubSpot access token by making a lightweight API call.
        Returns True if valid. If raise_on_invalid is True, raises HubspotAPIError on invalid credentials.
        """
        logger.info("Validating HubSpot credentials")
        try:
            # lightweight endpoint to validate token and scopes
            self._request("GET", "/integrations/v1/me")
            logger.info("HubSpot credentials validated successfully")
            return True
        except HubspotAPIError as e:
            logger.error("HubSpot credential validation failed: %s (status=%s)", e, getattr(e, "status_code", None))
            if raise_on_invalid:
                raise
            return False

    def get_deals(self, properties: Optional[List[str]] = None, limit: int = 100, archived: bool = False) -> List[Dict[str, Any]]:
        """
        Fetch all deals from HubSpot using pagination.

        - properties: list of property names to request (defaults to HUBSPOT_DEFAULT_PROPERTIES env var)
        - limit: page size (max 100 according to HubSpot; keep <=100)
        - archived: include archived deals if True
        Returns list of deal objects (as dicts).
        """
        logger.info("Starting get_deals: limit=%s archived=%s", limit, archived)
        if properties is None:
            default_props = os.getenv("HUBSPOT_DEFAULT_PROPERTIES", "")
            properties = [p.strip() for p in default_props.split(",") if p.strip()]
            logger.debug("Using default properties: %s", properties)

        params: Dict[str, Any] = {"limit": limit}
        if properties:
            params["properties"] = ",".join(properties)
        params["archived"] = "true" if archived else "false"

        all_results: List[Dict[str, Any]] = []
        path = "/crm/v3/objects/deals"

        page = 0
        while True:
            page += 1
            logger.debug("Fetching page %s for deals with params=%s", page, params)
            data = self._request("GET", path, params=params)
            results = data.get("results", [])
            logger.info("Fetched %s deals on page %s", len(results), page)
            all_results.extend(results)

            paging = data.get("paging", {})
            next_info = paging.get("next")
            if not next_info or "after" not in next_info:
                logger.debug("No further pages found after page %s", page)
                break

            params["after"] = next_info["after"]

        logger.info("Completed get_deals: total_deals=%s", len(all_results))
        return all_results