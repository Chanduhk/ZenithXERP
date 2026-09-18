"""
Unit tests for CompanyBackupService.
Covers:
- Backup creation, metadata, checksum, quick_check
- Corrupted source, corrupted backup, malformed metadata, checksum mismatch
- Path traversal protection
- Retention and deletion
- Concurrency protection
- Temporary file cleanup
- Restore, pre-restore snapshots, rollback on failure, post-restore session usability
"""

import hashlib
import json
import os
import shutil
import sqlite3
import zipfile
from datetime import datetime, timedelta
from pathlib import Path
from unittest.mock import patch, MagicMock

import pytest

from app.config.app_config import AppConfig
from app.config.paths import AppPaths
from app.config.settings import AppSettings
from app.core.constants import AppConstants
from app.core.exceptions import ServiceError
from app.database.engine import create_engine_factory
from app.database.session import DatabaseSession
from app.services.backup_service import CompanyBackupService


@pytest.fixture
def backup_env(tmp_path):
    """Sets up an isolated test environment with dedicated database and backup paths."""
    test_root = tmp_path / "zenithx_test"
    test_root.mkdir()
    
    db_file = test_root / "data" / "zenithx.db"
    db_file.parent.mkdir(parents=True, exist_ok=True)
    
    backups_dir = test_root / "backups"
    backups_dir.mkdir(parents=True, exist_ok=True)
    
    temp_dir = test_root / "temp"
    temp_dir.mkdir(parents=True, exist_ok=True)
    
    # Initialize SQLite database with a sample schema and records
    with sqlite3.connect(str(db_file)) as conn:
        conn.execute("CREATE TABLE test_entity (id INTEGER PRIMARY KEY, name TEXT, value REAL);")
        conn.execute("INSERT INTO test_entity (name, value) VALUES ('Initial Item', 100.50);")
        conn.commit()

    engine = create_engine_factory(f"sqlite:///{db_file}", echo=False)
    db_session = DatabaseSession(engine)

    # Initialize isolated AppConfig
    settings = AppSettings(ENVIRONMENT="testing", DB_DRIVER="sqlite")
    paths = AppPaths(
        environment="testing",
        project_root=test_root,
        db_path_override=db_file,
    )
    paths._base_dir = test_root
    
    config = AppConfig.initialize_for_testing(settings=settings, paths=paths)
    config.paths._backups_dir = backups_dir
    config.paths._temp_dir = temp_dir
    
    service = CompanyBackupService(db_session=db_session)
    service._database_path = db_file
    service._backup_dir = backups_dir
    
    yield {
        "service": service,
        "db_file": db_file,
        "backups_dir": backups_dir,
        "temp_dir": temp_dir,
        "db_session": db_session,
        "engine": engine,
        "config": config,
    }

    db_session.close_all()
    engine.dispose()
    AppConfig.reset()


# ── Backup Creation Tests ──────────────────────────────────────────────────

def test_backup_creation_success(backup_env):
    service = backup_env["service"]
    backups_dir = backup_env["backups_dir"]

    metadata = service.create_backup(backup_type="manual")

    assert metadata.status == "valid"
    assert metadata.backup_type == "manual"
    assert metadata.filename.endswith(AppConstants.BACKUP_FILE_EXTENSION)
    assert (backups_dir / metadata.filename).exists()
    assert metadata.size_bytes > 0


def test_backup_metadata_and_checksum(backup_env):
    service = backup_env["service"]
    backups_dir = backup_env["backups_dir"]

    metadata = service.create_backup(backup_type="manual")
    backup_file = backups_dir / metadata.filename

    with zipfile.ZipFile(backup_file, "r") as zf:
        namelist = zf.namelist()
        assert "metadata.json" in namelist
        assert AppConstants.DB_FILENAME in namelist

        meta_content = json.loads(zf.read("metadata.json").decode("utf-8"))
        assert meta_content["filename"] == metadata.filename
        assert meta_content["application_version"] == AppConstants.VERSION_STRING
        assert meta_content["status"] == "valid"

        # Verify checksum matches database inside zip
        db_bytes = zf.read(AppConstants.DB_FILENAME)
        actual_checksum = hashlib.sha256(db_bytes).hexdigest()
        assert actual_checksum == metadata.checksum
        assert actual_checksum == meta_content["checksum"]


