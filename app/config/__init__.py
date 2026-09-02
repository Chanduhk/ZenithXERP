"""
ZenithX ERP — Configuration System

Provides ``AppSettings``, ``AppPaths``, and ``AppConfig`` for environment-
variable-backed, type-safe configuration.
"""

from app.config.app_config import AppConfig
from app.config.paths import AppPaths
from app.config.settings import AppSettings

__all__ = ["AppConfig", "AppPaths", "AppSettings"]
