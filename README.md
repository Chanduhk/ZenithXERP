# Vinyas Smart ERP

**Commercial-grade ERP desktop application for Indian SMEs.**

Built with PySide6 · SQLAlchemy · SQLite · Clean Architecture

---

## Quick Start

### Prerequisites

- Python 3.10+
- Windows 7 / 8 / 8.1 / 10 / 11

### Setup

```bash
# 1. Clone the repository
git clone <repository-url>
cd VinyasSmartERP

# 2. Create virtual environment
python -m venv .venv

# 3. Activate virtual environment
.venv\Scripts\activate

# 4. Install dependencies
pip install -r requirements.txt

# 5. Copy environment configuration
copy .env.example .env

# 6. Run the application
python main.py
```

### Development

```bash
# Install dev dependencies
pip install -r requirements.txt
pip install -e ".[dev]"

# Run tests
python -m pytest

# Run with debug logging
set LOG_LEVEL=DEBUG
python main.py
```

---

## Architecture

```
MVC + Clean Architecture + Repository Pattern + Service Layer + DI
```

| Layer | Responsibility |
|-------|---------------|
| **Views** | PySide6 UI components |
| **Controllers** | UI event handling, view-model binding |
| **Services** | Business logic, validation, orchestration |
| **Repositories** | Data access, query building |
| **Models** | SQLAlchemy ORM entities |
| **Core** | Shared kernel (constants, enums, exceptions, interfaces) |

### Key Principles

- **Dependency Injection** — Services are wired through a DI container
- **Repository Pattern** — All database access goes through repositories
- **Domain Events** — Decoupled communication between modules
- **Result Pattern** — Explicit error handling without exceptions in the service layer
- **Soft Delete** — No data is ever permanently deleted
- **Audit Trail** — Every critical action is logged with before/after values
- **Sync-Ready** — Every table includes UUID, timestamps, and sync metadata

---

## Project Structure

```
VinyasSmartERP/
├── main.py              # Entry point
├── app/
│   ├── core/            # Shared kernel
│   ├── config/          # Configuration system
│   ├── logging/         # Structured logging
│   ├── database/        # Engine, session, migrations
│   ├── models/          # ORM models
│   ├── repositories/    # Data access layer
│   ├── services/        # Business logic
│   ├── controllers/     # UI controllers
│   ├── views/           # PySide6 views
│   ├── widgets/         # Reusable UI components
│   ├── themes/          # QSS stylesheets
│   └── utils/           # Utility functions
├── assets/              # Icons, images, fonts
├── resources/           # Templates
├── tests/               # Unit and integration tests
└── docs/                # Documentation
```

---

## License

Proprietary — © Vinyas Technologies. All rights reserved.
