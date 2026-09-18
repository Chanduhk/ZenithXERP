"""
ZenithX ERP - Database backup and restore service.
Production-hardened with SQLite safe streaming, atomic operations,
checksum integrity, pre-restore snapshots, rollback protection,
and cross-process + thread concurrency safety.
"""

from __future__ import annotations

import hashlib
import json
import logging
import os
import shutil
import sqlite3
import sys
import threading
import zipfile
from contextlib import contextmanager
from datetime import datetime
from pathlib import Path
from typing import Generator, List, Optional

from app.config.app_config import AppConfig
from app.core.constants import AppConstants
from app.core.exceptions import ServiceError
from app.database.session import DatabaseSession
from app.schemas.backup import BackupMetadata

logger = logging.getLogger(__name__)


class CompanyBackupService:
    """Creates and restores safe SQLite database backups with .vbak packaging."""

    _thread_lock = threading.Lock()

    def __init__(self, db_session: Optional[DatabaseSession] = None) -> None:
        self.config = AppConfig.get_instance()
        paths = self.config.paths
        self._database_path = paths.database_file
        self._backup_dir = paths.backups_dir
        self._db_session = db_session
        self._app_version = AppConstants.VERSION_STRING

    def _validate_filename(self, filename: str) -> Path:
        """Validate filename to prevent path traversal and ensure proper format."""
        if not filename or not isinstance(filename, str):
            raise ServiceError("Backup filename must be a non-empty string.")

        # Check for path traversal characters
        if ".." in filename or "/" in filename or "\\" in filename or "\x00" in filename:
            raise ServiceError("Invalid backup filename: path traversal characters detected.")

        if Path(filename).name != filename:
            raise ServiceError("Invalid backup filename.")

        if not filename.endswith(AppConstants.BACKUP_FILE_EXTENSION):
            raise ServiceError(f"Backup filename must end with '{AppConstants.BACKUP_FILE_EXTENSION}'.")

        target = (self._backup_dir / filename).resolve()
        backup_dir_resolved = self._backup_dir.resolve()
        try:
            target.relative_to(backup_dir_resolved)
        except ValueError:
            raise ServiceError("Access denied: path traversal detected.")

        return target

    def _check_sqlite_integrity(self, path: Path) -> bool:
        """Execute PRAGMA quick_check to verify database integrity."""
        conn = None
        try:
            conn = sqlite3.connect(str(path))
            result = conn.execute("PRAGMA quick_check").fetchone()
            return bool(result and result[0] == "ok")
        except Exception as exc:
            logger.warning("PRAGMA quick_check failed on %s: %s", path.name, exc)
            return False
        finally:
            if conn is not None:
                try:
                    conn.close()
                except Exception:
                    pass

    @contextmanager
    def _acquire_lock(self) -> Generator[None, None, None]:
        """Acquire both process-level file lock and thread-level lock."""
        acquired_thread = self._thread_lock.acquire(blocking=False)
        if not acquired_thread:
            raise ServiceError("Another backup or restore operation is already in progress.")

        self._backup_dir.mkdir(parents=True, exist_ok=True)
        lock_file_path = self._backup_dir / ".backup.lock"
        lock_fd: Optional[int] = None

        try:
            try:
                lock_fd = os.open(str(lock_file_path), os.O_CREAT | os.O_RDWR, 0o600)
                if sys.platform == "win32":
                    import msvcrt
                    try:
                        msvcrt.locking(lock_fd, msvcrt.LK_NBLCK, 1)
                    except (OSError, IOError) as exc:
                        raise ServiceError("Another backup or restore operation is already in progress.") from exc
                else:
                    import fcntl
                    try:
                        fcntl.flock(lock_fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
                    except (OSError, IOError) as exc:
                        raise ServiceError("Another backup or restore operation is already in progress.") from exc
            except (OSError, IOError) as exc:
                if isinstance(exc, ServiceError):
                    raise
                logger.warning("Could not obtain OS file lock: %s", exc)

            yield
        finally:
            if lock_fd is not None:
                try:
                    if sys.platform == "win32":
                        import msvcrt
                        try:
                            os.lseek(lock_fd, 0, os.SEEK_SET)
                            msvcrt.locking(lock_fd, msvcrt.LK_UNLCK, 1)
                        except Exception:
                            pass
                    else:
                        import fcntl
                        try:
                            fcntl.flock(lock_fd, fcntl.LOCK_UN)
                        except Exception:
                            pass
                    os.close(lock_fd)
                except Exception:
                    pass
            self._thread_lock.release()

    def list_backups(self) -> List[BackupMetadata]:
        """List all available backups in the backup directory."""
        backups: List[BackupMetadata] = []
        if not self._backup_dir.exists():
            return backups

        for path in self._backup_dir.glob(f"*{AppConstants.BACKUP_FILE_EXTENSION}"):
            try:
                with zipfile.ZipFile(path, "r") as zf:
                    if "metadata.json" in zf.namelist():
                        meta_bytes = zf.read("metadata.json")
                        meta_dict = json.loads(meta_bytes.decode("utf-8"))
                        meta_dict["filename"] = path.name
                        meta_dict["size_bytes"] = path.stat().st_size
                        backups.append(BackupMetadata(**meta_dict))
                    else:
                        backups.append(BackupMetadata(
                            filename=path.name,
                            backup_type="manual",
                            size_bytes=path.stat().st_size,
                            created_at=datetime.fromtimestamp(path.stat().st_mtime),
                            application_version="unknown",
                            checksum="",
                            status="invalid",
                            validation_error="Missing metadata.json in archive",
                        ))
            except Exception as exc:
                logger.warning("Corrupt backup archive detected: %s (%s)", path.name, exc)
                backups.append(BackupMetadata(
                    filename=path.name,
                    backup_type="manual",
                    size_bytes=path.stat().st_size if path.exists() else 0,
                    created_at=datetime.fromtimestamp(path.stat().st_mtime) if path.exists() else datetime.now(),
                    application_version="unknown",
                    checksum="",
                    status="invalid",
                    validation_error=f"Corrupted archive: {str(exc)}",
                ))

        # Sort newest first
        backups.sort(key=lambda x: x.created_at, reverse=True)
        return backups

    def create_backup(self, backup_type: str = "manual") -> BackupMetadata:
        """Create an atomic, consistent backup of the active SQLite database."""
        with self._acquire_lock():
            return self._create_backup_internal(backup_type=backup_type)

    def _create_backup_internal(self, backup_type: str = "manual") -> BackupMetadata:
        """Internal backup creation logic assuming lock is held."""
        if not self._database_path.exists():
            raise ServiceError("The database file does not exist yet. Initialize database before backing up.")

        # 1. Validate live source database before starting
        if not self._check_sqlite_integrity(self._database_path):
            raise ServiceError("Source database validation failed: database appears corrupted.")

        timestamp = datetime.now()
        timestamp_str = timestamp.strftime("%Y%m%d_%H%M%S")
        self._backup_dir.mkdir(parents=True, exist_ok=True)

        # Handle duplicate timestamps cleanly
        base_name = f"backup_{backup_type}_{timestamp_str}"
        filename = f"{base_name}{AppConstants.BACKUP_FILE_EXTENSION}"
        destination = self._backup_dir / filename
        counter = 1
        while destination.exists():
            filename = f"{base_name}_{counter}{AppConstants.BACKUP_FILE_EXTENSION}"
            destination = self._backup_dir / filename
            counter += 1

        temp_dir = self.config.paths.temp_dir / f"backup_tmp_{timestamp_str}_{os.getpid()}_{counter}"
        temp_dir.mkdir(parents=True, exist_ok=True)

        temp_db = temp_dir / AppConstants.DB_FILENAME
        temp_meta = temp_dir / "metadata.json"
        temp_zip = temp_dir / filename

        source_conn = None
        target_conn = None

        try:
            # 2. SQLite safe backup streaming with explicit connection cleanup
            source_conn = sqlite3.connect(str(self._database_path))
            target_conn = sqlite3.connect(str(temp_db))
            source_conn.backup(target_conn)
            target_conn.close()
            target_conn = None
            source_conn.close()
            source_conn = None

            # 3. PRAGMA quick_check on target database
            if not self._check_sqlite_integrity(temp_db):
                raise ServiceError("Backup validation failed: target database failed quick_check.")

            # 4. SHA-256 Checksum
            hasher = hashlib.sha256()
            with open(temp_db, "rb") as f:
                for chunk in iter(lambda: f.read(65536), b""):
                    hasher.update(chunk)
            checksum = hasher.hexdigest()

            # 5. Metadata creation
            metadata = BackupMetadata(
                filename=filename,
                backup_type=backup_type,
                size_bytes=temp_db.stat().st_size,
                created_at=timestamp,
                application_version=self._app_version,
                checksum=checksum,
                status="valid",
                validation_error=None,
            )
            with open(temp_meta, "w", encoding="utf-8") as f:
                f.write(metadata.model_dump_json(indent=2))

            # 6. Package into .vbak in temp_dir first
            with zipfile.ZipFile(
                temp_zip,
                "w",
                compression=zipfile.ZIP_DEFLATED,
                compresslevel=AppConstants.BACKUP_COMPRESSION_LEVEL,
            ) as zf:
                zf.write(temp_db, arcname=AppConstants.DB_FILENAME)
                zf.write(temp_meta, arcname="metadata.json")

            # 7. Atomically move/copy into destination
            shutil.copy2(temp_zip, destination)
            metadata.size_bytes = destination.stat().st_size

            logger.info("Database backup created successfully: %s", filename)
            return metadata

        except Exception as exc:
            if destination.exists():
                destination.unlink(missing_ok=True)
            logger.exception("Database backup creation failed.")
            if isinstance(exc, ServiceError):
                raise
            raise ServiceError(f"Database backup failed: {str(exc)}") from exc
        finally:
            if target_conn is not None:
                try:
                    target_conn.close()
                except Exception:
                    pass
            if source_conn is not None:
                try:
                    source_conn.close()
                except Exception:
                    pass
            if temp_dir.exists():
                shutil.rmtree(temp_dir, ignore_errors=True)

    def restore_backup(self, filename: str) -> None:
        """Restore the database from a .vbak backup file with rollback safety."""
        with self._acquire_lock():
            source = self._validate_filename(filename)
            if not source.exists():
                raise ServiceError(f"Backup file not found: {filename}")

            temp_dir = self.config.paths.temp_dir / f"restore_tmp_{datetime.now().strftime('%Y%m%d_%H%M%S')}_{os.getpid()}"
            temp_dir.mkdir(parents=True, exist_ok=True)

            rollback_snapshot_path: Optional[Path] = None

            try:
                # 1. Extract and Verify Backup Archive
                try:
                    with zipfile.ZipFile(source, "r") as zf:
                        namelist = zf.namelist()
                        if "metadata.json" not in namelist or AppConstants.DB_FILENAME not in namelist:
                            raise ServiceError("Invalid backup format: missing required files in archive.")

                        # Zip slip protection
                        for member in zf.infolist():
                            member_path = (temp_dir / member.filename).resolve()
                            try:
                                member_path.relative_to(temp_dir.resolve())
                            except ValueError:
                                raise ServiceError("Security violation: path traversal detected in backup archive.")
                            zf.extract(member, temp_dir)
                except zipfile.BadZipFile as exc:
                    raise ServiceError(f"Corrupted backup archive: {exc}") from exc

                temp_db = temp_dir / AppConstants.DB_FILENAME
                temp_meta = temp_dir / "metadata.json"

                # 2. Validate metadata.json
                try:
                    with open(temp_meta, "r", encoding="utf-8") as f:
                        meta_dict = json.load(f)
                    metadata = BackupMetadata(**meta_dict)
                except Exception as exc:
                    raise ServiceError(f"Invalid backup metadata: {exc}") from exc

                # 3. SHA-256 Checksum validation
                hasher = hashlib.sha256()
                with open(temp_db, "rb") as f:
                    for chunk in iter(lambda: f.read(65536), b""):
                        hasher.update(chunk)
                computed_checksum = hasher.hexdigest()

                if computed_checksum != metadata.checksum:
                    raise ServiceError(
                        f"Backup validation failed: checksum mismatch (expected {metadata.checksum[:8]}, computed {computed_checksum[:8]})."
                    )

                # 4. PRAGMA quick_check on candidate database
                if not self._check_sqlite_integrity(temp_db):
                    raise ServiceError("Candidate backup database is invalid: quick_check failed.")

                # 5. Pre-Restore Safety Snapshot & Rollback Preparation
                if self._database_path.exists():
                    timestamp_str = datetime.now().strftime("%Y%m%d_%H%M%S")
                    rollback_snapshot_path = temp_dir / f"live_pre_restore_{timestamp_str}.db"

                    live_conn = None
                    rb_conn = None
                    try:
                        live_conn = sqlite3.connect(str(self._database_path))
                        rb_conn = sqlite3.connect(str(rollback_snapshot_path))
                        live_conn.backup(rb_conn)
                    finally:
                        if rb_conn is not None:
                            try:
                                rb_conn.close()
                            except Exception:
                                pass
                        if live_conn is not None:
                            try:
                                live_conn.close()
                            except Exception:
                                pass

                    # Create pre_restore .vbak archive in backups directory
                    try:
                        self._create_backup_internal(backup_type="pre_restore")
                    except Exception as exc:
                        logger.warning("Failed to create full pre-restore .vbak, but rollback snapshot secured: %s", exc)

                # 6. Flush WAL and safely close database sessions and dispose connection pool
                try:
                    checkpoint_conn = sqlite3.connect(str(self._database_path))
                    try:
                        checkpoint_conn.execute("PRAGMA wal_checkpoint(TRUNCATE);")
                    finally:
                        checkpoint_conn.close()
                except Exception:
                    pass

                if self._db_session:
                    self._db_session.close_all()

                # 7. Remove or truncate stale WAL and SHM files
                wal_path = self._database_path.with_suffix(self._database_path.suffix + "-wal")
                shm_path = self._database_path.with_suffix(self._database_path.suffix + "-shm")
                for extra_path in (wal_path, shm_path):
                    if extra_path.exists():
                        try:
                            extra_path.unlink()
                        except OSError:
                            try:
                                with open(extra_path, "wb") as f:
                                    pass
                            except OSError:
                                pass

                # 8. Replace live database file
                self._database_path.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(str(temp_db), str(self._database_path))

                # 9. Post-restore live validation
                if not self._check_sqlite_integrity(self._database_path):
                    logger.warning("Post-restore validation failed. Initiating immediate rollback...")
                    if rollback_snapshot_path and rollback_snapshot_path.exists():
                        shutil.copy2(str(rollback_snapshot_path), str(self._database_path))
                        raise ServiceError("Post-restore validation failed. Rolled back to pre-restore state.")
                    raise ServiceError("Post-restore validation failed and rollback snapshot unavailable.")

                logger.info("Database restored successfully from %s.", filename)

            except Exception as exc:
                logger.exception("Database restore operation failed.")
                if rollback_snapshot_path and rollback_snapshot_path.exists():
                    try:
                        shutil.copy2(str(rollback_snapshot_path), str(self._database_path))
                        logger.info("Successfully rolled back database to pre-restore state.")
                    except Exception as rb_exc:
                        logger.critical("CRITICAL: Failed to rollback database to pre-restore state: %s", rb_exc)
                if isinstance(exc, ServiceError):
                    raise
                raise ServiceError(f"Database restore failed: {str(exc)}") from exc
            finally:
                if self._db_session:
                    self._db_session.close_all()
                if temp_dir.exists():
                    shutil.rmtree(temp_dir, ignore_errors=True)

    def delete_backup(self, filename: str) -> None:
        """Delete a specific backup file safely."""
        with self._acquire_lock():
            path = self._validate_filename(filename)
            if not path.exists():
                raise ServiceError(f"Backup file not found: {filename}")
            try:
                path.unlink()
                logger.info("Deleted backup file: %s", filename)
            except OSError as exc:
                logger.exception("Failed to delete backup file: %s", filename)
                raise ServiceError(f"Failed to delete backup file: {exc}") from exc

    def cleanup_old_backups(self, retention_count: int) -> int:
        """Keep only the latest `retention_count` automatic backups."""
        if retention_count < 1:
            retention_count = 1

        with self._acquire_lock():
            backups = []
            for path in self._backup_dir.glob(f"*{AppConstants.BACKUP_FILE_EXTENSION}"):
                try:
                    with zipfile.ZipFile(path, "r") as zf:
                        if "metadata.json" in zf.namelist():
                            meta_dict = json.loads(zf.read("metadata.json").decode("utf-8"))
                            if meta_dict.get("backup_type") == "automatic":
                                backups.append((path, datetime.fromisoformat(meta_dict["created_at"])))
                except Exception:
                    pass

            # Sort newest first
            backups.sort(key=lambda x: x[1], reverse=True)
            deleted_count = 0

            # Delete older backups exceeding retention
            for path, _ in backups[retention_count:]:
                try:
                    path.unlink()
                    deleted_count += 1
                    logger.info("Pruned old automatic backup: %s", path.name)
                except OSError:
                    logger.exception("Failed to prune old backup: %s", path.name)

            return deleted_count
