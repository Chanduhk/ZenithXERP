"""
ZenithX ERP — Database Layer Tests
"""

from __future__ import annotations

import pytest

from app.core.result import PaginatedResult, Result
from app.database.base_entity import BaseEntity
from app.models.company import Company
from app.models.role import Role
from app.models.setting import AppSetting
from app.models.user import User


class TestBaseEntity:
    """Tests for the BaseEntity and its core fields and methods."""

    def test_tables_created(self, db_engine):
        """All model tables should be created in the database."""
        table_names = BaseEntity.metadata.tables.keys()
        assert "users" in table_names
        assert "companies" in table_names
        assert "roles" in table_names
        assert "permissions" in table_names
        assert "role_permissions" in table_names
        assert "user_companies" in table_names
        assert "audit_logs" in table_names
        assert "app_settings" in table_names
        assert "licenses" in table_names
        assert "documents" in table_names
        assert "notifications" in table_names
        assert "sync_metadata" in table_names

    def test_to_dict(self, db_session):
        """to_dict should serialize all columns."""
        role = Role(name="test_role", display_name="Test Role")
        with db_session.session() as session:
            session.add(role)
            session.flush()
            session.refresh(role)
            d = role.to_dict()
            assert d["name"] == "test_role"
            assert d["display_name"] == "Test Role"
            assert "id" in d
            assert "created_at" in d

    def test_update_from_dict(self, db_session):
        """update_from_dict should update allowed fields only."""
        role = Role(name="original", display_name="Original")
        with db_session.session() as session:
            session.add(role)
            session.flush()
            session.refresh(role)
            original_id = role.id
            role.update_from_dict({"name": "updated", "id": "hacked"})
            assert role.name == "updated"
            assert role.id == original_id  # Protected field


class TestUserRepository:
    """Tests for the UserRepository."""

    def _make_user(self, username: str = "testuser", email: str = "test@example.com") -> User:
        return User(
            username=username,
            email=email,
            first_name="Test",
            last_name="User",
        )

    def test_create_user(self, user_repo):
        user = self._make_user()
        created = user_repo.create(user)
        assert created.id is not None
        assert created.username == "testuser"

    def test_get_by_id(self, user_repo):
        user = self._make_user()
        created = user_repo.create(user)
        found = user_repo.get_by_id(created.id)
        assert found is not None
        assert found.username == "testuser"


    def test_find_by_username(self, user_repo):
        user_repo.create(self._make_user())
        found = user_repo.find_by_username("TESTUSER")  # Case-insensitive
        assert found is not None
        assert found.username == "testuser"

    def test_find_by_email(self, user_repo):
        user_repo.create(self._make_user())
        found = user_repo.find_by_email("TEST@EXAMPLE.COM")
        assert found is not None

    def test_username_exists(self, user_repo):
        user_repo.create(self._make_user())
        assert user_repo.username_exists("testuser") is True
        assert user_repo.username_exists("nonexistent") is False

    def test_soft_delete(self, user_repo):
        user = user_repo.create(self._make_user())
        assert user_repo.soft_delete(user.id) is True
        assert user_repo.get_by_id(user.id) is None  # Hidden from normal queries
        assert user_repo.get_by_id(user.id, include_deleted=True) is not None

    def test_restore(self, user_repo):
        user = user_repo.create(self._make_user())
        user_repo.soft_delete(user.id)
        assert user_repo.restore(user.id) is True
        assert user_repo.get_by_id(user.id) is not None

    def test_paginated_get_all(self, user_repo):
        for i in range(10):
            user_repo.create(self._make_user(
                username=f"user{i}", email=f"user{i}@example.com"
            ))
        result = user_repo.get_all(page=1, per_page=3)
        assert isinstance(result, PaginatedResult)
        assert len(result.items) == 3
        assert result.total == 10
        assert result.total_pages == 4
        assert result.has_next is True

    def test_count(self, user_repo):
        for i in range(5):
            user_repo.create(self._make_user(
                username=f"user{i}", email=f"user{i}@example.com"
            ))
        assert user_repo.count() == 5


class TestCompanyRepository:
    """Tests for the CompanyRepository."""

    def _make_company(self, name: str = "Test Corp") -> Company:
        return Company(name=name, business_type="private_limited")

    def test_create_company(self, company_repo):
        company = self._make_company()
        created = company_repo.create(company)
        assert created.id is not None
        assert created.name == "Test Corp"

    def test_find_by_gstin(self, company_repo):
        company = Company(name="GST Co", business_type="llp", gstin="29ABCDE1234F1Z5")
        company_repo.create(company)
        found = company_repo.find_by_gstin("29ABCDE1234F1Z5")
        assert found is not None
        assert found.name == "GST Co"


class TestSettingRepository:
    """Tests for the SettingRepository."""

    def test_upsert_creates_new(self, setting_repo):
        setting = setting_repo.upsert("test_key", "test_value", category="general")
        assert setting.id is not None
        assert setting.key == "test_key"
        assert setting.value == "test_value"

    def test_upsert_updates_existing(self, setting_repo):
        setting_repo.upsert("test_key", "original")
        setting_repo.upsert("test_key", "updated")
        found = setting_repo.get_by_key("test_key")
        assert found is not None
        assert found.value == "updated"

    def test_get_value_with_default(self, setting_repo):
        value = setting_repo.get_value("nonexistent", default="fallback")
        assert value == "fallback"

    def test_get_by_category(self, setting_repo):
        setting_repo.upsert("key1", "val1", category="appearance")
        setting_repo.upsert("key2", "val2", category="appearance")
        setting_repo.upsert("key3", "val3", category="security")
        results = setting_repo.get_by_category("appearance")
        assert len(results) == 2


class TestResult:
    """Tests for the Result[T] pattern."""

    def test_ok_result(self):
        result = Result.ok(42)
        assert result.is_success is True
        assert result.is_failure is False
        assert result.value == 42
        assert bool(result) is True

    def test_fail_result(self):
        result = Result.fail("Something went wrong", error_code="ERR_001")
        assert result.is_success is False
        assert result.is_failure is True
        assert result.error == "Something went wrong"
        assert result.error_code == "ERR_001"
        assert bool(result) is False

    def test_value_raises_on_failure(self):
        result = Result.fail("error")
        with pytest.raises(ValueError):
            _ = result.value

    def test_value_or_none(self):
        ok = Result.ok(42)
        fail = Result.fail("error")
        assert ok.value_or_none == 42
        assert fail.value_or_none is None

    def test_value_or_default(self):
        fail = Result.fail("error")
        assert fail.value_or(0) == 0

    def test_map(self):
        result = Result.ok(5).map(lambda x: x * 2)
        assert result.value == 10

    def test_map_propagates_failure(self):
        result = Result.fail("error").map(lambda x: x * 2)
        assert result.is_failure
        assert result.error == "error"

    def test_flat_map(self):
        result = Result.ok(5).flat_map(lambda x: Result.ok(x + 1))
        assert result.value == 6

    def test_to_dict(self):
        result = Result.ok(42)
        d = result.to_dict()
        assert d["success"] is True


class TestPaginatedResult:
    """Tests for PaginatedResult."""

    def test_pagination_metadata(self):
        result = PaginatedResult(items=[1, 2, 3], total=10, page=1, per_page=3)
        assert result.total_pages == 4
        assert result.has_next is True
        assert result.has_previous is False
        assert result.is_empty is False

    def test_last_page(self):
        result = PaginatedResult(items=[10], total=10, page=4, per_page=3)
        assert result.has_next is False
        assert result.has_previous is True
