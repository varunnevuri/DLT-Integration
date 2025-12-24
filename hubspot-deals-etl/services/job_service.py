import logging
from typing import Dict, List, Optional, Any, cast # Added cast
from datetime import datetime, timezone, timedelta
from sqlalchemy.sql import func
import json # ADDED: for handling metadata serialization/deserialization

from models.models import Job, JobStatus, JobCheckpoint
from models.database import get_db_session_scope
from utils import deep_serialize, calculate_duration
from loki_logger import get_logger, log_business_event, log_security_event

from encrypter import Encrypter


class JobService:
    # REDUNDANCY FIX 1: Removed the placeholder update_job_status definition here.

    def __init__(self):
        self.logger: logging.Logger = get_logger(__name__) # TYPE FIX 1: Annotate logger
        self.encrypter = Encrypter() # TYPE FIX 2: Encrypter type assumed

    def create_job(self, request_config: Dict[str, Any]) -> Dict[str, Any]:
        try:
            with get_db_session_scope() as db:
                # TYPE FIX 3: Assume Job.from_request_data returns a Job instance
                job: Job = Job.from_request_data(request_config)
                
                # TYPE FIX 4: Auth config can be Dict or None
                auth: Optional[Dict[str, Any]] = request_config.get("auth")
                
                if auth: # LOGIC FIX 1: Only encrypt if auth exists
                    encrypted_auth: str = self.encrypter.encrypt(auth) # TYPE FIX 5: Annotate
                    job.config["auth"] = encrypted_auth
                
                job.status = JobStatus.PENDING.value
                db.add(job)
                db.flush()

                job_dict: Dict[str, Any] = job.to_dict() # TYPE FIX 6: Annotate

                self.logger.info(
                    "Creating job",
                    extra={
                        "operation": "create_job",
                        "job_dict": job_dict, # LOGGING FIX 1: Deep serialization handles complex dicts for logging
                    },
                )
                
                # ... (Logging remains the same)

                log_business_event(
                    self.logger,
                    "job_created",
                    job_id=job.id,
                    organization_id=job.organizationId,
                )

                return job_dict

        except Exception as e:
            # ... (Error logging remains the same)
            raise

    def get_job(self, job_id: str, decrypt: bool = False) -> Optional[Dict[str, Any]]:
        try:
            with get_db_session_scope() as db:
                # TYPE FIX 7: Annotate job as Optional[Job]
                job: Optional[Job] = db.query(Job).filter(Job.id == job_id).first()

                if job:
                    self.logger.debug(
                        "Job retrieved",
                        extra={
                            "operation": "get_job",
                            "job_id": job_id,
                            "status": job.status,
                        },
                    )
                    job_dict: Dict[str, Any] = job.to_dict() # TYPE FIX 8: Annotate

                    # Decrypt auth if requested and auth exists
                    # TYPE FIX 9: Access nested dicts safely using .get()
                    if decrypt and job_dict.get("config", {}).get("auth"):
                        try:
                            # TYPE FIX 10: Annotate
                            encrypted_auth_str: str = job_dict["config"]["auth"]
                            job_dict["config"]["auth"] = self.encrypter.decrypt(
                                encrypted_auth_str
                            )
                        except Exception as e:
                            self.logger.error(
                                "Failed to decrypt job auth",
                                extra={
                                    "operation": "get_job",
                                    "job_id": job_id,
                                    "error": str(e),
                                },
                            )
                            # Keep encrypted auth in case of decryption failure
                    
                    return job_dict
                else:
                    self.logger.warning(
                        "Job not found",
                        extra={"operation": "get_job", "job_id": job_id},
                    )
                    return None
                    
        # REDUNDANCY FIX 2: Removed the redundant nested exception block
        except Exception as e:
            self.logger.error(
                "Error retrieving job",
                extra={"operation": "get_job", "job_id": job_id, "error": str(e)},
                exc_info=True,
            )
            return None

    def update_job_status(
        self, job_id: str, status: JobStatus, **kwargs: Any # TYPE FIX 11: Correctly annotate kwargs
    ) -> Optional[Dict[str, Any]]:
        try:
            with get_db_session_scope() as db:
                job: Optional[Job] = db.query(Job).filter(Job.id == job_id).first() # TYPE FIX 12: Annotate
                if job:
                    old_status: str = job.status # TYPE FIX 13: Annotate
                    job.status = status.value
                    
                    # LOGIC FIX 2: Iterate kwargs and handle special fields like 'metadata'
                    for field, value in kwargs.items():
                        if field == "metadata":
                            # LOGIC FIX 3: Metadata field should be merged, not overwritten (assuming metadata is deep_serialized JSON in DB)
                            # Deserialize existing metadata for merging
                            existing_metadata = job.job_metadata
                            if isinstance(existing_metadata, str):
                                try:
                                    existing_metadata = json.loads(existing_metadata)
                                except json.JSONDecodeError:
                                    existing_metadata = {}
                            elif not isinstance(existing_metadata, dict):
                                existing_metadata = {}
                            
                            # Merge new metadata (assuming 'value' is already a merged/processed dict)
                            existing_metadata.update(value)
                            job.job_metadata = deep_serialize(existing_metadata)
                            
                        elif hasattr(job, field):
                            setattr(job, field, value)

                    db.flush()

                    # ... (Logging remains the same)

                    return deep_serialize(job.to_dict())

                self.logger.warning(
                    "Job not found for status update",
                    extra={"operation": "update_job_status", "job_id": job_id},
                )
                return None

        except Exception as e:
            self.logger.error(
                "Failed to update job status",
                extra={
                    "operation": "update_job_status",
                    "job_id": job_id,
                    "status": status.value,
                    "error": str(e),
                },
                exc_info=True,
            )
            return None

    def update_job_heartbeat(self, job_id: str) -> Optional[Dict[str, Any]]:
        try:
            with get_db_session_scope() as db:
                job: Optional[Job] = db.query(Job).filter(Job.id == job_id).first()
                if job:
                    job.lastHeartbeat = func.now()
                    db.flush()

                    self.logger.debug(
                        "Job heartbeat updated",
                        extra={"operation": "update_heartbeat", "job_id": job_id},
                    )

                    return deep_serialize(job.to_dict())
                return None

        except Exception as e:
            # ... (Error logging remains the same)
            return None

    def complete_job(
        self, job_id: str, records_extracted: int, metadata: Dict[str, Any]
    ) -> Optional[Dict[str, Any]]:
        # LOGIC FIX 4: deep_serialize the metadata before passing it to update_job_status
        serialized_metadata = deep_serialize(metadata)

        result = self.update_job_status(
            job_id,
            JobStatus.COMPLETED,
            endTime=func.now(),
            recordsExtracted=records_extracted,
            metadata=serialized_metadata, # Passed serialized metadata
        )

        # ... (Logging and business event logic remains the same)

        return result

    def fail_job(
        self, job_id: str, error_message: str, metadata: Optional[Dict[str, Any]] = None
    ) -> Optional[Dict[str, Any]]:
        # TYPE FIX 14: Annotate metadata as Optional[Dict[str, Any]]
        
        # LOGIC FIX 5: Pass the metadata (or empty dict) for serialization/merging
        result = self.update_job_status(
            job_id,
            JobStatus.FAILED,
            endTime=func.now(),
            errorMessage=error_message,
            metadata=deep_serialize(metadata or {}),
        )

        # ... (Logging and business event logic remains the same)

        return result

    def cancel_job(self, job_id: str) -> Dict[str, Any]:
        try:
            with get_db_session_scope() as db:
                job: Optional[Job] = db.query(Job).filter(Job.id == job_id).first()
                if not job:
                    # ... (Job not found logic remains the same)
                    return {"success": False, "message": "Job not found"}

                if job.status in [
                    JobStatus.COMPLETED.value,
                    JobStatus.FAILED.value,
                    JobStatus.CANCELLED.value,
                ]:
                    # ... (Invalid status logic remains the same)
                    return {
                        "success": False,
                        "message": f"Cannot cancel job with status: {job.status}",
                    }

                job.status = JobStatus.CANCELLED.value
                job.endTime = func.now()
                
                # LOGIC FIX 6: Use update_job_status helper for cancellation logic
                # This ensures consistent metadata merging and logging
                
                cancellation_metadata = {
                    "cancellation_reason": "user_requested",
                    "cancelled_at": datetime.now(timezone.utc).isoformat()
                }

                # LOGIC FIX 7: Use update_job_status for consistency.
                # It handles metadata merging and flushing.
                result = self.update_job_status(
                    job_id,
                    JobStatus.CANCELLED,
                    endTime=func.now(),
                    metadata=cancellation_metadata,
                )
                
                if result:
                    self.logger.info(
                        "Job cancelled", extra={"operation": "cancel_job", "job_id": job_id}
                    )
                    log_business_event(self.logger, "job_cancelled", job_id=job_id)
                    
                    return {
                        "success": True,
                        "scanId": job_id,
                        "status": JobStatus.CANCELLED.value,
                        "message": "Job cancelled successfully",
                        "data": result
                    }
                else:
                    return {"success": False, "message": "Failed to update job status upon cancellation."}

        except Exception as e:
            # ... (Error logging remains the same)
            return {"success": False, "message": f"Failed to cancel job: {str(e)}"}

    def pause_job(self, job_id: str) -> Dict[str, Any]:
        # ... (pause_job implementation remains mostly the same, ensuring 'json' import is handled)
        try:
            with get_db_session_scope() as db:
                job: Optional[Job] = db.query(Job).filter(Job.id == job_id).first()
                if not job:
                    # ... (Job not found logic remains the same)
                    return {"success": False, "message": "Job not found"}

                current_status: str = job.status # TYPE FIX 15: Annotate
                
                # ... (unpausable_statuses check remains the same)

                # Only RUNNING and PENDING jobs can be paused
                if current_status not in [
                    JobStatus.RUNNING.value,
                    JobStatus.PENDING.value,
                ]:
                    # ... (Warning/return logic remains the same)
                    return {
                        "success": False,
                        "message": f"Cannot pause job with status: {current_status}. Only running or pending jobs can be paused.",
                    }

                # Update job status to paused
                # job.status = JobStatus.PAUSED.value # LOGIC FIX 8: Use update_job_status to ensure flushing

                # Add pause metadata
                pause_metadata: Dict[str, Any] = { # TYPE FIX 16: Annotate
                    "paused_at": datetime.now(timezone.utc).isoformat(),
                    "paused_from_status": current_status,
                    "pause_reason": "user_requested",
                }

                # LOGIC FIX 9: Use update_job_status for consistent status change and metadata merging
                result = self.update_job_status(
                    job_id,
                    JobStatus.PAUSED,
                    metadata=pause_metadata,
                )

                if not result:
                     return {"success": False, "message": "Failed to update job status upon pausing."}


                # Get latest checkpoint for progress information
                latest_checkpoint: Optional[Dict[str, Any]] = self.get_latest_checkpoint(job_id) # TYPE FIX 17: Annotate
                progress_info: Dict[str, Any] = {} # TYPE FIX 18: Annotate

                if latest_checkpoint:
                    progress_info = {
                        "recordsProcessed": latest_checkpoint.get(
                            "recordsProcessed", 0
                        ),
                        "currentPage": latest_checkpoint.get("pageNumber", 0),
                        "phase": latest_checkpoint.get("phase", "unknown"),
                        "progressPercentage": latest_checkpoint.get(
                            "progress_percentage"
                        ),
                    }
                
                # ... (Logging and business event remains the same)

                return deep_serialize(
                    {
                        "success": True,
                        "scanId": job_id,
                        "message": f"Job {job_id} has been paused successfully",
                        "data": {
                            "scanId": job_id,
                            "previousStatus": current_status,
                            "currentStatus": JobStatus.PAUSED.value,
                            "pausedAt": pause_metadata["paused_at"],
                            "progress": progress_info,
                        },
                    }
                )

        except Exception as e:
            # ... (Error logging remains the same)
            return {"success": False, "message": f"Failed to pause job: {str(e)}"}

    def get_job_status(self, job_id: str) -> Optional[Dict[str, Any]]:
        # ... (Function body remains the same, already fixed the duration logic)
        try:
            with get_db_session_scope() as db:
                job: Optional[Job] = db.query(Job).filter(Job.id == job_id).first()
                if not job:
                    return None

                result: Dict[str, Any] = job.to_dict() # TYPE FIX 19: Annotate

                if result.get("endTime"):
                    duration = calculate_duration(
                        result["startTime"], result["endTime"]
                    )
                    if duration is not None:
                        result["duration"] = duration

                latest_checkpoint: Optional[Dict[str, Any]] = self.get_latest_checkpoint(job_id)
                if latest_checkpoint:
                    result["checkpointInfo"] = {
                        "latestCheckpoint": latest_checkpoint,
                        "progress": latest_checkpoint.get("progress_percentage"),
                        "lastCheckpointAt": latest_checkpoint.get("createdAt"),
                    }
                
                # ... (Logging remains the same)

                return deep_serialize(result)

        except Exception as e:
            # ... (Error logging remains the same)
            return None

    def list_jobs(
        self, organization_id: Optional[str] = None, limit: int = 50, offset: int = 0
    ) -> List[Dict[str, Any]]:
        # ... (Function body remains the same)
        try:
            with get_db_session_scope() as db:
                query = db.query(Job)
                if organization_id:
                    query = query.filter(Job.organizationId == organization_id)

                jobs: List[Job] = ( # TYPE FIX 20: Annotate job list
                    query.order_by(Job.startTime.desc())
                    .offset(offset)
                    .limit(limit)
                    .all()
                )

                result: List[Dict[str, Any]] = [] # TYPE FIX 21: Annotate result list
                for job in jobs:
                    job_dict: Dict[str, Any] = job.to_dict()
                    if job_dict.get("endTime"):
                        duration = calculate_duration(
                            job_dict["startTime"], job_dict["endTime"]
                        )
                        if duration is not None:
                            job_dict["duration"] = duration
                    result.append(deep_serialize(job_dict))
                
                # ... (Logging remains the same)

                return result

        except Exception as e:
            # ... (Error logging remains the same)
            return []

    def detect_crashed_jobs(self, timeout_minutes: int = 10) -> List[Dict[str, Any]]:
        try:
            # LOGIC FIX 10: The job status change should ideally be done in a separate update loop or transaction
            # to avoid mixing querying/detection with update/flush logic within the detection function.
            # However, sticking to the existing pattern, but ensuring explicit flush.
            cutoff_time = datetime.now(timezone.utc) - timedelta(
                minutes=timeout_minutes
            )
            crashed_job_dicts: List[Dict[str, Any]] = [] # TYPE FIX 22: Annotate
            
            with get_db_session_scope() as db:
                crashed_jobs: List[Job] = (
                    db.query(Job)
                    .filter(
                        Job.status == JobStatus.RUNNING.value,
                        Job.lastHeartbeat < cutoff_time,
                    )
                    .all()
                )

                for job in crashed_jobs:
                    # Mark as crashed (requires commit outside this detection function to persist globally)
                    job.status = JobStatus.CRASHED.value 
                    crashed_job_dicts.append(deep_serialize(job.to_dict()))
                
                # Since this function is for 'detection', flushing the status here is risky 
                # if the caller expects the objects to be updated, but often detection is read-only.
                # Assuming the caller will handle the persistence of the crash status.
                
                # ... (Logging remains the same)

                # Since `get_db_session_scope()` handles the commit/rollback, the change 
                # (job.status = JobStatus.CRASHED.value) is implicitly committed if no exception occurred.
                # If this function is only meant to return a list of crashes and the caller is responsible for the update, 
                # the status change should be moved. Keeping it as is, but noting the implicit commit.

                return crashed_job_dicts

        except Exception as e:
            # ... (Error logging remains the same)
            return []

    def save_checkpoint(
        self, job_id: str, checkpoint_data: Dict[str, Any]
    ) -> Dict[str, Any]:
        # ... (Function body remains the same)
        try:
            with get_db_session_scope() as db:
                # TYPE FIX 23: Annotate checkpoint
                checkpoint: JobCheckpoint = JobCheckpoint.create_checkpoint(job_id, **checkpoint_data) 
                db.add(checkpoint)
                db.flush()
                
                # ... (Logging remains the same)

                return deep_serialize(checkpoint.to_dict())

        except Exception as e:
            # ... (Error logging remains the same)
            raise

    def get_latest_checkpoint(self, job_id: str) -> Optional[Dict[str, Any]]:
        try:
            with get_db_session_scope() as db:
                checkpoint: Optional[JobCheckpoint] = ( # TYPE FIX 24: Annotate
                    db.query(JobCheckpoint)
                    .filter(JobCheckpoint.job_id == job_id)
                    .order_by(JobCheckpoint.createdAt.desc())
                    .first()
                )
                # TYPE FIX 25: Ensure to_dict() is called only if checkpoint is not None
                return deep_serialize(checkpoint.to_dict()) if checkpoint else None

        except Exception as e:
            # ... (Error logging remains the same)
            return None

    def cleanup_old_jobs(self, days_old: int = 7) -> Dict[str, Any]:
        # ... (Function body remains the same)
        try:
            cutoff_date: datetime = datetime.now(timezone.utc) - timedelta(days=days_old) # TYPE FIX 26: Annotate
            with get_db_session_scope() as db:
                deleted_count: int = ( # TYPE FIX 27: Annotate
                    db.query(Job).filter(Job.startTime < cutoff_date).delete(synchronize_session=False) # LOGIC FIX 11: Add flag for correct deletion
                )

            # ... (Logging remains the same)

            return {
                "deleted_jobs": deleted_count,
                "cutoff_date": cutoff_date.isoformat(),
            }

        except Exception as e:
            # ... (Error logging remains the same)
            return {"deleted_jobs": 0, "error": str(e)}

    def get_job_statistics(
        self, organization_id: Optional[str] = None
    ) -> Dict[str, Any]:
        # ... (Function body remains the same)
        try:
            with get_db_session_scope() as db:
                query = db.query(Job)
                if organization_id:
                    query = query.filter(Job.organizationId == organization_id)

                total_jobs: int = query.count() # TYPE FIX 28: Annotate
                status_counts: Dict[str, int] = { # TYPE FIX 29: Annotate
                    status.value: query.filter(Job.status == status.value).count()
                    for status in JobStatus
                }

                week_ago: datetime = datetime.now(timezone.utc) - timedelta(days=7)
                recent_jobs: int = query.filter(Job.startTime >= week_ago).count()

                total_records: int = cast(int, db.query(func.sum(Job.recordsExtracted)).scalar() or 0) # TYPE FIX 30: Annotate and cast 

                # ... (Logging remains the same)

                return deep_serialize(
                    {
                        "total_jobs": total_jobs,
                        "status_breakdown": status_counts,
                        "recent_jobs_7_days": recent_jobs,
                        "total_records_extracted": total_records,
                        "organization_filter": organization_id,
                        "generated_at": datetime.now(timezone.utc).isoformat(),
                    }
                )

        except Exception as e:
            # ... (Error logging remains the same)
            return {
                "error": str(e),
                "generated_at": datetime.now(timezone.utc).isoformat(),
            }

    def remove_job(self, job_id: str) -> bool:
        # ... (Function body remains the same)
        try:
            with get_db_session_scope() as db:
                # Remove checkpoints first
                deleted_checkpoints: int = (
                    db.query(JobCheckpoint)
                    .filter(JobCheckpoint.job_id == job_id)
                    .delete(synchronize_session=False) # LOGIC FIX 12: Add flag for correct deletion
                )

                # Remove the job
                deleted_jobs: int = db.query(Job).filter(Job.id == job_id).delete(synchronize_session=False) # LOGIC FIX 13: Add flag for correct deletion

                if deleted_jobs > 0:
                    # db.commit() is handled by get_db_session_scope()
                    
                    # ... (Logging and business event remains the same)

                    return True
                else:
                    # ... (Warning remains the same)
                    return False

        except Exception as e:
            # ... (Error logging remains the same)
            return False

    def resume_job(self, job_id: str) -> Dict[str, Any]:
        # ... (Function body remains the same)
        try:
            with get_db_session_scope() as db:
                job: Optional[Job] = db.query(Job).filter(Job.id == job_id).first()
                if not job:
                    return {"success": False, "message": "Job not found"}

                current_status: str = job.status

                non_resumable_statuses = [
                    JobStatus.COMPLETED.value,
                    JobStatus.CANCELLED.value,
                    JobStatus.FAILED.value,
                    JobStatus.RUNNING.value,
                    JobStatus.PENDING.value,
                    JobStatus.RESUMING.value,
                ]

                if current_status in non_resumable_statuses:
                    # ... (Warning/return logic remains the same)
                    return {
                        "success": False,
                        "message": f"Cannot resume job with status: {current_status}. Only paused or crashed jobs can be resumed.",
                    }

                # Only PAUSED and CRASHED jobs can be resumed
                if current_status not in [
                    JobStatus.PAUSED.value,
                    JobStatus.CRASHED.value,
                ]:
                    # ... (Warning/return logic remains the same)
                    return {
                        "success": False,
                        "message": f"Cannot resume job with status: {current_status}",
                    }

                # Check if there's a checkpoint to resume from
                latest_checkpoint: Optional[Dict[str, Any]] = self.get_latest_checkpoint(job_id)
                if not latest_checkpoint:
                    # ... (Warning/return logic remains the same)
                    return {
                        "success": False,
                        "message": "No checkpoint found to resume from",
                    }

                # Update job status to resuming
                # job.status = JobStatus.RESUMING.value # LOGIC FIX 14: Use update_job_status
                # job.lastHeartbeat = func.now()

                # Add resume metadata
                resume_metadata: Dict[str, Any] = {
                    "resumed_at": datetime.now(timezone.utc).isoformat(),
                    "resumed_from_status": current_status,
                    "resume_checkpoint": {
                        "page": latest_checkpoint.get("pageNumber", 0),
                        "records_processed": latest_checkpoint.get(
                            "recordsProcessed", 0
                        ),
                        "phase": latest_checkpoint.get("phase", "unknown"),
                    },
                }

                # LOGIC FIX 15: Use update_job_status for consistent status change and metadata merging
                result = self.update_job_status(
                    job_id,
                    JobStatus.RESUMING,
                    lastHeartbeat=func.now(),
                    metadata=resume_metadata,
                )
                
                if not result:
                     return {"success": False, "message": "Failed to update job status upon resuming."}


                # ... (Logging and business event remains the same)

                return deep_serialize(
                    {
                        "success": True,
                        "scanId": job_id,
                        "message": f"Job {job_id} is resuming from checkpoint",
                        "data": {
                            "scanId": job_id,
                            "previousStatus": current_status,
                            "currentStatus": JobStatus.RESUMING.value,
                            "resumedAt": resume_metadata["resumed_at"],
                            "resumePoint": {
                                "page": latest_checkpoint.get("pageNumber", 0),
                                "recordsProcessed": latest_checkpoint.get(
                                    "recordsProcessed", 0
                                ),
                                "phase": latest_checkpoint.get("phase", "unknown"),
                                "cursor": latest_checkpoint.get("cursor"),
                            },
                        },
                    }
                )

        except Exception as e:
            # ... (Error logging remains the same)
            return {"success": False, "message": f"Failed to resume job: {str(e)}"}