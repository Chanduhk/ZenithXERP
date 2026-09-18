"""
ZenithX ERP - Backup & Restore API Router
"""

import logging
from typing import Annotated, List
from fastapi import APIRouter, Depends, HTTPException, status

from app.api.dependencies import get_container, get_current_user
from app.core.di_container import DIContainer
from app.core.exceptions import ServiceError
from app.models.api_user import ApiUser
from app.repositories.role_repository import SettingRepository
from app.schemas.backup import BackupMetadata, BackupSettings, BackupSettingsUpdate, RestoreRequest
from app.services.backup_service import CompanyBackupService

logger = logging.getLogger(__name__)

router = APIRouter(tags=["Backups"])


def _sanitize_backup_filename(filename: str) -> str:
    """Validate and sanitize filename parameter at the API boundary."""
    if not filename or not isinstance(filename, str):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Backup filename must be provided."
        )
    if ".." in filename or "/" in filename or "\\" in filename or "\x00" in filename:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid filename: path traversal characters are forbidden."
        )
    if not filename.endswith(".vbak"):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid backup filename: must have .vbak extension."
        )
    return filename


@router.get("/", response_model=List[BackupMetadata])
def list_backups(
    user: Annotated[ApiUser, Depends(get_current_user)],
    container: Annotated[DIContainer, Depends(get_container)]
):
    """List all available database backup archives."""
    backup_service = container.resolve(CompanyBackupService)
    try:
        return backup_service.list_backups()
    except Exception as exc:
        logger.exception("Failed to list backups.")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to retrieve backup archive list."
        )


@router.post("/", response_model=BackupMetadata, status_code=status.HTTP_201_CREATED)
def create_backup(
    user: Annotated[ApiUser, Depends(get_current_user)],
    container: Annotated[DIContainer, Depends(get_container)]
):
    """Create a new manual backup snapshot of the active database."""
    backup_service = container.resolve(CompanyBackupService)
    try:
        return backup_service.create_backup(backup_type="manual")
    except ServiceError as exc:
        logger.warning("Backup creation rejected: %s", exc)
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc))
    except Exception as exc:
        logger.exception("Unexpected error during backup creation.")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Backup creation failed due to an internal server error."
        )


@router.delete("/{filename}", status_code=status.HTTP_204_NO_CONTENT)
def delete_backup(
    filename: str,
    user: Annotated[ApiUser, Depends(get_current_user)],
    container: Annotated[DIContainer, Depends(get_container)]
):
    """Delete a specific backup archive file."""
    safe_filename = _sanitize_backup_filename(filename)
    backup_service = container.resolve(CompanyBackupService)
    try:
        backup_service.delete_backup(safe_filename)
    except ServiceError as exc:
        if "not found" in str(exc).lower():
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc))
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc))
    except Exception as exc:
        logger.exception("Failed to delete backup: %s", safe_filename)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to delete backup file."
        )


@router.post("/{filename}/restore", status_code=status.HTTP_200_OK)
def restore_backup(
    filename: str,
    payload: RestoreRequest,
    user: Annotated[ApiUser, Depends(get_current_user)],
    container: Annotated[DIContainer, Depends(get_container)]
):
    """Restore the active database from a verified backup archive."""
    if payload.confirmation_text != "RESTORE":
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Strict confirmation text 'RESTORE' is required to perform a restore operation."
        )

    safe_filename = _sanitize_backup_filename(filename)
    backup_service = container.resolve(CompanyBackupService)
    try:
        backup_service.restore_backup(safe_filename)
        return {"message": "Database restored successfully."}
    except ServiceError as exc:
        logger.warning("Restore operation rejected: %s", exc)
        if "not found" in str(exc).lower():
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc))
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc))
    except Exception as exc:
        logger.exception("Critical error during database restore.")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Database restore failed due to an internal server error."
        )


@router.get("/settings", response_model=BackupSettings)
def get_backup_settings(
    user: Annotated[ApiUser, Depends(get_current_user)],
    container: Annotated[DIContainer, Depends(get_container)]
):
    """Get current automatic backup settings."""
    setting_repo = container.resolve(SettingRepository)

    auto_enabled = setting_repo.get_value("auto_backup_enabled", "true").lower() == "true"
    frequency = setting_repo.get_value("backup_frequency", "daily")
    try:
        retention = int(setting_repo.get_value("backup_retention_count", "7"))
    except ValueError:
        retention = 7

    config = container.resolve(CompanyBackupService).config
    location = str(config.paths.backups_dir)

    return BackupSettings(
        automatic_backup_enabled=auto_enabled,
        frequency=frequency,
        retention_count=retention,
        backup_location=location,
    )


@router.put("/settings", response_model=BackupSettings)
def update_backup_settings(
    settings: BackupSettingsUpdate,
    user: Annotated[ApiUser, Depends(get_current_user)],
    container: Annotated[DIContainer, Depends(get_container)]
):
    """Update automatic backup configuration settings."""
    setting_repo = container.resolve(SettingRepository)

    if settings.automatic_backup_enabled is not None:
        val = "true" if settings.automatic_backup_enabled else "false"
        setting_repo.upsert(key="auto_backup_enabled", value=val, category="backup", value_type="bool")

    if settings.frequency is not None:
        if settings.frequency not in ("daily", "weekly"):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Frequency must be 'daily' or 'weekly'."
            )
        setting_repo.upsert(key="backup_frequency", value=settings.frequency, category="backup")

    if settings.retention_count is not None:
        if settings.retention_count < 1 or settings.retention_count > 30:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Retention count must be between 1 and 30."
            )
        setting_repo.upsert(
            key="backup_retention_count",
            value=str(settings.retention_count),
            category="backup",
            value_type="integer",
        )

    return get_backup_settings(user=user, container=container)
