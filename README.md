# ZenithX ERP

**Commercial-grade ERP desktop application for SMEs.**

ZenithX ERP is a comprehensive desktop business management application built for modern operations. It integrates billing, inventory, reporting, and financial tracking into a single, fully offline-capable desktop package.

## Key Capabilities

- **Company Management**: Multi-company support, customizable logos, taglines, and configurable invoice/quotation terms.
- **Authentication**: Isolated user authentication and authorization logic.
- **Master Data**: Complete lifecycle management for Customers, Vendors, Products, and Services.
- **Billing & Quotes**: End-to-end workflows for Quotations, Invoices, and Vendor Bills.
- **Returns**: Full support for Sales Returns and Vendor Returns.
- **Inventory & Stock**: Synchronized inventory movements linked directly to invoicing, billing, and returns.
- **Payments**: Comprehensive tracking of receivables and payables.
- **Reports**: Powerful backend-generated data insights including Sales Register, Purchase Register, Stock, Payments, and Returns.
- **GST & Financials**: Robust backend-authoritative tax engine supporting Taxable amounts, CGST, SGST, IGST, and Total Tax calculations.
- **Document Generation**: Canonical document templating with robust PDF export, instant Print preview, and fully offline-capable headless Chromium document rendering.
- **Local Operation**: 100% local, self-contained desktop deployment using an embedded SQLite database and local filesystem storage.

## Architecture

The application is built on a highly modular and secure stack, explicitly separating business logic from the user interface presentation.

```text
React + TypeScript
        ↓
Tauri Desktop Shell
        ↓
FastAPI Backend
        ↓
Services / Repositories
        ↓
SQLite
```

### Component Responsibilities

- **Frontend (React + TypeScript + Vite)**: Handles presentation, UI workflows, routing, forms, document preview, and user interaction.
- **Backend (FastAPI + Python)**: The ultimate source of truth. Handles business logic, financial calculations, GST math, data validation, authentication, and PDF rendering coordination.
- **Database (SQLite)**: Secure, persistent local ERP database.
- **Desktop Shell (Tauri + Rust)**: Manages the desktop application lifecycle, system integration, and orchestrates the FastAPI sidecar process.
- **Document Renderer (Playwright/Chromium)**: Bundled directly into the production application, enabling completely offline, high-fidelity PDF rendering using the canonical React document template.

## Data and Security Principles

- **Backend Authority**: The backend is the definitive source of truth. Financial calculations, validations, and tax logic are never duplicated or trusted from the client.
- **Company Isolation**: Data is strictly isolated by the active company context.
- **Authenticated Access**: All backend APIs enforce strict JWT-based authentication.
- **Local Persistence**: Data remains entirely on the user's local machine.

## Document Generation

ZenithX ERP uses a unified canonical document pipeline for high-fidelity document generation:

```text
Application
  ↓
FastAPI Document Endpoint
  ↓
Local Production Render Route
  ↓
Bundled Playwright Chromium
  ↓
Canonical React Document Template
  ↓
PDF Download
```

- **PDF Export**: Both Invoice and Quotation PDF generation operates locally using a bundled headless Chromium runtime. No active internet connection is required.
- **Print**: Uses the canonical document template and routes through the standard system print dialog.
- **Share**: This feature is currently marked as "Coming Soon".

## Offline / Local Architecture

ZenithX ERP is a self-contained desktop application designed for 100% offline operation.

The production package contains all required runtime components. **End users do not need to install Python, Node.js, Playwright, or Chromium.** The application bundles its own Chromium binary specifically for offline PDF rendering.

*(Note: Dependencies like Python, Node.js, and Playwright are only required for source-level development, not for the installed application).*

## Technology Stack

- **Frontend**: React, TypeScript, Vite, TailwindCSS
- **Backend**: Python, FastAPI, SQLAlchemy, Pydantic, Playwright (Chromium)
- **Database**: SQLite (via aiosqlite)
- **Desktop Shell**: Tauri, Rust
- **Packaging**: PyInstaller (Backend), Tauri Bundler (MSI/NSIS)

## Project Structure

```text
/
├── app/
│   ├── api/            # FastAPI routers and endpoints
│   ├── core/           # Security, dependencies, config
│   ├── database/       # SQLAlchemy models and migrations
│   ├── models/         # Database models
│   ├── repositories/   # Data access layer
│   ├── schemas/        # Pydantic validation schemas
│   └── services/       # Business logic and PDF rendering
├── assets/             # Static application assets
├── frontend/
│   ├── src/            # React application source code
│   └── src-tauri/      # Tauri Rust configuration and build scripts
├── playwright_browsers/# Bundled Chromium storage location
├── resources/          # Additional bundled resources
├── build_backend.py    # PyInstaller backend compilation script
├── main.py             # FastAPI entrypoint
├── pyproject.toml      # Python package metadata (uv)
├── requirements.txt    # Python dependencies
├── QUICKSTART.md       # Developer quick start guide
└── README.md           # Project documentation
```

## Development Requirements

To build and run ZenithX ERP from source, you need:
- Windows OS
- Python 3.10+
- Node.js & npm
- Rust & Cargo
- `uv` (recommended for Python environment management)
- Git

## Development Setup

1. **Clone the repository:**
   ```bash
   git clone <repository-url>
   cd <repository-name>
   ```

2. **Backend Setup:**
   ```bash
   uv venv
   uv pip install -r requirements.txt
   uv pip install playwright
   uv run playwright install chromium
   ```

3. **Frontend Setup:**
   ```bash
   cd frontend
   npm install
   ```

4. **Run the Application:**
   ```bash
   npm run tauri dev
   ```
   *(This launches the Vite dev server, starts the FastAPI backend sidecar, and opens the Tauri desktop window).*

## Testing

Run the Python backend test suite (requires the virtual environment to be active):
```bash
uv run pytest
```

The test suite validates backend API endpoints, authentication flows, business logic, GST calculations, database relationships, and isolated component behaviors.

## Production Build

The production compilation process packages the backend into a standalone executable, bundles the React frontend, and creates the final MSI/NSIS Windows installers.

```bash
cd frontend
npm run build:all
```

This single command orchestrates:
1. Compiling the Vite frontend (`npm run build`).
2. Packaging the FastAPI backend and bundling the Playwright Chromium cache (`build_backend.py` via PyInstaller).
3. Compiling the Tauri Rust binary and generating the `.msi` and `.exe` installers (`tauri build`).

## End-User Installation

End users install ZenithX ERP simply by executing the generated `ZenithX ERP_1.0.1_x64_en-US.msi` or `ZenithX ERP_1.0.1_x64-setup.exe` package. 

The installer extracts the pre-compiled backend, the bundled Chromium environment, and the application shell directly to `C:\Program Files\ZenithX ERP`. **No additional dependencies or internet access are required for the application to function.**

## Application Data

In production, application data is securely persisted in the user's local AppData directory:
- **Database**: `%APPDATA%\ZenithXERP\database\zenithx.db`
- **Logs**: `%APPDATA%\ZenithXERP\logs`

These paths contain the authoritative ERP data and should be targeted for backups or migration.

## Current Limitations

- **Share functionality**: Currently marked as "Coming Soon".

## License

Proprietary — © ZenithX ERP. All rights reserved.
