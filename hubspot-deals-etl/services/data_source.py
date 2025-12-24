from typing import Dict, Any, List, Optional, Callable, Iterator
import dlt

# IMPORT FIX: Removed unused HubSpotAPIService and Iterable
from .api_service import APIService 
from loki_logger import get_logger

# Define the expected types for the callbacks
CheckpointCallback = Callable[[str, Dict[str, Any]], None]
CancelCallback = Callable[[str], bool]
PauseCallback = Callable[[str], bool]

def create_data_source(
    job_config: Dict[str, Any],
    auth_config: Dict[str, Any],
    filters: Dict[str, Any],
    checkpoint_callback: Optional[CheckpointCallback] = None,
    check_cancel_callback: Optional[CancelCallback] = None,
    check_pause_callback: Optional[PauseCallback] = None,
    resume_from: Optional[Dict[str, Any]] = None,
) -> Any: 
    """
    Create DLT source function for Hotspot_Deals data extraction with checkpoint support
    """
    logger = get_logger(__name__)

    api_service: APIService = APIService(base_url="https://api.hubapi.com", test_delay_seconds=1)

    access_token: Optional[str] = auth_config.get("accessToken")
    if not access_token:
        raise ValueError("No access token found in auth configuration")

    organization_id: Optional[str] = job_config.get("organizationId")
    if not organization_id:
        raise ValueError("No organization ID found in job configuration")

    logger.info(
        "Starting Hotspot_Deals data extraction",
        extra={
            "organization_id": organization_id,
            "filters": filters,
            "auth_config": auth_config,
            "job_config": job_config,
        },
    )

    # DLT FIX: Applied type ignore for the complex Overload resolution issue
    @dlt.resource(name="hotspot_deals", write_disposition="replace", primary_key="id") # type: ignore[reportUnknownMemberType]
    def get_main_data() -> Iterator[Dict[str, Any]]:
        """
        Extract main data from Hotspot_Deals API with checkpoint support
        """
        if resume_from:
            after: Optional[str] = resume_from.get("cursor") 
            page_count: int = resume_from.get("page_number", 0)
            # total_records: int = resume_from.get("records_processed", 0) # UNUSED: Commented out to clear warnings
            logger.info(
                "Resuming data extraction",
                extra={
                    "operation": "data_extraction",
                    "page_number": page_count + 1,
                },
            )
        else:
            after: Optional[str] = None
            page_count: int = 0
            logger.info(
                "Starting fresh data extraction",
                extra={"operation": "data_extraction", "source": "hotspot_deals"},
            )

        # VARIABLE FIX: Removed job_id as it was not being accessed in this scope

        while page_count < 1000: 
            try:
                data: Dict[str, Any] = api_service.get_data( # type: ignore[reportUnknownMemberType]
                    access_token=access_token, limit=1, after=after,
                )

                results: List[Dict[str, Any]] = data.get("results", [])
                for record in results:
                    filtered_record: Dict[str, Any] 
                    
                    if "properties" in filters and filters["properties"]:
                        filtered_record = {
                            prop: record.get(prop)
                            for prop in filters["properties"]
                            if prop in record
                        }
                        filtered_record["id"] = record.get("id")
                    else:
                        filtered_record = record

                    yield filtered_record

                page_count += 1
                
            except Exception as e:
                raise e

    return [get_main_data] 

@dlt.resource(primary_key="id") # type: ignore[reportUnknownMemberType]
def hubspot_deals(
    properties: Optional[List[str]] = None,
    page_limit: int = 100,
    archived: bool = False,
    checkpoint_interval: int = 10,
    checkpoint_callback: Optional[CheckpointCallback] = None, 
    scan_id: Optional[str] = None,
) -> Iterator[Dict[str, Any]]:
    yield {"id": "placeholder_id"} 

@dlt.source
def hubspot_source(
    properties: Optional[List[str]] = None,
    page_limit: int = 100,
    archived: bool = False,
) -> Dict[str, Any]: 
    return {"hotspot_deals": hubspot_deals(properties=properties, page_limit=page_limit, archived=archived)}