def test_backup_quick_check(backup_env):
    service = backup_env["service"]
    backups_dir = backup_env["backups_dir"]

    metadata = service.create_backup()
    backup_file = backups_dir / metadata.filename

    extract_path = backup_env["temp_dir"] / "check_db.sqlite"
    with zipfile.ZipFile(backup_file, "r") as zf:
        with open(extract_path, "wb") as f:
            f.write(zf.read(AppConstants.DB_FILENAME))

    assert service._check_sqlite_integrity(extract_path) is True


def test_backup_fails_if_source_missing(backup_env):
    service = backup_env["service"]
    service._database_path = backup_env["temp_dir"] / "nonexistent_source.db"

    with pytest.raises(ServiceError, match="does not exist"):
        service.create_backup()


def test_backup_fails_if_source_corrupt(backup_env):
    service = backup_env["service"]
    db_file = backup_env["db_file"]

    service._db_session.close_all()
    backup_env["engine"].dispose()

    # Corrupt the header of the SQLite database
    with open(db_file, "r+b") as f:
        f.seek(0)
        f.write(b"NOT_A_SQLITE_DATABASE_HEADER_DATA_CORRUPTION!!")

    with pytest.raises(ServiceError, match="validation failed|corrupt"):
        service.create_backup()


def test_temporary_file_cleanup_on_failure(backup_env):
    service = backup_env["service"]
    temp_dir = backup_env["temp_dir"]

    with patch("sqlite3.connect", side_effect=sqlite3.DatabaseError("Disk I/O failure")):
        with pytest.raises(ServiceError):
            service.create_backup()

    leftover = list(temp_dir.glob("backup_tmp_*"))
    assert len(leftover) == 0


# ── Security & Traversal Tests ─────────────────────────────────────────────

def test_path_traversal_protection_in_validate_filename(backup_env):
    service = backup_env["service"]

    traversal_payloads = [
        "../escape.vbak",
        "..\\escape.vbak",
        "../../etc/passwd.vbak",
        "sub/folder/backup.vbak",
        "/absolute/path/backup.vbak",
        "C:\\Windows\\System32\\backup.vbak",
        "backup\x00malicious.vbak",
        "normal_file.txt",
        "",
    ]

    for payload in traversal_payloads:
        with pytest.raises(ServiceError, match="Invalid backup filename|path traversal|must end with|non-empty string"):
            service._validate_filename(payload)


def test_zip_slip_protection_during_restore(backup_env):
    service = backup_env["service"]
    backups_dir = backup_env["backups_dir"]
    malicious_vbak = backups_dir / "malicious.vbak"

    with zipfile.ZipFile(malicious_vbak, "w") as zf:
        zf.writestr("../../escaped_file.txt", "evil data")
        zf.writestr("metadata.json", "{}")
        zf.writestr(AppConstants.DB_FILENAME, "dummy")

    with pytest.raises(ServiceError, match="Security violation|path traversal"):
        service.restore_backup("malicious.vbak")


# ── Listing & Retention Tests ──────────────────────────────────────────────

def test_list_backups_includes_corrupt_entries_gracefully(backup_env):
    service = backup_env["service"]
    backups_dir = backup_env["backups_dir"]

    # 1. Valid backup
    service.create_backup(backup_type="manual")

    # 2. Corrupt zip archive
    corrupt_file = backups_dir / "corrupted_archive.vbak"
    corrupt_file.write_bytes(b"THIS_IS_NOT_A_ZIP_ARCHIVE")

    # 3. Zip missing metadata.json
    missing_meta = backups_dir / "missing_meta.vbak"
    with zipfile.ZipFile(missing_meta, "w") as zf:
        zf.writestr("some_file.txt", "data")

    backups = service.list_backups()
    assert len(backups) == 3

    statuses = {b.filename: b.status for b in backups}
    assert statuses["corrupted_archive.vbak"] == "invalid"
    assert statuses["missing_meta.vbak"] == "invalid"


