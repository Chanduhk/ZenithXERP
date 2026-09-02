"""
ZenithX ERP — Logging System

Provides a ``LoggerFactory`` for consistent logger creation, custom
formatters for structured (JSON) and human-readable (colored) output,
and rotating file handlers.
"""

from app.logging.logger import LoggerFactory, setup_logging

__all__ = ["LoggerFactory", "setup_logging"]
