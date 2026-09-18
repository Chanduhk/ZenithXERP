"""
ZenithX ERP - Backup Schemas
"""

from datetime import datetime
from typing import Optional, List
from pydantic import BaseModel, Field


class BackupMetadata(BaseModel):
    filename: str = Field(..., description="Name of the backup file")
    backup_type: str = Field(..., description="manual, automatic, pre_restore, migration")
    size_bytes: int = Field(..., description="Size of the backup file in bytes")
    created_at: datetime = Field(..., description="When the backup was created")
    application_version: str = Field(..., description="Version of ZenithX ERP")
    checksum: str = Field(..., description="SHA-256 checksum of the SQLite database file")
    status: str = Field(..., description="valid, invalid")
    validation_error: Optional[str] = Field(None, description="Error message if validation failed")


class BackupSettings(BaseModel):
    automatic_backup_enabled: bool = Field(True, description="Whether automatic backups are enabled")
    frequency: str = Field("daily", description="Backup frequency (daily, weekly)")
    retention_count: int = Field(7, description="Number of automatic backups to retain")
    backup_location: str = Field(..., description="Directory where backups are stored")


class BackupSettingsUpdate(BaseModel):
    automatic_backup_enabled: Optional[bool] = None
    frequency: Optional[str] = None
    retention_count: Optional[int] = None
    backup_location: Optional[str] = None


class RestoreRequest(BaseModel):
    confirmation_text: str = Field(..., description="Must be exactly 'RESTORE'")