def test_cleanup_old_backups_retention(backup_env):
    service = backup_env["service"]
    backups_dir = backup_env["backups_dir"]

    # Create 5 automatic backups with distinct filenames
    auto_files = []
    for i in range(5):
        meta = service.create_backup(backup_type="automatic")
        path = backups_dir / meta.filename
        auto_files.append(path)
        
        # Read and re-save with distinct created_at dates
        with zipfile.ZipFile(path, "r") as zf:
            meta_dict = json.loads(zf.read("metadata.json").decode("utf-8"))
            db_bytes = zf.read(AppConstants.DB_FILENAME)
        
        meta_dict["created_at"] = (datetime.now() - timedelta(days=5 - i)).isoformat()
        with zipfile.ZipFile(path, "w") as zf:
            zf.writestr("metadata.json", json.dumps(meta_dict))
            zf.writestr(AppConstants.DB_FILENAME, db_bytes)

    assert len(auto_files) == 5

    # Also create 2 manual backups and 1 pre_restore backup
    service.create_backup(backup_type="manual")
    service.create_backup(backup_type="manual")
    service.create_backup(backup_type="pre_restore")

    # Retain only 2 automatic backups
    deleted = service.cleanup_old_backups(retention_count=2)
    assert deleted == 3

    # Verify current backups on disk
    remaining = service.list_backups()
    auto_remaining = [b for b in remaining if b.backup_type == "automatic"]
    manual_remaining = [b for b in remaining if b.backup_type == "manual"]
    pre_restore_remaining = [b for b in remaining if b.backup_type == "pre_restore"]

    assert len(auto_remaining) == 2
    assert len(manual_remaining) == 2
    assert len(pre_restore_remaining) == 1


def test_delete_backup(backup_env):
    service = backup_env["service"]
    backups_dir = backup_env["backups_dir"]

    meta = service.create_backup()
    assert (backups_dir / meta.filename).exists()

    service.delete_backup(meta.filename)
    assert not (backups_dir / meta.filename).exists()

    with pytest.raises(ServiceError, match="not found"):
        service.delete_backup(meta.filename)


# ── Restore & Rollback Tests ───────────────────────────────────────────────

def test_restore_success_and_data_integrity(backup_env):
    service = backup_env["service"]
    db_file = backup_env["db_file"]

    initial_backup = service.create_backup(backup_type="manual")

    # Modify live database: insert 2 new rows
    with sqlite3.connect(str(db_file)) as conn:
        conn.execute("INSERT INTO test_entity (name, value) VALUES ('Second Item', 200.00);")
        conn.execute("INSERT INTO test_entity (name, value) VALUES ('Third Item', 300.00);")
        conn.commit()

    with sqlite3.connect(str(db_file)) as conn:
        count = conn.execute("SELECT COUNT(*) FROM test_entity;").fetchone()[0]
        assert count == 3

    # Restore initial backup
    service.restore_backup(initial_backup.filename)

    # Verify live database restored to initial 1 row
    with sqlite3.connect(str(db_file)) as conn:
        count = conn.execute("SELECT COUNT(*) FROM test_entity;").fetchone()[0]
        assert count == 1
        name = conn.execute("SELECT name FROM test_entity WHERE id=1;").fetchone()[0]
        assert name == "Initial Item"

    # Verify automatic pre-restore backup was created
    all_backups = service.list_backups()
    pre_restore_backups = [b for b in all_backups if b.backup_type == "pre_restore"]
    assert len(pre_restore_backups) >= 1


