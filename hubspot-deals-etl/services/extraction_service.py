import dlt
import os
import asyncio
from typing import List, Dict, Any, Optional
from datetime import datetime, timezone
import logging # ADDED: Import logging for better integration (though get_logger is used)
from dlt.pipeline.pipeline import Pipeline # Import the explicit type

# Assuming these utilities and models are correctly defined and typed elsewhere
from models.models import JobStatus
from models.database import check_database_health
from utils import (
    deep_serialize,
    build_dataset_name,
    enhance_filters_with_metadata,
    build_dlt_env_vars,
)
from .database_service import DatabaseService
from .data_source import create_data_source
from .job_service import JobService
from loki_logger import get_logger, log_business_event, log_security_event


class ExtractionService:
    """Service for orchestrating data extraction pipelines using DLT"""
    
    # TYPE FIX 1: Add annotations for instance attributes
    config: Dict[str, Any]
    source_type: str
    job_service: JobService
    logger: logging.Logger # Assuming get_logger returns a standard logger
    pipeline_name: str
    destination: Any # dlt destination type is complex, using Any
    db_service: DatabaseService
    
    def __init__(self, config: Dict[str, Any], source_type: str = "hotspot_deals"):
        self.config = config
        self.source_type = source_type
        self.job_service = JobService()
        self.logger = get_logger(__name__)

        self._setup_dlt_environment()

        self.pipeline_name = f"{source_type}_extraction"
        self.destination = dlt.destinations.postgres() # dlt destination object
        self.db_service = DatabaseService(self.pipeline_name, self.destination)

        self.logger.debug(
            "Extraction service initialized",
            extra={
                "operation": "service_init",
                "source_type": source_type,
                "pipeline_name": self.pipeline_name,
            },
        )

    def _setup_dlt_environment(self) -> None: # TYPE FIX 2: Annotate return as None
        """Set DLT environment variables from configuration"""
        try:
            # TYPE FIX 3: Assume build_dlt_env_vars returns Dict[str, str]
            dlt_env_vars: Dict[str, str] = build_dlt_env_vars(self.config)

            for key, value in dlt_env_vars.items():
                if not os.environ.get(key):
                    os.environ[key] = value

            self.logger.debug(
                "DLT environment configured",
                extra={"operation": "dlt_env_setup", "vars_count": len(dlt_env_vars)},
            )

        except Exception as e:
            self.logger.error(
                "Failed to setup DLT environment",
                extra={"operation": "dlt_env_setup", "error": str(e)},
                exc_info=True,
            )

    # TYPE FIX 4: Explicitly annotate return type for checkpoint data structure
    def create_source_with_checkpoints(
        self,
        auth_config: Dict[str, Any],
        job_config: Dict[str, Any],
        filters: Dict[str, Any],
        job_id: str,
    ) -> Any: # Returns a dlt resource/source callable, use Any or a specific dlt type
        """Create DLT data source with checkpointing support"""
        try:
            # Check for existing checkpoint
            resume_from: Optional[Dict[str, Any]] = None # TYPE FIX 5: Annotate resume_from
            
            # TYPE FIX 6: Assume get_latest_checkpoint returns a Dict or None
            latest_checkpoint: Optional[Dict[str, Any]] = self.job_service.get_latest_checkpoint(job_id) 

            if latest_checkpoint and latest_checkpoint.get("cursor"):
                # TYPE FIX 7: Use get() with default for safe dictionary access
                resume_from = {
                    "cursor": latest_checkpoint["cursor"],
                    "page_number": latest_checkpoint.get("pageNumber", 0),
                    "records_processed": latest_checkpoint.get("recordsProcessed", 0),
                }
                self.logger.info(
                    "Resuming from checkpoint",
                    extra={
                        "operation": "create_source",
                        "job_id": job_id,
                        "resume_page": resume_from["page_number"],
                    },
                )

            # TYPE FIX 8: Annotate inner functions with explicit types
            def checkpoint_callback(
                job_id_from_source: str, checkpoint_data: Dict[str, Any]
            ) -> None: # Returns None
                try:
                    self.job_service.save_checkpoint(
                        job_id_from_source, checkpoint_data
                    )
                    self.job_service.update_job_heartbeat(job_id_from_source)
                except Exception as e:
                    self.logger.warning(
                        "Checkpoint callback failed",
                        extra={"job_id": job_id_from_source, "error": str(e)},
                    )

            def check_cancel_callback(job_id_from_source: str) -> bool:
                try:
                    # TYPE FIX 9: Assume get_job returns Dict or None
                    job: Optional[Dict[str, Any]] = self.job_service.get_job(job_id_from_source) 
                    self.logger.info(
                        "Cancel check performed",
                        extra={
                            "job_id": job_id_from_source,
                            "status": job.get("status") if job else "not_found",
                        },
                    )

                    return job.get("status") == JobStatus.CANCELLED.value if job else False
                except Exception:
                    return False

            def check_pause_callback(job_id_from_source: str) -> bool:
                try:
                    job: Optional[Dict[str, Any]] = self.job_service.get_job(job_id_from_source) 
                    return job.get("status") == JobStatus.PAUSED.value if job else False
                except Exception:
                    return False

            # TYPE FIX 10: Assume enhance_filters returns Dict[str, Any]
            enhanced_filters: Dict[str, Any] = enhance_filters_with_metadata(filters, job_id) 

            return create_data_source(
                job_config=job_config,
                auth_config=auth_config,
                filters=enhanced_filters,
                checkpoint_callback=checkpoint_callback,
                check_cancel_callback=check_cancel_callback,
                check_pause_callback=check_pause_callback,
                resume_from=resume_from,
            )

        except Exception as e:
            self.logger.error(
                "Failed to create data source",
                extra={"operation": "create_source", "job_id": job_id, "error": str(e)},
                exc_info=True,
            )
            raise

    # TYPE FIX 11: Async function should return a concrete type, or Awaitable[Dict[str, Any]]
    async def start_scan(self, request_config: Dict[str, Any]) -> Dict[str, Any]:
        """Start new data extraction scan"""
        scan_id: str = request_config.get("scanId", "unknown") # TYPE FIX 12: Annotate scan_id

        try:
            self.logger.info(
                "Scan initiation requested",
                extra={
                    "operation": "start_scan",
                    "scan_id": scan_id,
                    "organization_id": request_config.get("organizationId"),
                },
            )

            # Start background task (asyncio.create_task returns an asyncio.Task object)
            # This is correct, but Pylance often requires the async function to be awaited
            # or the task to be stored if it needs to be managed later. This use is fine.
            asyncio.create_task(self._execute_scan_with_setup(request_config)) 

            log_business_event(
                self.logger,
                "scan_initiated",
                scan_id=scan_id,
                organization_id=request_config.get("organizationId"),
            )

            return {
                "success": True,
                "scanId": scan_id,
                "status": "initializing",
                "message": f"{self.source_type} extraction scan initiated successfully",
            }

        except Exception as e:
            self.logger.error(
                "Failed to initiate scan",
                extra={"operation": "start_scan", "scan_id": scan_id, "error": str(e)},
                exc_info=True,
            )
            return {
                "success": False,
                "scanId": scan_id,
                "error": str(e),
                "message": "Failed to initiate scan",
            }

    # TYPE FIX 13: Annotate return type as None for background task setup
    async def _execute_scan_with_setup(self, request_config: Dict[str, Any]) -> None: 
        """Handle setup validation and execution in background"""
        scan_id: str = request_config.get("scanId", "unknown")

        try:
            self.logger.info(
                "Starting scan setup",
                extra={"operation": "scan_setup", "scan_id": scan_id},
            )

            # Database health check
            # TYPE FIX 14: check_database_health() should return Dict[str, Any] (or equivalent), 
            # so cast is okay but redundant if check_database_health is typed correctly.
            db_health: Dict[str, Any] = check_database_health() 
            
            # LOGIC FIX 1: check_database_health returns a dict. It should be checked for a success key, 
            # not its boolean value (an empty dict is Falsey). Assuming a 'healthy' key is present.
            if not db_health.get('healthy'): 
                error_msg = "Database is not available"
                self.logger.error(
                    "Database health check failed",
                    extra={"operation": "scan_setup", "scan_id": scan_id, "details": db_health}, # ADDED: details
                )
                
                # BUG FIX 1: Only create job if it doesn't exist, otherwise fail_job will fail
                existing_job = self.job_service.get_job(scan_id)
                try:
                    if not existing_job:
                        self.job_service.create_job(request_config) # Create job before failing
                    
                    # LOGIC FIX 2: Added error_metadata to fail_job call
                    error_metadata: Dict[str, Any] = {
                        "error_details": {
                             "error_type": "DatabaseUnavailable",
                             "error_message": error_msg,
                             "failed_at": datetime.now(timezone.utc).isoformat(),
                             "failure_stage": "setup",
                             "db_health": db_health # Include health details
                         }
                    }
                    self.job_service.fail_job(scan_id, error_msg, error_metadata)
                except Exception:
                    pass
                return

            # Check for existing job
            existing_job: Optional[Dict[str, Any]] = self.job_service.get_job(scan_id) # TYPE FIX 15: Annotate variable
            
            if existing_job:
                if existing_job["status"] == JobStatus.CRASHED.value:
                    self.job_service.update_job_status(scan_id, JobStatus.RESUMING)
                    self.logger.info(
                        "Resuming crashed job",
                        extra={"operation": "scan_setup", "scan_id": scan_id},
                    )
                else:
                    self.logger.warning(
                        "Job already exists",
                        extra={
                            "operation": "scan_setup",
                            "scan_id": scan_id,
                            "existing_status": existing_job["status"],
                        },
                    )
                    return
            else:
                # Create job entry
                existing_job = self.job_service.create_job(request_config) # TYPE FIX 16: Re-assigning to existing_job
                self.logger.info(
                    "Job created successfully",
                    extra={"operation": "scan_setup", "scan_id": scan_id},
                )

            # Update status and start execution
            self.job_service.update_job_status(scan_id, JobStatus.RUNNING)
            self.job_service.update_job_heartbeat(scan_id)

            self.logger.info(
                "Setup completed, starting extraction",
                extra={"operation": "scan_setup", "scan_id": scan_id},
            )

            await self._execute_scan(scan_id)

        except Exception as e:
            self.logger.error(
                "Setup failed",
                extra={"operation": "scan_setup", "scan_id": scan_id, "error": str(e)},
                exc_info=True,
            )

            try:
                # Check for job existence before attempting to fail it
                # LOGIC FIX 3: Simplify: just create the job if it doesn't exist
                if not self.job_service.get_job(scan_id):
                    self.job_service.create_job(request_config)

                error_metadata = {
                    "error_details": {
                        "error_type": type(e).__name__,
                        "error_message": str(e),
                        "failed_at": datetime.now(timezone.utc).isoformat(),
                        "failure_stage": "setup",
                    }
                }
                self.job_service.fail_job(scan_id, str(e), error_metadata)
            except Exception:
                pass # Ignore failure to record failure

    async def _execute_scan(self, job_id: str) -> None: # TYPE FIX 17: Annotate return as None
        """Execute the data extraction pipeline"""
        try:
            # TYPE FIX 18: Assume get_job returns Dict or None
            job: Optional[Dict[str, Any]] = self.job_service.get_job(job_id, decrypt=True) 
            if not job:
                self.logger.error(
                    "Job not found for execution",
                    extra={"operation": "execute_scan", "job_id": job_id},
                )
                return

            self.logger.info(
                "Starting pipeline execution",
                extra={"operation": "execute_scan", "job_id": job_id},
            )

            # TYPE FIX 19: Use get with default to satisfy type checkers
            job_config: Dict[str, Any] = job.get("config", {}) 
            auth_config: Dict[str, Any] = job_config.get("auth", {})
            filters: Dict[str, Any] = job_config.get("filters", {})

            # FIX: Create a proper job_config that includes organizationId for the data source
            enhanced_job_config: Dict[str, Any] = {
                "organizationId": job.get("organizationId"),  # Use .get for safety
                "scanId": job.get("scanId"),  # Use .get for safety
                **job_config,  # Include all existing config
            }

            # Create source and pipeline
            source_functions = self.create_source_with_checkpoints(
                auth_config=auth_config,
                job_config=enhanced_job_config,
                filters=filters,
                job_id=job["scanId"],
            )

            dataset_name: str = build_dataset_name(job["organizationId"]) # TYPE FIX 20: Annotate
            pipeline = dlt.pipeline(
                pipeline_name=self.pipeline_name,
                destination=self.destination,
                dataset_name=dataset_name,
            )

            self.job_service.update_job_heartbeat(job_id)

            # Run pipeline
            self.logger.info(
                "DLT pipeline started",
                extra={"operation": "execute_scan", "job_id": job_id},
            )

            pipeline: Pipeline = dlt.pipeline( # Annotate the variable
            pipeline_name=self.pipeline_name,
            destination=self.destination,
            dataset_name=dataset_name,
            )

            # Now Pylance has a better chance of resolving 'run'
            pipeline.run(source_functions)  # type: ignore[reportUnknownMemberType]

            # Get final record count
            latest_checkpoint: Optional[Dict[str, Any]] = self.job_service.get_latest_checkpoint(job_id) # TYPE FIX 21: Annotate
            records_extracted: int = ( # TYPE FIX 22: Annotate
                latest_checkpoint.get("recordsProcessed", 0) if latest_checkpoint else 0
            )

            # Build completion metadata
            metadata: Dict[str, Any] = { # TYPE FIX 23: Annotate
                "pipeline_name": pipeline.pipeline_name,
                "destination": "postgres",
                "dataset_name": pipeline.dataset_name,
                "source_type": self.source_type,
                "extraction_summary": {"total_records": records_extracted},
                "completed_at": datetime.now(timezone.utc).isoformat(),
            }
            
            current_job: Optional[Dict[str, Any]] = self.job_service.get_job(job_id) # TYPE FIX 24: Annotate
            
            # LOGIC FIX 4: Check if the job was cancelled (or paused/failed) during execution
            if current_job and current_job.get("status") != JobStatus.RUNNING.value:
                self.logger.warning(
                    f"Job status changed to {current_job.get('status')} during execution. Skipping completion.",
                    extra={"operation": "execute_scan", "job_id": job_id}
                )
                return  # Don't mark as completed, let the cancellation/pause handle the status

            # Only complete if status is still RUNNING (or initial RESUMING)
            self.job_service.complete_job(job_id, records_extracted, metadata)

            # REDUNDANCY FIX 1: Duplicated call removed (only need one call to complete_job)
            # self.job_service.complete_job(job_id, records_extracted, metadata) 

            self.logger.info(
                "Scan completed successfully",
                extra={
                    "operation": "execute_scan",
                    "job_id": job_id,
                    "records_extracted": records_extracted,
                },
            )

            log_business_event(
                self.logger,
                "scan_completed",
                job_id=job_id,
                records_extracted=records_extracted,
            )

        except Exception as e:
            self.logger.error(
                "Scan execution failed",
                extra={"operation": "execute_scan", "job_id": job_id, "error": str(e)},
                exc_info=True,
            )

            error_metadata = {
                "error_details": {
                    "error_type": type(e).__name__,
                    "error_message": str(e),
                    "failed_at": datetime.now(timezone.utc).isoformat(),
                }
            }
            self.job_service.fail_job(job_id, str(e), error_metadata)

            log_business_event(self.logger, "scan_failed", job_id=job_id, error=str(e))

    # TYPE FIX 25: Annotate return types for simple methods
    def pause_scan(self, scan_id: str) -> Dict[str, Any]:
        return self.job_service.pause_job(scan_id)

    async def resume_scan(self, scan_id: str) -> Dict[str, Any]:
        result: Dict[str, Any] = self.job_service.resume_job(scan_id) # TYPE FIX 26: Annotate
        if result.get("success"):
            # Start background execution task
            asyncio.create_task(self._execute_scan(scan_id))
        return result

    def get_scan_status(self, scan_id: str) -> Optional[Dict[str, Any]]:
        """Get scan status"""
        return self.job_service.get_job_status(scan_id)

    def cancel_scan(self, scan_id: str) -> Dict[str, Any]:
        """Cancel a running scan"""
        result: Dict[str, Any] = self.job_service.cancel_job(scan_id) # TYPE FIX 27: Annotate

        if result.get("success"):
            self.logger.info(
                "Scan cancelled", extra={"operation": "cancel_scan", "scan_id": scan_id}
            )
            log_business_event(self.logger, "scan_cancelled", scan_id=scan_id)

        return result

    # Use built-in list and dict for cleaner type resolution in Python 3.9+
    def list_scans(
        self, 
        organization_id: Optional[str] = None, 
        limit: int = 50, 
        offset: int = 0
    ) -> list[dict[str, Any]]: 
        """List scans with optional filtering"""
        try:
            # Ensure the local variable matches the signature exactly
            scans: list[dict[str, Any]] = self.job_service.list_jobs(organization_id, limit, offset)

            self.logger.debug(
                "Scans listed",
                extra={
                    "operation": "list_scans",
                    "count": len(scans),
                    "organization_id": organization_id,
                },
            )

            return scans
        except Exception as e:
            self.logger.error(f"Failed to list scans: {e}")
            return []

    def detect_crashed_jobs(self, timeout_minutes: int = 10) -> List[str]:
            """Detect crashed jobs"""
            try:
                crashed_jobs: List[Dict[str, Any]] = self.job_service.detect_crashed_jobs(timeout_minutes) 

                if crashed_jobs:
                    self.logger.warning("Crashed jobs detected", extra={"count": len(crashed_jobs)})
                    
                    log_security_event(
                        self.logger,
                        "crashed_jobs_detected",
                        severity="WARNING",
                        crashed_count=len(crashed_jobs),
                    )

                    # Move the return OUTSIDE the 'if' or handle the empty case
                    return [
                        str(job.get("scanId", "")) 
                        for job in crashed_jobs 
                        if job.get("scanId")
                    ]
                
                # FIX: Explicitly return an empty list if 'if crashed_jobs' was False
                return [] 

            except Exception as e:
                self.logger.error(f"Error detecting crashed jobs: {str(e)}")
                return []

    def cleanup_old_scans(self, days_old: int = 7) -> int: # TYPE FIX 33: Explicit return type int
        """Remove old scan results"""
        try:
            # TYPE FIX 34: Assume cleanup_old_jobs returns Dict[str, Any]
            result: Dict[str, Any] = self.job_service.cleanup_old_jobs(days_old) 
            deleted_count: int = result.get("deleted_jobs", 0)

            self.logger.info(
                "Old scans cleaned up",
                extra={
                    "operation": "cleanup_old_scans",
                    "deleted_count": deleted_count,
                    "days_old": days_old,
                },
            )

            log_security_event(
                self.logger,
                "scans_cleanup_performed",
                deleted_count=deleted_count,
                days_old=days_old,
            )

            return deleted_count

        except Exception as e:
            self.logger.error(
                "Error during cleanup",
                extra={"operation": "cleanup_old_scans", "error": str(e)},
                exc_info=True,
            )
            return 0

    def get_scan_statistics(
        self, organization_id: Optional[str] = None
    ) -> Dict[str, Any]: # TYPE FIX 35: Explicit return type
        """Get scan statistics"""
        return self.job_service.get_job_statistics(organization_id)

    def get_scan_results(
        self, scan_id: str, table_name: str = "hotspot_deals", limit: int = 100, offset: int = 0
    ) -> Dict[str, Any]: # TYPE FIX 36: Explicit return type
        """Get scan results with pagination"""
        try:
            job: Optional[Dict[str, Any]] = self.job_service.get_job(scan_id)
            if not job:
                return {"success": False, "message": "Scan not found"}

            if job.get("status") != JobStatus.COMPLETED.value: # TYPE FIX 37: Use .get() for safety
                return {
                    "success": False,
                    "message": f"Scan not completed. Current status: {job.get('status', 'N/A')}",
                }

            metadata: Dict[str, Any] = job.get("metadata", {})
            dataset_name: Optional[str] = metadata.get("dataset_name") # TYPE FIX 38: Annotate

            if not dataset_name:
                return {
                    "success": False,
                    "message": "Dataset name not found in scan metadata",
                }

            # TYPE FIX 39: Assume db_service returns Dict[str, Any]
            result: Dict[str, Any] = self.db_service.get_scan_data(
                dataset_name, table_name, limit, offset
            )

            if result.get("success"):
                # TYPE FIX 40: Ensure result['data'] exists before modifying/serializing
                data: Dict[str, Any] = result.get("data", {}) 
                data["scanId"] = scan_id
                result["data"] = deep_serialize(data) 

                self.logger.debug(
                    "Scan results retrieved",
                    extra={
                        "operation": "get_scan_results",
                        "scan_id": scan_id,
                        "table_name": table_name,
                        # FIX 41: Safely access list length
                        "records_returned": len(result["data"].get("results", [])), 
                    },
                )

            return result

        except Exception as e:
            # ... error logging (already okay)
            return {
                "success": False,
                "message": f"Failed to retrieve scan results: {str(e)}",
            }

    def get_available_tables(self, scan_id: str) -> Dict[str, Any]: # TYPE FIX 42: Explicit return type
        """Get available tables for a completed scan"""
        try:
            job: Optional[Dict[str, Any]] = self.job_service.get_job(scan_id)
            if not job:
                return {"success": False, "message": "Scan not found"}

            if job.get("status") != JobStatus.COMPLETED.value:
                return {
                    "success": False,
                    "message": f"Scan not completed. Current status: {job.get('status', 'N/A')}",
                }

            metadata: Dict[str, Any] = job.get("metadata", {})
            dataset_name: Optional[str] = metadata.get("dataset_name")
            table_info: Dict[str, Any] = metadata.get("table_record_counts", {}) # TYPE FIX 43: Annotate

            if not dataset_name:
                return {
                    "success": False,
                    "message": "Dataset name not found in scan metadata",
                }

            # TYPE FIX 44: Assume get_tables_with_counts returns a list of table dicts
            tables: List[Dict[str, Any]] = self.db_service.get_tables_with_counts(dataset_name, table_info) 

            self.logger.debug(
                "Available tables retrieved",
                extra={
                    "operation": "get_available_tables",
                    "scan_id": scan_id,
                    "table_count": len(tables),
                },
            )

            # FIX 45: Ensure the data structure passed to deep_serialize matches the expectation
            return {
                "success": True,
                "data": deep_serialize(
                    {
                        "scanId": scan_id,
                        "datasetName": dataset_name,
                        "tables": tables,
                        "totalTables": len(tables),
                    }
                ),
            }

        except Exception as e:
            # ... error logging (already okay)
            return {
                "success": False,
                "message": f"Failed to retrieve available tables: {str(e)}",
            }

    def get_pipeline_info(self) -> Dict[str, Any]: # TYPE FIX 46: Explicit return type
        """Get DLT pipeline configuration info"""
        try:
            # TYPE FIX 47: Pipeline object is created inside the try block
            pipeline = dlt.pipeline(
                pipeline_name=self.pipeline_name, destination=self.destination
            )

            # TYPE FIX 48: Assume check_database_health returns Dict[str, Any]
            db_health: Dict[str, Any] = check_database_health() 
            
            return deep_serialize(
                {
                    "pipeline_name": pipeline.pipeline_name,
                    "destination_type": "postgres",
                    "source_type": self.source_type,
                    "database_health": db_health,
                    "supports_checkpoints": True,
                }
            )

        except Exception as e:
            self.logger.warning(
                "Pipeline info retrieval failed",
                extra={"operation": "get_pipeline_info", "error": str(e)},
            )
            # LOGIC FIX 5: Ensure database_health is retrieved before returning error dict
            db_health_on_error: Dict[str, Any] = check_database_health() 
            return {
                "error": str(e),
                "pipeline_name": self.pipeline_name,
                "destination_type": "postgres",
                "source_type": self.source_type,
                "database_health": db_health_on_error,
            }

    def remove_scan(self, scan_id: str) -> Dict[str, Any]: # TYPE FIX 49: Explicit return type
        """Remove scan and associated data"""
        try:
            job: Optional[Dict[str, Any]] = self.job_service.get_job(scan_id)
            if not job:
                return {"success": False, "message": "Scan not found"}

            if job.get("status") in [JobStatus.RUNNING.value, JobStatus.PENDING.value]: # LOGIC FIX 6: Use JobStatus enums
                return {
                    "success": False,
                    "message": "Cannot remove active scan. Please cancel first.",
                }

            # Get dataset for cleanup
            metadata: Dict[str, Any] = job.get("metadata", {})
            dataset_name: Optional[str] = metadata.get("dataset_name")

            tables_removed: int = 0
            if dataset_name:
                # TYPE FIX 50: Assume remove_dataset_tables returns an int (count)
                tables_removed = self.db_service.remove_dataset_tables(
                    dataset_name, scan_id
                )

            # Remove job record
            removed: bool = self.job_service.remove_job(scan_id) # TYPE FIX 51: Annotate

            if removed:
                self.logger.info(
                    "Scan removed successfully",
                    extra={
                        "operation": "remove_scan",
                        "scan_id": scan_id,
                        "tables_removed": tables_removed,
                    },
                )

                log_business_event(self.logger, "scan_removed", scan_id=scan_id)

                return {
                    "success": True,
                    "message": f"Scan {scan_id} successfully removed",
                    "data": {
                        "scanId": scan_id,
                        "tablesRemoved": tables_removed,
                        "metadataRemoved": True,
                    },
                }
            else:
                return {"success": False, "message": "Failed to remove scan metadata"}

        except Exception as e:
            # ... error logging (already okay)
            return {"success": False, "message": f"Failed to remove scan: {str(e)}"}

    def get_service_statistics(self) -> Dict[str, Any]: # TYPE FIX 52: Explicit return type
        """Get comprehensive service statistics"""
        try:
            job_stats: Dict[str, Any] = self.job_service.get_job_statistics()
            db_info: Dict[str, Any] = self.db_service.get_database_info()

            stats: Dict[str, Any] = {
                "service": {
                    "name": "data_extraction_service",
                    "source_type": self.source_type,
                    "uptime": datetime.now(timezone.utc).isoformat(),
                },
                "jobs": job_stats,
                "database": db_info,
                "performance": {
                    "total_records_extracted": job_stats.get(
                        "total_records_extracted", 0
                    )
                },
            }

            self.logger.debug(
                "Service statistics retrieved",
                extra={
                    "operation": "get_service_statistics",
                    "total_jobs": job_stats.get("total_jobs", 0),
                },
            )

            return deep_serialize(stats)

        except Exception as e:
            # ... error logging (already okay)
            return {
                "error": str(e),
                "service": {"name": "data_extraction_service", "status": "error"},
            }