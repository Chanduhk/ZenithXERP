"""
ZenithX ERP — Application-Wide Constants

Centralizes all magic numbers and literal values used throughout the
application. Every module MUST reference values from this file instead of
using inline literals.

Usage:
    from app.core.constants import AppConstants
    if attempts > AppConstants.MAX_LOGIN_ATTEMPTS: ...
"""

from __future__ import annotations


class AppConstants:
    """Immutable application-wide constants.

    This class is not meant to be instantiated. Access values directly
    via ``AppConstants.CONSTANT_NAME``.
    """

    # ── Application Metadata ────────────────────────────────────────────
    APP_NAME: str = "ZenithX ERP"
    APP_DISPLAY_NAME: str = "ZenithX ERP"
    APP_AUTHOR: str = "ZenithX ERP"
    APP_WEBSITE: str = "https://zenithxerp.com"
    APP_SUPPORT_EMAIL: str = "support@zenithxerp.com"
    APP_IDENTIFIER: str = "com.zenithx.smarterp"
    APP_REGISTRY_KEY: str = r"Software\ZenithXERP\SmartERP"

    # ── Version ─────────────────────────────────────────────────────────
    VERSION_MAJOR: int = 1
    VERSION_MINOR: int = 0
    VERSION_PATCH: int = 0
    VERSION_STRING: str = f"{VERSION_MAJOR}.{VERSION_MINOR}.{VERSION_PATCH}"
    BUILD_NUMBER: int = 1

    # ── Authentication ──────────────────────────────────────────────────
    MAX_LOGIN_ATTEMPTS: int = 5
    LOCKOUT_DURATION_MINUTES: int = 30
    MIN_PASSWORD_LENGTH: int = 8
    MAX_PASSWORD_LENGTH: int = 128
    MIN_USERNAME_LENGTH: int = 3
    MAX_USERNAME_LENGTH: int = 50
    PASSWORD_REQUIRE_UPPERCASE: bool = True
    PASSWORD_REQUIRE_LOWERCASE: bool = True
    PASSWORD_REQUIRE_DIGIT: bool = True
    PASSWORD_REQUIRE_SPECIAL: bool = True
    PASSWORD_SPECIAL_CHARACTERS: str = "!@#$%^&*()_+-=[]{}|;':\",./<>?"

    # ── OTP ─────────────────────────────────────────────────────────────
    OTP_LENGTH: int = 6
    OTP_EXPIRY_MINUTES: int = 10
    OTP_MAX_ATTEMPTS: int = 3
    OTP_RESEND_COOLDOWN_SECONDS: int = 60

    # ── Tokens ──────────────────────────────────────────────────────────
    TOKEN_LENGTH: int = 64
    REFRESH_TOKEN_LENGTH: int = 128
    VERIFICATION_TOKEN_LENGTH: int = 64

    # ── Session ─────────────────────────────────────────────────────────
    DEFAULT_SESSION_TIMEOUT_MINUTES: int = 30
    MAX_CONCURRENT_SESSIONS: int = 5
    SESSION_REFRESH_THRESHOLD_MINUTES: int = 5

    # ── Database ────────────────────────────────────────────────────────
    DB_FILENAME: str = "zenithx.db"
    DB_POOL_SIZE: int = 5
    DB_MAX_OVERFLOW: int = 10
    DB_POOL_TIMEOUT_SECONDS: int = 30
    DB_POOL_RECYCLE_SECONDS: int = 3600
    QUERY_PAGE_SIZE_DEFAULT: int = 25
    QUERY_PAGE_SIZE_MAX: int = 100

    # ── File System ─────────────────────────────────────────────────────
    APP_DATA_FOLDER: str = "ZenithXERP"
    DATA_SUBFOLDER: str = "data"
    DATABASE_SUBFOLDER: str = "database"
    DRAFTS_SUBFOLDER: str = "drafts"
    CONFIG_SUBFOLDER: str = "config"
    SETTINGS_SUBFOLDER: str = "settings"
    LOGOS_SUBFOLDER: str = "logos"
    EXPORTS_SUBFOLDER: str = "exports"
    LOGS_SUBFOLDER: str = "logs"
    BACKUPS_SUBFOLDER: str = "backups"
    TEMP_SUBFOLDER: str = "temp"
    PLUGINS_SUBFOLDER: str = "plugins"
    DOCUMENTS_SUBFOLDER: str = "documents"
    UPLOADS_SUBFOLDER: str = "uploads"
    CACHE_SUBFOLDER: str = "cache"

    # ── File Uploads ────────────────────────────────────────────────────
    MAX_FILE_SIZE_MB: int = 50
    MAX_FILE_SIZE_BYTES: int = MAX_FILE_SIZE_MB * 1024 * 1024
    MAX_LOGO_SIZE_MB: int = 5
    MAX_LOGO_SIZE_BYTES: int = MAX_LOGO_SIZE_MB * 1024 * 1024
    MAX_SIGNATURE_SIZE_MB: int = 2
    MAX_SIGNATURE_SIZE_BYTES: int = MAX_SIGNATURE_SIZE_MB * 1024 * 1024
    SUPPORTED_IMAGE_FORMATS: tuple[str, ...] = (
        ".png", ".jpg", ".jpeg", ".bmp", ".ico", ".svg",
    )
    SUPPORTED_DOCUMENT_FORMATS: tuple[str, ...] = (
        ".pdf", ".doc", ".docx", ".xls", ".xlsx", ".csv",
        ".txt", ".rtf", ".odt", ".ods",
    )
    SUPPORTED_ARCHIVE_FORMATS: tuple[str, ...] = (".zip", ".rar", ".7z")
    SUPPORTED_CAD_FORMATS: tuple[str, ...] = (".dwg", ".dxf", ".dwf")
    SUPPORTED_VIDEO_FORMATS: tuple[str, ...] = (".mp4", ".avi", ".mkv", ".mov")

    # ── PDF / Printing ──────────────────────────────────────────────────
    PDF_DEFAULT_FONT: str = "Helvetica"
    PDF_DEFAULT_FONT_SIZE: int = 10
    PDF_HEADER_FONT_SIZE: int = 14
    PDF_TITLE_FONT_SIZE: int = 18
    PDF_PAGE_MARGIN_MM: int = 15
    PAPER_A4_WIDTH_MM: float = 210.0
    PAPER_A4_HEIGHT_MM: float = 297.0
    PAPER_A5_WIDTH_MM: float = 148.0
    PAPER_A5_HEIGHT_MM: float = 210.0
    THERMAL_PAPER_WIDTH_MM: float = 80.0

    # ── Indian Business ─────────────────────────────────────────────────
    GSTIN_LENGTH: int = 15
    PAN_LENGTH: int = 10
    IFSC_LENGTH: int = 11
    PINCODE_LENGTH: int = 6
    PHONE_MIN_LENGTH: int = 10
    PHONE_MAX_LENGTH: int = 15
    DEFAULT_CURRENCY: str = "INR"
    DEFAULT_CURRENCY_SYMBOL: str = "₹"
    DEFAULT_COUNTRY: str = "India"
    DEFAULT_DATE_FORMAT: str = "%d-%m-%Y"
    DEFAULT_DATETIME_FORMAT: str = "%d-%m-%Y %H:%M:%S"
    FINANCIAL_YEAR_START_MONTH: int = 4  # April

    # ── Indian States (for GST) ─────────────────────────────────────────
    INDIAN_STATES: tuple[str, ...] = (
        "Andhra Pradesh", "Arunachal Pradesh", "Assam", "Bihar",
        "Chhattisgarh", "Goa", "Gujarat", "Haryana", "Himachal Pradesh",
        "Jharkhand", "Karnataka", "Kerala", "Madhya Pradesh",
        "Maharashtra", "Manipur", "Meghalaya", "Mizoram", "Nagaland",
        "Odisha", "Punjab", "Rajasthan", "Sikkim", "Tamil Nadu",
        "Telangana", "Tripura", "Uttar Pradesh", "Uttarakhand",
        "West Bengal", "Andaman and Nicobar Islands", "Chandigarh",
        "Dadra and Nagar Haveli and Daman and Diu", "Delhi", "Jammu and Kashmir",
        "Ladakh", "Lakshadweep", "Puducherry",
    )

    # ── GST State Codes ─────────────────────────────────────────────────
    GST_STATE_CODES: dict[str, str] = {
        "01": "Jammu and Kashmir", "02": "Himachal Pradesh",
        "03": "Punjab", "04": "Chandigarh", "05": "Uttarakhand",
        "06": "Haryana", "07": "Delhi", "08": "Rajasthan",
        "09": "Uttar Pradesh", "10": "Bihar", "11": "Sikkim",
        "12": "Arunachal Pradesh", "13": "Nagaland", "14": "Manipur",
        "15": "Mizoram", "16": "Tripura", "17": "Meghalaya",
        "18": "Assam", "19": "West Bengal", "20": "Jharkhand",
        "21": "Odisha", "22": "Chhattisgarh", "23": "Madhya Pradesh",
        "24": "Gujarat", "25": "Dadra and Nagar Haveli and Daman and Diu",
        "27": "Maharashtra", "28": "Andhra Pradesh", "29": "Karnataka",
        "30": "Goa", "31": "Lakshadweep", "32": "Kerala",
        "33": "Tamil Nadu", "34": "Puducherry", "35": "Andaman and Nicobar Islands",
        "36": "Telangana", "37": "Andhra Pradesh (New)", "38": "Ladakh",
    }

    # ── Backup ──────────────────────────────────────────────────────────
    BACKUP_FILE_EXTENSION: str = ".vbak"
    BACKUP_MAX_AUTO_BACKUPS: int = 10
    BACKUP_COMPRESSION_LEVEL: int = 6  # zlib: 0-9

    # ── Sync ────────────────────────────────────────────────────────────
    SYNC_BATCH_SIZE: int = 100
    SYNC_RETRY_ATTEMPTS: int = 3
    SYNC_RETRY_DELAY_SECONDS: int = 5
    SYNC_TIMEOUT_SECONDS: int = 30

    # ── UI ──────────────────────────────────────────────────────────────
    WINDOW_MIN_WIDTH: int = 1024
    WINDOW_MIN_HEIGHT: int = 680
    WINDOW_DEFAULT_WIDTH: int = 1280
    WINDOW_DEFAULT_HEIGHT: int = 800
    SIDEBAR_WIDTH: int = 260
    SIDEBAR_COLLAPSED_WIDTH: int = 64
    SPLASH_DISPLAY_SECONDS: int = 3
    ANIMATION_DURATION_MS: int = 250
    TOAST_DISPLAY_MS: int = 3000

    # ── License ─────────────────────────────────────────────────────────
    TRIAL_PERIOD_DAYS: int = 30
    GRACE_PERIOD_DAYS: int = 7
    LICENSE_CHECK_INTERVAL_HOURS: int = 24
    LICENSE_KEY_LENGTH: int = 25  # XXXXX-XXXXX-XXXXX-XXXXX-XXXXX

    # ── Background Jobs ─────────────────────────────────────────────────
    JOB_MAX_RETRIES: int = 3
    JOB_RETRY_DELAY_SECONDS: int = 60
    JOB_CLEANUP_DAYS: int = 30
    SCHEDULER_TICK_SECONDS: int = 60

    def __init__(self) -> None:
        raise TypeError(
            f"{self.__class__.__name__} is not meant to be instantiated. "
            "Access constants directly via class attributes."
        )