def test_restore_fails_on_checksum_mismatch(backup_env):
    service = backup_env["service"]
    backups_dir = backup_env["backups_dir"]

    valid_backup = service.create_backup()
    backup_path = backups_dir / valid_backup.filename

    # Tamper with database.db inside the zip archive
    with zipfile.ZipFile(backup_path, "r") as zf:
        meta_bytes = zf.read("metadata.json")

    with zipfile.ZipFile(backup_path, "w") as zf:
        zf.writestr("metadata.json", meta_bytes)
        zf.writestr(AppConstants.DB_FILENAME, b"TAMPERED_DATABASE_PAYLOAD_HERE")

    with pytest.raises(ServiceError, match="checksum mismatch"):
        service.restore_backup(valid_backup.filename)


def test_restore_fails_on_corrupt_database(backup_env):
    service = backup_env["service"]
    backups_dir = backup_env["backups_dir"]

    corrupt_db_path = backup_env["temp_dir"] / "bad.db"
    corrupt_db_path.write_bytes(b"INVALID_SQLITE_DATA_THAT_FAILS_CHECKSUM")
    hasher = hashlib.sha256(corrupt_db_path.read_bytes()).hexdigest()

    meta_dict = {
        "filename": "corrupt_db.vbak",
        "backup_type": "manual",
        "size_bytes": corrupt_db_path.stat().st_size,
        "created_at": datetime.now().isoformat(),
        "application_version": AppConstants.VERSION_STRING,
        "checksum": hasher,
        "status": "valid",
        "validation_error": None
    }

    corrupt_vbak = backups_dir / "corrupt_db.vbak"
    with zipfile.ZipFile(corrupt_vbak, "w") as zf:
        zf.writestr("metadata.json", json.dumps(meta_dict))
        zf.write(corrupt_db_path, arcname=AppConstants.DB_FILENAME)

    with pytest.raises(ServiceError, match="Candidate backup database is invalid"):
        service.restore_backup("corrupt_db.vbak")


def test_rollback_on_failed_post_restore_validation(backup_env):
    service = backup_env["service"]
    db_file = backup_env["db_file"]

    backup = service.create_backup()

    # Modify live DB
    with sqlite3.connect(str(db_file)) as conn:
        conn.execute("INSERT INTO test_entity (name, value) VALUES ('Rollback Preserved', 999);")
        conn.commit()

    # Patch _check_sqlite_integrity to fail specifically on post-restore check (the live database path)
    original_check = service._check_sqlite_integrity

    def mock_check(path: Path) -> bool:
        if path.resolve() == db_file.resolve():
            # Fail post-restore validation
            return False
        return original_check(path)

    with patch.object(service, "_check_sqlite_integrity", side_effect=mock_check):
        with pytest.raises(ServiceError, match="Post-restore validation failed|Rolled back"):
            service.restore_backup(backup.filename)

    # Ensure live database was rolled back and preserves previous state
    with sqlite3.connect(str(db_file)) as conn:
        row = conn.execute("SELECT name FROM test_entity WHERE value=999;").fetchone()
        assert row is not None
        assert row[0] == "Rollback Preserved"


def test_database_session_usable_after_restore(backup_env):
    service = backup_env["service"]
    db_session = backup_env["db_session"]

    backup = service.create_backup()
    service.restore_backup(backup.filename)

    with db_session.session() as session:
        from sqlalchemy import text
        res = session.execute(text("SELECT COUNT(*) FROM test_entity;")).scalar()
        assert res == 1


# ── Concurrency Tests ──────────────────────────────────────────────────────

def test_concurrent_backup_protection(backup_env):
    service = backup_env["service"]

    with service._thread_lock:
        with pytest.raises(ServiceError, match="Another backup or restore operation is already in progress"):
            service.create_backup()


def test_concurrent_restore_protection(backup_env):
    service = backup_env["service"]
    backup = service.create_backup()

    with service._thread_lock:
        with pytest.raises(ServiceError, match="Another backup or restore operation is already in progress"):
            service.restore_backup(backup.filename)
